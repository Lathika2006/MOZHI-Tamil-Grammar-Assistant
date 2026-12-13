"""The evidence the LLM sees: a compact, deterministic view of the frozen Phase 7 retrieval result.

Retrieval itself is unchanged (frozen configuration, K = 10). Phase 8 only chooses how many of the ten ranked rules
(R) are shown to the LLM and shortens long fields at letter boundaries; every rule text and source reference in the
final output is copied from Knowledge Base v1.2, never generated.
"""
from __future__ import annotations

from . import config as C
from . import tamil_text as T

FIELD_LIMITS = {  # characters, fixed before any LLM output was seen (token budget: Qwen ~1.1 tokens per Tamil char)
    "rule_ta": 280, "summary_en": 240, "example": 90, "example_sentence": 160, "exceptions": 160}
LABEL_HINT = {  # direction of each label in plain words (config.LABEL_SEMANTICS of Phase 7, shortened)
    "RWE_M": "a confusable letter (ல/ள/ழ, ர/ற, ந/ன/ண) gave another real word; restore the intended letter",
    "RWE_KN": "a short/long vowel swap gave another real word; restore the intended vowel length",
    "SE_VA": "a required vallina mei (க்/ச்/த்/ப்) is MISSING; the correction ADDS it",
    "SE_VD": "an unnecessary vallina mei (க்/ச்/த்/ப்) is PRESENT; the correction DELETES it",
    "NWE_INS": "an extra letter was inserted (non-word); the correction deletes it",
    "NWE_SUB": "a letter was substituted (non-word); the correction restores it",
    "NWE_DEL": "a letter was deleted (non-word); the correction re-inserts it",
    "NWE_TPN": "two adjacent letters were swapped (non-word); the correction swaps them back",
}


def clip(s: str, n: int) -> str:
    s = T.normalize(s or "")
    if len(s) <= n:
        return s
    out, total = [], 0
    for l in T.letters(s):
        if total + len(l) > n - 1:
            break
        out.append(l)
        total += len(l)
    return "".join(out).rstrip() + "…"


def retrieval_record(result, input_id: str, mode: str, k: int = C.RAG_K) -> dict:
    """What is cached per input and mode: the ranked rule IDs with their scores (rule text comes from the KB)."""
    return {"input_id": input_id, "mode": mode, "status": result.status, "label_states": result.label_states,
            "ranked": [{"rule_id": h.rule_id, "score": round(h.score, 6), "semantic": round(h.semantic, 6),
                        "boost": round(h.boost, 6), "matched_labels": h.matched_labels} for h in result.ranked[:k]],
            "taxonomy_hits": [r for r, _ in result.taxonomy_hits], "config": result.config,
            "seconds": round(result.seconds, 6)}


def compact_rule(entry) -> dict:
    f = entry.fields
    return {"rule_id": entry.rule_id, "title_ta": entry.title_ta, "title_en": entry.title_en, "labels": entry.labels,
            "rule_ta": clip(f.get("Grammar rule in Tamil"), FIELD_LIMITS["rule_ta"]),
            "summary_en": clip(f.get("Short English explanation"), FIELD_LIMITS["summary_en"]),
            "example": f"{clip(f.get('Incorrect word or phrase'), FIELD_LIMITS['example'])} → "
                       f"{clip(f.get('Corrected word or phrase'), FIELD_LIMITS['example'])}",
            "example_sentence": f"{clip(f.get('Incorrect sentence'), FIELD_LIMITS['example_sentence'])} → "
                                f"{clip(f.get('Correct sentence'), FIELD_LIMITS['example_sentence'])}",
            "exceptions": clip(f.get("Exceptions and contextual conditions"), FIELD_LIMITS["exceptions"])}


def rules_for_prompt(record: dict | None, kb, r: int) -> list:
    if not record:
        return []
    return [compact_rule(kb.entries[x["rule_id"]]) for x in record["ranked"][:r]]


def render_rules(rules: list) -> str:
    if not rules:
        return "(no knowledge-base rules are provided for this sentence)"
    out = []
    for x in rules:
        out.append(f"[{x['rule_id']}] {x['title_ta']} | {x['title_en']} | labels: {', '.join(x['labels']) or '-'}\n"
                   f"Rule: {x['rule_ta']}\nSummary: {x['summary_en']}\nExample: {x['example']}\n"
                   f"Example sentence: {x['example_sentence']}" +
                   (f"\nExceptions: {x['exceptions']}" if x["exceptions"] else ""))
    return "\n\n".join(out)


def label_view(kind: str | None, pred: dict | None, gold: list | None) -> dict | None:
    """Labels shown to the LLM: classifier predictions (B2, B4), gold labels (B5, reference only) or none."""
    if kind is None:
        return None
    if kind == "gold":
        return {"kind": "gold", "labels": [{"label": l, "probability": None} for l in (gold or [])]}
    labels = [{"label": l, "probability": round(float(pred["probabilities"][l]), 3)}
              for l in C.LABELS if l in (pred or {}).get("predicted_labels", [])]
    return {"kind": "predicted", "labels": labels,
            "status": (pred or {}).get("error_detection_status", "not_supported")}


def render_labels(view: dict | None) -> str:
    if view is None:
        return ""
    if view["kind"] == "gold":
        head = "Reference error categories for this sentence (given for a diagnostic experiment):"
        if not view["labels"]:
            return head + " none (the sentence is expected to be correct)."
    else:
        head = ("Error categories predicted by a sentence-level classifier. They are HINTS, not facts: the "
                "classifier can miss errors and flags about 14% of correct sentences.")
        if not view["labels"]:
            return head + " It predicted NO error for this sentence."
    rows = [f"- {x['label']}" + (f" (p={x['probability']})" if x["probability"] is not None else "") +
            f": {LABEL_HINT[x['label']]}" for x in view["labels"]]
    return head + "\n" + "\n".join(rows)


def kb_rule_payload(kb, rule_id: str | None) -> tuple:
    """(applicable_rule, source_reference) copied verbatim from the KB; (None, None) without a rule."""
    if not rule_id or rule_id not in kb.entries:
        return None, None
    e = kb.entries[rule_id]
    f = e.fields
    rule = {"rule_id": e.rule_id, "title_ta": e.title_ta, "title_en": e.title_en,
            "rule_ta": T.normalize(f.get("Grammar rule in Tamil", "")),
            "summary_en": T.normalize(f.get("Short English explanation", "")),
            "kb_version": "1.2", "expert_review_status": e.expert_review_status}
    src = T.normalize(f.get("Reference source", "")) + (f" [sources: {', '.join(e.source_ids)}]" if e.source_ids else "")
    return rule, src
