"""Deterministic sandhi and fixed-spelling rules from Knowledge Base v1.2.

A rule fires only when its condition can be checked on the letters of two neighbouring words; unsure cases are left to the LLM.
It changes one consonant at a word end (or one fixed spelling pattern), never a word choice, so the meaning stays the same.
Words with Latin letters, digits or punctuation are never changed.

Differences from the feasibility version (found on development data or by reading its known mistakes): whole-word matching for the
short nouns in AANA_WORD (அழகான was skipped because it ends in கான), nouns such as ஆசிரியை, வார்த்தை and நூற்றாண்டு, and word
indices in the result.
"""
from __future__ import annotations

import re

from mozhi_llm import tamil_text as T

HARD = "கசதப"
TAMIL_WORD = re.compile(r"^[஀-௿]+$")
DEMO = {"அந்த", "இந்த", "எந்த", "அப்படி", "இப்படி", "எப்படி", "அங்கு", "இங்கு", "எங்கு"}
PRON_ACC = {"என்னை", "உன்னை", "அவனை", "அவளை", "அவரை", "இவனை", "இவளை", "இவரை", "அதை", "இதை", "எதை", "நம்மை", "தன்னை",
            "யாரை", "எங்களை", "உங்களை", "அவர்களை"}
ATHU = {"அது", "இது", "எது"}
NUM = {"ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "ஒன்பது", "நூறு", "ஒரு", "இரு"}
PALA = {"பல", "சில"}
KU_NOUN = ("அழுக்கு", "கணக்கு", "இலக்கு", "விளக்கு", "வழக்கு", "கிழக்கு", "மேற்கு", "தெற்கு", "வடக்கு", "சரக்கு", "சிக்கு",
           "முறுக்கு", "செருக்கு", "நொறுக்கு", "பெருக்கு", "ஒதுக்கு", "பாக்கு", "சுக்கு", "நாக்கு", "வாக்கு", "போக்கு", "தேக்கு", "மூக்கு")
TTAI_NOUN = {"அத்தை", "தத்தை", "வித்தை", "சொத்தை", "நத்தை", "மெத்தை", "சித்தை", "வார்த்தை", "சிறுத்தை"}
AI_NOUN = ("ஆசிரியை", "ாசிரியை", "சித்திரவதை", "வதை")
ADJ_A = {"நல்ல", "பெரிய", "சிறிய", "புதிய", "பழைய", "இனிய", "அரிய", "எளிய", "கொடிய", "முந்தைய", "இன்றைய", "அன்றைய", "நேற்றைய", "ஏனைய",
         "உரிய", "தகுந்த", "சிறந்த", "மிகுந்த", "நிறைந்த", "வந்த", "சென்ற", "இருந்த", "பார்த்த", "செய்த", "எழுதிய", "கூறிய", "உள்ள", "இல்லாத"}
PART_VAL = ("ித்து", "ைத்து", "டுத்து", "ார்த்து", "ேர்த்து", "விட்டு", "ப்பட்டு", "ெற்று", "ேற்று", "கற்று")
PART_NOUN = ("எழுத்து", "பித்து", "சொத்து", "வித்து", "நேற்று", "காற்று")
NOT_INF = {"மிக்க", "தக்க", "ஒக்க", "வாய்ந்த", "செய்யத்தக்க", "குறிப்பிடத்தக்க", "பாராட்டத்தக்க", "கவனிக்கத்தக்க", "அமெரிக்க", "ஆப்பிரிக்க"}
AANA_NOUN = ("விமான", "மைதான", "சமாதான", "நிதான", "வருமான", "அவமான", "அபிமான", "கட்டுமான", "சன்மான", "பிரதான", "வெகுமான", "விஞ்ஞான", "அஞ்ஞான",
             "தியான", "அனுமான", "சோபான")
AANA_WORD = {"கான", "தான", "ஞான", "மான", "ஆன", "நிதான"}


def _hit(i, rule, inc, cor, kind, cond):
    return {"word": i, "rule_id": rule, "incorrect_text": inc, "corrected_text": cor, "kind": kind, "condition": cond}


def add_rule(w):
    """(rule, condition) if a hard consonant must double after w."""
    n = len(T.letters(w))
    if w in DEMO:
        return "MZ-VA-003", "சுட்டு/வினாச் சொல்"
    if w in PRON_ACC or (n >= 4 and w.endswith("களை")) or (n >= 4 and w.endswith("த்தை") and w not in TTAI_NOUN) or \
            (n >= 3 and w.endswith("ியை") and not w.endswith(AI_NOUN[:2])):
        return "MZ-VA-001", "இரண்டாம் வேற்றுமை உருபு 'ஐ'"
    if w in {"அதனை", "இதனை", "எதனை"} or (n >= 4 and w.endswith(("வதை", "வற்றை", "மையை", "றையை")) and w not in AI_NOUN):
        return "MZ-VA-001", "இரண்டாம் வேற்றுமை உருபு 'ஐ'"
    if w == "என":
        return "MZ-VA-007", "'என' இடைச்சொல்"
    if w == "அனைத்து" or (n >= 3 and w.endswith(PART_VAL) and not w.endswith(PART_NOUN)):
        return "MZ-VA-006", "வன்தொடர்க் குற்றியலுகர ஈறு"
    if n >= 3 and w.endswith(("க்க", "ப்பட", "ய்ய")) and w not in NOT_INF:
        return "MZ-VA-004", "'அ' ஈற்று வினையெச்சம்"
    if n >= 3 and w.endswith(("ுக்கு", "ைக்கு", "ிக்கு", "னக்கு", "மக்கு", "ிற்கு", "தற்கு")) and not w.endswith(KU_NOUN):
        return "MZ-VA-002", "நான்காம் வேற்றுமை உருபு 'கு'"
    if n >= 3 and w.endswith("ாக") and not w.endswith(("பாக", "நாக")):
        return "MZ-VA-007", "'ஆக' ஈற்று வினையடை"
    if n >= 3 and w.endswith("பாக") and n >= 4:
        return "MZ-VA-007", "'ஆக' ஈற்று வினையடை"
    return None


def drop_rule(w):
    """(rule, condition) if a hard consonant must NOT double after w."""
    n = len(T.letters(w))
    if w in ATHU:
        return "MZ-VD-002", "சுட்டு/வினாப் பெயர்"
    if w in NUM:
        return "MZ-VD-011", "எண்ணுப் பெயர்"
    if w in PALA:
        return "MZ-VD-013", "'பல/சில'"
    if w.endswith(("ிருந்து", "ோடு")) and n >= 3 or w == "இருந்து":
        return "MZ-VD-014", "'இருந்து' / 'ஓடு' உருபு"
    if w not in {"இன்று", "அன்று", "நன்று"} and w.endswith(("ந்து", "ண்டு", "ன்று", "ய்து")) and not w.endswith(("மருந்து", "விருந்து", "பந்து", "வண்டு", "ஆண்டு", "கன்று", "சிந்து", "கரண்டு", "ாண்டு", "ஈண்டு")):
        return "MZ-VD-005", "மென்தொடர்/இடைத்தொடர்க் குற்றியலுகர வினையெச்சம்"
    if w in ADJ_A or (n >= 4 and w.endswith("ான") and not w.endswith(AANA_NOUN) and w not in AANA_WORD):
        return "MZ-VD-003", "பெயரெச்சம்"
    return None


SPELL = [  # in-word patterns that Tamil spelling never allows
    ("MZ-VD-012", re.compile(r"ற்([கசதப])்(?=\1)"), "ற்", "வல்லின மெய்யை அடுத்து வல்லின ஒற்று இரட்டிக்காது"),
    ("MZ-MY-008", re.compile(r"கிர(?=(ான்|ாள்|ார்|ார்கள்|ேன்|ோம்|ாய்|ீர்கள்|து|ார்களா|ாயா)$)"), "கிற", "நிகழ்கால இடைநிலை 'கிறு'"),
]


def correct(text: str) -> tuple:
    """(corrected text, hits). Words are separated by single spaces (normalised input)."""
    ws, hits = text.split(" "), []
    for i, w in enumerate(ws):
        if TAMIL_WORD.match(w):
            for rule, pat, rep, cond in SPELL:
                new = pat.sub(rep, w)
                if new != w:
                    hits.append(_hit(i, rule, w, new, "spell", cond))
                    ws[i] = w = new
    for i in range(len(ws) - 1):
        w, nx = ws[i], ws[i + 1]
        if not (TAMIL_WORD.match(w) and nx and nx[0] in HARD) or (len(nx) > 1 and nx[1] == T.PULLI):
            continue
        if w[-1] == T.PULLI and len(w) > 2 and w[-2] in HARD:
            base = w[:-2]
            r = drop_rule(base) if w[-2] == nx[0] else None
            if r:
                hits.append(_hit(i, r[0], w, base, "drop", r[1]) | {"next": nx})
                ws[i] = base
            continue
        r = add_rule(w)
        if r:
            hits.append(_hit(i, r[0], w, w + nx[0] + T.PULLI, "add", r[1]) | {"next": nx})
            ws[i] = w + nx[0] + T.PULLI
    return " ".join(ws), hits


def still_valid(hit: dict, word: str, next_word: str) -> bool:
    """Would the same rule still give `word` before `next_word`? Used when the LLM also changes one of the two words."""
    if hit["kind"] == "spell":
        return not any(p.search(word) for _, p, _, _ in SPELL)
    if not next_word or next_word[0] != hit["next"][0]:
        return False
    if hit["kind"] == "add":
        end = next_word[0] + T.PULLI
        return word.endswith(end) and (add_rule(word[:-2]) or ("",))[0] == hit["rule_id"]
    return (drop_rule(word) or ("",))[0] == hit["rule_id"]


def rule_ids() -> set:
    """Every rule this module can cite (checked against the knowledge base by the tests)."""
    import inspect
    return set(re.findall(r"MZ-[A-Z]{2}-\d{3}", inspect.getsource(add_rule) + inspect.getsource(drop_rule))) | {x[0] for x in SPELL}
