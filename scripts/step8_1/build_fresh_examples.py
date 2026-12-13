"""Fresh examples for the 8.1.0 prototype (AI-drafted; NOT yet checked by a Tamil reader).

Written after the Phase 8 results were known, so they are disjoint from every Phase 7/8 input (checked below) and
are never mixed with the frozen evaluation set. Output: dataset/prototype_eval/v1/fresh_examples.jsonl + a review CSV.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "step8"), str(ROOT / "scripts" / "step7"), str(ROOT / "scripts" / "step6")]
from mozhi_llm import tamil_text as T  # noqa: E402

E = [  # (labels, text, reference)
    ("SE_VA", "நான் தம்பியை கூப்பிட்டேன்", "நான் தம்பியைக் கூப்பிட்டேன்"),
    ("SE_VA", "அவர் வேலைக்கு போனார்", "அவர் வேலைக்குப் போனார்"),
    ("SE_VA", "இந்த புத்தகம் நன்றாக இருக்கிறது", "இந்தப் புத்தகம் நன்றாக இருக்கிறது"),
    ("SE_VA", "அவள் வேகமாக பேசினாள்", "அவள் வேகமாகப் பேசினாள்"),
    ("SE_VA", "எந்த கடையில் வாங்கினாய்", "எந்தக் கடையில் வாங்கினாய்"),
    ("SE_VA", "அப்பா செய்தித்தாளை படித்தார்", "அப்பா செய்தித்தாளைப் படித்தார்"),
    ("SE_VA", "குழந்தைக்கு பால் கொடுத்தாள்", "குழந்தைக்குப் பால் கொடுத்தாள்"),
    ("SE_VA", "அவன் மெதுவாக திரும்பினான்", "அவன் மெதுவாகத் திரும்பினான்"),
    ("SE_VD", "நான் வந்துச் சேர்ந்தேன்", "நான் வந்து சேர்ந்தேன்"),
    ("SE_VD", "சிறியக் குழந்தை அழுதது", "சிறிய குழந்தை அழுதது"),
    ("SE_VD", "எதுப் பெரிய நகரம்", "எது பெரிய நகரம்"),
    ("SE_VD", "அவர் நண்பரோடுப் பேசினார்", "அவர் நண்பரோடு பேசினார்"),
    ("SE_VD", "அழகானப் பூக்கள் மலர்ந்தன", "அழகான பூக்கள் மலர்ந்தன"),
    ("SE_VD", "இரண்டுப் பறவைகள் பறந்தன", "இரண்டு பறவைகள் பறந்தன"),
    ("RWE_M", "அவள் தலையில் பூ வைத்தால்", "அவள் தலையில் பூ வைத்தாள்"),
    ("RWE_M", "நேற்று இரவு மலை பெய்தது", "நேற்று இரவு மழை பெய்தது"),
    ("RWE_M", "மீனவர்கள் கடலில் வளை வீசினர்", "மீனவர்கள் கடலில் வலை வீசினர்"),
    ("NWE_SUB", "பூனை எளியைப் பிடித்தது", "பூனை எலியைப் பிடித்தது"),
    ("RWE_KN", "அவர் காடையில் அரிசி வாங்கினார்", "அவர் கடையில் அரிசி வாங்கினார்"),
    ("RWE_KN", "நான் தினமும் பாடி ஏறுகிறேன்", "நான் தினமும் படி ஏறுகிறேன்"),
    ("RWE_KN", "ஆசிரியர் பல கேள்விகள் கெட்டார்", "ஆசிரியர் பல கேள்விகள் கேட்டார்"),
    ("RWE_KN", "நாய் வலை ஆட்டியது", "நாய் வாலை ஆட்டியது"),
    ("NWE_SUB", "அவள் பாடசாளைக்குச் சென்றாள்", "அவள் பாடசாலைக்குச் சென்றாள்"),
    ("NWE_SUB", "என் அன்ணன் வந்தான்", "என் அண்ணன் வந்தான்"),
    ("NWE_SUB", "நான் தமில் படிக்கிறேன்", "நான் தமிழ் படிக்கிறேன்"),
    ("NWE_SUB", "அவர் நல்ல மறுத்துவர்", "அவர் நல்ல மருத்துவர்"),
    ("NWE_DEL", "என் நண்ன் ஊரில் இருக்கிறான்", "என் நண்பன் ஊரில் இருக்கிறான்"),
    ("NWE_DEL", "அவர் மருத்துமனையில் இருக்கிறார்", "அவர் மருத்துவமனையில் இருக்கிறார்"),
    ("NWE_DEL", "அம்மா காய்றி வாங்கினார்", "அம்மா காய்கறி வாங்கினார்"),
    ("NWE_INS", "நாங்கள் சினிமமா பார்த்தோம்", "நாங்கள் சினிமா பார்த்தோம்"),
    ("NWE_INS", "வானத்தில் நிலவவு தெரிகிறது", "வானத்தில் நிலவு தெரிகிறது"),
    ("NWE_INS", "அவர் அலுவலகத்திற்க்கு வந்தார்", "அவர் அலுவலகத்திற்கு வந்தார்"),
    ("NWE_TPN", "அவன் காலையில் சாபிப்ட்டான்", "அவன் காலையில் சாப்பிட்டான்"),
    ("NWE_TPN", "அவள் கதடிம் எழுதினாள்", "அவள் கடிதம் எழுதினாள்"),
    ("NWE_TPN", "நான் மாபம்ழம் சாப்பிட்டேன்", "நான் மாம்பழம் சாப்பிட்டேன்"),
    ("OTHER", "என் அக்கா நேற்று வந்தான்", "என் அக்கா நேற்று வந்தாள்"),
    ("OTHER", "நாங்கள் நாளை சந்தித்தோம்", "நாங்கள் நாளை சந்திப்போம்"),
    ("OTHER", "பறவைகள் வானில் பறக்கிறது", "பறவைகள் வானில் பறக்கின்றன"),
    ("OTHER", "நீங்கள் எப்போது வந்தாய்", "நீங்கள் எப்போது வந்தீர்கள்"),
    ("SE_VA", "நான் அந்த கடைக்கு போனேன்", "நான் அந்தக் கடைக்குப் போனேன்"),
    ("SE_VA|NWE_SUB", "நான் அவளை பார்த்தேன் ஆனால் பேசவிள்ளை", "நான் அவளைப் பார்த்தேன் ஆனால் பேசவில்லை"),
    ("SE_VA|NWE_SUB", "இந்த பாடசாளை பெரியது", "இந்தப் பாடசாலை பெரியது"),
    ("SE_VA|NWE_SUB", "எனக்கு தமில் தெரியும்", "எனக்குத் தமிழ் தெரியும்"),
]
OK = ["அவர் ஊரிலிருந்து வந்தார்", "உனக்குப் பசிக்கிறதா", "அந்தப் பெண் நன்றாகப் பாடினாள்", "வானம் நீலமாக இருக்கிறது",
      "ஊர் மக்கள் ஒன்று கூடினர்", "ஊஞ்சல் ஆடுவது குழந்தைகளுக்குப் பிடிக்கும்", "ஊசி கீழே விழுந்தது",
      "மூன்று பூனைகள் தூங்குகின்றன", "நல்ல பழக்கம் நன்மை தரும்", "அவள் கதவைத் திறந்தாள்", "தாத்தா கடிதம் எழுதினார்",
      "நான் தேநீர் குடித்தேன்", "அவர்கள் பாடிக்கொண்டே நடந்தார்கள்", "ஆசிரியர் பாடத்தை விளக்கினார்", "இது என் புத்தகம்",
      "காக்கை மரத்தில் அமர்ந்தது", "அப்பா சந்தைக்குச் சென்றார்", "மழைக்காலத்தில் குடை தேவை", "குயில் இனிமையாகக் கூவியது",
      "ஊழியர்கள் கூட்டத்தில் பேசினார்கள்"]


def main():
    rows = [dict(input_id=f"PF{i + 1:03d}", text=t, reference=r, expected_categories=l.split("|") if l else [],
                 source="prototype_fresh_v1", author="AI-drafted", human_check="pending")
            for i, (l, t, r) in enumerate(E + [("", s, s) for s in OK])]
    seen = set()
    for p in ("dataset/rag_eval/v1/queries_all_draft.jsonl", "dataset/llm_eval/v1/inputs_new_draft.jsonl"):
        for line in open(ROOT / p, encoding="utf-8"):
            x = json.loads(line)
            seen |= {T.normalize(x["text"]), T.normalize(x.get("corrected_text") or x.get("reference") or x["text"])}
    for x in rows:
        assert x["text"] == T.normalize(x["text"]) and x["reference"] == T.normalize(x["reference"]), x["input_id"]
        assert (x["text"] != x["reference"]) == bool(x["expected_categories"]), x["input_id"]
        assert x["text"] not in seen and x["reference"] not in seen, (x["input_id"], "already used in Phase 7/8")
    assert len({x["text"] for x in rows}) == len(rows)
    out = ROOT / "dataset" / "prototype_eval" / "v1"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "fresh_examples.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for x in rows:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    rev = out / "review_fresh_examples.csv"
    if not rev.exists():                                  # never overwrite a person's review
        with open(rev, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["input_id", "text", "reference", "expected_categories", "review_status", "corrected_reference", "notes", "reviewer"])
            w.writerows([x["input_id"], x["text"], x["reference"], "|".join(x["expected_categories"]), "", "", "", ""] for x in rows)
    print(len(rows), "examples:", sum(bool(x["expected_categories"]) for x in rows), "with errors,", len(OK), "correct")


if __name__ == "__main__":
    main()
