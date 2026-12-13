"""python eval_spelling.py DEV.jsonl [TEST.jsonl]: choose one acceptance rule on dev, then report it once on test.

Pre-set selection rule: among settings with dev edit precision >= 0.90 and at most 2% of correct dev sentences changed, take the
highest dev recall; if none qualifies, the method is not usable and the closest setting is reported for information.
The vocabulary flags are recomputed without any Error Annotated Corpus words: the recorded dev flags contain the dev answers.
At most one word per sentence is changed. Only non-punctuation Tamil words are considered.
"""
import collections
import itertools
import json
import sys

from mlm_candidates import vocab

GATES = {"any": lambda w, c: True, "unknown_word": lambda w, c: not w["known"], "known_candidate": lambda w, c: c[3],
         "unknown_word+known_candidate": lambda w, c: not w["known"] and c[3],
         "unknown_word, deletion needs known": lambda w, c: not w["known"] and (c[2] != "delete" or c[3]),
         "deletion needs known": lambda w, c: c[2] != "delete" or c[3]}
KINDS = {"all": None, "confusable+length": {"confusable", "length"}}
TS = [0, 2, 4, 6, 8, 10, 12, 15, 20]


V = vocab(with_corpus=False)


def load(p):
    rows = [json.loads(l) for l in open(p, encoding="utf-8")]
    for r in rows:
        for w in r["words"]:
            w["known"] = w["w"] in V
            w["cands"] = [(c[0], c[1], c[2], c[0] in V) for c in w["cands"] if c[2] != "dictionary" or c[0] in V]
    return rows


def fix(r, gate, kinds, t):
    best = None
    for w in r["words"]:
        for c in w["cands"]:
            if GATES[gate](w, c) and (not KINDS[kinds] or c[2] in KINDS[kinds]) and c[1] >= t and (best is None or c[1] > best[1]):
                best = (w, c[1], c[0])
    if not best:
        return None
    ws = r["text"].split()
    ws[best[0]["i"]] = best[2]
    return best[0]["i"], best[2], " ".join(ws)


def score(rows, *cfg):
    right = wrong = full = n = fc = nc = 0
    src = collections.defaultdict(lambda: [0, 0, 0])
    for r in rows:
        f, err = fix(r, *cfg), r["text"] != r["ref"]
        k = src[r["src"]]
        k[0] += 1
        if err:
            n += 1
            if f:
                ok = len(r["ref"].split()) > f[0] and r["ref"].split()[f[0]] == f[1] and r["text"].split()[f[0]] != f[1]
                right, wrong = right + ok, wrong + (not ok)
                full += f[2] == r["ref"]
                k[1] += ok
                k[2] += not ok
        else:
            nc += 1
            fc += bool(f)
            k[2] += bool(f)
    p = right / (right + wrong + fc) if right + wrong + fc else 0
    return {"precision": round(p, 3), "recall": round(right / n, 3) if n else 0, "full": full, "errors": n, "right": right, "wrong": wrong,
            "correct_changed": f"{fc}/{nc}", "fc": fc / nc if nc else 0, "by_source[n,right,wrong]": dict(src)}


dev = load(sys.argv[1])
res = [(c, score(dev, *c)) for c in itertools.product(GATES, KINDS, TS)]
good = [x for x in res if x[1]["precision"] >= .90 and x[1]["fc"] <= .02 and x[1]["right"]]
key = (lambda x: (x[1]["recall"], x[1]["precision"])) if good else (lambda x: (x[1]["precision"] if x[1]["right"] >= 10 else 0, x[1]["recall"]))
for g in GATES:
    for k in KINDS:
        print(g, k, [(c[2], s["precision"], s["recall"], s["correct_changed"]) for c, s in res if c[0] == g and c[1] == k and c[2] in (4, 8, 12, 20)])
best = max(good or res, key=key)
print("QUALIFIES" if good else "NO SETTING QUALIFIES", best)
if len(sys.argv) > 2:
    t = load(sys.argv[2])
    print("TEST", best[0], json.dumps(score(t, *best[0]), ensure_ascii=False, indent=1))
    for r in t:
        f = fix(r, *best[0])
        if f and f[2] != r["ref"] or r["src"].startswith("fresh") and f:
            print("  ", r["src"], "OK " if f[2] == r["ref"] else "BAD", r["text"], "->", f[2], "| ref", r["ref"])
