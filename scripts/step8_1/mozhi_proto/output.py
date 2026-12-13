"""Output record mozhi.output/2.

status
    suggestion      at least one change is suggested (it is never presented as a verified correction)
    possible_error  the classifier or the LLM flagged an error, but there is no reliable correction
    no_error_found  nothing was flagged; this is not a guarantee that the sentence is correct
Fix 2 gives `possible_error`; fix 3 gives the suggestion / unverified wording and renames the 8.0.0 status "grounded"
(which only ever meant: a retrieved rule with a matching label is cited and the steps have the right form).
"""
from __future__ import annotations

from mozhi_llm import config as C
from mozhi_llm import evidence as EV

SCHEMA = "mozhi.output/2"
MESSAGE = {
    "suggestion": {"ta": "இது ஒரு பரிந்துரை மட்டுமே; சரிபார்த்துப் பயன்படுத்தவும்.",
                   "en": "This is a suggestion only. Please check it before using it."},
    "possible_error": {"ta": "பிழை இருக்கலாம்; ஆனால் நம்பகமான திருத்தம் கிடைக்கவில்லை.",
                       "en": "There may be an error, but no reliable correction was found."},
    "no_error_found": {"ta": "பிழை எதுவும் கண்டறியப்படவில்லை; ஆனால் இது உறுதி அல்ல.",
                       "en": "No error was found. This is not a guarantee that the sentence is correct."}}
RULE_LINK = {"grounded": "rule_cited", "partially_grounded": "rule_cited_weak", "no_kb_rule": "no_rule",
             "rejected_ungrounded": "no_rule", None: "no_rule"}
UNVERIFIED = {"ta": "இந்த விளக்கம் தானாக உருவாக்கப்பட்டது; சரிபார்க்கப்படவில்லை.",
              "en": "This explanation was generated automatically and has not been verified."}


def _possible(correction, classifier, edits):
    out = [dict(x, reason="flagged_without_a_change") for x in correction.get("unchanged_errors", [])]
    done = {e["error_category"] for e in edits} | {x["category"] for x in out}
    prob = classifier.get("probabilities", {})
    for l in C.LABELS:
        if l in classifier.get("predicted_labels", []) and l not in done:
            out.append({"text": None, "category": l, "source": "classifier", "probability": prob.get(l),
                        "reason": "predicted_but_not_corrected"})
    if not correction["ok"] and not out:
        out.append({"text": None, "category": None, "source": "validator", "reason": "correction_failed_validation"})
    return out


def build(original: str, correction: dict, explanations: list, kb, classifier: dict, trace: dict | None = None) -> dict:
    edits = correction["edits"] if correction["ok"] else []
    possible = _possible(correction, classifier, edits)
    status = "suggestion" if edits else "possible_error" if possible else "no_error_found"
    errors = []
    for i, e in enumerate(edits):
        x = explanations[i] if i < len(explanations) else None
        good = bool(x and x["ok"])
        rid = x.get("rule_id") if good else None
        rule, src = EV.kb_rule_payload(kb, rid)
        errors.append({
            "error_id": i + 1, "error_category": e["error_category"], "other_category": e.get("other_category"),
            "incorrect_text": e["incorrect_text"], "suggested_text": e["corrected_text"],
            "error_location": e["error_location"], "correction_status": "suggestion_unverified",
            "explanation_tamil": x["explanation_tamil"] if good else None,
            "explanation_status": "generated_unverified" if good else "not_available",
            "explanation_note": UNVERIFIED if good else None,
            "rule_application_steps": x["rule_application_steps"] if good else [],
            "applicable_rule": rule, "rule_id": rid, "source_reference": src,
            "rule_link": RULE_LINK[x.get("evidence_status")] if good else "no_rule"})
    cats = list(dict.fromkeys([e["error_category"] for e in edits] + [p["category"] for p in possible if p["category"]]))
    reasons = []
    if not correction["ok"]:
        reasons.append("correction_failed_validation")
    if correction.get("foreign_letters"):
        reasons.append("non_tamil_letters_rejected")
    if possible:
        reasons.append("flagged_error_without_correction")
    if edits:
        reasons.append("correction_not_verified")
    if any(e["explanation_status"] == "not_available" for e in errors):
        reasons.append("explanation_not_available")
    return {"schema": SCHEMA, "original_text": original, "status": status, "message": MESSAGE[status],
            "suggested_text": correction["corrected_text"] if edits else None, "detected_categories": cats,
            "errors": errors, "possible_errors": possible,
            "uncertainty": {"level": "high" if possible or not correction["ok"] else "medium", "reasons": reasons},
            "warnings": correction.get("warnings", []), "trace": trace or {}}
