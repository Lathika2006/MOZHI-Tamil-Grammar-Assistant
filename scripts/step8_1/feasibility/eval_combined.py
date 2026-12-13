"""Rules + IndicBERT-MLM spelling together on the fresh examples (setting fixed on dev): python eval_combined.py TEST.jsonl"""
import collections
import sys

TEST = sys.argv.pop(1)
sys.argv.append(TEST)
import data as D  # noqa: E402
import sandhi_rules as SR  # noqa: E402
from mozhi_llm import tamil_text as T  # noqa: E402
import contextlib, io  # noqa: E401,E402
with contextlib.redirect_stdout(io.StringIO()):
    import eval_spelling as ES  # noqa: E402
CFG = ("unknown_word, deletion needs known", "all", 12)
rows = {r["text"]: r for r in ES.load(TEST) if r["src"].startswith("fresh")}
tab, full, ch, tp, fp, fn = collections.defaultdict(collections.Counter), 0, [], 0, 0, 0
for x in D.fresh():
    f = ES.fix(rows[x["text"]], *CFG)
    out = SR.correct(f[2] if f else x["text"])[0]
    ref, k = x["reference"] or x["text"], "|".join(x["expected_categories"]) or "correct"
    g, w = T.word_edit_set(x["text"], out), T.word_edit_set(x["text"], ref)
    tp, fp, fn = tp + len(g & w), fp + len(g - w), fn + len(w - g)
    tab[k]["right" if out == ref else "unchanged" if out == x["text"] else "other"] += 1
    if out != ref:
        print(x["input_id"], k, "|", x["text"], "|", out, "|", ref)
print({k: dict(v) for k, v in tab.items()}, "edits right/wrong/missed", tp, fp, fn)
