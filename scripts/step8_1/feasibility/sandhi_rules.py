"""FEASIBILITY PROTOTYPE, not part of the pipeline: sandhi and fixed-spelling rules from Knowledge Base v1.2.

A rule fires only when its condition can be checked on the letters of two neighbouring words; unsure cases are left alone.
Each result names the KB rule, so the explanation can be filled from the same condition (see explain()).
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
TTAI_NOUN = {"அத்தை", "தத்தை", "வித்தை", "சொத்தை", "நத்தை", "மெத்தை", "சித்தை"}
ADJ_A = {"நல்ல", "பெரிய", "சிறிய", "புதிய", "பழைய", "இனிய", "அரிய", "எளிய", "கொடிய", "முந்தைய", "இன்றைய", "அன்றைய", "நேற்றைய", "ஏனைய",
         "உரிய", "தகுந்த", "சிறந்த", "மிகுந்த", "நிறைந்த", "வந்த", "சென்ற", "இருந்த", "பார்த்த", "செய்த", "எழுதிய", "கூறிய", "உள்ள", "இல்லாத"}
PART_VAL = ("ித்து", "ைத்து", "டுத்து", "ார்த்து", "ேர்த்து", "விட்டு", "ப்பட்டு", "ெற்று", "ேற்று", "கற்று")
PART_NOUN = ("எழுத்து", "பித்து", "சொத்து", "வித்து", "நேற்று", "காற்று")
NOT_INF = {"மிக்க", "தக்க", "ஒக்க", "வாய்ந்த", "செய்யத்தக்க", "குறிப்பிடத்தக்க", "பாராட்டத்தக்க", "கவனிக்கத்தக்க", "அமெரிக்க", "ஆப்பிரிக்க"}
AANA_NOUN = ("விமான", "மைதான", "சமாதான", "நிதான", "வருமான", "அவமான", "அபிமான", "கட்டுமான", "சன்மான", "பிரதான", "வெகுமான", "விஞ்ஞான", "அஞ்ஞான",
             "கான", "தான", "ஞான", "தியான", "அனுமான", "சோபான", "மான", "ஆன")


def _hit(rule, inc, cor, kind, cond):
    return {"rule_id": rule, "incorrect_text": inc, "corrected_text": cor, "kind": kind, "condition": cond}


def add_rule(w):
    """(rule, condition) if a hard consonant must double after w."""
    n = len(T.letters(w))
    if w in DEMO:
        return "MZ-VA-003", "சுட்டு/வினாச் சொல்"
    if w in PRON_ACC or (n >= 4 and w.endswith("களை")) or (n >= 4 and w.endswith("த்தை") and w not in TTAI_NOUN) or \
            (n >= 3 and w.endswith("ியை")):
        return "MZ-VA-001", "இரண்டாம் வேற்றுமை உருபு 'ஐ'"
    if w in {"அதனை", "இதனை", "எதனை"} or (n >= 4 and w.endswith(("வதை", "வற்றை", "மையை", "றையை"))):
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
    if w.endswith(("ந்து", "ண்டு", "ன்று", "ய்து")) and not w.endswith(("மருந்து", "விருந்து", "பந்து", "வண்டு", "ஆண்டு", "கன்று", "சிந்து", "கரண்டு")):
        return "MZ-VD-005", "மென்தொடர்/இடைத்தொடர்க் குற்றியலுகர வினையெச்சம்"
    if w in ADJ_A or (n >= 4 and w.endswith("ான") and not w.endswith(AANA_NOUN)):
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
                    hits.append(_hit(rule, w, new, "spell", cond))
                    ws[i] = w = new
    for i in range(len(ws) - 1):
        w, nx = ws[i], ws[i + 1]
        if not (TAMIL_WORD.match(w) and nx and nx[0] in HARD) or (len(nx) > 1 and nx[1] == T.PULLI):
            continue
        if w[-1] == T.PULLI and len(w) > 2 and w[-2] in HARD:
            base = w[:-2]
            r = drop_rule(base) if w[-2] == nx[0] else None
            if r:
                hits.append(_hit(r[0], w, base, "drop", r[1]) | {"next": nx})
                ws[i] = base
            continue
        r = add_rule(w)
        if r:
            hits.append(_hit(r[0], w, w + nx[0] + T.PULLI, "add", r[1]) | {"next": nx})
            ws[i] = w + nx[0] + T.PULLI
    return " ".join(ws), hits


def explain(h: dict) -> dict:
    """Template explanation: every statement is something the rule condition has just checked."""
    a, b = h["incorrect_text"], h["corrected_text"]
    if h["kind"] == "spell":
        return {"rule_id": h["rule_id"], "text": f"\"{a}\" என்ற வடிவம் தவறு. விதி: {h['condition']}. எனவே \"{b}\" என்பதே சரியான வடிவம்.",
                "steps": [f"உள்ள வடிவம்: {a}", f"விதி: {h['condition']}", f"திருத்திய வடிவம்: {b}"]}
    nx, c = h["next"], h["next"][0]
    o = c + T.PULLI
    if h["kind"] == "add":
        return {"rule_id": h["rule_id"], "text": f"\"{a}\" – {h['condition']}. அடுத்த சொல் \"{nx}\" வல்லின எழுத்தான '{c}' வரிசையில் தொடங்குகிறது. "
                f"எனவே இடையில் '{o}' மிகும்: \"{b} {nx}\".",
                "steps": [f"{a} + {nx}", f"{h['condition']} + வல்லினம் '{c}' → '{o}' மிகும்", f"{a} + {o} + {nx} = {b} {nx}"]}
    return {"rule_id": h["rule_id"], "text": f"\"{b}\" – {h['condition']}. இதன் பின் \"{nx}\" என்ற வல்லினச் சொல் வந்தாலும் ஒற்று மிகாது. "
            f"எனவே '{o}' தேவையில்லை: \"{b} {nx}\".",
            "steps": [f"{a} + {nx}", f"{h['condition']} → வல்லினம் மிகாது", f"'{o}' நீங்கும்: {b} {nx}"]}
