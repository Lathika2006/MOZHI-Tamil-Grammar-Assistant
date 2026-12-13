"""mozhi.response/1: the 8.2.0 result plus status, warnings, times and a display plan for the dashboard.

Display policy (approved 2026-12-13)
  rule correction            explanation shown directly, with rule, steps, rule ID and source
  LLM suggestion             shown with the warning "AI-generated suggestion. Not independently verified."
    Qwen-written text        collapsed behind "View AI-generated explanation"
    letter template          collapsed too: the letter change is a fact, but the suggestion it explains is not verified
    nothing reliable         the user is told so; whatever the LLM wrote is kept under `internal` only
Nothing is marked as verified: the rules themselves have not been reviewed by a Tamil expert.
"""
from __future__ import annotations

from mozhi_hybrid import output as O3
from mozhi_rag import config as RC

from . import PIPELINE_VERSION, __version__

SCHEMA, DISPLAY = "mozhi.response/1", "mozhi.display/1"


def _m(code, en, ta):
    return {"code": code, "en": en, "ta": ta}


MSG = {m["code"]: m for m in [
    _m("ai_suggestion", "AI-generated suggestion. Not independently verified.",
       "செயற்கை நுண்ணறிவு (AI) உருவாக்கிய பரிந்துரை. இது தனியாகச் சரிபார்க்கப்படவில்லை."),
    _m("view_ai_explanation", "View AI-generated explanation", "AI உருவாக்கிய விளக்கத்தைப் பார்க்க"),
    _m("view_template_explanation", "View explanation of this AI suggestion", "இந்த AI பரிந்துரைக்கான விளக்கத்தைப் பார்க்க"),
    _m("ai_explanation", "This explanation was written by AI. It may be wrong; do not treat it as a grammar rule.",
       "இந்த விளக்கத்தை AI எழுதியது. இது தவறாக இருக்கலாம்; இதை இலக்கண விதியாகக் கொள்ள வேண்டாம்."),
    _m("template_explanation", "This text describes the letter that was changed. Whether the suggested word is right has not been checked.",
       "மாற்றப்பட்ட எழுத்தை மட்டுமே இந்த விளக்கம் காட்டுகிறது. பரிந்துரைத்த சொல் சரியானதா என்பது சரிபார்க்கப்படவில்லை."),
    _m("no_explanation", "No reliable explanation is available for this correction.", O3.NO_EXPLANATION["ta"]),
    _m("rule_based", "Rule-based correction", "விதி அடிப்படையிலான திருத்தம்"),
    _m("ai_generated", "AI suggestion", "AI பரிந்துரை"),
    _m("rule_word_changed_by_ai", "A word in this explanation also contains an unverified AI spelling change.",
       "இந்த விளக்கத்தில் உள்ள ஒரு சொல்லில், சரிபார்க்கப்படாத AI எழுத்துத் திருத்தமும் உள்ளது."),
    _m("not_expert_validated", "The rules and corrections have not been validated by a Tamil expert.",
       "விதிகளும் திருத்தங்களும் தமிழ் வல்லுநரால் சரிபார்க்கப்படவில்லை."),
    _m("check_incomplete", "The sentence could not be checked completely. It may contain errors that are not shown.",
       "வாக்கியத்தை முழுமையாகச் சரிபார்க்க முடியவில்லை. இங்கே காட்டப்படாத பிழைகள் இருக்கலாம்."),
    _m("rules_only", "Only the built-in grammar rules were checked, because the language model gave no usable answer.",
       "மொழி மாதிரியிடமிருந்து பயன்படுத்தத்தக்க விடை கிடைக்காததால், நிலையான இலக்கண விதிகள் மட்டுமே சரிபார்க்கப்பட்டன."),
    _m("classifier_unavailable", "The error classifier was not available.", "பிழை வகைப்படுத்தி இயங்கவில்லை."),
    _m("retrieval_unavailable", "The grammar-rule search was not available.", "இலக்கண விதித் தேடல் இயங்கவில்லை."),
    _m("sandhi_rules_unavailable", "The built-in grammar rules could not be checked.", "நிலையான இலக்கண விதிகளைச் சரிபார்க்க முடியவில்லை."),
    _m("ai_changes_dropped", "The AI suggestions could not be checked and were left out.",
       "AI பரிந்துரைகளைச் சரிபார்க்க முடியாததால் அவை தவிர்க்கப்பட்டன."),
    _m("explanation_failed", "An explanation could not be created.", "ஒரு விளக்கத்தை உருவாக்க முடியவில்லை."),
    _m("empty_input", "Please enter a sentence.", "ஒரு வாக்கியத்தை உள்ளிடவும்."),
    _m("input_too_long", "The text is too long. Please enter one sentence.", "உரை மிக நீளமாக உள்ளது. ஒரு வாக்கியத்தை மட்டும் உள்ளிடவும்."),
    _m("not_tamil", "Please enter a sentence in Tamil.", "தமிழில் ஒரு வாக்கியத்தை உள்ளிடவும்."),
    _m("internal_error", "The sentence could not be checked. Please try again.", "வாக்கியத்தைச் சரிபார்க்க முடியவில்லை. மீண்டும் முயலவும்."),
]}
WARNING = {"classifier": "classifier_unavailable", "sandhi_rules": "sandhi_rules_unavailable", "retrieval": "retrieval_unavailable",
           "llm_correction": "rules_only", "validation": "ai_changes_dropped", "llm_explanation": "explanation_failed",
           "explanation": "explanation_failed"}
