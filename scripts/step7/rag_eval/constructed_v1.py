"""MOZHI Phase 7 - constructed evaluation queries, version 1 (AI-drafted, PENDING HUMAN REVIEW).

These sentences were written for retrieval evaluation by an AI assistant (Claude). They are NOT expert-validated and
NOT from the TamilSpell dataset. Every item goes through the annotation review CSV before the final set is frozen.

Why constructed queries are needed:
  * SE_VA has only 2 single-label validation rows, so rule-specific SE_VA coverage comes from here;
  * errors OUTSIDE the 8 classifier labels (agreement, case, tense, marapu, colloquial) cannot come from TamilSpell;
  * valid alternatives and context-dependent real-word errors test that retrieval does not over-trigger.

Row format: (group, query_type, text, corrected_text, expected_labels, relevance, difficulty, justification)
  group         'C-<target rule>' - queries built for the same rule are one group (same split, bootstrap unit)
  relevance     'RULE:GRADE; ...' - 2 = directly explains the error / acceptability, 1 = related background
  query_type    single | multi | context_dependent | out_of_label | valid_alternative | error_free
"""
from __future__ import annotations

VERSION = "constructed_v1"
DRAFT_BY = "AI draft (Claude), pending human review - not expert-validated"

_SE_VA = [
    ("C-VA-001", "நான் என் தோழியை பார்த்தேன்", "நான் என் தோழியைப் பார்த்தேன்", "MZ-VA-001:2; MZ-SN-004:1; MZ-TX-004:1",
     "easy", "accusative -ஐ (தோழியை) followed by a hard-initial word: ப் doubles"),
    ("C-VA-002", "தங்கைக்கு புத்தகம் வாங்கினேன்", "தங்கைக்குப் புத்தகம் வாங்கினேன்", "MZ-VA-002:2; MZ-SN-004:1; MZ-TX-004:1",
     "easy", "dative -கு (தங்கைக்கு) before ப: ப் doubles"),
    ("C-VA-003", "அந்த கடையில் பழம் விற்கிறார்கள்", "அந்தக் கடையில் பழம் விற்கிறார்கள்", "MZ-VA-003:2; MZ-SN-004:1; MZ-TX-004:1",
     "easy", "demonstrative அந்த before க: க் doubles"),
    ("C-VA-004", "மழை பெய்ய தொடங்கியது", "மழை பெய்யத் தொடங்கியது", "MZ-VA-004:2; MZ-SN-004:1; MZ-TX-004:1",
     "easy", "infinitive in -அ (பெய்ய) before த: த் doubles"),
    ("C-VA-005", "அவள் கடிதம் எழுதி கொடுத்தாள்", "அவள் கடிதம் எழுதிக் கொடுத்தாள்", "MZ-VA-005:2; MZ-SN-004:1; MZ-TX-004:1",
     "easy", "verbal participle in -இ (எழுதி) before க: க் doubles"),
    ("C-VA-006", "குழந்தையை அணைத்து படுத்தாள்", "குழந்தையை அணைத்துப் படுத்தாள்", "MZ-VA-006:2; MZ-EZ-010:1; MZ-SN-004:1",
     "medium", "verbal participle in hard-cluster short u (-த்து) before ப: ப் doubles; contrast with nasal-cluster -ந்து (VD-005)"),
    ("C-VA-007", "பூனை அமைதியாக தூங்கியது", "பூனை அமைதியாகத் தூங்கியது", "MZ-VA-007:2; MZ-SN-004:1; MZ-TX-004:1",
     "easy", "adverb in -ஆக (அமைதியாக) before த: த் doubles"),
    ("C-VA-008", "இரு நாடுகளுக்கும் இடையே தீரா பகை இருந்தது", "இரு நாடுகளுக்கும் இடையே தீராப் பகை இருந்தது",
     "MZ-VA-008:2; MZ-SN-004:1", "medium", "truncated negative relative participle (தீரா) before ப: ப் doubles"),
    ("C-VA-009", "மரத்தில் குருவி கூடு இருந்தது", "மரத்தில் குருவிக் கூடு இருந்தது", "MZ-VA-009:2; MZ-VA-012:1; MZ-SN-004:1",
     "medium", "genitive compound with a non-human first noun (குருவியின் கூடு): க் doubles"),
    ("C-VA-011", "சித்திரை திங்களில் திருவிழா நடக்கும்", "சித்திரைத் திங்களில் திருவிழா நடக்கும்", "MZ-VA-011:2; MZ-SN-004:1",
     "hard", "appositional compound (சித்திரை ஆகிய திங்கள்): த் doubles"),
    ("C-VA-012", "வீட்டின் மேலே தண்ணீர் தொட்டி உள்ளது", "வீட்டின் மேலே தண்ணீர்த் தொட்டி உள்ளது", "MZ-VA-012:2; MZ-VA-009:1; MZ-SN-004:1",
     "hard", "compound with case marker and purpose dropped (தண்ணீருக்கான தொட்டி): த் doubles"),
]

