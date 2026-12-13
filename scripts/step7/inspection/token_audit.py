import json, sys, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
from transformers import AutoTokenizer
P = sys.argv[1]
E = json.load(open(f"{P}/entries.json", encoding="utf-8"))
te = AutoTokenizer.from_pretrained(f"{P}/hf/e5base"); tm = AutoTokenizer.from_pretrained(f"{P}/hf/minilm")
n = lambda t, s: len(t(s, add_special_tokens=True)["input_ids"])
s = "பள்ளிக்கு சென்றான் அவனுக்குக் கொடுத்தேன்"
print("same tokenization e5 vs minilm:", te.tokenize(s) == tm.tokenize(s), te.tokenize(s))
allt = " ".join(" ".join(v for k, v in e.items()) for e in E.values())
ta = sum(0x0B80 <= ord(c) <= 0x0BFF for c in allt)
print(f"chars/token over KB text: {len(allt) / n(te, allt):.2f}; Tamil code points {ta}")
FIELDS = [k for k in next(iter(E.values())) if k != "title"]
print("\nper-field tokens (E5 tokenizer, no prefix): median / p90 / max")
for f in FIELDS:
    v = np.array([n(te, e.get(f, "")) for e in E.values()])
    print(f"  {f:40s} {int(np.median(v)):5d} {int(np.percentile(v, 90)):5d} {v.max():5d}")
RULE = ["Rule title in English", "Grammar category", "Error classification label", "Keywords", "Grammar rule in Tamil",
        "Detailed explanation in Tamil", "Short English explanation"]
EXAM = ["Incorrect sentence", "Correct sentence", "Incorrect word or phrase", "Corrected word or phrase", "Reason for correction",
        "Additional examples", "Exceptions and contextual conditions"]
def block(rid, e, keys): return f"{rid} | {e['title']}\n" + "\n".join(f"{k}: {e[k]}" for k in keys)
def stats(name, texts, tok, lim):
    v = np.array([n(tok, "passage: " + t) for t in texts])
    print(f"  {name:52s} median {int(np.median(v)):4d}  p90 {int(np.percentile(v, 90)):4d}  max {v.max():4d}  > {lim}: {int((v > lim).sum())}/{len(v)}")
    return v
elig = {k: e for k, e in E.items() if e["Retrieval eligibility"] == "ELIGIBLE"}
print(f"\neligible entries: {len(elig)}")
for tok, lim, name in ((te, 512, "E5 (limit 512)"), (tm, 128, "MiniLM (limit 128)"), (tm, 512, "MiniLM (if raised to 512)")):
    print(name)
    stats("whole entry without references/metadata", [block(k, e, RULE + EXAM) for k, e in elig.items()], tok, lim)
    stats("rule chunk (titles, labels, keywords, rule, explanations)", [block(k, e, RULE) for k, e in elig.items()], tok, lim)
    stats("example chunk (sentences, phrases, reason, examples, exceptions)", [block(k, e, EXAM) for k, e in elig.items()], tok, lim)
    stats("Reference source field alone", [e["Reference source"] for e in elig.values()], tok, lim)