CHECKING = {"classifier", "sandhi_rules", "retrieval", "llm_correction", "validation"}       # without these an error can be missed
OUTCOMES = ("corrected", "partly_corrected", "possible_error", "no_error_found", "check_incomplete", "failed")


def _category(code, kb) -> dict:
    if code not in RC.LABEL_CARDS:
        return {"code": code, "name_en": "Other", "name_ta": "பிற"}
    card = kb.entries.get(RC.LABEL_CARDS[code])
    return {"code": code, "name_en": RC.LABEL_NAMES_EN[code], "name_ta": card.title_ta if card else None}


def _explanation(e: dict, ai_words: set) -> dict:
    st, warn = e["explanation_status"], []
    if st == "not_available":
        return {"kind": "none", "visibility": "unavailable", "toggle": None, "message": MSG["no_explanation"], "warnings": [],
                "text_ta": None, "steps": [], "rule": None, "rule_id": None, "source_reference": None, "rule_chosen_by": None}
    if st == "rule_template":
        kind, vis, toggle, by = "rule_based", "shown", None, "matched_rule"
        w = e["error_location"]
        if ai_words & set(range(w["word_start"], w["word_end"] + 1)):       # the word itself or the next one
            warn.append(MSG["rule_word_changed_by_ai"])
    elif st == "letter_template":
        kind, vis, toggle, by = "letter_template", "collapsed", MSG["view_template_explanation"], "letter_change"
        warn.append(MSG["template_explanation"])
    else:                                                                   # llm_unverified, and anything unknown
        kind, vis, toggle, by = "ai_generated", "collapsed", MSG["view_ai_explanation"], "ai_unverified"
        warn.append(MSG["ai_explanation"])
    return {"kind": kind, "visibility": vis, "toggle": toggle, "message": None, "warnings": warn, "text_ta": e["explanation_tamil"],
            "steps": e["rule_application_steps"], "rule": e["applicable_rule"], "rule_id": e["rule_id"],
            "source_reference": e["source_reference"], "rule_chosen_by": by}


def display(result: dict, outcome: str, message: dict, notices: list, rule_text: str, kb) -> dict:
    ai_words = {i for e in result["errors"] if e["source"] != "rule"
                for i in range(e["error_location"]["word_start"], e["error_location"]["word_end"])}
    items = []
    for e in result["errors"]:
        rule = e["source"] == "rule"
        items.append({"error_id": e["error_id"], "incorrect_text": e["incorrect_text"], "corrected_text": e["corrected_text"],
                      "location": e["error_location"], "category": _category(e["error_category"], kb),
                      "correction": {"origin": "rule" if rule else "ai", "label": MSG["rule_based" if rule else "ai_generated"],
                                     "warning": None if rule else MSG["ai_suggestion"], "independently_verified": False},
                      "explanation": _explanation(e, ai_words)})
    return {"schema": DISPLAY, "outcome": outcome, "message": message, "original_text": result["original_text"],
            "corrected_text": result["corrected_text"], "corrected_text_contains_ai_suggestions": bool(ai_words),
            "corrected_text_rules_only": rule_text, "items": items,
            "possible_errors": [{"text": p["text"], "category": _category(p["category"], kb), "detected_by": p["source"]}
                                for p in result["possible_errors"] if p.get("category")],
            "notices": notices}