_OUT = [
    ("C-SL-002", "நாய் வேகமாக ஓடினான்", "நாய் வேகமாக ஓடியது", "MZ-SL-002:2; MZ-WG-006:1; MZ-SL-012:1",
     "easy", "non-rational subject (நாய்) with a rational masculine verb: tiṇai disagreement"),
    ("C-SL-002", "என் தம்பி நேற்று சந்தைக்குச் சென்றது", "என் தம்பி நேற்று சந்தைக்குச் சென்றான்", "MZ-SL-002:2; MZ-WG-006:1; MZ-SL-012:1",
     "easy", "rational subject (தம்பி) with a non-rational verb ending: tiṇai disagreement"),
    ("C-SL-002", "மரங்கள் காற்றில் ஆடினார்கள்", "மரங்கள் காற்றில் ஆடின", "MZ-SL-002:2; MZ-SL-004:1; MZ-WG-006:1",
     "medium", "non-rational plural subject with a rational plural verb"),
    ("C-SL-003", "அக்கா சமையல் செய்தான்", "அக்கா சமையல் செய்தாள்", "MZ-SL-003:2; MZ-WG-007:1; MZ-SL-012:1",
     "easy", "feminine subject (அக்கா) with a masculine verb: gender (pāl) disagreement"),
    ("C-SL-003", "அந்தப் பெண் பாடல் பாடினான்", "அந்தப் பெண் பாடல் பாடினாள்", "MZ-SL-003:2; MZ-WG-007:1; MZ-SL-012:1",
     "easy", "feminine subject with a masculine verb ending"),
    ("C-SL-003", "அப்பா நேற்று ஊருக்கு வந்தாள்", "அப்பா நேற்று ஊருக்கு வந்தார்", "MZ-SL-003:2; MZ-SL-007:1; MZ-WG-007:1",
     "medium", "masculine (honoured) subject with a feminine verb; the conventional form is honorific -ஆர்"),
    ("C-SL-004", "வீரர்கள் மைதானத்தில் பயிற்சி செய்தான்", "வீரர்கள் மைதானத்தில் பயிற்சி செய்தார்கள்", "MZ-SL-004:2; MZ-WG-008:1; MZ-SL-012:1",
     "easy", "plural subject with a singular verb: number (eṇ) disagreement"),
    ("C-SL-004", "பசுக்கள் வயலில் மேய்ந்தது", "பசுக்கள் வயலில் மேய்ந்தன", "MZ-SL-004:2; MZ-WG-008:1; MZ-SL-002:1",
     "medium", "non-rational plural subject with singular -அது instead of plural -அன"),
    ("C-SL-004", "குழந்தைகள் தோட்டத்தில் விளையாடியது", "குழந்தைகள் தோட்டத்தில் விளையாடின", "MZ-SL-004:2; MZ-WG-008:1",
     "medium", "plural subject with a singular verb"),
    ("C-SL-005", "நான் நாளை ஊருக்குச் செல்வான்", "நான் நாளை ஊருக்குச் செல்வேன்", "MZ-SL-005:2; MZ-WG-009:1; MZ-SL-012:1",
     "easy", "first-person subject with a third-person verb: person (iṭam) disagreement"),
    ("C-SL-005", "நீ நேற்று எங்கே சென்றேன்?", "நீ நேற்று எங்கே சென்றாய்?", "MZ-SL-005:2; MZ-WG-009:1; MZ-KN-006:1",
     "medium", "second-person subject with a first-person ending"),
    ("C-SL-005", "நாங்கள் பாடம் படித்தீர்கள்", "நாங்கள் பாடம் படித்தோம்", "MZ-SL-005:2; MZ-WG-009:1",
     "medium", "first-person plural subject with a second-person plural ending"),
    ("C-SL-006", "ராமுவும் சோமுவும் கடைக்குச் சென்றான்", "ராமுவும் சோமுவும் கடைக்குச் சென்றனர்", "MZ-SL-006:2; MZ-SL-004:1",
     "medium", "two subjects joined by -உம் need a plural verb"),
    ("C-SL-006", "பூனையும் நாயும் சண்டையிட்டது", "பூனையும் நாயும் சண்டையிட்டன", "MZ-SL-006:2; MZ-SL-002:1; MZ-SL-004:1",
     "medium", "two non-rational subjects joined by -உம் need non-rational plural -அன"),
    ("C-SL-007", "ஆசிரியர் வகுப்பில் பாடம் நடத்தினான்", "ஆசிரியர் வகுப்பில் பாடம் நடத்தினார்", "MZ-SL-007:2; MZ-SL-003:1",
     "hard", "ஆசிரியர் takes the honorific -ஆர் form; -ஆன் is grammatical but breaks the honorific convention (register)"),
    ("C-SL-007", "தாத்தா காலையில் நடைப்பயிற்சி செய்தான்", "தாத்தா காலையில் நடைப்பயிற்சி செய்தார்", "MZ-SL-007:2; MZ-SL-003:1",
     "hard", "elder (தாத்தா) conventionally takes the honorific plural verb (register)"),
    ("C-SL-008", "நேற்று நான் சினிமாவுக்குப் போவேன்", "நேற்று நான் சினிமாவுக்குப் போனேன்", "MZ-SL-008:2; MZ-WG-013:1; MZ-SL-012:1",
     "easy", "past time adverb (நேற்று) with a future verb"),
    ("C-SL-008", "நாளை அவர் சென்னைக்கு வந்தார்", "நாளை அவர் சென்னைக்கு வருவார்", "MZ-SL-008:2; MZ-WG-013:1; MZ-SL-012:1",
     "easy", "future time adverb (நாளை) with a past verb"),
    ("C-SL-008", "இப்போது வெளியே மழை பெய்தது", "இப்போது வெளியே மழை பெய்கிறது", "MZ-SL-008:2; MZ-WG-013:1",
     "medium", "present time adverb (இப்போது) with a past verb"),
    ("C-SL-009", "அவன் வீட்டுக்கு வந்து சாப்பிடுவான், பிறகு தூங்கினான்", "அவன் வீட்டுக்கு வந்து சாப்பிட்டான், பிறகு தூங்கினான்",
     "MZ-SL-009:2; MZ-WG-013:1", "medium", "future and past finite verbs mixed in one narrated sequence"),
    ("C-SL-009", "நேற்று நான் கடைக்குச் சென்றேன், அங்கே பழம் வாங்குவேன்", "நேற்று நான் கடைக்குச் சென்றேன், அங்கே பழம் வாங்கினேன்",
     "MZ-SL-009:2; MZ-SL-008:1; MZ-WG-013:1", "medium", "second clause switches to future inside a past narrative"),
    ("C-SL-010", "அவன் காலையில் கடைக்குச் சென்று", "அவன் காலையில் கடைக்குச் சென்றான்", "MZ-SL-010:2; MZ-WG-003:1",
     "easy", "sentence ends in a verbal participle (சென்று): no finite verb"),
    ("C-SL-010", "மாணவர்கள் வகுப்பறையில் அமர்ந்து பாடம் கேட்டு", "மாணவர்கள் வகுப்பறையில் அமர்ந்து பாடம் கேட்டனர்",
     "MZ-SL-010:2; MZ-WG-003:1", "medium", "sentence ends in a verbal participle (கேட்டு): incomplete"),
    ("C-SL-011", "அதிகாலையில் சேவல் குரைத்தது", "அதிகாலையில் சேவல் கூவியது", "MZ-SL-011:2; MZ-SL-012:1",
     "medium", "marapu: the cock's sound is கூவுதல், not குரைத்தல் (dog)"),
    ("C-SL-011", "காட்டில் சிங்கம் கனைத்தது", "காட்டில் சிங்கம் முழங்கியது", "MZ-SL-011:2; MZ-SL-012:1",
     "medium", "marapu: கனைத்தல் is the horse's sound; the lion முழங்கும்"),
    ("C-SL-011", "யானைக் குட்டி தாயின் பின்னால் நடந்தது", "யானைக் கன்று தாயின் பின்னால் நடந்தது", "MZ-SL-011:2; MZ-SL-012:1",
     "hard", "marapu: the young of an elephant is கன்று, not குட்டி"),
    ("C-WG-004", "நாளை நீ பள்ளிக்கு வருவாயே?", "நாளை நீ பள்ளிக்கு வருவாயா?", "MZ-WG-004:2",
     "medium", "a yes/no question needs the interrogative particle -ஆ, not emphatic -ஏ"),
    ("C-WG-011", "நான் பேனாவை கடிதம் எழுதினேன்", "நான் பேனாவால் கடிதம் எழுதினேன்", "MZ-WG-011:2; MZ-WG-010:1",
     "medium", "the instrument takes -ஆல், not accusative -ஐ"),
    ("C-WG-011", "அவன் கத்தியோடு பழத்தை வெட்டினான்", "அவன் கத்தியால் பழத்தை வெட்டினான்", "MZ-WG-011:2; MZ-WG-010:1",
     "medium", "instrument -ஆல் vs sociative -ஓடு: the knife is the instrument"),
    ("C-WG-011", "அம்மா மகளால் கோவிலுக்குச் சென்றாள்", "அம்மா மகளோடு கோவிலுக்குச் சென்றாள்", "MZ-WG-011:2; MZ-WG-010:1",
     "medium", "accompaniment takes sociative -ஓடு, not instrumental -ஆல்"),
    ("C-WG-012", "அவன் பள்ளியில் வீட்டுக்கு வந்தான்", "அவன் பள்ளியிலிருந்து வீட்டுக்கு வந்தான்", "MZ-WG-012:2; MZ-WG-010:1",
     "medium", "motion away from a place takes ablative -இலிருந்து, not locative -இல்"),
    ("C-WG-012", "மீன்கள் குளத்திலிருந்து நீந்துகின்றன", "மீன்கள் குளத்தில் நீந்துகின்றன", "MZ-WG-012:2; MZ-WG-010:1",
     "medium", "location (no motion away) takes locative -இல்"),
    ("C-WG-010", "அவன் அம்மாவை ஒரு கடிதம் எழுதினான்", "அவன் அம்மாவுக்கு ஒரு கடிதம் எழுதினான்", "MZ-WG-010:2; MZ-VA-002:1",
     "medium", "the recipient takes dative -கு, not accusative -ஐ"),
    ("C-WG-014", "நான் நாளை உன் வீட்டுக்கு வரவில்லை", "நான் நாளை உன் வீட்டுக்கு வரமாட்டேன்", "MZ-WG-014:2; MZ-SL-008:1",
     "hard", "future negation uses -மாட்டு-; -இல்லை states a non-event (here contradicts நாளை)"),
    ("C-WG-014", "அவள் நேற்று பள்ளிக்குப் போகமாட்டாள்", "அவள் நேற்று பள்ளிக்குப் போகவில்லை", "MZ-WG-014:2; MZ-SL-008:1",
     "hard", "past negation uses -இல்லை; -மாட்டு- is future/habitual"),
    ("C-NW-003", "நான் இப்போது வீட்டுக்குப் போறேன்", "நான் இப்போது வீட்டுக்குப் போகிறேன்", "MZ-NW-003:2; MZ-MY-008:1",
     "medium", "colloquial போறேன் in written Tamil; written form போகிறேன்"),
    ("C-NW-003", "அவன் எங்க இருக்கான்?", "அவன் எங்கே இருக்கிறான்?", "MZ-NW-003:2",
     "medium", "colloquial எங்க / இருக்கான் in written Tamil"),
    ("C-NW-003", "இந்தப் புத்தகத்தை நான் நேற்று படிச்சேன்", "இந்தப் புத்தகத்தை நான் நேற்று படித்தேன்", "MZ-NW-003:2",
     "medium", "colloquial படிச்சேன் (த்த → ச்ச) in written Tamil"),
]

