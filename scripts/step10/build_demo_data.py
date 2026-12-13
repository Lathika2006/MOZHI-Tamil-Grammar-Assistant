"""Prepares the replay examples from saved real GPU outputs. Reads only; writes dashboard/data/replay_examples.json.

    python scripts/step10/build_demo_data.py

`result` is copied without any change. Only the display wording is brought to version 9.0.1. The comments on correct and wrong
corrections were written by an AI assistant, not by a Tamil expert, and they say so.
"""
import json
from pathlib import Path

from mozhi_app.core import REPLAY_FILE, ROOT, RulesEngine

from mozhi_graph import parity as P  # noqa: E402
from mozhi_graph import response as R  # noqa: E402
from mozhi_graph_901 import refine as RF  # noqa: E402

BY = {"en": "Note by the AI assistant: ", "ta": "AI உதவியாளரின் குறிப்பு: "}
BOTH = ("Both corrections match the expected result.", "இரு திருத்தங்களும் எதிர்பார்த்த முடிவுடன் பொருந்துகின்றன.")
SAME = ("The sentence needs no correction and was left unchanged.", "வாக்கியத்திற்குத் திருத்தம் தேவையில்லை; அது மாற்றப்படவில்லை.")
LIVE = {  # id: (title en, ta), (comment en, ta)
    "L2": (("Sandhi error corrected by a rule", "விதியால் திருத்தப்பட்ட சந்திப் பிழை"), ("The correction matches the expected result: அவளைக்.", "திருத்தம் எதிர்பார்த்த முடிவுடன் பொருந்துகிறது: அவளைக்.")),
    "L7": (("Long sentence with two sandhi errors", "இரு சந்திப் பிழைகள் உள்ள நீண்ட வாக்கியம்"), BOTH),
    "L3": (("Two errors, one corrected", "இரு பிழைகள்; ஒன்று திருத்தப்பட்டது"),
           ("The joining was corrected. The spelling error தமில் (expected: தமிழ்) was not corrected; the result reports that an error may remain.",
            "சந்தி திருத்தப்பட்டது. தமில் (எதிர்பார்த்தது: தமிழ்) என்ற எழுத்துப்பிழை திருத்தப்படவில்லை; வேறு பிழை இருக்கலாம் என முடிவு தெரிவிக்கிறது.")),
    "L4": (("AI suggestion that differs from the expected word", "எதிர்பார்த்த சொல்லிலிருந்து வேறுபடும் AI பரிந்துரை"),
           ("The expected word is சென்றனர். The AI suggestion and its explanation are incorrect here, which shows why AI content is labelled separately.",
            "எதிர்பார்த்த சொல் சென்றனர். இங்கு AI பரிந்துரையும் அதன் விளக்கமும் தவறானவை; AI உள்ளடக்கம் ஏன் தனியாகக் குறிக்கப்படுகிறது என்பதை இது காட்டுகிறது.")),
    "L5": (("Undetected spelling error (மலை / மழை)", "கண்டறியப்படாத எழுத்துப்பிழை (மலை / மழை)"), ("The expected word is மழை (rain). This error was not detected.", "எதிர்பார்த்த சொல் மழை. இந்தப் பிழை கண்டறியப்படவில்லை.")),
    "L8": (("Undetected agreement error", "கண்டறியப்படாத இயைபுப் பிழை"), ("The expected word is வந்தாள். This error was not detected.", "எதிர்பார்த்த சொல் வந்தாள். இந்தப் பிழை கண்டறியப்படவில்லை.")),
    "L1": (("Correct sentence", "சரியான வாக்கியம்"), SAME),
    "L6": (("Correct sentence with English and numbers", "ஆங்கிலமும் எண்களும் உள்ள சரியான வாக்கியம்"), SAME)}
