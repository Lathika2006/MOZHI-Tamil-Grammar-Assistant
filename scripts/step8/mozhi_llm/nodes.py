"""Single-sentence processing as pure node functions over one state dict: the interface for the later LangGraph
integration (Phase 9 wraps these nodes; nothing here imports LangGraph).

    normalize -> classify -> retrieve -> correct -> verify_correction -> explain -> verify_explanation -> assemble

Conditional edges (implemented by `route_*` and by `run`): a correction that fails verification is repaired once,
then the node abstains (sentence returned unchanged, uncertainty high); no edits -> assemble directly.
`Services` bundles the loaded components (classifier, embedder, retriever, KB, LLM backend, frozen settings).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict

from . import backends as B
from . import config as C
from . import evidence as EV
from . import prompts as PR
from . import schema as S
from . import tamil_text as T
from . import validators as V


class MozhiState(TypedDict, total=False):
    text: str
    normalized: str
    classifier: dict          # mozhi6 prediction (labels, probabilities, thresholds, status)
    evidence: dict            # evidence.retrieval_record (frozen Phase 7 retrieval, K = 10)
    rules: list               # compact rules shown to the LLM (top R)
    draft: dict               # Stage A raw answers (attempts)
    verification_a: dict      # validators.validate_stage_a result
    explanations: list        # Stage B results aligned with the verified edits
    output: dict              # mozhi.llm.output/1
    warnings: list
    trace: dict


@dataclass
class Services:
    classifier: object        # mozhi6.infer.MozhiBertClassifier
    embedder: object          # mozhi_rag.embeddings.HFEmbedder (E5-base, query prefix)
    retriever: object         # mozhi_rag.retriever.Retriever(ChromaBackend)
    retrieval_config: object  # frozen label_boosted RetrievalConfig
    kb: object
    backend: object           # loaded LLM backend
    r: int = C.DEFAULT_R
    lexicon: frozenset = frozenset()
    guided: bool = True
    info: dict = field(default_factory=dict)


def normalize(state: MozhiState, sv: Services) -> MozhiState:
    return state | {"normalized": T.normalize(state["text"]), "warnings": [], "trace": {"nodes": ["normalize"]}}


def classify(state, sv):
    p = sv.classifier.predict(state["normalized"])
    pred = {"predicted_labels": p["predicted_error_labels"], "probabilities": p["probabilities"],
            "thresholds": p["thresholds"], "error_detection_status": p["error_detection_status"]}
    return state | {"classifier": pred, "trace": _t(state, "classify")}


def retrieve(state, sv):
    q = sv.embedder.encode([state["normalized"]], "query")[0]
    res = sv.retriever.retrieve(q, sv.retrieval_config, pred=state["classifier"])
    rec = EV.retrieval_record(res, "interactive", "label_boosted")
    return state | {"evidence": rec, "rules": EV.rules_for_prompt(rec, sv.kb, sv.r), "trace": _t(state, "retrieve")}


def correct(state, sv, repair: bool = False):
    lv = EV.label_view("predicted", state["classifier"], None)
    msgs = PR.stage_a_messages(state["normalized"], lv, state["rules"])
    prev = (state.get("draft") or {}).get("attempts", [])
    if repair and prev:
        msgs = PR.repair_messages(msgs, prev[-1]["raw"], state["verification_a"]["problems"])
    g = sv.backend.generate([B.GenRequest("a", msgs, C.DECODING["max_tokens"]["A"],
                                          S.stage_a_schema() if sv.guided else None, "A")])[0]
    att = prev + [{"raw": g.text, "finish_reason": g.finish_reason, "seconds": g.seconds}]
    return state | {"draft": {"attempts": att}, "trace": _t(state, "correct")}


def verify_correction(state, sv):
    a = state["draft"]["attempts"][-1]
    chk = V.validate_stage_a(state["normalized"], a["raw"], a["finish_reason"], sv.lexicon)
    return state | {"verification_a": chk, "trace": _t(state, "verify_correction")}


def route_after_verification(state) -> str:
    if state["verification_a"]["ok"]:
        return "explain" if state["verification_a"]["edits"] else "assemble"
    return "correct_repair" if len(state["draft"]["attempts"]) <= C.REPAIR_ATTEMPTS else "assemble"


def explain(state, sv):
    chk, out = state["verification_a"], []
    allowed = [r["rule_id"] for r in state["rules"]]
    for e in chk["edits"]:
        msgs = PR.stage_b_messages(state["normalized"], chk["corrected_text"], e, state["rules"])
        x = None
        for attempt in range(1 + C.REPAIR_ATTEMPTS):
            g = sv.backend.generate([B.GenRequest("b", msgs, C.DECODING["max_tokens"]["B"],
                                                  S.stage_b_schema(allowed) if sv.guided else None, "B")])[0]
            x = V.validate_stage_b(g.text, e, allowed, sv.kb, g.finish_reason)
            if x["ok"]:
                break
            msgs = PR.repair_messages(msgs, g.text, x["problems"])
        out.append(x)
    return state | {"explanations": out, "trace": _t(state, "explain")}


def verify_explanation(state, sv):
    # Stage B answers were validated inside `explain` (with one repair); this node records the outcome.
    bad = [i for i, x in enumerate(state.get("explanations", [])) if x and not x["ok"]]
    w = state.get("warnings", []) + [f"explanation {i + 1} failed validation" for i in bad]
    return state | {"warnings": w, "trace": _t(state, "verify_explanation")}


def assemble(state, sv):
    chk = state.get("verification_a") or {"edits": [], "corrected_text": state["normalized"], "warnings": []}
    abstained = not chk.get("ok", False)
    a = {"corrected_text": chk["corrected_text"], "edits": chk.get("edits", []), "confidence": chk.get("confidence"),
         "warnings": chk.get("warnings", [])}
    out = V.assemble_output(state["normalized"], a, state.get("explanations", []), sv.kb, pred=state["classifier"],
                            record=state.get("evidence"), abstained=abstained,
                            trace=state.get("trace", {}) | {"retrieval_k": C.RAG_K, "r": sv.r,
                                                             "prompt_version": PR.PROMPT_VERSION} | sv.info)
    return state | {"output": out}


def run(text: str, sv: Services) -> dict:
    """Sequential driver with the same control flow LangGraph will express as edges."""
    s = normalize({"text": text}, sv)
    s = classify(s, sv)
    s = retrieve(s, sv)
    s = verify_correction(correct(s, sv), sv)
    route = route_after_verification(s)
    if route == "correct_repair":
        s = verify_correction(correct(s, sv, repair=True), sv)
        route = "explain" if s["verification_a"]["ok"] and s["verification_a"]["edits"] else "assemble"
    if route == "explain":
        s = verify_explanation(explain(s, sv), sv)
    return assemble(s, sv)["output"]


def _t(state, node):
    t = dict(state.get("trace", {}))
    t["nodes"] = t.get("nodes", []) + [node]
    return t
