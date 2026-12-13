"""Graph nodes. Each one calls the 8.2.0 function of the same step; what is new here is only what happens when a step fails."""
from __future__ import annotations

import time
from dataclasses import replace
from types import SimpleNamespace

from langgraph.runtime import Runtime

from mozhi_hybrid import flow as FL
from mozhi_llm import config as C
from mozhi_llm import tamil_text as T

from . import response as R
from . import worker as W
from .state import GraphContext, MozhiState

KIND = {W.LLMBusy: "busy", W.LLMTimeout: "timeout", W.LLMUnavailable: "unavailable"}


def failure(component: str, e) -> dict:
    """e: an exception, or a kind such as "not_loaded"."""
    if isinstance(e, str):
        return {"component": component, "kind": e, "detail": None}
    return {"component": component, "kind": KIND.get(type(e), "error"), "detail": f"{type(e).__name__}: {e}"[:300]}


def node(f):
    """Adds the graph path and the time of the node."""
    def run(state: MozhiState, runtime: Runtime[GraphContext]) -> dict:
        t0 = time.perf_counter()
        up = f(dict(state), runtime.context)
        return up | {"path": [f.__name__], "timings": [{"node": f.__name__, "seconds": round(time.perf_counter() - t0, 4)}]}
    run.__name__ = f.__name__
    return run


def _new(s, out) -> dict:
    """The 8.2.0 functions return the whole state; LangGraph needs only the changed keys."""
    return {k: v for k, v in out.items() if k not in s or s[k] is not v}


def _ran(s, name):
    return s.get("trace", []) + [name]


# ------------------------------------------------------------------------------------------------ input
@node
def validate_input(s, c):
    text, why = s.get("text"), None
    if not isinstance(text, str) or not T.normalize(text):
        why = "empty_input"
    elif len(T.normalize(text)) > c.limits.max_chars:
        why = "input_too_long"
    elif not any(T.is_tamil(ch) for ch in text):
        why = "not_tamil"
    if why:
        return {"invalid": why}
    return {"invalid": None} | _new(s, FL.normalize(s, c.services))


def route_after_input(s) -> str:
    return "respond" if s["invalid"] else "classify"


# ------------------------------------------------------------------------------- classification, rules, retrieval
@node
def classify(s, c):
    down = {"classifier": None, "remaining": None, "trace": _ran(s, "classify")}
    if c.services.use_classifier and c.services.classifier is None:
        return down | {"failures": [failure("classifier", "not_loaded")]}
    try:
        return _new(s, FL.classify(s, c.services))
    except Exception as e:  # noqa: BLE001
        return down | {"failures": [failure("classifier", e)]}


@node
def apply_rules(s, c):
    try:
        return _new(s, FL.apply_rules(s, c.services))
    except Exception as e:  # noqa: BLE001
        return {"ruled": s["normalized"], "hits": [], "trace": _ran(s, "apply_rules"), "failures": [failure("sandhi_rules", e)]}


def route_after_rules(s) -> str:
    down = any(f["component"] == "classifier" for f in s.get("failures", []))
    return "retrieve" if down else FL.route_after_rules(s)


@node
def reclassify(s, c):
    try:
        return _new(s, FL.reclassify(s, c.services))
    except Exception as e:  # noqa: BLE001 - the first prediction would list errors the rules have already fixed
        return {"remaining": None, "trace": _ran(s, "reclassify"), "failures": [failure("classifier", e)]}


@node
def retrieve(s, c):
    sv = c.services
    up = {"llm_state": "not_loaded" if sv.corrector is None else c.worker.status()}
    down = up | {"evidence": None, "rules": [], "trace": _ran(s, "retrieve")}
    if sv.use_rag and (sv.embedder is None or sv.retriever is None):
        return down | {"failures": [failure("retrieval", "not_loaded")]}
    err = None
    for _ in range(2):                                                # one retry: an index read can fail for a moment
        try:
            return _new(s, FL.retrieve(s, sv)) | up
        except Exception as e:  # noqa: BLE001
            err = e
    return down | {"failures": [failure("retrieval", err)]}


