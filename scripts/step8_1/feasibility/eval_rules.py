"""python eval_rules.py dev|test  -> precision / recall of the sandhi prototype on human-annotated errors."""
import collections
import sys

import data as D
import sandhi_rules as SR
from mozhi_llm import tamil_text as T

part, show = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0
rows = D.corpus()[part]
S = [r for r in rows if D.ottru_only(r[0], r[1])]
st, per, bad, miss = collections.Counter(), collections.defaultdict(collections.Counter), [], []
for a, b, lab in S:
    out, hits = SR.correct(a)
    kind = "add" if len(b) > len(a) else "drop"
    ok = out == b
    st[kind, "fixed" if ok else "wrong" if hits else "missed"] += 1
    for h in hits:
        good = h["corrected_text"] in b.split()
        per[h["rule_id"]]["right" if good else "wrong"] += 1
        if not good:
            bad.append((h["rule_id"], a, b, out))
    if not hits:
        miss.append((a, b))
print(part, "corpus pairs", len(rows), "| sandhi pairs", len(S), dict(st))
print("hits on erroneous text by rule", {k: dict(v) for k, v in sorted(per.items())})
fp = []
good_side = sorted({b for a, b, _ in rows if len(b.split()) > 1})
for b in good_side:
    out, hits = SR.correct(b)
    fp += [(h["rule_id"], b, out) for h in hits]
print(f"corrected side: {len(good_side)} phrases, {len(fp)} changed", collections.Counter(x[0] for x in fp))
if part == "test":
    ts = D.ts_correct()
    t = [(h["rule_id"], s, o) for s in ts for o, hs in [SR.correct(s)] for h in hs]
    print(f"TamilSpell validation correct sentences: {len(ts)}, changed {len({x[1] for x in t})}", t[:25])
    F = D.fresh()
    ex = [x for x in F if x["expected_categories"]]
    fixed = [x for x in ex if SR.correct(x["text"])[0] == x["reference"]]
    some = [x for x in ex if SR.correct(x["text"])[1]]
    print("fresh: erroneous", len(ex), "fully fixed", len(fixed), "changed", len(some), collections.Counter("|".join(x["expected_categories"]) for x in fixed),
          "| correct changed", sum(bool(SR.correct(x["text"])[1]) for x in F if not x["expected_categories"]), [x["input_id"] for x in some if x not in fixed])
for n, l in (("WRONG", bad), ("FALSE POS", fp), ("MISSED", miss)):
    print("\n", n, len(l)) if show else None
    for x in l[:show]:
        print("  ", " | ".join(x))
