"""Deterministic checks added in 8.1.0 around the frozen validators.

Fix 1: a correction (or explanation) that introduces letters of another script is not accepted.
Fix 2: errors the LLM lists without changing them are kept and reported instead of being dropped.
"""
from __future__ import annotations

import unicodedata

from mozhi_llm import schema as S
from mozhi_llm import tamil_text as T
from mozhi_llm import validators as V


def foreign_letters(text: str, allowed: str = "", latin_ok: bool = False) -> list:
    """Letters and vowel signs outside the Tamil block that do not already occur in `allowed` (the user's text)."""
    out = []
    for ch in T.normalize(text):
        if unicodedata.category(ch)[0] not in "LM" or T.is_tamil(ch) or ch in allowed or ch in out:
            continue
        if latin_ok and "LATIN" in unicodedata.name(ch, ""):
            continue
        out.append(ch)
    return out


def unchanged_errors(original: str, raw: str, edits: list) -> list:
    """Items the LLM listed as errors but returned with the same text, unless an accepted edit covers the words."""
    obj, _ = S.parse_json(raw)
    out, seen = [], set()
    for e in (obj or {}).get("errors", []) if isinstance(obj, dict) else []:
        if not isinstance(e, dict):
            continue
        inc, cor = T.normalize(e.get("incorrect_text", "")), T.normalize(e.get("corrected_text", ""))
        cat = e.get("error_category")
        if not inc or inc != cor or inc not in original or (inc, cat) in seen:
            continue
        if any(x["incorrect_text"] and (inc in x["incorrect_text"] or x["incorrect_text"] in inc) for x in edits):
            continue
        seen.add((inc, cat))
        out.append({"text": inc, "category": cat, "source": "llm"})
    return out


def check_correction(original: str, raw: str, finish_reason=None, lexicon=None) -> dict:
    """validators.validate_stage_a (8.0.0) + the script check + the unchanged-error list."""
    chk = V.validate_stage_a(original, raw, finish_reason, lexicon)
    bad = foreign_letters(chk["corrected_text"], allowed=original) if chk["parsed"] else []
    if bad:
        chk["problems"] = chk["problems"] + [f"corrected_text contains letters that are not Tamil ({' '.join(bad)}); "
                                             "use Tamil letters only"]
        chk["ok"] = False
    chk["foreign_letters"] = bad
    chk["unchanged_errors"] = unchanged_errors(original, raw, chk["edits"] if chk["ok"] else [])
    return chk


def check_explanation(raw: str, edit: dict, allowed_rules: list, kb, finish_reason=None, original: str = "") -> dict:
    """validators.validate_stage_b (8.0.0) + the script check (Latin letters are allowed, e.g. label names)."""
    x = V.validate_stage_b(raw, edit, allowed_rules, kb, finish_reason)
    txt = " ".join([x.get("explanation_tamil") or ""] + list(x.get("rule_application_steps") or []))
    bad = foreign_letters(txt, allowed=original, latin_ok=True)
    if bad:
        x["problems"] = x["problems"] + [f"the explanation contains letters that are not Tamil ({' '.join(bad)})"]
        x["ok"] = False
    return x
