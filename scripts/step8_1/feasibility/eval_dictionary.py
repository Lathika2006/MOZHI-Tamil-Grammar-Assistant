"""Dictionary-only spelling candidates: an unknown word is changed if exactly one known word is one letter (or one swap) away."""
import data as D
import mlm_candidates as M
from mozhi_llm import tamil_text as T

V, idx = M.vocab(), {}
for v in V:
    for k in M.deletes(T.letters(v)) | {v}:
        idx.setdefault(k, []).append(v)


def fix(s):
    ws, hit = s.split(), False
    for i, w in enumerate(ws):
        ls = T.letters(w)
        if not M.WORD.match(w) or w in V or len(ls) < 4:
            continue
        c = {x for k in M.deletes(ls) | {w} for x in idx.get(k, ()) if x != w and T.letter_distance(x, w) == 1}
        c |= {y for y in ("".join(ls[:j] + [ls[j + 1], ls[j]] + ls[j + 2:]) for j in range(len(ls) - 1)) if y in V and y != w}
        if len(c) == 1:
            ws[i], hit = c.pop(), True
    return " ".join(ws), hit


def rep(name, rows, show=0):
    e = [(a, b, *fix(a)) for a, b in rows]
    ch = [x for x in e if x[3]]
    ok = [x for x in ch if x[2] == x[1] and x[0] != x[1]]
    print(f"{name}: n {len(e)} | changed {len(ch)} | exactly the reference {len(ok)} | vocabulary covers "
          f"{sum(w in V for _, b in rows for w in b.split())}/{sum(len(b.split()) for _, b in rows)} reference words")
    for x in [x for x in ch if x not in ok][:show]:
        print("    ", " | ".join(x[:3]))


if __name__ == "__main__":
    print("vocabulary", len(V))
    C = D.corpus()["test"]
    for l in ("LETTER_SUBSTITUTION", "TYPOGRAPHICAL_ERROR"):
        rep("corpus test " + l, [(a, b) for a, b, x in C if x == l], 6)
    rep("corpus test, correct side", [(b, b) for b in sorted({b for _, b, _ in C})], 8)
    F = D.fresh()
    rep("fresh non-word errors", [(x["text"], x["reference"]) for x in F if any(c.startswith("NWE") for c in x["expected_categories"])], 20)
    rep("fresh correct", [(x["text"], x["text"]) for x in F if not x["expected_categories"]], 9)
