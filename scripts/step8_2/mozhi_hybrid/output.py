"""Output record mozhi.output/3: the nine required fields, with the origin and the reliability of every statement.

status: corrected | partly_corrected | possible_error | no_error_found
error.source                rule (deterministic knowledge-base rule) | llm (Qwen3-8B suggestion, unverified)
error.explanation_status    rule_template | letter_template | llm_unverified | not_available
Nothing here has been validated by a Tamil expert, and every record says so.
"""
from __future__ import annotations

from mozhi_llm import evidence as EV
from mozhi_proto import output as O1

SCHEMA = "mozhi.output/3"
NOT_VALIDATED = "not_validated_by_a_tamil_expert"
MESSAGE = {
    "corrected": {"ta": "திருத்தம் கீழே உள்ளது. இது தானியங்கித் திருத்தம்; சரிபார்த்துப் பயன்படுத்தவும்.",
                  "en": "A correction is shown below. It was made automatically; please check it."},
    "partly_corrected": {"ta": "சில பிழைகள் திருத்தப்பட்டன; வேறு பிழைகளும் இருக்கலாம், அவற்றுக்கு நம்பகமான திருத்தம் கிடைக்கவில்லை.",
                         "en": "Some errors were corrected. There may be others for which no reliable correction was found."},
    "possible_error": O1.MESSAGE["possible_error"], "no_error_found": O1.MESSAGE["no_error_found"]}
NO_EXPLANATION = {"ta": "இந்தத் திருத்தத்துக்கு நம்பகமான இலக்கண விளக்கம் கிடைக்கவில்லை.",
                  "en": "No reliable grammar explanation is available for this correction."}


def build(original: str, merged: dict, llm: dict, kb, classifier: dict, remaining: dict, record: dict | None, trace: dict) -> dict:
    """classifier: prediction for the input; remaining: prediction after the rule corrections (the same when no rule fired)."""
    retrieved = [x["rule_id"] for x in (record or {}).get("ranked", [])]
    errors = []
    for n, c in enumerate(merged["changes"]):
        x = c["explanation"]
        rule, src = EV.kb_rule_payload(kb, x["rule_id"])
        errors.append({
            "error_id": n + 1, "error_category": c["category"], "incorrect_text": c["incorrect_text"],
            "corrected_text": c["corrected_text"], "error_location": c["error_location"], "source": c["source"],
            "correction_status": "rule_based" if c["source"] == "rule" else "llm_suggestion_unverified",
            "explanation_tamil": x["text"] or NO_EXPLANATION["ta"], "explanation_status": x["status"],
            "applicable_rule": rule, "rule_application_steps": x["steps"], "rule_id": x["rule_id"], "source_reference": src,
            "rule_also_retrieved": x["rule_id"] in retrieved if x["rule_id"] else None})
    llm_edits = [{"incorrect_text": c["edit"]["incorrect_text"], "error_category": c["category"]}
                 for c in merged["changes"] if c["source"] == "llm"]
    possible = O1._possible({"ok": llm["ok"], "unchanged_errors": llm.get("unchanged_errors", [])}, remaining or {}, llm_edits)
    status = ("partly_corrected" if possible else "corrected") if errors else "possible_error" if possible else "no_error_found"
    reasons = [r for r, on in [("flagged_error_without_correction", bool(possible)), ("llm_answer_failed_validation", not llm["ok"]),
                               ("llm_correction_not_verified", bool(llm_edits)),
                               ("llm_change_rejected", bool(merged["rejected"])),
                               ("explanation_not_available", any(e["explanation_status"] == "not_available" for e in errors))] if on]
    prob, pred = (classifier or {}).get("probabilities", {}), (classifier or {}).get("predicted_labels", [])
    cats = {}
    for e in errors:
        cats.setdefault(e["error_category"], set()).add(e["source"])
    for l in pred:
        cats.setdefault(l, set()).add("classifier")
    return {"schema": SCHEMA, "original_text": original, "corrected_text": merged["corrected_text"] if errors else original,
            "status": status, "message": MESSAGE[status],
            "detected_categories": [{"category": c, "detected_by": sorted(s), "classifier_probability": prob.get(c)} for c, s in cats.items()],
            "errors": errors, "possible_errors": possible,
            "uncertainty": {"level": "high" if possible or not llm["ok"] else "medium" if llm_edits or not errors else "low",
                            "reasons": reasons},
            "validation": NOT_VALIDATED, "trace": trace | {"retrieved_rules": retrieved, "rejected_llm_changes": merged["rejected"]}}
