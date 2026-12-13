"""Single-sentence flow as pure node functions over one state dict (the interface for Phase 9; no LangGraph here).

    normalize -> classify -> retrieve -> correct -> (edits?) -> explain -> assemble
                                             \\---- no edits --------------/
normalize, classify and retrieve are the frozen 8.0.0 nodes. Repair and validation happen inside the engines.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from mozhi_llm import config as C
from mozhi_llm import nodes as N

from . import __version__, output

ORDER = ["normalize", "classify", "retrieve", "correct", "explain", "assemble"]


@dataclass
class Services:
    classifier: object
    embedder: object
    retriever: object
    retrieval_config: object
    kb: object
    corrector: object           # engines.Corrector
    explainer: object           # engines.Explainer
    r: int = C.DEFAULT_R
    info: dict = field(default_factory=dict)


def normalize(state, sv):
    s = N.normalize(state, sv)
    if not s["normalized"]:
        raise ValueError("empty input")
    return s


classify, retrieve = N.classify, N.retrieve


def correct(state, sv):
    r = sv.corrector.correct(state["normalized"], state["classifier"], state["rules"])
    return state | {"correction": r, "trace": N._t(state, "correct")}


def route_after_correction(state) -> str:
    return "explain" if state["correction"]["ok"] and state["correction"]["edits"] else "assemble"


def explain(state, sv):
    c = state["correction"]
    x = [sv.explainer.explain(state["normalized"], c["corrected_text"], e, state["rules"]) for e in c["edits"]]
    return state | {"explanations": x, "trace": N._t(state, "explain")}


def assemble(state, sv):
    trace = state.get("trace", {}) | {"version": __version__, "corrector": sv.corrector.name,
                                      "explainer": sv.explainer.name, "r": sv.r} | sv.info
    out = output.build(state["normalized"], state["correction"], state.get("explanations", []), sv.kb,
                       state["classifier"], trace)
    return state | {"output": out}


def run_state(text: str, sv: Services) -> dict:
    """Sequential driver with the control flow Phase 9 will express as edges. Returns the whole state."""
    s = retrieve(classify(normalize({"text": text}, sv), sv), sv)
    s = correct(s, sv)
    if route_after_correction(s) == "explain":
        s = explain(s, sv)
    return assemble(s, sv)


def run(text: str, sv: Services) -> dict:
    return run_state(text, sv)["output"]


def from_phase8(old) -> Services:
    """Services from mozhi_llm.pipeline.demo_services (the frozen models and settings)."""
    from .engines import QwenCorrector, QwenExplainer
    return Services(old.classifier, old.embedder, old.retriever, old.retrieval_config, old.kb,
                    QwenCorrector(old.backend, old.lexicon, old.guided), QwenExplainer(old.backend, old.kb, old.guided),
                    old.r, dict(old.info))
