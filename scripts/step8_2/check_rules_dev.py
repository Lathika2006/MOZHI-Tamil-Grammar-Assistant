"""Development check of the 8.2.0 rules (Error Annotated Corpus, development half only)."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "step8_1" / "feasibility"), str(Path(__file__).resolve().parent)]
import data as D  # noqa: E402
from mozhi_hybrid import sandhi as SR  # noqa: E402

rows = D.corpus()["dev"]
S = [r for r in rows if D.ottru_only(r[0], r[1])]
out = [SR.correct(a) for a, _, _ in S]
ok = sum(o[0] == b for o, (_, b, _) in zip(out, S))
good = sorted({b for _, b, _ in rows if len(b.split()) > 1})
ch = [(b, SR.correct(b)[0]) for b in good if SR.correct(b)[1]]
print(f"dev sandhi phrases {len(S)}: corrected {ok}, wrong {sum(bool(o[1]) and o[0] != b for o, (_, b, _) in zip(out, S))} | "
      f"corrected side: {len(ch)} of {len(good)} changed")
ts = D.ts_correct()
print("TamilSpell validation correct sentences changed:", [(s, SR.correct(s)[0]) for s in ts if SR.correct(s)[1]], "of", len(ts))