def _internal(s: dict) -> dict:
    """For logs and later review, not for learners: the complete LLM answers, shown or not."""
    out = []
    for n, c in enumerate((s.get("merged") or {}).get("changes", []), 1):
        x = c.get("explanation") or {}
        if "llm_answer" in x:
            y = x["llm_answer"]
            out.append({"error_id": n, "offered_to_user": x["status"] == "llm_unverified", "explanation_tamil": y.get("explanation_tamil"),
                        "rule_application_steps": y.get("rule_application_steps"), "rule_id": y.get("rule_id"),
                        "evidence_status": y.get("evidence_status"), "problems": y.get("problems", []), "attempts": y.get("attempts", [])})
    return {"ai_explanations": out, "ai_correction_attempts": (s.get("llm") or {}).get("attempts", []), "failures": s.get("failures", []),
            "path": s.get("path", []) + ["respond"]}


def _versions(sv) -> dict:
    return {"graph": __version__, "pipeline": PIPELINE_VERSION, "llm_config": (getattr(sv, "info", None) or {}).get("llm_config")}


def _times(s) -> dict:
    t = {x["node"]: x["seconds"] for x in s.get("timings", [])}
    return t | {"total": round(sum(t.values()), 4)}


def failed(rid, text, code: str, fail: dict | None, sv, s: dict | None = None) -> dict:
    s = s or {}
    raw = text if isinstance(text, str) else None
    return {"schema": SCHEMA, "request_id": rid, "status": "failed", "unavailable_components": [], "warnings": [MSG[code]],
            "timings_s": _times(s), "versions": _versions(sv), "result": None,
            "display": {"schema": DISPLAY, "outcome": "failed", "message": MSG[code], "original_text": raw, "corrected_text": raw,
                        "corrected_text_contains_ai_suggestions": False, "corrected_text_rules_only": raw, "items": [], "possible_errors": [],
                        "notices": []},
            "internal": _internal(s | ({"failures": [fail]} if fail else {}))}


def build(s: dict, sv) -> dict:
    rid = s["request_id"]
    if s.get("invalid"):
        return failed(rid, s.get("text"), s["invalid"], None, sv, s)
    fails, result = s.get("failures", []), s["output"]
    incomplete = any(f["component"] in CHECKING for f in fails)
    nothing = not result["errors"] and not [p for p in result["possible_errors"] if p.get("category")]
    outcome, message = result["status"], result["message"]
    if incomplete and nothing:                                        # never "no error found" after an incomplete check
        outcome, message = "check_incomplete", MSG["check_incomplete"]
        if any(f["kind"] != "invalid_answer" for f in fails if f["component"] in CHECKING):     # 8.2.0 has its own status for an invalid answer
            result = result | {"status": outcome, "message": {k: message[k] for k in ("ta", "en")}, "possible_errors": [],
                               "uncertainty": {"level": "high", "reasons": ["check_incomplete"]}}
    warnings = [MSG[w] for w in dict.fromkeys(WARNING[f["component"]] for f in fails)]
    notices = [MSG["not_expert_validated"]] + ([MSG["check_incomplete"]] if incomplete and not nothing else [])
    return {"schema": SCHEMA, "request_id": rid, "status": "degraded" if fails else "ok",
            "unavailable_components": sorted({f["component"] for f in fails if f["kind"] != "invalid_answer"}), "warnings": warnings,
            "timings_s": _times(s), "versions": _versions(sv), "result": result,
            "display": display(result, outcome, message, notices, s["ruled"], sv.kb), "internal": _internal(s)}


def public(response: dict) -> dict:
    """What the dashboard may receive: everything except `internal`."""
    return {k: v for k, v in response.items() if k != "internal"}


# ------------------------------------------------------------------------------------------------ JSON Schema
def _o(**p) -> dict:
    return {"type": "object", "properties": p, "required": list(p)}


