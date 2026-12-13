"""Final held-out set for 8.1.0 vs 8.2.0: dataset/prototype_eval/v2/final_examples.jsonl + a review CSV.

Three sources, reported separately:
  tamilspell_unused  TamilSpell TEST rows whose sentence group was not used in Phase 7/8
  real_phrases       Error Annotated Corpus, held-out half: real errors in short phrases (rule results on this half were seen in aggregate)
  drafted_v2         new AI-drafted sentences: every category, several errors, English, numbers, punctuation, correct sentences
The sentences were written / sampled after the rules were finished and are not used to change them.
"""
import collections
import csv
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "step8_1" / "feasibility")]
import data as D  # noqa: E402  (also puts mozhi_llm on the path)
from mozhi_llm import config as C, tamil_text as T  # noqa: E402

OUT = ROOT / "dataset" / "prototype_eval" / "v2"
E = [  # (categories, text, reference, acceptable KB rules for the sandhi part)
    ("SE_VA", "அவள் அந்தக் கதையை கேட்டாள்", "அவள் அந்தக் கதையைக் கேட்டாள்", "MZ-VA-001"),
    ("SE_VA", "மாணவர்களுக்கு பரிசு கிடைத்தது", "மாணவர்களுக்குப் பரிசு கிடைத்தது", "MZ-VA-002"),
    ("SE_VA", "இதை எப்படி படிக்க வேண்டும்", "இதை எப்படிப் படிக்க வேண்டும்", "MZ-VA-003"),
    ("SE_VA", "அவர் எல்லாவற்றையும் தெளிவாக கூறினார்", "அவர் எல்லாவற்றையும் தெளிவாகக் கூறினார்", "MZ-VA-007"),
    ("SE_VA", "தாத்தா கதை சொல்ல தொடங்கினார்", "தாத்தா கதை சொல்லத் தொடங்கினார்", "MZ-VA-004"),
    ("SE_VA", "அவன் பயந்து ஓடி போனான்", "அவன் பயந்து ஓடிப் போனான்", "MZ-VA-005"),
    ("SE_VA", "நான் புத்தகத்தை எடுத்து கொடுத்தேன்", "நான் புத்தகத்தை எடுத்துக் கொடுத்தேன்", "MZ-VA-006"),
    ("SE_VA", "நேற்று வந்தவர்களை பார்த்தோம்", "நேற்று வந்தவர்களைப் பார்த்தோம்", "MZ-VA-001"),
    ("SE_VA", "மாலை பொழுது அழகாக இருந்தது", "மாலைப் பொழுது அழகாக இருந்தது", "MZ-VA-011"),
    ("SE_VA", "வீட்டை சுற்றி மரங்கள் உள்ளன", "வீட்டைச் சுற்றி மரங்கள் உள்ளன", "MZ-VA-001"),
    ("SE_VD", "நல்லப் பாடல் ஒன்று கேட்டேன்", "நல்ல பாடல் ஒன்று கேட்டேன்", "MZ-VD-003"),
    ("SE_VD", "அதுப் பழைய வீடு", "அது பழைய வீடு", "MZ-VD-002"),
    ("SE_VD", "மூன்றுக் குழந்தைகள் விளையாடினர்", "மூன்று குழந்தைகள் விளையாடினர்", "MZ-VD-011"),
    ("SE_VD", "தோட்டத்தில் பலப் பூக்கள் உள்ளன", "தோட்டத்தில் பல பூக்கள் உள்ளன", "MZ-VD-013"),
    ("SE_VD", "அவன் ஊரிலிருந்துத் திரும்பினான்", "அவன் ஊரிலிருந்து திரும்பினான்", "MZ-VD-014"),
    ("SE_VD", "நாங்கள் உட்கார்ந்துப் பேசினோம்", "நாங்கள் உட்கார்ந்து பேசினோம்", "MZ-VD-005"),
    ("SE_VD", "ஓடுகிறக் குதிரை அழகாக உள்ளது", "ஓடுகிற குதிரை அழகாக உள்ளது", "MZ-VD-003"),
    ("SE_VD", "இன்று மழைப் பெய்கிறது", "இன்று மழை பெய்கிறது", "MZ-VD-001"),
    ("SE_VD", "அம்மா இரவில் கதைச் சொன்னாள்", "அம்மா இரவில் கதை சொன்னாள்", "MZ-VD-010"),
    ("RWE_M", "மரத்தில் பலம் பழுத்துள்ளது", "மரத்தில் பழம் பழுத்துள்ளது", ""),
    ("RWE_M", "குளத்தில் தாமரை இளை மிதக்கிறது", "குளத்தில் தாமரை இலை மிதக்கிறது", ""),
    ("RWE_M", "கடல் அழை கரையைத் தொட்டது", "கடல் அலை கரையைத் தொட்டது", ""),
    ("RWE_M", "அவன் பந்தை வேகமாக எரிந்தான்", "அவன் பந்தை வேகமாக எறிந்தான்", ""),
    ("RWE_KN", "அவள் தினமும் பல் குடிக்கிறாள்", "அவள் தினமும் பால் குடிக்கிறாள்", ""),
    ("RWE_KN", "நாங்கள் ரயிலில் உருக்குப் போனோம்", "நாங்கள் ரயிலில் ஊருக்குப் போனோம்", ""),
    ("RWE_KN", "அவன் கல் வலியால் அழுதான்", "அவன் கால் வலியால் அழுதான்", ""),
    ("RWE_KN", "குழந்தை இனிமையாகப் படுகிறது", "குழந்தை இனிமையாகப் பாடுகிறது", ""),
    ("NWE_SUB", "மன்னர் அரன்மனையில் வசித்தார்", "மன்னர் அரண்மனையில் வசித்தார்", ""),
    ("NWE_SUB", "நான் நண்பனுக்குக் கடிதம் எளுதினேன்", "நான் நண்பனுக்குக் கடிதம் எழுதினேன்", ""),
    ("NWE_SUB", "குழந்தைகள் தெருவில் விலையாடினார்கள்", "குழந்தைகள் தெருவில் விளையாடினார்கள்", ""),
    ("NWE_SUB", "இந்தக் கிணறு மிகவும் ஆளமானது", "இந்தக் கிணறு மிகவும் ஆழமானது", ""),
    ("NWE_SUB", "அவள் மாலையில் வீட்டிர்கு வந்தாள்", "அவள் மாலையில் வீட்டிற்கு வந்தாள்", ""),
    ("NWE_DEL", "மாணவன் பள்ளிக்கூத்தில் இருந்தான்", "மாணவன் பள்ளிக்கூடத்தில் இருந்தான்", ""),
    ("NWE_DEL", "எங்கள் ஆசியர் பாடம் நடத்தினார்", "எங்கள் ஆசிரியர் பாடம் நடத்தினார்", ""),
    ("NWE_DEL", "நாங்கள் பேருதில் பயணம் செய்தோம்", "நாங்கள் பேருந்தில் பயணம் செய்தோம்", ""),
    ("NWE_DEL", "அவன் குளிர்ந்த தண்ர் குடித்தான்", "அவன் குளிர்ந்த தண்ணீர் குடித்தான்", ""),
    ("NWE_INS", "பறவைககள் கூட்டில் உள்ளன", "பறவைகள் கூட்டில் உள்ளன", ""),
    ("NWE_INS", "நான் புதிய புத்தககம் வாங்கினேன்", "நான் புதிய புத்தகம் வாங்கினேன்", ""),
    ("NWE_INS", "அவர் அதற்க்கு விலை கேட்டார்", "அவர் அதற்கு விலை கேட்டார்", "MZ-VD-012"),
    ("NWE_INS", "விவசாயயி வயலில் உழைத்தார்", "விவசாயி வயலில் உழைத்தார்", ""),
    ("NWE_TPN", "அம்மா சயமைல் செய்தார்", "அம்மா சமையல் செய்தார்", ""),
    ("NWE_TPN", "என் நண்பன் திமிவண்டியில் ஊருக்குச் சென்றான்", "என் நண்பன் மிதிவண்டியில் ஊருக்குச் சென்றான்", ""),
    ("NWE_TPN", "அவர் இரவில் தொலைக்காசிட் பார்த்தார்", "அவர் இரவில் தொலைக்காட்சி பார்த்தார்", ""),
    ("OTHER", "என் தம்பி நாளை வந்தான்", "என் தம்பி நாளை வருவான்", ""),
    ("OTHER", "அவர்கள் மேடையில் பாடினான்", "அவர்கள் மேடையில் பாடினார்கள்", ""),
    ("OTHER", "நான் தினமும் நடக்கிறாய்", "நான் தினமும் நடக்கிறேன்", ""),
    ("OTHER", "மாடுகள் வயலில் மேய்ந்தது", "மாடுகள் வயலில் மேய்ந்தன", ""),
    ("SE_VA", "நாங்கள் இந்த படத்தை பார்த்தோம்", "நாங்கள் இந்தப் படத்தைப் பார்த்தோம்", "MZ-VA-001 MZ-VA-003"),
    ("SE_VA|RWE_M", "அந்த கடையில் இனிப்பான பலம் வாங்கினேன்", "அந்தக் கடையில் இனிப்பான பழம் வாங்கினேன்", "MZ-VA-003"),
    ("SE_VD|SE_VA", "நல்லப் பாடத்தை படித்தேன்", "நல்ல பாடத்தைப் படித்தேன்", "MZ-VD-003 MZ-VA-001"),
    ("SE_VA|RWE_KN", "பூனைக்கு பல் ஊற்றினேன்", "பூனைக்குப் பால் ஊற்றினேன்", "MZ-VA-002"),
    ("SE_VA|NWE_DEL", "அவன் வேகமாக பள்ளிக்கூத்திற்கு போனான்", "அவன் வேகமாகப் பள்ளிக்கூடத்திற்குப் போனான்", "MZ-VA-007 MZ-VA-002"),
    ("SE_VD|NWE_INS", "மூன்றுப் பறவைககள் பறந்தன", "மூன்று பறவைகள் பறந்தன", "MZ-VD-011"),
    ("SE_VA|NWE_SUB", "மாணவர்கள் அமைதியாக கடிதம் எளுதினர்", "மாணவர்கள் அமைதியாகக் கடிதம் எழுதினர்", "MZ-VA-007"),
    ("SE_VA|NWE_DEL", "அவனுக்கு தண்ர் கொடுத்தோம்", "அவனுக்குத் தண்ணீர் கொடுத்தோம்", "MZ-VA-002"),
    ("SE_VA|NWE_DEL", "அவர்கள் மெதுவாக சென்று பேருதில் ஏறினர்", "அவர்கள் மெதுவாகச் சென்று பேருந்தில் ஏறினர்", "MZ-VA-007"),
    ("SE_VA", "நீ எந்த சட்டையை கொடுத்தாய்", "நீ எந்தச் சட்டையைக் கொடுத்தாய்", "MZ-VA-003 MZ-VA-001"),
    ("SE_VA|NWE_DEL", "எங்கள் ஆசியர் என்னை பாராட்டினார்", "எங்கள் ஆசிரியர் என்னைப் பாராட்டினார்", "MZ-VA-001"),
    ("SE_VD|NWE_SUB", "அதுச் சிறிய கினறு", "அது சிறிய கிணறு", "MZ-VD-002"),
    ("SE_VA", "நான் Chennai நகரத்தை பார்த்தேன்.", "நான் Chennai நகரத்தைப் பார்த்தேன்.", "MZ-VA-001"),
    ("SE_VA", "2024 ஆம் ஆண்டில் அவர் இந்த பள்ளியில் சேர்ந்தார்.", "2024 ஆம் ஆண்டில் அவர் இந்தப் பள்ளியில் சேர்ந்தார்.", "MZ-VA-003"),
    ("SE_VA", "அவள் WhatsApp மூலம் செய்தியை கேட்டாள்!", "அவள் WhatsApp மூலம் செய்தியைக் கேட்டாள்!", "MZ-VA-001"),
    ("SE_VA", "எனக்கு 10 ரூபாய் வேண்டும், உனக்கு பத்து போதுமா?", "எனக்கு 10 ரூபாய் வேண்டும், உனக்குப் பத்து போதுமா?", "MZ-VA-002"),
]
OK = ["அது மிகப் பெரிய மரம்", "அவர் Google நிறுவனத்தில் வேலை செய்கிறார்.", "மொத்தம் 25 மாணவர்கள் வந்தனர்.", "சில பறவைகள் இரவில் பறக்கும்",
      "அவன் அருகில் வந்து பார்த்தான்", "அந்தக் காலத்தில் மின்சாரம் இல்லை", "கணக்கு கடினமாக இருந்தது", "சரியான வார்த்தை கிடைக்கவில்லை",
      "அவர் கூறிய கதை நன்றாக இருந்தது", "நாங்கள் இரண்டு கடிதங்கள் எழுதினோம்", "விழாவுக்கு எட்டுப் பேர் வந்தார்கள்",
      "என் தங்கை நன்றாகப் பாடுவாள்", "விளக்கு திடீரென்று அணைந்தது", "காற்று பலமாக வீசியது", "அவர் நூலைப் படித்துக் கொண்டிருந்தார்",
      "எங்கள் ஆசிரியை பாடம் நடத்தினார்", "யானை பெரிய விலங்கு", "வெளியே மழை பெய்து கொண்டிருக்கிறது", "எனக்கு அந்தப் பாட்டு பிடித்திருந்தது",
      "குழந்தை அமைதியாகத் தூங்குகிறது"]