_CONTEXT = [
    ("C-MY-002", "எனக்குக் கால் வளி அதிகமாக இருக்கிறது", "எனக்குக் கால் வலி அதிகமாக இருக்கிறது", ["RWE_M"],
     "MZ-MY-002:2; MZ-MY-001:1; MZ-TX-002:1", "medium", "வளி (air) is a real word; context (கால் - leg pain) needs வலி: ல/ள"),
    ("C-MY-002", "குழந்தைகள் தினமும் பல்லிக்கு நடந்து போகின்றனர்", "குழந்தைகள் தினமும் பள்ளிக்கு நடந்து போகின்றனர்", ["RWE_M"],
     "MZ-MY-002:2; MZ-MY-001:1; MZ-TX-002:1", "medium", "பல்லி (lizard) is a real word; context needs பள்ளி (school)"),
    ("C-MY-003", "அரசு மக்களுக்கு நிவாரணம் அழித்தது", "அரசு மக்களுக்கு நிவாரணம் அளித்தது", ["RWE_M"],
     "MZ-MY-003:2; MZ-MY-001:1; MZ-TX-002:1", "medium", "அழித்தது (destroyed) vs அளித்தது (gave): ழ/ள"),
    ("C-MY-004", "அவன் தன் அரையில் தூங்கினான்", "அவன் தன் அறையில் தூங்கினான்", ["RWE_M"],
     "MZ-MY-004:2; MZ-MY-001:1; MZ-TX-002:1", "medium", "அரை (half/waist) vs அறை (room): ர/ற"),
    ("C-MY-005", "மல்லிகைப் பூவின் மனம் எங்கும் வீசியது", "மல்லிகைப் பூவின் மணம் எங்கும் வீசியது", ["RWE_M"],
     "MZ-MY-005:2; MZ-MY-001:1; MZ-TX-002:1", "medium", "மனம் (mind) vs மணம் (fragrance): ன/ண"),
    ("C-KN-001", "மாணவன் தமிழ் படத்தை நன்றாகப் படித்தான்", "மாணவன் தமிழ் பாடத்தை நன்றாகப் படித்தான்", ["RWE_KN"],
     "MZ-KN-001:2; MZ-EZ-001:1; MZ-TX-003:1", "medium", "படம் (picture) vs பாடம் (lesson): அ/ஆ"),
    ("C-KN-002", "நாங்கள் ஊரில் புதிய விடு கட்டினோம்", "நாங்கள் ஊரில் புதிய வீடு கட்டினோம்", ["RWE_KN"],
     "MZ-KN-002:2; MZ-EZ-001:1; MZ-TX-003:1", "medium", "விடு (leave!) vs வீடு (house): இ/ஈ"),
    ("C-KN-003", "அம்மா குடையில் காய்கறி வாங்கி வந்தாள்", "அம்மா கூடையில் காய்கறி வாங்கி வந்தாள்", ["RWE_KN"],
     "MZ-KN-003:2; MZ-EZ-001:1; MZ-TX-003:1", "hard", "குடை (umbrella) vs கூடை (basket): உ/ஊ; குடையில் is plausible out of context"),
    ("C-KN-004", "என் தம்பிக்கு எழு வயது ஆகிறது", "என் தம்பிக்கு ஏழு வயது ஆகிறது", ["RWE_KN"],
     "MZ-KN-004:2; MZ-EZ-001:1; MZ-TX-003:1", "medium", "எழு (rise!) vs ஏழு (seven): எ/ஏ"),
    ("C-KN-005", "ஆசிரியர் கரும்பலகையில் ஒரு கொடு வரைந்தார்", "ஆசிரியர் கரும்பலகையில் ஒரு கோடு வரைந்தார்", ["RWE_KN"],
     "MZ-KN-005:2; MZ-EZ-001:1; MZ-TX-003:1", "medium", "கொடு (give!) vs கோடு (line): ஒ/ஓ"),
    ("C-VD-010", "அவர் மாலையில் கதைப் படித்தார்", "அவர் மாலையில் கதை படித்தார்", ["SE_VD"],
     "MZ-VD-010:2; MZ-VA-001:1; MZ-TX-005:1", "hard",
     "unexpressed accusative (கதையை படித்தார் → கதை படித்தார்): no doubling; with -ஐ expressed it would double (VA-001)"),
    ("C-VD-001", "பூனைப் பால் குடித்தது", "பூனை பால் குடித்தது", ["SE_VD"],
     "MZ-VD-001:2; MZ-VA-009:1; MZ-TX-005:1", "hard",
     "பூனை is the subject: no doubling; பூனைப் பால் would wrongly read as a genitive compound (cat's milk, VA-009)"),
    ("C-VD-005", "அவன் செய்துக் காட்டினான்", "அவன் செய்து காட்டினான்", ["SE_VD"],
     "MZ-VD-005:2; MZ-VA-006:1; MZ-TX-005:1", "medium", "participle in a medial-cluster short u (-ய்து): no doubling"),
    ("C-VD-002", "அதுப் பெரிய மரம்", "அது பெரிய மரம்", ["SE_VD"],
     "MZ-VD-002:2; MZ-TX-005:1", "easy", "no doubling after the pronoun அது"),
    ("C-VD-003", "நான் நேற்று படித்தப் புத்தகம் நன்றாக இருந்தது", "நான் நேற்று படித்த புத்தகம் நன்றாக இருந்தது", ["SE_VD"],
     "MZ-VD-003:2; MZ-TX-005:1", "medium", "no doubling after a relative participle (படித்த)"),
]

