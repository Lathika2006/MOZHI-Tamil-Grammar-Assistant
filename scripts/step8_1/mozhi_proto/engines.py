"""Replaceable correction and explanation engines (fix 4).

The pipeline only needs the two small interfaces below, so a rule-based or hybrid engine can later be added or put in
front of the LLM without touching the flow, the output format or the LangGraph nodes.

Corrector.correct(text, classifier, rules)  -> dict with
    ok, corrected_text, edits, unchanged_errors, confidence, warnings, problems, attempts
Explainer.explain(text, corrected, edit, rules) -> dict with
    ok, rule_id, evidence_status, explanation_tamil, rule_application_steps, warnings, problems, attempts
"""
from __future__ import annotations

from typing import Protocol

from mozhi_llm import backends as B
from mozhi_llm import config as C
from mozhi_llm import evidence as EV
from mozhi_llm import prompts as PR
from mozhi_llm import schema as S

from . import guards as GD


class Corrector(Protocol):
    name: str
    def correct(self, text: str, classifier: dict, rules: list) -> dict: ...


class Explainer(Protocol):
    name: str
    def explain(self, text: str, corrected: str, edit: dict, rules: list) -> dict: ...


def _ask(backend, messages, kind, schema, check) -> dict:
    """One call and at most one repair, as in 8.0.0. check(raw, finish_reason) -> dict with ok and problems."""
    attempts, msgs, chk = [], messages, None
    for _ in range(1 + C.REPAIR_ATTEMPTS):
        g = backend.generate([B.GenRequest(kind.lower(), msgs, C.DECODING["max_tokens"][kind], schema, kind)])[0]
        chk = check(g.text, g.finish_reason)
        attempts.append({"raw": g.text, "finish_reason": g.finish_reason, "seconds": g.seconds, "ok": chk["ok"],
                         "problems": chk["problems"]})
        if chk["ok"]:
            break
        msgs = PR.repair_messages(messages, g.text, chk["problems"])
    return chk | {"attempts": attempts}


class QwenCorrector:
    """Stage A of the frozen configuration: same prompt, decoding and repair policy."""
    name = "qwen3_8b_stage_a"

    def __init__(self, backend, lexicon=frozenset(), guided=True):
        self.backend, self.lexicon, self.guided = backend, lexicon, guided

    def correct(self, text, classifier, rules):
        msgs = PR.stage_a_messages(text, EV.label_view("predicted", classifier, None), rules)
        r = _ask(self.backend, msgs, "A", S.stage_a_schema() if self.guided else None,
                 lambda raw, fin: GD.check_correction(text, raw, fin, self.lexicon))
        if not r["ok"]:
            r.update(corrected_text=text, edits=[])
        return r


class QwenExplainer:
    """Stage B of the frozen configuration: same prompt, decoding and repair policy."""
    name = "qwen3_8b_stage_b"

    def __init__(self, backend, kb, guided=True):
        self.backend, self.kb, self.guided = backend, kb, guided

    def explain(self, text, corrected, edit, rules):
        ids = [r["rule_id"] for r in rules]
        return _ask(self.backend, PR.stage_b_messages(text, corrected, edit, rules), "B",
                    S.stage_b_schema(ids) if self.guided else None,
                    lambda raw, fin: GD.check_explanation(raw, edit, ids, self.kb, fin, original=text + corrected))
