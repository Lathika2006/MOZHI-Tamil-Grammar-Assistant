"""RAG evaluation queries: sampling, draft relevance annotations, leakage check, grouped split, review, freeze.

Sources
  tamilspell_validation  rows of the classification VALIDATION split (and its error-free sentences); the test split
                         is never read. At most one row per component, so a base sentence appears once.
  constructed            sentences written for this evaluation (AI-drafted, see rag_eval/constructed_v1.py);
                         errors outside the eight labels, context-dependent and ambiguous cases, extra SE_VA cases.

Relevance annotations are DRAFTS produced by explicit heuristics (edit analysis between the incorrect and the
correct sentence + rule patterns) or written with the constructed sentence. Every draft carries a justification and
must be reviewed by the team (annotation_review.csv). Nothing here is an expert annotation.
"""
from __future__ import annotations

import collections
import csv
import difflib
import json
import os
import random
import re
import unicodedata

from . import config as C

# ------------------------------------------------------------------------------------------- Tamil letters
_LETTER = re.compile(r"[க-ஹ](?:்|[ா-ௌ]|ௗ)?|[அ-ஔ]|ஃ|.", re.S)
PULLI = "்"
HARD = "கசதப"
SIGN_VOWEL = {"": "அ", "ா": "ஆ", "ி": "இ", "ீ": "ஈ", "ு": "உ", "ூ": "ஊ", "ெ": "எ", "ே": "ஏ", "ை": "ஐ",
              "ொ": "ஒ", "ோ": "ஓ", "ௌ": "ஔ"}
KN_PAIRS = {frozenset("அஆ"): "MZ-KN-001", frozenset("இஈ"): "MZ-KN-002", frozenset("உஊ"): "MZ-KN-003",
            frozenset("எஏ"): "MZ-KN-004", frozenset("ஒஓ"): "MZ-KN-005"}


def letters(w: str) -> list:
    return _LETTER.findall(w)


def base(l: str) -> str:
    return l[0]


def vowel(l: str) -> str | None:
    if "அ" <= l[0] <= "ஔ":
        return l[0]
    if PULLI in l:
        return None
    return SIGN_VOWEL.get(l[1:], None)


def nfc(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s).split())


