"""JSON schemas: what the LLM must return at each stage (also used for grammar-guided decoding in vLLM), and the
final MOZHI output `mozhi.llm.output/1`. A small dependency-free validator covers the subset of JSON Schema used.
"""
from __future__ import annotations

import json
import re

from . import config as C

NONE_RULE = "NONE"
CONFIDENCE = ["high", "medium", "low"]
EVIDENCE_FIT = ["direct", "partial", "none"]
EVIDENCE_STATUS = ["grounded", "partially_grounded", "no_kb_rule", "rejected_ungrounded"]
OTHER_SUB = C.OTHER_SUBTYPES + ["none"]


def _error_item(extra=None, rule_ids=None):
    props = {"incorrect_text": {"type": "string"}, "corrected_text": {"type": "string"},
             "error_category": {"type": "string", "enum": C.CATEGORIES},
             "other_category": {"type": "string", "enum": OTHER_SUB}}
    req = ["incorrect_text", "corrected_text", "error_category", "other_category"]
    if extra:
        props.update({"rule_id": {"type": "string", "enum": list(rule_ids or []) + [NONE_RULE]},
                      "explanation_tamil": {"type": "string"},
                      "rule_application_steps": {"type": "array", "items": {"type": "string"},
                                                 "minItems": C.MIN_STEPS, "maxItems": C.MAX_STEPS}})
        req += ["rule_id", "explanation_tamil", "rule_application_steps"]
    return {"type": "object", "properties": props, "required": req, "additionalProperties": False}


def stage_a_schema() -> dict:
    return {"type": "object",
            "properties": {"errors": {"type": "array", "items": _error_item(), "maxItems": 8},
                           "corrected_text": {"type": "string"},
                           "confidence": {"type": "string", "enum": CONFIDENCE}},
            "required": ["errors", "corrected_text", "confidence"], "additionalProperties": False}


def stage_b_schema(rule_ids) -> dict:
    return {"type": "object",
            "properties": {"rule_id": {"type": "string", "enum": list(rule_ids) + [NONE_RULE]},
                           "explanation_tamil": {"type": "string"},
                           "rule_application_steps": {"type": "array", "items": {"type": "string"},
                                                      "minItems": C.MIN_STEPS, "maxItems": C.MAX_STEPS},
                           "evidence_fit": {"type": "string", "enum": EVIDENCE_FIT}},
            "required": ["rule_id", "explanation_tamil", "rule_application_steps", "evidence_fit"],
            "additionalProperties": False}


def single_call_schema(rule_ids) -> dict:
    return {"type": "object",
            "properties": {"errors": {"type": "array", "items": _error_item(True, rule_ids), "maxItems": 8},
                           "corrected_text": {"type": "string"},
                           "confidence": {"type": "string", "enum": CONFIDENCE}},
            "required": ["errors", "corrected_text", "confidence"], "additionalProperties": False}


def judge_schema() -> dict:
    s = {"type": "integer", "enum": [0, 1, 2]}
    return {"type": "object",
            "properties": {"correction_correct": s, "explanation_correct": s, "rule_appropriate": s,
                           "steps_correct": s, "sentence_specific": s, "clarity": s,
                           "hallucination": {"type": "string", "enum": ["yes", "no"]}},
            "required": ["correction_correct", "explanation_correct", "rule_appropriate", "steps_correct",
                         "sentence_specific", "clarity", "hallucination"], "additionalProperties": False}