_VALID = [
    ("C-SN-005", "கடையில் பல பொருட்கள் உள்ளன", "MZ-SN-005:2; MZ-VD-013:1", "medium",
     "பொருள் + கள் → பொருட்கள் (ள் → ட்) is a standard sandhi form; பொருள்கள் is also accepted - neither is an error"),
    ("C-EZ-007", "ராமன் காட்டுக்குச் சென்றான்", "MZ-EZ-007:2", "hard",
     "ர is not a native word-initial letter, but proper names like ராமன் are written this way; not an error"),
    ("C-VA-013", "தோட்டத்தில் பூப் பறித்தேன்", "MZ-VA-013:2", "medium",
     "doubling after the one-letter word பூ is correct (VA-013); the sentence has no error"),
    ("C-VD-013", "பல கடைகள் மூடியிருந்தன", "MZ-VD-013:2", "medium", "no doubling after பல is correct; no error"),
    ("C-VD-002", "அது பெரிய கோவில்", "MZ-VD-002:2", "easy", "no doubling after அது is correct; no error"),
    ("C-VD-011", "ஒரு கதை சொல்லுங்கள்", "MZ-VD-011:2", "easy", "no doubling after the numeral ஒரு is correct; no error"),
]

_MULTI = [
    ("C-MX-01", "அந்த பள்ளியில் என் தங்கை படம் கற்றாள்", "அந்தப் பள்ளியில் என் தங்கை பாடம் கற்றாள்", ["RWE_KN", "SE_VA"],
     "MZ-VA-003:2; MZ-KN-001:2; MZ-SN-004:1; MZ-EZ-001:1", "hard", "missing க் after அந்த (VA-003) + படம்/பாடம் (KN-001)"),
    ("C-MX-02", "அவன் மரத்தை வெட்டுவதர்க்கு கோடரி எடுத்தான்", "அவன் மரத்தை வெட்டுவதற்குக் கோடரி எடுத்தான்", ["SE_VA", "NWE_SUB"],
     "MZ-VA-002:2; MZ-MY-001:2; MZ-MY-004:1; MZ-NW-007:1", "hard",
     "non-word வெட்டுவதர்க்கு (ர/ற substitution, MY-001) + missing க் after the dative (VA-002)"),
    ("C-MX-03", "மாணவர்கள் தேர்வை எழுதினான், பிறகு வீட்டுக்கு சென்றனர்", "மாணவர்கள் தேர்வை எழுதினர், பிறகு வீட்டுக்குச் சென்றனர்",
     ["SE_VA"], "MZ-SL-004:2; MZ-VA-002:2; MZ-SN-004:1", "hard",
     "number disagreement (outside the 8 labels, SL-004) + missing ச் after the dative (VA-002)"),
    ("C-MX-04", "அவள் அமைதியாக பாடம் படிக்கிராள்", "அவள் அமைதியாகப் பாடம் படிக்கிறாள்", ["SE_VA", "NWE_SUB"],
     "MZ-VA-007:2; MZ-MY-008:2; MZ-MY-001:1", "hard", "missing ப் after -ஆக (VA-007) + present marker -கிற- written with ர (MY-008)"),
]

