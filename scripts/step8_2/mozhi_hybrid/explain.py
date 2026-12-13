"""Template explanations: every statement is something the program has checked on this input (no LLM text).

rule_explanation    a sandhi rule fired: the rule, its condition, the next word and the added / removed letter are known facts
letter_explanation  the LLM changed exactly one letter (or swapped two): the letter change and the matching KB rule are facts;
                    whether the suggested word is right is NOT checked, and the text says so
"""
from __future__ import annotations

import difflib

from mozhi_llm import tamil_text as T

PUNCT = ".,!?;:…\"'“”‘’()"
UNCHECKED = " இது மொழி மாதிரியின் பரிந்துரை; சரிபார்க்கவும்."
MAY_RULE = [(set("லளழ"), "MZ-MY-002"), (set("ரற"), "MZ-MY-004"), (set("நனண"), "MZ-MY-005")]
KN_RULE = {"அ": "MZ-KN-001", "ஆ": "MZ-KN-001", "இ": "MZ-KN-002", "ஈ": "MZ-KN-002", "உ": "MZ-KN-003", "ஊ": "MZ-KN-003",
           "எ": "MZ-KN-004", "ஏ": "MZ-KN-004", "ஒ": "MZ-KN-005", "ஓ": "MZ-KN-005"}
LONG = set("ஆஈஊஏஓ")


def rule_explanation(hit: dict, original: str, final: str, next_word: str) -> dict:
    """original: the user's word; final: the word in the corrected sentence (the LLM may have fixed its spelling as well)."""
    nx, c = next_word.strip(PUNCT), hit["condition"]
    if hit["kind"] == "spell":
        return {"text": f"\"{original}\" என்ற வடிவம் தவறு. விதி: {c}. எனவே \"{final}\" என்பதே சரியான வடிவம்.",
                "steps": [f"உள்ள வடிவம்: {original}", f"விதி: {c}", f"திருத்திய வடிவம்: {final}"]}
    o = hit["next"][0] + T.PULLI
    if hit["kind"] == "add":
        stem = final[:-2]
        return {"text": f"\"{stem}\" – {c}. அடுத்த சொல் \"{nx}\" வல்லின எழுத்தான '{nx[0]}' வரிசையில் தொடங்குகிறது. எனவே இடையில் '{o}' "
                        f"மிகும். இந்த வாக்கியத்தில் அந்த '{o}' விடுபட்டுள்ளது; சரியான வடிவம் \"{final} {nx}\".",
                "steps": [f"{stem} + {nx}", f"{c} + வல்லினம் '{nx[0]}' → '{o}' மிகும்", f"{stem} + {o} + {nx} = {final} {nx}"]}
    return {"text": f"\"{final}\" – {c}. இதன் பின் \"{nx}\" என்ற வல்லினச் சொல் வந்தாலும் ஒற்று மிகாது. இந்த வாக்கியத்தில் '{o}' தேவையின்றி "
                    f"வந்துள்ளது; சரியான வடிவம் \"{final} {nx}\".",
            "steps": [f"{final}{o} + {nx}", f"{c} → வல்லினம் மிகாது", f"'{o}' நீங்கும்: {final} {nx}"]}


def _one_change(a: list, b: list):
    """(kind, letters of a, letters of b) when a and b differ by one letter or one swap of neighbours, else None."""
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        if len(d) == 1:
            return "sub", a[d[0]], b[d[0]]
        if len(d) == 2 and d[1] == d[0] + 1 and (a[d[0]], a[d[1]]) == (b[d[1]], b[d[0]]):
            return "swap", a[d[0]], a[d[1]]
        return None
    if abs(len(a) - len(b)) != 1:
        return None
    ops = [o for o in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes() if o[0] != "equal"]
    if len(ops) != 1 or ops[0][0] == "replace":
        return None
    _, i1, i2, j1, j2 = ops[0]
    return ("extra", "".join(a[i1:i2]), "") if i2 > i1 else ("missing", "", "".join(b[j1:j2]))


def letter_explanation(wrong: str, right: str, category: str) -> dict | None:
    """None when the change is not a single-letter change, or is a sandhi / grammar change the template cannot justify."""
    a, b = wrong.strip(PUNCT), right.strip(PUNCT)
    if category in ("SE_VA", "SE_VD", "OTHER") or not a or not b or " " in a or " " in b:
        return None
    ch = _one_change(T.letters(a), T.letters(b))
    if not ch:
        return None
    kind, x, y = ch
    if kind == "extra" and a == b + x and x in T.HARD_OTTRU or kind == "missing" and b == a + y and y in T.HARD_OTTRU:
        return None                                                   # a word-final ottru is sandhi, not spelling
    if kind == "swap":
        rule, fact = "MZ-NW-006" if T.PULLI in x + y else "MZ-NW-005", f"'{x}', '{y}' என்ற அடுத்தடுத்த எழுத்துகள் இடம் மாறியுள்ளன"
    elif kind == "extra":
        rule, fact = ("MZ-NW-001" if T.PULLI in x else "MZ-TX-006"), f"'{x}' என்ற எழுத்து கூடுதலாக வந்துள்ளது"
    elif kind == "missing":
        rule, fact = ("MZ-NW-001" if T.PULLI in y else "MZ-TX-007"), f"'{y}' என்ற எழுத்து விடுபட்டுள்ளது"
    else:
        rule, fact = "MZ-TX-008", f"'{y}' வர வேண்டிய இடத்தில் '{x}' வந்துள்ளது"
        vx, vy = T.vowel_of(x), T.vowel_of(y)
        if x[0] != y[0] and vx == vy:
            for group, rid in MAY_RULE:
                if {x[0], y[0]} <= group:
                    rule = "MZ-MY-003" if "ழ" in (x[0], y[0]) else rid
                    fact += f"; '{x[0]}', '{y[0]}' ஒலியால் மயங்கும் எழுத்துகள் (மயங்கொலி)"
        elif vx and vy and (x[0] == y[0] or x == vx and y == vy) and KN_RULE.get(vx) and KN_RULE.get(vx) == KN_RULE.get(vy):
            rule, n = KN_RULE[vx], ("நெடில்", "குறில்") if vx in LONG else ("குறில்", "நெடில்")
            fact += f"; '{x}' {n[0]}, '{y}' {n[1]} (குறில்–நெடில் மயக்கம்)"
    step = {"swap": f"'{x}', '{y}' எழுத்துகளை இடம் மாற்றுக", "extra": f"கூடுதலான '{x}' எழுத்தை நீக்குக",
            "missing": f"விடுபட்ட '{y}' எழுத்தைச் சேர்க்க", "sub": f"'{x}' → '{y}'"}[kind]
    return {"rule_id": rule, "text": f"பரிந்துரைக்கப்பட்ட \"{b}\" என்ற வடிவத்துடன் ஒப்பிட்டால், \"{a}\" என்பதில் {fact}." + UNCHECKED,
            "steps": [f"உள்ள வடிவம்: {a}", step, f"பரிந்துரைத்த வடிவம்: {b}"]}