# ------------------------------------------------------------------------------------------ final output
_STR, _NSTR = {"type": "string"}, {"type": ["string", "null"]}
OUTPUT_SCHEMA = {
    "type": "object",
    "required": ["schema", "original_text", "corrected_text", "has_error", "detected_categories", "errors",
                 "uncertainty", "warnings", "trace"],
    "properties": {
        "schema": {"type": "string", "enum": ["mozhi.llm.output/1"]},
        "original_text": _STR, "corrected_text": _STR, "has_error": {"type": ["boolean", "null"]},
        "detected_categories": {"type": "array", "items": {
            "type": "object", "required": ["category", "source"],
            "properties": {"category": {"type": "string", "enum": C.CATEGORIES},
                           "source": {"type": "string", "enum": ["classifier+llm", "llm_only", "classifier_only"]},
                           "probability": {"type": ["number", "null"]}}}},
        "errors": {"type": "array", "items": {
            "type": "object",
            "required": ["error_id", "error_category", "incorrect_text", "corrected_text", "error_location",
                         "explanation_tamil", "applicable_rule", "rule_application_steps", "rule_id",
                         "source_reference", "evidence_status"],
            "properties": {
                "error_id": {"type": "integer"}, "error_category": {"type": "string", "enum": C.CATEGORIES},
                "other_category": _NSTR, "incorrect_text": _STR, "corrected_text": _STR,
                "error_location": {"type": "object", "required": ["char_start", "char_end", "word_start", "word_end"],
                                   "properties": {k: {"type": "integer"} for k in
                                                  ("char_start", "char_end", "word_start", "word_end")}},
                "explanation_tamil": _NSTR,
                "applicable_rule": {"type": ["object", "null"]},
                "rule_application_steps": {"type": "array", "items": _STR},
                "rule_id": _NSTR, "source_reference": _NSTR,
                "evidence_status": {"type": ["string", "null"], "enum": EVIDENCE_STATUS + [None]}}}},
        "uncertainty": {"type": "object", "required": ["level", "reasons"],
                        "properties": {"level": {"type": "string", "enum": ["low", "medium", "high"]},
                                       "reasons": {"type": "array", "items": _STR}}},
        "warnings": {"type": "array", "items": _STR},
        "trace": {"type": "object"}},
}


# ------------------------------------------------------------------------------------------------ validator
_TYPES = {"string": str, "boolean": bool, "array": list, "object": dict, "null": type(None)}


def _is(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, _TYPES[t])


def validate(obj, schema, path="$") -> list:
    """Errors as strings ([] = valid) for the JSON Schema subset used in this module."""
    errs = []
    t = schema.get("type")
    if t:
        ts = t if isinstance(t, list) else [t]
        if not any(_is(obj, x) for x in ts):
            return [f"{path}: expected {t}, got {type(obj).__name__}"]
    if "enum" in schema and obj not in schema["enum"]:
        errs.append(f"{path}: {str(obj)[:40]!r} not in allowed values")
    if isinstance(obj, dict):
        for k in schema.get("required", []):
            if k not in obj:
                errs.append(f"{path}: missing {k}")
        props = schema.get("properties", {})
        for k, v in obj.items():
            if k in props:
                errs += validate(v, props[k], f"{path}.{k}")
            elif schema.get("additionalProperties") is False:
                errs.append(f"{path}: unexpected field {k}")
    if isinstance(obj, list):
        if "minItems" in schema and len(obj) < schema["minItems"]:
            errs.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(obj) > schema["maxItems"]:
            errs.append(f"{path}: more than {schema['maxItems']} items")
        if "items" in schema:
            for i, v in enumerate(obj):
                errs += validate(v, schema["items"], f"{path}[{i}]")
    return errs


def parse_json(text: str):
    """(obj, problem). Accepts a bare JSON object, optionally inside a ```json fence or after a <think></think>
    block; anything else is a parse failure (no guessing)."""
    if text is None:
        return None, "empty output"
    s = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", s, flags=re.S)
    if m:
        s = m.group(1)
    try:
        obj = json.loads(s)
    except ValueError as e:
        i, j = s.find("{"), s.rfind("}")
        if 0 <= i < j:
            try:
                obj = json.loads(s[i:j + 1])
                return obj, "extra text around the JSON object"
            except ValueError:
                pass
        return None, f"invalid JSON ({str(e)[:60]})"
    if not isinstance(obj, dict):
        return None, "JSON is not an object"
    return obj, None