_ERROR_FREE = [
    "அம்மா சமையலறையில் இட்லி செய்தாள்",
    "மாணவர்கள் நூலகத்தில் அமைதியாகப் படித்தனர்",
    "நேற்று இரவு பலத்த மழை பெய்தது",
    "என் தாத்தா தினமும் காலையில் நடக்கிறார்",
    "குழந்தைகள் பூங்காவில் விளையாடுகின்றனர்",
    "இந்தக் கோவில் மிகவும் பழமையானது",
]


def _parse_rel(s):
    out = {}
    for part in [p.strip() for p in s.split(";") if p.strip()]:
        rid, g = part.split(":")
        out[rid.strip()] = int(g)
    return out


def constructed_queries() -> list:
    """All constructed queries as dicts (without query_id / split, assigned by the build script)."""
    out = []

    def add(group, qtype, text, cor, labels, rel, diff, why, category):
        out.append({"source": VERSION, "row_id": "", "component_id": "", "group_id": group, "text": text,
                    "corrected_text": cor, "expected_labels": list(labels), "query_type": qtype,
                    "relevance": _parse_rel(rel) if rel else {}, "difficulty": diff, "justification": why,
                    "grammar_category": category, "annotation_flags": [], "draft_by": DRAFT_BY})

    for g, t, c, r, d, w in _SE_VA:
        add(g, "single", t, c, ["SE_VA"], r, d, w, "Sandhi – vallinam mikum")
    for g, t, c, r, d, w in _OUT:
        add(g, "out_of_label", t, c, [], r, d, w, "Outside the 8 labels – " + (
            "colloquial form" if g == "C-NW-003" else "word grammar" if g.startswith("C-WG") else "sentence grammar"))
    for g, t, c, labs, r, d, w in _CONTEXT:
        cat = {"RWE_M": "Mayangoli (real-word, context)", "RWE_KN": "Kuril–Nedil (real-word, context)",
               "SE_VD": "Sandhi – vallinam mikaa (context)"}[labs[0]]
        add(g, "context_dependent", t, c, labs, r, d, w, cat)
    for g, t, r, d, w in _VALID:
        add(g, "valid_alternative", t, t, [], r, d, w, "Valid form (no error)")
    for g, t, c, labs, r, d, w in _MULTI:
        add(g, "multi", t, c, labs, r, d, w, "Multiple errors")
    for i, t in enumerate(_ERROR_FREE, 1):
        add(f"C-EF-{i:02d}", "error_free", t, t, [], "", "n/a", "constructed error-free sentence; no rule applies",
            "none (error-free)")
    return out