DEV = {"இந்த பாடசாளை பெரியது": ("D1", ("One rule correction and one AI suggestion", "ஒரு விதித் திருத்தமும் ஒரு AI பரிந்துரையும்"), BOTH),
       "நான் அவளை பார்த்தேன் ஆனால் பேசவிள்ளை": ("D2", ("Sandhi error and spelling error", "சந்திப் பிழையும் எழுத்துப்பிழையும்"), BOTH),
       "நான் தம்பியை கூப்பிட்டேன்": ("D3", ("Sandhi error from the development set", "உருவாக்கத் தொகுப்பிலிருந்து ஒரு சந்திப் பிழை"),
                                 ("The correction matches the expected result: தம்பியைக்.", "திருத்தம் எதிர்பார்த்த முடிவுடன் பொருந்துகிறது: தம்பியைக்."))}


def one(pattern):
    hits = list(ROOT.glob(pattern))
    assert len(hits) == 1, (pattern, hits)
    return hits[0]


def rebuilt(result: dict, rules: RulesEngine, name: str) -> dict:
    """A Phase 8.2 output has no display part. It is built with the frozen 9.0.0 functions."""
    assert P.code_hash() == "cd6a8a4b6c8fd297"
    rule_text = rules.check(result["original_text"])["response"]["display"]["corrected_text_rules_only"]
    r = {"schema": R.SCHEMA, "request_id": name, "status": "ok", "unavailable_components": [], "warnings": [], "timings_s": {},
         "versions": {"graph": "9.0.0", "pipeline": "8.2.0", "llm_config": "6d951b3ca5576402"}, "result": result,
         "display": R.display(result, result["status"], result["message"], [R.MSG["not_expert_validated"]], rule_text, rules._kb)}
    return r


def main():
    rules, out = RulesEngine(), []
    gpu = one("reports/phase9/reports-*/reports/gpu_check_*.json")
    g = json.loads(gpu.read_text(encoding="utf-8"))
    rows = {x["id"]: x["response"] for x in g["live"]["rows"]}
    src = {"source": gpu.relative_to(ROOT).as_posix(), "recorded": "2026-12-13", "hardware": "Kaggle, " + g["meta"]["hardware"]["gpu"],
           "models": "IndicBERT, E5, Qwen3-8B-AWQ", "display": "wording of version 9.0.1"}
    for k, (title, comment) in LIVE.items():
        out.append((k, title, comment, rows[k], src))
    nb = ROOT / "prototype_v82.ipynb"
    cell = json.loads(nb.read_text(encoding="utf-8"))["cells"][11]
    text = "".join("".join(o.get("text", [])) for o in cell["outputs"])
    text, dec, found = text[text.index('{\n "schema": "mozhi.output/3"'):], json.JSONDecoder(), {}
    while text.lstrip().startswith("{"):
        o, end = dec.raw_decode(text.lstrip())
        text = text.lstrip()[end:]
        found[o["original_text"]] = o
    rules.check("வணக்கம்")                                            # loads the knowledge base
    src = {"source": "prototype_v82.ipynb, output of section 6 (development set)", "recorded": "2026-12-13", "hardware": "Kaggle, Tesla T4",
           "models": "IndicBERT, E5, Qwen3-8B-AWQ", "display": "built later from the saved result; wording of version 9.0.1"}
    for t, (k, title, comment) in DEV.items():
        out.append((k, title, comment, rebuilt(found[t], rules, k), src))
    order = ["D1", "L2", "L4", "L3", "D2", "L7", "L5", "L8", "L1", "L6", "D3"]
    ex = []
    for k, title, comment, r, prov in sorted(out, key=lambda x: order.index(x[0])):
        q = RF.refine(r)
        RF.validate(q)
        assert q["result"] == r["result"]
        ex.append({"id": k, "title": dict(zip(("en", "ta"), title)), "text": q["display"]["original_text"], "comment": {k: BY[k] + c for k, c in zip(("en", "ta"), comment)}, "provenance": prov, "response": R.public(q)})
    REPLAY_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPLAY_FILE.write_text(json.dumps({"note": "Saved outputs of real GPU runs. Not live inference.", "examples": ex}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(ex)} examples -> {REPLAY_FILE.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