def item(i, text, ref, cats, source, group, rules=()):
    n = len(T.word_edits(text, ref))
    return {"input_id": i, "text": text, "reference": ref, "expected_categories": cats, "rule_ids": list(rules), "source": source,
            "group_id": group, "split": "final_v2", "query_type": "multi" if n > 1 else "single" if n else "error_free", "human_check": "pending"}


def used_texts():
    seen, groups = set(), set()
    for p in ("dataset/rag_eval/v1/queries_all_draft.jsonl", "dataset/llm_eval/v1/inputs_new_draft.jsonl", "dataset/prototype_eval/v1/fresh_examples.jsonl"):
        for x in D.ED.read_jsonl(ROOT / p):
            seen |= {T.normalize(x["text"]), T.normalize(x.get("corrected_text") or x.get("reference") or x["text"])}
            if str(x.get("group_id", "")).startswith("TS:"):
                groups.add(x["group_id"][3:])
    return seen, groups


def tamilspell(seen, groups, rnd):
    by = collections.defaultdict(lambda: collections.defaultdict(list))      # kind -> group -> rows
    for r in csv.DictReader(open(ROOT / "dataset/splits/tamilspell_v1/test.csv", encoding="utf-8")):
        if r["num_acceptable_targets"] not in ("1", "1.0") or r["component_id"] in groups or not 2 <= len(r["incorrect_sentence"].split()) <= 12:
            continue
        if {T.normalize(r["incorrect_sentence"]), T.normalize(r["correct_sentence"])} & seen:
            continue
        labs = [l for l in C.LABELS if r[l] == "1"]
        by["multi" if len(labs) > 1 else labs[0]][r["component_id"]].append(r)
    ef = [r for r in csv.DictReader(open(ROOT / "dataset/subsets/tamilspell_v1/error_free_test.csv", encoding="utf-8"))
          if r["component_id"] not in groups and T.normalize(r["text"]) not in seen and 2 <= len(r["text"].split()) <= 12]
    out, taken = [], set()
    for kind, n in [("SE_VA", 4), ("SE_VD", 4), ("RWE_M", 4), ("RWE_KN", 4), ("NWE_TPN", 3), ("NWE_DEL", 3), ("NWE_SUB", 3), ("NWE_INS", 3), ("multi", 12)]:
        got = 0
        for g in rnd.sample(sorted(by[kind]), len(by[kind])):
            if got == n:
                break
            if g in taken:
                continue
            r = rnd.choice(by[kind][g])
            taken.add(g)
            got += 1
            out.append((T.normalize(r["incorrect_sentence"]), T.normalize(r["correct_sentence"]), [l for l in C.LABELS if r[l] == "1"], g))
        if got < n:
            print("only", got, "unused groups for", kind)
    for r in rnd.sample(ef, len(ef)):
        if sum(not x[2] for x in out) == 12:
            break
        if r["component_id"] not in taken:
            taken.add(r["component_id"])
            out.append((T.normalize(r["text"]), T.normalize(r["text"]), [], r["component_id"]))
    return [item(f"TU{n:03d}", a, b, c, "tamilspell_unused", f"TS:{g}") for n, (a, b, c, g) in enumerate(out, 1)]


