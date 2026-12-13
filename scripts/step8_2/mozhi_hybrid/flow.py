"""Hybrid flow as pure node functions over one state dict (each node can become a LangGraph node; no LangGraph here).

    normalize -> classify -> apply_rules -(rules fired)-> reclassify -> retrieve -> correct_llm -> merge -(changes)-> explain -> assemble
                                         \\-(no rule)----------------/                                 \\-(none)-----------------/
The classifier, E5 + ChromaDB retrieval, Qwen prompts and decoding are the frozen ones. When a rule fires, classification and retrieval
are repeated on the rule-corrected sentence, so the LLM sees only what is left and relevant rules are retrieved for that.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from mozhi_llm import config as C
from mozhi_llm import evidence as EV
from mozhi_llm import nodes as N
from mozhi_llm import prompts as PR
from mozhi_llm import schema as S
from mozhi_proto import engines as EN
from mozhi_proto import guards as GD

from . import __version__, explain as X, merge as MG, output, sandhi

ORDER = ["normalize", "classify", "apply_rules", "reclassify", "retrieve", "correct_llm", "merge", "explain", "assemble"]


class HybridCorrector(EN.QwenCorrector):
    """The 8.1.0 Qwen corrector; it also accepts 'no classifier' for the ablation (identical prompt otherwise)."""

    def correct(self, text, classifier, rules):
        if classifier is not None:
            return super().correct(text, classifier, rules)
        r = EN._ask(self.backend, PR.stage_a_messages(text, EV.label_view(None, None, None), rules), "A",
                    S.stage_a_schema() if self.guided else None, lambda raw, fin: GD.check_correction(text, raw, fin, self.lexicon))
        return r if r["ok"] else r | {"corrected_text": text, "edits": []}


@dataclass
class Services:
    classifier: object
    embedder: object
    retriever: object
    retrieval_config: object
    kb: object
    corrector: object
    explainer: object = None            # None: no LLM explanations (ablations measure correction only)
    r: int = C.DEFAULT_R
    use_classifier: bool = True         # ablation switches; both stay on in the product
    use_rag: bool = True
    info: dict = field(default_factory=dict)


def _t(s, node):
    return s.get("trace", []) + [node]


def normalize(s, sv):
    text = N.normalize({"text": s["text"]}, sv)["normalized"]
    if not text:
        raise ValueError("empty input")
    return s | {"normalized": text, "trace": ["normalize"]}


def _predict(text, sv):
    return N.classify({"normalized": text}, sv)["classifier"] if sv.use_classifier else None


def classify(s, sv):
    p = _predict(s["normalized"], sv)
    return s | {"classifier": p, "remaining": p, "trace": _t(s, "classify")}


def apply_rules(s, sv):
    text, hits = sandhi.correct(s["normalized"])
    return s | {"ruled": text, "hits": hits, "trace": _t(s, "apply_rules")}


def route_after_rules(s) -> str:
    return "reclassify" if s["hits"] else "retrieve"


def reclassify(s, sv):
    return s | {"remaining": _predict(s["ruled"], sv), "trace": _t(s, "reclassify")}


def retrieve(s, sv):
    if not sv.use_rag:
        return s | {"evidence": None, "rules": [], "trace": _t(s, "retrieve")}
    x = N.retrieve({"normalized": s["ruled"], "classifier": s["remaining"]}, sv)
    return s | {"evidence": x["evidence"], "rules": x["rules"], "trace": _t(s, "retrieve")}


def correct_llm(s, sv):
    return s | {"llm": sv.corrector.correct(s["ruled"], s["remaining"], s["rules"]), "trace": _t(s, "correct_llm")}


def merge(s, sv):
    m = MG.merge(s["normalized"], s["ruled"], s["hits"], s["llm"]["corrected_text"], s["llm"]["edits"])
    return s | {"merged": m, "trace": _t(s, "merge")}


def route_after_merge(s) -> str:
    return "explain" if s["merged"]["changes"] else "assemble"


def _explain_one(s, c, sv):
    if c["source"] == "rule":
        x = X.rule_explanation(c["hit"], c["incorrect_text"], c["final_word"], c["next_word"])
        rid = c["hit"]["rule_id"]
        return sv.kb.entries[rid].labels[0], {"rule_id": rid, "status": "rule_template", **x}
    e = c["edit"]
    cat = e.get("error_category") or C.OTHER
    x = X.letter_explanation(e["incorrect_text"], e["corrected_text"], cat)
    if x:
        return cat, x | {"status": "letter_template"}
    none = {"rule_id": None, "status": "not_available", "text": None, "steps": []}
    if sv.explainer is None or not s["rules"]:
        return cat, none
    y = sv.explainer.explain(s["ruled"], s["merged"]["corrected_text"], e, s["rules"])
    said = " ".join([y.get("explanation_tamil") or ""] + list(y.get("rule_application_steps") or []))
    good = y["ok"] and y.get("evidence_status") == "grounded" and all(
        w.strip(X.PUNCT) in said for w in (e["incorrect_text"] + " " + e["corrected_text"]).split())
    return cat, ({"rule_id": y["rule_id"], "status": "llm_unverified", "text": y["explanation_tamil"],
                  "steps": y["rule_application_steps"]} if good else none) | {"llm_answer": y}


def explain(s, sv):
    out = []
    for c in s["merged"]["changes"]:
        cat, x = _explain_one(s, c, sv)
        out.append(c | {"category": cat, "explanation": x})
    return s | {"merged": s["merged"] | {"changes": out}, "trace": _t(s, "explain")}


def assemble(s, sv):
    trace = {"version": __version__, "nodes": _t(s, "assemble"), "corrector": sv.corrector.name, "r": sv.r, "classifier": sv.use_classifier,
             "rag": sv.use_rag, "labels_after_rules": (s["remaining"] or {}).get("predicted_labels")} | sv.info
    return s | {"output": output.build(s["normalized"], s["merged"], s["llm"], sv.kb, s["classifier"], s["remaining"], s["evidence"], trace)}


def run_state(text: str, sv: Services) -> dict:
    s = apply_rules(classify(normalize({"text": text}, sv), sv), sv)
    if route_after_rules(s) == "reclassify":
        s = reclassify(s, sv)
    s = merge(correct_llm(retrieve(s, sv), sv), sv)
    if route_after_merge(s) == "explain":
        s = explain(s, sv)
    return assemble(s, sv)


def run(text: str, sv: Services) -> dict:
    return run_state(text, sv)["output"]


def from_phase8(old, backend=None) -> Services:
    """Services from mozhi_llm.pipeline.demo_services: the same loaded classifier, E5, ChromaDB index, KB and Qwen model."""
    be = backend or old.backend
    return Services(old.classifier, old.embedder, old.retriever, old.retrieval_config, old.kb, HybridCorrector(be, old.lexicon, old.guided),
                    EN.QwenExplainer(be, old.kb, old.guided), old.r, info=dict(old.info))