def route_after_retrieval(s) -> str:
    return "correct_llm" if s["llm_state"] == "ready" else "rules_only"


# ------------------------------------------------------------------------------------------------ correction
@node
def correct_llm(s, c):
    try:
        out = c.worker.call(lambda: FL.correct_llm(s, c.services), c.limits.correct_s)
    except Exception as e:  # noqa: BLE001
        return {"trace": _ran(s, "correct_llm"), "failures": [failure("llm_correction", e)]}
    up = _new(s, out)
    if not up["llm"]["ok"]:                                           # still invalid after the repair; 8.2.0 keeps the rule corrections
        up["failures"] = [failure("llm_correction", "invalid_answer")]
    return up


def route_after_llm(s) -> str:
    return "merge_validate" if s.get("llm") else "rules_only"


def _no_llm(s) -> dict:
    return {"ok": False, "corrected_text": s["ruled"], "edits": [], "unchanged_errors": [], "attempts": [], "problems": ["llm_not_used"]}


@node
def rules_only(s, c):
    """Fallback: an empty LLM result, so the rule corrections go on alone."""
    up = {"llm": _no_llm(s), "trace": _ran(s, "rules_only")}
    if not any(f["component"] == "llm_correction" for f in s.get("failures", [])):
        up["failures"] = [failure("llm_correction", s["llm_state"])]
    return up


@node
def merge_validate(s, c):
    try:
        return _new(s, FL.merge(s, c.services))
    except Exception as e:  # noqa: BLE001 - once more without the LLM changes; a second error ends the request
        s2 = s | {"llm": _no_llm(s) | {"attempts": s["llm"].get("attempts", [])}}
        return _new(s, FL.merge(s2, c.services)) | {"failures": [failure("validation", e)]}


def route_after_merge(s) -> str:
    return FL.route_after_merge(s)


# ------------------------------------------------------------------------------------------------ explanation
class _GuardedExplainer:
    """The 8.2.0 explainer behind the worker. A failure leaves the correction without an explanation."""

    def __init__(self, c, failures):
        self.c, self.failures = c, failures

    def explain(self, *a):
        try:
            return self.c.worker.call(lambda: self.c.services.explainer.explain(*a), self.c.limits.explain_s)
        except Exception as e:  # noqa: BLE001
            self.failures.append(failure("llm_explanation", e))
            return {"ok": False, "problems": [self.failures[-1]["kind"]], "attempts": []}


def _category(ch, sv) -> str:
    if ch["source"] == "llm":
        return ch["edit"].get("error_category") or C.OTHER
    try:
        return sv.kb.entries[ch["hit"]["rule_id"]].labels[0]
    except Exception:  # noqa: BLE001
        return C.OTHER


@node
def explain(s, c):
    """Same order as 8.2.0: rule template, letter template, Qwen3-8B."""
    bad, changes = [], []
    sv = replace(c.services, explainer=_GuardedExplainer(c, bad)) if c.services.explainer is not None else c.services
    for ch in s["merged"]["changes"]:
        try:
            cat, x = FL._explain_one(s, ch, sv)
        except Exception as e:  # noqa: BLE001
            bad.append(failure("explanation", e))
            cat, x = _category(ch, sv), {"rule_id": None, "status": "not_available", "text": None, "steps": []}
        changes.append(ch | {"category": cat, "explanation": x})
    return {"merged": s["merged"] | {"changes": changes}, "trace": _ran(s, "explain")} | ({"failures": bad} if bad else {})


# ------------------------------------------------------------------------------------------------ output
@node
def assemble(s, c):
    sv, down = c.services, {f["component"] for f in s.get("failures", [])}
    sv = replace(sv, corrector=sv.corrector or SimpleNamespace(name="none"), use_classifier=sv.use_classifier and "classifier" not in down,
                 use_rag=sv.use_rag and "retrieval" not in down)       # the trace must not claim a component that did not work
    return _new(s, FL.assemble(s, sv))


@node
def respond(s, c):
    return {"response": R.build(s, c.services)}
