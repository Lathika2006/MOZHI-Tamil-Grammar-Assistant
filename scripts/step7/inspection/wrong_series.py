"""C-07 dataset check (training split only): sandhi consonant of the wrong series.

Counts rows where the incorrect sentence has 'X் Y...' (X, Y in க ச த ப, X != Y) at a word
junction that is absent from the correct sentence, grouped by label combination. Reads only
dataset/splits/tamilspell_v1/train.csv (never the test split)."""
import csv, re, sys, collections, json
sys.stdout.reconfigure(encoding="utf-8")
csv.field_size_limit(10**8)
path = sys.argv[1] if len(sys.argv) > 1 else "dataset/splits/tamilspell_v1/train.csv"
assert "test" not in path.replace("\\", "/").split("/")[-1], "refusing to read the test split"
LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
PAT = re.compile(r"([கசதப])்\s+([கசதப])")
cnt, ex, total = collections.Counter(), collections.defaultdict(list), 0
with open(path, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        total += 1
        inc, cor = r["incorrect_sentence"], r["correct_sentence"]
        bad = [(a, b) for a, b in PAT.findall(inc) if a != b]
        if not bad: continue
        good = set((a, b) for a, b in PAT.findall(cor) if a != b)
        new = [p for p in bad if p not in good]
        if not new: continue
        key = "+".join(l for l in LABELS if str(r.get(l, "0")).strip() in ("1", "1.0", "True", "true"))
        cnt[key] += 1
        if len(ex[key]) < 3: ex[key].append((inc, cor))
print("rows scanned:", total)
print("rows with a new wrong-series junction (incorrect only):", sum(cnt.values()))
for k, v in cnt.most_common(): print(f"  {k or '(no label)'}: {v}")
for k in list(cnt)[:6]:
    for inc, cor in ex[k]: print(f"  [{k}] {inc}  ->  {cor}")
json.dump({"rows": total, "counts": dict(cnt), "examples": {k: v for k, v in ex.items()}},
          open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1) if len(sys.argv) > 2 else None