CAT = {"LETTER_SUBSTITUTION": ["NWE_SUB"]}


def phrases(seen, rnd):
    ok = re.compile(r"^[஀-௿ ]+$")
    rows = [r for r in D.corpus()["test"] if 2 <= len(r[1].split()) <= 4 and len(r[0].split()) == len(r[1].split()) and ok.match(r[0] + r[1])
            and r[2] not in ("COLLOQUIAL_USAGE", "UNICODE_CORRECTION", "OR_USAGE") and not {r[0], r[1]} & seen]
    err = rnd.sample(rows, 28)
    out = []
    for a, b, lab in err:
        cats = set()
        for e in T.word_edits(a, b):
            t = T.edit_types(e.orig_text, e.corr_text)
            cats.add(next((c for c in ("SE_VA", "SE_VD", "NWE_DEL", "NWE_INS", "NWE_TPN", "NWE_SUB") if c in t), "OTHER"))
        out.append((a, b, [c for c in C.LABELS if c in cats] or ["OTHER"]))
    used = {x[1] for x in out}
    good = [r[1] for r in rnd.sample(rows, 60) if r[1] not in used][:12]
    return [item(f"EA{n:03d}", a, b, c, "real_phrases", f"EA:{b}") for n, (a, b, c) in enumerate(out + [(g, g, []) for g in good], 1)]