def word_pairs(inc: str, cor: str):
    """Aligned (incorrect_word, correct_word, next_correct_word, index) pairs that differ."""
    a, b = inc.split(), cor.split()
    out = []
    if len(a) == len(b):            # same word count: align by position (difflib mis-pairs reduplication)
        return [(x, y, b[i + 1] if i + 1 < len(b) else "", i) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                out.append((a[i1 + k], b[j1 + k], b[j1 + k + 1] if j1 + k + 1 < len(b) else "", j1 + k))
        else:
            out.append((" ".join(a[i1:i2]), " ".join(b[j1:j2]), b[j2] if j2 < len(b) else "", j1))
    return out


def letter_diff(x: str, y: str):
    """Letter-unit opcodes between an incorrect word x and a correct word y."""
    lx, ly = letters(x), letters(y)
    return lx, ly, [o for o in difflib.SequenceMatcher(a=lx, b=ly, autojunk=False).get_opcodes() if o[0] != "equal"]


# ------------------------------------------------------------------------------------------ rule patterns
DEMONSTRATIVE = {"அந்த", "இந்த", "எந்த", "அப்படி", "இப்படி", "எப்படி", "அங்கு", "இங்கு", "எங்கு", "ஆங்கு",
                 "ஈங்கு", "அவ்வாறு", "இவ்வாறு", "எவ்வாறு"}
NUMERALS = {"ஒரு", "இரு", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "ஒன்பது", "ஒன்று", "நூறு", "ஆயிரம்"}
ATU = {"அது", "இது", "எது"}


def _add(rel, why, rid, grade, reason):
    if grade > rel.get(rid, 0):
        rel[rid] = grade
    line = f"{rid}:{grade} {reason}"
    if line not in why:
        why.append(line)


_ZW = re.compile("[\u200b\u200c\u200d\ufeff]")


def _reduplicated(w: str, nxt: str = "") -> bool:
    """கிடு கிடு, கச கச, சொரசொர…: the same 2-3 letter unit repeated (அடுக்குத்தொடர் / இரட்டைக்கிளவி)."""
    if nxt and (w == nxt or (len(w) > 2 and nxt.startswith(w))):
        return True
    L = letters(w.replace(" ", ""))
    return any(len(L) >= 2 * k and L[:k] == L[k:2 * k] for k in (2, 3))


def se_va_rules(w: str, nxt: str, rel, why, internal=False):
    L = letters(w)
    tag = f"'{w}' + '{nxt}'"
    if internal:
        _add(rel, why, "MZ-SN-004", 2, f"vallina mei missing at a compound junction {tag} (insertion, tōṉṟal)")
        _add(rel, why, "MZ-VA-012", 1, "compound doubling")
        _add(rel, why, "MZ-VA-009", 1, "genitive compound?")
        return
    if w in DEMONSTRATIVE:
        _add(rel, why, "MZ-VA-003", 2, f"demonstrative/interrogative base {tag}")
    elif w.endswith("க்கு") or (w.endswith("கு") and len(L) > 2 and not w.endswith("ங்கு")):
        _add(rel, why, "MZ-VA-002", 2, f"dative -கு {tag}")
    elif len(L) == 1:
        _add(rel, why, "MZ-VA-013", 2, f"one-letter word {tag}")
    elif w.endswith("ை"):
        _add(rel, why, "MZ-VA-001", 2, f"accusative -ஐ {tag} (check: could be a compound, MZ-VA-009/012)")
        _add(rel, why, "MZ-VA-009", 1, "if the -ஐ is part of a noun in a genitive compound")
    elif w.endswith("ாக"):
        _add(rel, why, "MZ-VA-007", 2, f"adverb in -ஆக {tag}")
    elif re.search(r"(த்து|ட்டு|ற்று|ப்பு|க்கு)$", w):
        _add(rel, why, "MZ-VA-006", 2, f"participle in a hard-cluster short u {tag}")
    elif w.endswith("ி") or w in ("போய்", "ஆய்") or w.endswith("ாய்"):
        _add(rel, why, "MZ-VA-005", 2, f"verbal participle in -இ / ஆய் / போய் {tag} (check: noun ending -இ -> MZ-VA-009)")
        _add(rel, why, "MZ-VA-009", 1, "if the word is a noun in a genitive compound")
    elif w.endswith("ா"):
        _add(rel, why, "MZ-VA-008", 2, f"truncated negative relative participle {tag}")
    elif L and PULLI not in L[-1] and vowel(L[-1]) == "அ":
        _add(rel, why, "MZ-VA-004", 2, f"infinitive-type participle in -அ {tag}")
    else:
        _add(rel, why, "MZ-VA-009", 1, f"no specific pattern for {tag}: genitive compound?")
        _add(rel, why, "MZ-VA-012", 1, "compound doubling?")
    _add(rel, why, "MZ-SN-004", 1, "insertion (tōṉṟal) background for SE_VA")


def se_vd_rules(w: str, nxt: str, rel, why, internal=False):
    tag = f"'{w}' + '{nxt}'"
    if _reduplicated(w, nxt):
        _add(rel, why, "MZ-VD-013", 2, f"reduplicated form (அடுக்குத்தொடர்/இரட்டைக்கிளவி) {tag}")
        _add(rel, why, "MZ-SN-002", 1, "natural sandhi background for SE_VD")
        return
    if internal:
        _add(rel, why, "MZ-VD-004", 2, f"extra vallina mei inside a closed compound {tag} (verbal compound?)")
        _add(rel, why, "MZ-SN-002", 1, "natural sandhi background")
        return
    if w in ATU:
        _add(rel, why, "MZ-VD-002", 2, f"pronoun அது/இது/எது {tag}")
    elif w in NUMERALS:
        _add(rel, why, "MZ-VD-011", 2, f"numeral {tag}")
    elif w in ("பல", "சில") or w.endswith("ோ"):
        _add(rel, why, "MZ-VD-013", 2, f"பல/சில or interrogative -ஓ {tag}")
    elif w.endswith("ா"):
        _add(rel, why, "MZ-VD-013", 2, f"interrogative -ஆ {tag} (check)")
    elif re.search(r"(ோடு|ொடு|ுடன்|ிருந்து|னின்று|னது|துடைய|ுடைய)$", w) or w == "கொண்டு":
        _add(rel, why, "MZ-VD-014", 2, f"-ஓடு/-உடன்/-இருந்து/அது/உடைய {tag}")
    elif re.search(r"(ந்து|ண்டு|ன்று|ய்து)$", w):
        _add(rel, why, "MZ-VD-005", 2, f"verbal participle in a nasal/medial-cluster short u {tag}")
    elif w.endswith("படி"):
        _add(rel, why, "MZ-VD-006", 2, f"-படி participle {tag}")
    elif re.search(r"(ிய|ந்த|ட்ட|ற்ற|ின்ற|ன்ன|ல்ல|ும்)$", w):
        _add(rel, why, "MZ-VD-003", 2, f"relative participle (பெயரெச்சம்) {tag}")
    elif re.search(r"(ான்|ாள்|ார்|ாம்|ேன்|ோம்|ந்தது|த்தது|ட்டது|ற்றது|ன்றது|கிறது)$", w) or \
            (w.endswith("க") and len(letters(w)) >= 3):
        _add(rel, why, "MZ-VD-007", 2, f"finite verb / optative {tag}")
    else:
        _add(rel, why, "MZ-VD-001", 1, f"no specific pattern for {tag}: subject?")
        _add(rel, why, "MZ-VD-008", 1, "coordinative compound?")
        _add(rel, why, "MZ-VD-010", 1, "unmarked object?")
        _add(rel, why, "MZ-VD-004", 1, "verbal compound (வினைத்தொகை)?")
    _add(rel, why, "MZ-SN-002", 1, "natural sandhi background for SE_VD")


def mayangoli_rule(c1: str, c2: str):
    s = {c1, c2}
    if "ழ" in s and s <= set("லளழ"):
        return "MZ-MY-003"
    if s <= set("லள"):
        return "MZ-MY-002"
    if s <= set("ரற"):
        return "MZ-MY-004"
    if s <= set("நனண"):
        return "MZ-MY-005"
    return None


def rwe_m_rules(x, y, rel, why):
    lx, ly, ops = letter_diff(x, y)
    found = False
    for op, i1, i2, j1, j2 in ops:
        if op == "replace" and i2 - i1 == j2 - j1:
            for a, b in zip(lx[i1:i2], ly[j1:j2]):
                r = mayangoli_rule(base(a), base(b))
                if r:
                    found = True
                    _add(rel, why, r, 2, f"'{x}' -> '{y}': {base(a)} / {base(b)}")
                    if j1 >= len(ly) - 2 and len(ly) >= 3 and re.search(r"ா[னளர]்$", y):
                        _add(rel, why, "MZ-MY-006", 1, "finite-verb ending -ஆன்/-ஆள்/-ஆர் (check: verb?)")
                    if re.search(r"(கள்|ில்|ால்)$", y) and j1 >= len(ly) - 2:
                        _add(rel, why, "MZ-MY-007", 2, "noun suffix -கள்/-இல்/-ஆல்")
                    if re.search(r"கி[ற]|கின்ற", y):
                        _add(rel, why, "MZ-MY-008", 1, "present-tense marker")
    _add(rel, why, "MZ-MY-001", 2 if not found else 1, "mayangoli general rule")


def rwe_kn_rules(x, y, rel, why):
    lx, ly, ops = letter_diff(x, y)
    found = False
    for op, i1, i2, j1, j2 in ops:
        if op == "replace" and i2 - i1 == j2 - j1:
            for a, b in zip(lx[i1:i2], ly[j1:j2]):
                va, vb = vowel(a), vowel(b)
                r = KN_PAIRS.get(frozenset({va, vb})) if va and vb else None
                if r:
                    found = True
                    _add(rel, why, r, 2, f"'{x}' -> '{y}': vowel {va} / {vb}")
    if found and re.search(r"(ேன்|ோம்|ாய்|ீர்கள்|ீர்)$", y):
        _add(rel, why, "MZ-KN-006", 2, "personal ending")
    _add(rel, why, "MZ-EZ-001", 1, "short/long vowels background")


def nwe_rules(label, x, y, rel, why):
    lx, ly, ops = letter_diff(x, y)
    tag = f"'{x}' -> '{y}'"
    if label == "NWE_TPN":
        _add(rel, why, "MZ-NW-005", 2, f"adjacent letters swapped {tag}")
        bad_start = lx and (PULLI in lx[0] or base(lx[0]) in "ஙணனறழள")
        _add(rel, why, "MZ-NW-006", 2 if bad_start else 1, "phonotactic cue" + (" (word starts with an impossible letter)" if bad_start else ""))
        _add(rel, why, "MZ-NW-007", 1, "letter-unit comparison guide")
        return
    _add(rel, why, "MZ-NW-007", 2, f"letter-unit comparison guide ({label}) {tag}")
    for op, i1, i2, j1, j2 in ops:
        if label == "NWE_INS" and op in ("insert", "delete", "replace"):
            ins = lx[i1:i2]
            if any(PULLI in l and (i2 < len(lx) and base(lx[i2]) == base(l) or i1 > 0 and base(lx[i1 - 1]) == base(l))
                   for l in ins):
                _add(rel, why, "MZ-NW-001", 2, "extra geminate consonant")
            if i2 == len(lx) and ins and PULLI in ins[-1] and base(ins[-1]) in HARD:
                _add(rel, why, "MZ-EZ-008", 2, "word ends in a hard consonant")
        if label == "NWE_DEL" and op in ("insert", "delete", "replace"):
            dele = ly[j1:j2]
            if any(PULLI in l and (j2 < len(ly) and base(ly[j2]) == base(l)) for l in dele):
                _add(rel, why, "MZ-NW-001", 2, "missing geminate consonant")
        if label == "NWE_SUB" and op == "replace" and i2 - i1 == j2 - j1:
            for a, b in zip(lx[i1:i2], ly[j1:j2]):
                r = mayangoli_rule(base(a), base(b))
                if r:
                    _add(rel, why, "MZ-MY-001", 2, f"mayangoli substitution {base(a)}/{base(b)} giving a non-word")
                    _add(rel, why, r, 1, "specific mayangoli pair")
                va, vb = vowel(a), vowel(b)
                if base(a) == base(b) and va != vb:
                    k = KN_PAIRS.get(frozenset({va, vb})) if va and vb else None
                    if k:
                        _add(rel, why, k, 1, "vowel-length substitution giving a non-word")
                    else:
                        _add(rel, why, "MZ-EZ-003", 1, "vowel sign / pulli substitution")
    if lx and (PULLI in lx[0] or base(lx[0]) in "ஙணனறழள"):
        _add(rel, why, "MZ-EZ-007", 1, "word starts with a letter that cannot begin a Tamil word")


def draft_relevance(inc: str, cor: str, labels: list) -> tuple[dict, list]:
    """Heuristic draft: {rule_id: grade}, [justification lines]."""
    rel, why = {}, []
    pairs = word_pairs(_ZW.sub("", inc), _ZW.sub("", cor))
    for x, y, nxt, _ in pairs:
        ox = x.replace(" ", "")
        if "SE_VA" in labels and " " in x and " " not in y and _one_ottru(y, ox):
            first, second = x.split(" ", 1)
            se_va_rules(first, second, rel, why, internal=True)
            continue
        if "SE_VD" in labels and " " in x and " " not in y and _one_ottru(ox, y):
            se_vd_rules(x.split(" ", 1)[0], x.split(" ", 1)[1], rel, why, internal=not _reduplicated(ox))
            continue
        if "SE_VA" in labels and y and len(y) > len(x) and y.startswith(x) and y[len(x):] in [h + PULLI for h in HARD]:
            se_va_rules(x, nxt, rel, why)
            continue
        if "SE_VD" in labels and x and len(x) > len(y) and x.startswith(y) and x[len(y):] in [h + PULLI for h in HARD]:
            se_vd_rules(y, nxt, rel, why)
            continue
        if "SE_VA" in labels and _one_ottru(y, ox):
            se_va_rules(x, nxt, rel, why, internal=True)
            continue
        if "SE_VD" in labels and _one_ottru(ox, y):
            se_vd_rules(y, nxt, rel, why, internal=not _reduplicated(y))
            continue
        lx, ly, ops = letter_diff(x, y)
        kind = _edit_kind(lx, ly, ops)
        if "RWE_M" in labels and kind == "sub" and any(mayangoli_rule(base(a), base(b))
                                                       for o in ops for a, b in zip(lx[o[1]:o[2]], ly[o[3]:o[4]])):
            rwe_m_rules(x, y, rel, why)
            continue
        if "RWE_KN" in labels and kind == "sub":
            before = len(rel)
            rwe_kn_rules(x, y, rel, why)
            if len(rel) > before:
                continue
        nwe = [l for l in labels if l.startswith("NWE")]
        lab = {"ins": "NWE_INS", "del": "NWE_DEL", "tpn": "NWE_TPN", "sub": "NWE_SUB"}.get(kind)
        if lab in nwe:
            nwe_rules(lab, x, y, rel, why)
        elif nwe:
            nwe_rules(nwe[0], x, y, rel, why)
        else:
            why.append(f"UNMATCHED edit '{x}' -> '{y}' for labels {labels}: annotate manually")
    return rel, why


def _one_ottru(longer: str, shorter: str) -> bool:
    """longer = shorter with exactly one hard ottru added somewhere."""
    if len(longer) != len(shorter) + 2:
        return False
    for i in range(len(shorter) + 1):
        if longer[:i] == shorter[:i] and longer[i + 2:] == shorter[i:] and longer[i:i + 2] in [h + PULLI for h in HARD]:
            return True
    return False


def _edit_kind(lx, ly, ops):
    if len(ops) == 1:
        op, i1, i2, j1, j2 = ops[0]
        if op == "insert":
            return "del"          # the correct word has a letter the incorrect lacks -> a deletion corruption
        if op == "delete":
            return "ins"
        if op == "replace" and i2 - i1 == j2 - j1 == 2 and lx[i1:i2] == ly[j1:j2][::-1]:
            return "tpn"
        if op == "replace" and i2 - i1 == j2 - j1:
            return "sub"
    if len(lx) > len(ly):
        return "ins"
    if len(lx) < len(ly):
        return "del"
    return "sub"


# ----------------------------------------------------------------------------------------- validation rows
CATEGORY = {"RWE_M": "Mayangoli (real-word)", "RWE_KN": "Kuril–Nedil (real-word)", "SE_VA": "Sandhi – vallinam mikum",
            "SE_VD": "Sandhi – vallinam mikaa", "NWE_INS": "Non-word – insertion", "NWE_SUB": "Non-word – substitution",
            "NWE_DEL": "Non-word – deletion", "NWE_TPN": "Non-word – transposition"}

SINGLE_PLAN = {"RWE_M": 12, "RWE_KN": 12, "SE_VA": 12, "SE_VD": 12, "NWE_INS": 12, "NWE_SUB": 12, "NWE_DEL": 12,
               "NWE_TPN": 12}
MULTI_N, ERROR_FREE_N = 40, 30


def sample_validation(validation_csv: str, error_free_csv: str, seed=C.SEED, single_plan=SINGLE_PLAN,
                      multi_n=MULTI_N, error_free_n=ERROR_FREE_N, log=print):
    """Stratified sample from the VALIDATION split: one row per component at most."""
    if "test" in os.path.basename(validation_csv).lower() or "test" in os.path.basename(error_free_csv).lower():
        raise ValueError("refusing to read a test file")
    csv.field_size_limit(10 ** 8)
    by_combo = collections.defaultdict(list)
    with open(validation_csv, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            combo = tuple(l for l in C.LABELS if r[l] == "1")
            if combo:
                by_combo[combo].append((r["row_id"], r["component_id"], r["incorrect_sentence"], r["correct_sentence"]))
    rng = random.Random(seed)
    used, out = set(), []

    def take(combo, n, qtype):
        rows = sorted(by_combo.get(combo, []))
        rng.shuffle(rows)
        got = 0
        for row_id, comp, inc, cor in rows:
            if comp in used or nfc(inc) == nfc(cor):
                continue
            used.add(comp)
            out.append({"source": "tamilspell_validation", "row_id": row_id, "component_id": comp,
                        "group_id": f"V-{comp}", "text": nfc(inc), "corrected_text": nfc(cor),
                        "expected_labels": list(combo), "query_type": qtype})
            got += 1
            if got == n:
                break
        return got

    shortfall = {}
    for lab, n in single_plan.items():
        got = take((lab,), n, "single")
        if got < n:
            shortfall[lab] = n - got
    multi = sorted(c for c in by_combo if len(c) >= 2)
    rng.shuffle(multi)
    per = max(1, multi_n // len(multi))
    n_multi = 0
    for c in multi:
        n_multi += take(c, per, "multi")
    i = 0
    while n_multi < multi_n and i < 10 * len(multi):
        n_multi += take(multi[i % len(multi)], 1, "multi")
        i += 1
    ef = []
    with open(error_free_csv, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            ef.append((r["example_id"], r["component_id"], r["text"]))
    ef.sort()
    rng.shuffle(ef)
    n_ef = 0
    for ex_id, comp, text in ef:
        if comp in used:
            continue
        used.add(comp)
        out.append({"source": "tamilspell_validation_error_free", "row_id": ex_id, "component_id": comp,
                    "group_id": f"V-{comp}", "text": nfc(text), "corrected_text": nfc(text), "expected_labels": [],
                    "query_type": "error_free"})
        n_ef += 1
        if n_ef == error_free_n:
            break
    log(f"validation sample: {sum(q['query_type'] == 'single' for q in out)} single, {n_multi} multi, {n_ef} "
        f"error-free; shortfall (filled by constructed queries): {shortfall or 'none'}")
    return out, shortfall


def annotate_validation(q: dict) -> dict:
    if q["query_type"] == "error_free":
        q.update(relevance={}, justification="error-free sentence from the validation split; no rule applies",
                 grammar_category="none (error-free)", difficulty="n/a", annotation_flags=[])
        return q
    rel, why = draft_relevance(q["text"], q["corrected_text"], q["expected_labels"])
    flags = [w for w in why if w.startswith("UNMATCHED") or "check" in w or "no specific pattern" in w]
    q.update(relevance=rel, justification=" | ".join(why),
             grammar_category="; ".join(CATEGORY[l] for l in q["expected_labels"]),
             difficulty={1: "easy", 2: "medium"}.get(len(q["expected_labels"]), "hard"),
             annotation_flags=flags)
    return q


# ------------------------------------------------------------------------------------------------- leakage
def _grams(s, n=5):
    s = re.sub(r"\s+", " ", s)
    return {s[i:i + n] for i in range(max(1, len(s) - n + 1))}


def leakage_check(queries, kb_strings, threshold=0.6):
    """Exact match, KB-phrase containment and character 5-gram Jaccard against every KB example string."""
    kb = [(rid, fld, s, _grams(s)) for rid, fld, s in kb_strings]
    rows = []
    for q in queries:
        for text_field in ("text", "corrected_text"):
            t = q.get(text_field) or ""
            if not t:
                continue
            g = _grams(t)
            best = (0.0, None)
            exact, contains = [], []
            for rid, fld, s, gs in kb:
                if nfc(s) == nfc(t):
                    exact.append(rid)
                if len(s.split()) >= 2 and nfc(s) in nfc(t):
                    contains.append(f"{rid}:{s}")
                j = len(g & gs) / len(g | gs) if g and gs else 0.0
                if j > best[0]:
                    best = (j, f"{rid}:{s[:60]}")
            flag = "exact" if exact else ("contains_kb_phrase" if contains else
                                          ("similar" if best[0] >= threshold else ""))
            rows.append({"query_id": q["query_id"], "field": text_field, "source": q["source"],
                         "max_jaccard5": round(best[0], 3), "closest_kb": best[1], "exact": "|".join(exact),
                         "contains": "|".join(contains[:3]), "flag": flag})
    return rows


# ------------------------------------------------------------------------------------------------ splitting
def split_dev_final(queries, dev_frac=0.3, seed=C.SEED):
    """Grouped, type-stratified 30/70 split: all queries of a group land in the same split."""
    rng = random.Random(seed)
    by_type = collections.defaultdict(lambda: collections.defaultdict(list))
    for q in queries:
        by_type[q["query_type"]][q["group_id"]].append(q)
    group_split = {}
    for qtype in sorted(by_type):
        groups = sorted(by_type[qtype])
        rng.shuffle(groups)
        n_dev = round(dev_frac * len(groups))
        for i, g in enumerate(groups):
            if g in group_split:
                continue
            group_split[g] = "dev" if i < n_dev else "final"
    for q in queries:
        q["split"] = group_split[q["group_id"]]
    gs = collections.defaultdict(set)
    for q in queries:
        gs[q["group_id"]].add(q["split"])
    assert all(len(v) == 1 for v in gs.values()), "a group is in both splits"
    return queries


# --------------------------------------------------------------------------------------- review CSV / freeze
REVIEW_COLUMNS = ["query_id", "tamil_sentence", "corrected_sentence", "query_source", "query_type", "split",
                  "expected_error_categories", "expected_grammar_category", "relevant_rule_ids",
                  "annotation_justification", "annotation_flags", "draft_by", "review_status", "reviewer",
                  "reviewer_comments", "corrected_relevant_rule_ids", "corrected_expected_error_categories"]
REVIEW_STATUSES = ("pending", "approved", "corrected", "rejected")


def rel_to_str(rel: dict) -> str:
    return "; ".join(f"{r}:{g}" for r, g in sorted(rel.items(), key=lambda x: (-x[1], x[0])))


def rel_from_str(s: str, valid_ids=None) -> dict:
    out = {}
    for part in [p.strip() for p in re.split(r"[;,]", s or "") if p.strip()]:
        m = re.fullmatch(r"(MZ-[A-Z]{2}-\d{3})\s*:\s*([12])", part)
        if not m:
            raise ValueError(f"bad relevance item {part!r}: use RULE-ID:GRADE, e.g. MZ-VA-002:2; MZ-SN-004:1")
        if valid_ids is not None and m.group(1) not in valid_ids:
            raise ValueError(f"unknown or ineligible rule {m.group(1)}")
        out[m.group(1)] = int(m.group(2))
    return out


def write_review_csv(queries, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REVIEW_COLUMNS)
        w.writeheader()
        for q in queries:
            w.writerow({"query_id": q["query_id"], "tamil_sentence": q["text"],
                        "corrected_sentence": q.get("corrected_text", ""), "query_source": q["source"],
                        "query_type": q["query_type"], "split": q["split"],
                        "expected_error_categories": "|".join(q["expected_labels"]),
                        "expected_grammar_category": q.get("grammar_category", ""),
                        "relevant_rule_ids": rel_to_str(q.get("relevance", {})),
                        "annotation_justification": q.get("justification", ""),
                        "annotation_flags": " | ".join(q.get("annotation_flags", [])),
                        "draft_by": q.get("draft_by", ""), "review_status": "pending", "reviewer": "",
                        "reviewer_comments": "", "corrected_relevant_rule_ids": "",
                        "corrected_expected_error_categories": ""})


def apply_review(queries, review_csv: str, valid_rule_ids) -> tuple[list, dict]:
    """Merge the reviewed CSV. Every query must be approved, corrected (with corrections) or rejected."""
    with open(review_csv, encoding="utf-8-sig", newline="") as f:
        rows = {r["query_id"]: r for r in csv.DictReader(f)}
    missing = [q["query_id"] for q in queries if q["query_id"] not in rows]
    if missing:
        raise ValueError(f"{len(missing)} queries missing from the review file, e.g. {missing[:5]}")
    out, stats, problems = [], collections.Counter(), []
    for q in queries:
        r = rows[q["query_id"]]
        st = (r.get("review_status") or "").strip().lower()
        if st not in REVIEW_STATUSES:
            problems.append(f"{q['query_id']}: review_status {st!r}")
            continue
        stats[st] += 1
        if st == "pending":
            problems.append(f"{q['query_id']}: still pending")
            continue
        if not (r.get("reviewer") or "").strip():
            problems.append(f"{q['query_id']}: reviewer name missing")
        if st == "rejected":
            continue
        q = dict(q)
        if st == "corrected":
            if r.get("corrected_relevant_rule_ids", "").strip():
                q["relevance"] = rel_from_str(r["corrected_relevant_rule_ids"], valid_rule_ids)
            if r.get("corrected_expected_error_categories", "").strip():
                labs = [x.strip() for x in r["corrected_expected_error_categories"].split("|") if x.strip()]
                bad = [x for x in labs if x not in C.LABELS and x != "NONE"]
                if bad:
                    problems.append(f"{q['query_id']}: unknown labels {bad}")
                q["expected_labels"] = [x for x in labs if x != "NONE"]
            if not (r.get("corrected_relevant_rule_ids", "").strip() or
                    r.get("corrected_expected_error_categories", "").strip() or r.get("reviewer_comments", "").strip()):
                problems.append(f"{q['query_id']}: 'corrected' without a correction or comment")
        else:
            q["relevance"] = rel_from_str(r["relevant_rule_ids"], valid_rule_ids)
        q["review_status"], q["reviewer"], q["reviewer_comments"] = st, r.get("reviewer", ""), r.get("reviewer_comments", "")
        if q["query_type"] != "error_free" and not q["relevance"]:
            problems.append(f"{q['query_id']}: no relevant rule left after review")
        out.append(q)
    if problems:
        raise ValueError("annotation review incomplete:\n  " + "\n  ".join(problems[:30]))
    return out, dict(stats)


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")


def read_jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def freeze(queries, out_dir: str, review_stats: dict, note: str = "") -> dict:
    """Write queries_dev.jsonl / queries_final.jsonl and checksums.json (refuses to overwrite a frozen set)."""
    ck = os.path.join(out_dir, "checksums.json")
    if os.path.exists(ck):
        raise FileExistsError(f"{ck} exists: the evaluation set is already frozen")
    dev = [q for q in queries if q["split"] == "dev"]
    fin = [q for q in queries if q["split"] == "final"]
    write_jsonl(os.path.join(out_dir, "queries_dev.jsonl"), dev)
    write_jsonl(os.path.join(out_dir, "queries_final.jsonl"), fin)
    rec = {"frozen": True, "n_dev": len(dev), "n_final": len(fin), "review": review_stats, "note": note,
           "files": {n: C.sha256_file(os.path.join(out_dir, n)) for n in ("queries_dev.jsonl", "queries_final.jsonl")},
           "code_version": C.VERSION}
    rec["fingerprint"] = C.fingerprint(rec["files"])[:16]
    with open(ck, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
    return rec


def load_frozen(out_dir: str) -> tuple[list, list, dict]:
    ck = json.load(open(os.path.join(out_dir, "checksums.json"), encoding="utf-8"))
    for n, h in ck["files"].items():
        if C.sha256_file(os.path.join(out_dir, n)) != h:
            raise ValueError(f"{n} changed after freezing (checksum mismatch)")
    return read_jsonl(os.path.join(out_dir, "queries_dev.jsonl")), read_jsonl(
        os.path.join(out_dir, "queries_final.jsonl")), ck