def _arr(x) -> dict:
    return {"type": "array", "items": x}


def _null(x) -> dict:
    return {"anyOf": [x, {"type": "null"}]}


def _when(cond: dict, then: dict) -> dict:
    return {"if": {"properties": cond, "required": list(cond)}, "then": {"properties": then}}


_STR, _NSTR, _BOOL, _INT = {"type": "string"}, {"type": ["string", "null"]}, {"type": "boolean"}, {"type": "integer"}
_OBJ = {"type": "object"}
_MSG = _o(code=_STR, en=_STR, ta=_STR)
_TXT = _o(en=_STR, ta=_STR)
_EXPL = _o(kind={"enum": ["rule_based", "letter_template", "ai_generated", "none"]}, visibility={"enum": ["shown", "collapsed", "unavailable"]},
           toggle=_null(_MSG), message=_null(_MSG), warnings=_arr(_MSG), text_ta=_NSTR, steps=_arr(_STR), rule=_null(_OBJ), rule_id=_NSTR,
           source_reference=_NSTR, rule_chosen_by={"enum": ["matched_rule", "letter_change", "ai_unverified", None]}) | {"allOf": [
               _when({"kind": {"const": "rule_based"}}, {"visibility": {"const": "shown"}, "text_ta": _STR, "rule_id": _STR,
                                                         "source_reference": _STR, "rule": _OBJ, "steps": {"minItems": 1}}),
               _when({"kind": {"enum": ["letter_template", "ai_generated"]}}, {"visibility": {"const": "collapsed"}, "toggle": _MSG,
                                                                               "warnings": {"minItems": 1}, "text_ta": _STR}),
               _when({"kind": {"const": "none"}}, {"visibility": {"const": "unavailable"}, "message": _MSG, "text_ta": {"type": "null"}})]}
_CORR = _o(origin={"enum": ["rule", "ai"]}, label=_MSG, warning=_null(_MSG), independently_verified={"const": False}) | {"allOf": [
    _when({"origin": {"const": "ai"}}, {"warning": _MSG})]}
_CAT = _o(code=_NSTR, name_en=_STR, name_ta=_NSTR)
_ITEM = _o(error_id=_INT, incorrect_text=_STR, corrected_text=_STR, location=_o(char_start=_INT, char_end=_INT, word_start=_INT, word_end=_INT),
           category=_CAT, correction=_CORR, explanation=_EXPL)
_RESULT = _o(schema={"const": O3.SCHEMA}, original_text=_STR, corrected_text=_STR, status={"enum": list(OUTCOMES[:5])}, message=_TXT,
             detected_categories=_arr(_OBJ), errors=_arr(_OBJ), possible_errors=_arr(_OBJ),
             uncertainty=_o(level={"enum": ["low", "medium", "high"]}, reasons=_arr(_STR)), validation={"const": O3.NOT_VALIDATED}, trace=_OBJ)
RESPONSE_SCHEMA = {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": SCHEMA} | _o(
    schema={"const": SCHEMA}, request_id=_STR, status={"enum": ["ok", "degraded", "failed"]}, unavailable_components=_arr(_STR),
    warnings=_arr(_MSG), timings_s={"type": "object", "additionalProperties": {"type": "number"}},
    versions=_o(graph=_STR, pipeline=_STR, llm_config=_NSTR), result=_null(_RESULT),
    display=_o(schema={"const": DISPLAY}, outcome={"enum": list(OUTCOMES)}, message=_TXT, original_text=_NSTR, corrected_text=_NSTR,
               corrected_text_contains_ai_suggestions=_BOOL, corrected_text_rules_only=_NSTR, items=_arr(_ITEM),
               possible_errors=_arr(_o(text=_NSTR, category=_CAT, detected_by=_STR)), notices=_arr(_MSG)))
RESPONSE_SCHEMA["allOf"] = [_when({"status": {"const": "failed"}}, {"result": {"type": "null"}}),
                            _when({"status": {"enum": ["ok", "degraded"]}}, {"result": _OBJ}),
                            _when({"status": {"const": "degraded"}}, {"warnings": {"minItems": 1}})]


def validate(response: dict):
    import jsonschema
    jsonschema.validate(response, RESPONSE_SCHEMA)