def main():
    rnd = random.Random(20261212)
    seen, groups = used_texts()
    items = tamilspell(seen, groups, rnd) + phrases(seen, rnd)
    items += [item(f"PG{n:03d}", a, b, c.split("|") if c else [], "drafted_v2", f"PG:{n}", r.split())
              for n, (c, a, b, r) in enumerate(E + [("", s, s, "") for s in OK], 1)]
    for x in items:
        assert x["text"] == T.normalize(x["text"]) and x["reference"] == T.normalize(x["reference"]), x["input_id"]
        assert (x["text"] != x["reference"]) == bool(x["expected_categories"]), x["input_id"]
        assert not {x["text"], x["reference"]} & seen, (x["input_id"], "already used")
    assert len({x["text"] for x in items}) == len(items), [k for k, v in collections.Counter(x["text"] for x in items).items() if v > 1]
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "final_examples.jsonl"
    text = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items)
    if f.exists() and f.read_text(encoding="utf-8") != text and "--force" not in sys.argv:
        raise SystemExit("final_examples.jsonl exists and would change (use --force only before its first use)")
    f.write_text(text, encoding="utf-8", newline="\n")
    rev = OUT / "review_final_examples.csv"
    reviewed = rev.exists() and any(r["review_status"] for r in csv.DictReader(open(rev, encoding="utf-8-sig")))
    if not reviewed:                                      # never overwrite a person's review
        with open(rev, "w", encoding="utf-8-sig", newline="") as h:
            w = csv.writer(h)
            w.writerow(["input_id", "text", "reference", "expected_categories", "review_status", "corrected_reference", "notes", "reviewer"])
            w.writerows([x["input_id"], x["text"], x["reference"], "|".join(x["expected_categories"]), "", "", "", ""] for x in items)
    for s in ("tamilspell_unused", "real_phrases", "drafted_v2"):
        z = [x for x in items if x["source"] == s]
        print(s, len(z), collections.Counter(x["query_type"] for x in z))


if __name__ == "__main__":
    main()
