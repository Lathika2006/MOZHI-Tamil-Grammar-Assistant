"""Tamil text utilities: normalisation, letters (graphemes), word spans, edits between two sentences, edit types.

A Tamil "letter" is one grapheme: a consonant with its pulli or vowel sign (க், கா), an independent vowel (அ), ஃ, or
any other single character (space, punctuation, Latin). Edit and error metrics are computed on letters, never on
Unicode code points, so a vowel-sign change counts as one letter edit.
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import asdict, dataclass

_LETTER = re.compile(r"[க-ஹ](?:்|[ா-ௌ]|ௗ)?|[அ-ஔ]|ஃ|.", re.S)
ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍⁠﻿­"), None)
PULLI = "்"
HARD = "கசதப"
HARD_OTTRU = {c + PULLI for c in HARD}
SIGN_VOWEL = {"": "அ", "ா": "ஆ", "ி": "இ", "ீ": "ஈ", "ு": "உ", "ூ": "ஊ", "ெ": "எ", "ே": "ஏ", "ை": "ஐ",
              "ொ": "ஒ", "ோ": "ஓ", "ௌ": "ஔ"}
KN_PAIRS = [set("அஆ"), set("இஈ"), set("உஊ"), set("எஏ"), set("ஒஓ")]
MAYANGOLI = [set("லளழ"), set("ரற"), set("நனண")]
TAMIL_RANGE = ("஀", "௿")


def normalize(text: str) -> str:
    """NFC, zero-width characters removed, whitespace collapsed. Applied to every input before anything else."""
    return " ".join(unicodedata.normalize("NFC", str(text)).translate(ZERO_WIDTH).split())


def letters(s: str) -> list:
    return _LETTER.findall(s)


def is_tamil(ch: str) -> bool:
    return TAMIL_RANGE[0] <= ch <= TAMIL_RANGE[1]


def tamil_ratio(s: str) -> float:
    """Share of Tamil characters among letters/digits (spaces and punctuation ignored)."""
    chars = [c for c in s if c.isalnum() or is_tamil(c)]
    return sum(is_tamil(c) for c in chars) / len(chars) if chars else 0.0


def vowel_of(l: str):
    if "அ" <= l[0] <= "ஔ":
        return l[0]
    if PULLI in l:
        return None
    return SIGN_VOWEL.get(l[1:])


def word_spans(text: str) -> list:
    """[(word, char_start, char_end)] for whitespace-separated words."""
    return [(m.group(0), m.start(), m.end()) for m in re.finditer(r"\S+", text)]


def levenshtein(a: list, b: list) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def letter_distance(a: str, b: str) -> int:
    return levenshtein(letters(a), letters(b))


def edit_ratio(original: str, corrected: str) -> float:
    n = max(len(letters(original)), 1)
    return letter_distance(original, corrected) / n


# ------------------------------------------------------------------------------------------------ edits
@dataclass
class Edit:
    """One changed region between an original and a corrected sentence, at word granularity."""
    orig_text: str
    corr_text: str
    char_start: int        # span in the original sentence ([start, end); start == end for a pure insertion)
    char_end: int
    corr_char_start: int   # span in the corrected sentence
    corr_char_end: int
    word_start: int        # word indices in the original ([start, end))
    word_end: int

    def to_dict(self):
        return asdict(self)


def word_edits(original: str, corrected: str) -> list:
    """Word-level differences. Same word count: aligned by position (difflib mis-pairs reduplicated words);
    otherwise difflib opcodes, with equal-length replacements split into one edit per word."""
    a, b = word_spans(original), word_spans(corrected)
    aw, bw = [w for w, _, _ in a], [w for w, _, _ in b]
    out = []

    def span(sp, i1, i2, text):
        if i1 < i2:
            return sp[i1][1], sp[i2 - 1][2]
        pos = sp[i1][1] if i1 < len(sp) else len(text)
        return pos, pos

    def add(i1, i2, j1, j2):
        cs, ce = span(a, i1, i2, original)
        ds, de = span(b, j1, j2, corrected)
        out.append(Edit(" ".join(aw[i1:i2]), " ".join(bw[j1:j2]), cs, ce, ds, de, i1, i2))

    if len(aw) == len(bw):
        for i, (x, y) in enumerate(zip(aw, bw)):
            if x != y:
                add(i, i + 1, i, i + 1)
        return out
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=aw, b=bw, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                add(i1 + k, i1 + k + 1, j1 + k, j1 + k + 1)
        else:
            add(i1, i2, j1, j2)
    return out


def letter_edits(original: str, corrected: str) -> set:
    """Letter-level edits as {(i1, i2, replacement)} on the original's letter sequence (spaces are letters too).
    Used for edit precision/recall: two corrections agree on an edit when the triple is identical."""
    la, lb = letters(original), letters(corrected)
    sm = difflib.SequenceMatcher(a=la, b=lb, autojunk=False)
    return {(i1, i2, "".join(lb[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"}


def word_edit_set(original: str, corrected: str) -> set:
    return {(e.word_start, e.word_end, e.corr_text) for e in word_edits(original, corrected)}


# ------------------------------------------------------------------------------------------- edit types
def _pair_types(x: str, y: str) -> set:
    vx, vy = vowel_of(x), vowel_of(y)
    if x[0] != y[0] and vx == vy and any({x[0], y[0]} <= g for g in MAYANGOLI):
        return {"RWE_M", "NWE_SUB"}
    if x[0] == y[0] and x != y:
        return {"RWE_KN", "NWE_SUB"}          # same consonant, vowel changed (TamilSpell calls this kuril/nedil)
    if ("அ" <= x[0] <= "ஔ") and ("அ" <= y[0] <= "ஔ"):
        return {"RWE_KN", "NWE_SUB"}
    return {"NWE_SUB"}


def edit_types(inc: str, cor: str, next_word: str = "") -> set:
    """Labels a change from `inc` to `cor` (one word or phrase) is consistent with, using the TamilSpell label
    semantics verified on the training split: SE_VA adds a vallinam ottru, SE_VD deletes one; NWE labels name the
    corruption (the correction undoes it). Each letter-level operation is typed and the types are united (a word can
    carry two errors). RWE vs NWE cannot be told from the edit alone (it depends on whether the wrong word is a real
    word), so both are returned; validators narrow this with the lexicon."""
    a, b = inc.replace(" ", ""), cor.replace(" ", "")
    li, lc = letters(a), letters(b)
    if li == lc:
        return {"OTHER"} if inc != cor else set()
    out = set()
    if len(li) == len(lc) and (sorted(li) == sorted(lc) or sorted(a) == sorted(b)):
        out.add("NWE_TPN")
    if len(li) == len(lc) and "NWE_TPN" not in out:      # same length: pair letters by position (difflib can
        for x, y in zip(li, lc):                           # misalign doubled letters such as ண்ண -> ன்ன)
            if x != y:
                out |= _pair_types(x, y)
        return out
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=li, b=lc, autojunk=False).get_opcodes():
        if op == "insert":
            out.add("NWE_DEL")
            if any(l in HARD_OTTRU for l in lc[j1:j2]):
                out.add("SE_VA")
        elif op == "delete":
            out.add("NWE_INS")
            if any(l in HARD_OTTRU for l in li[i1:i2]):
                out.add("SE_VD")
        elif op == "replace":
            if i2 - i1 == j2 - j1:
                for x, y in zip(li[i1:i2], lc[j1:j2]):
                    out |= _pair_types(x, y)
            else:
                out |= {"NWE_SUB", "NWE_INS" if i2 - i1 > j2 - j1 else "NWE_DEL"}
                if any(l in HARD_OTTRU for l in lc[j1:j2]) and j2 - j1 > i2 - i1:
                    out.add("SE_VA")
                if any(l in HARD_OTTRU for l in li[i1:i2]) and i2 - i1 > j2 - j1:
                    out.add("SE_VD")
    return out or {"OTHER"}


def narrow_with_lexicon(types: set, inc_word: str, lexicon) -> set:
    """RWE_* need the wrong word to be a real word, NWE_* a non-word. A word missing from the lexicon is not
    proof of a non-word (the lexicon is incomplete), so RWE_* are never removed; NWE_* are removed only when the
    wrong word IS in the lexicon."""
    if not lexicon or not inc_word:
        return types
    words = inc_word.split()
    if all(w in lexicon for w in words):
        return {t for t in types if not t.startswith("NWE_")} or types
    return types
