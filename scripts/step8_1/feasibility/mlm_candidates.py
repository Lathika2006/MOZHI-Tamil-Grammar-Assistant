"""Feasibility: spelling candidates (one letter changed) scored by the pretrained IndicBERTv2-MLM (CPU, offline, no training).

python mlm_candidates.py dev|test OUT.jsonl   -> every candidate's score difference to the original word; thresholds are chosen afterwards.
"""
import csv
import json
import os
import random
import re
import sys
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
import data as D  # noqa: E402
from mozhi_llm import tamil_text as T  # noqa: E402

SIGNS = {"": "ா", "ி": "ீ", "ு": "ூ", "ெ": "ே", "ொ": "ோ"}
SIGNS |= {v: k for k, v in SIGNS.items()}
IND = {a: b for a, b in ["அஆ", "இஈ", "உஊ", "எஏ", "ஒஓ"]}
IND |= {v: k for k, v in IND.items()}
MAY = {c: g - {c} for g in T.MAYANGOLI for c in g}
WORD = re.compile(r"^[஀-௿]+$")


def vocab(with_corpus=True):
    v = set(D.lexicon())
    for p in (D.ROOT / "knowledge_base/v1.2").glob("*.csv"):
        v |= {w for w in re.findall(r"[஀-௿]+", open(p, encoding="utf-8-sig").read())}
    if with_corpus:
        v |= {w for _, b, _ in D.corpus()["dev"] for w in b.split()}
    return v


def deletes(ls):
    return {"".join(ls[:i] + ls[i + 1:]) for i in range(len(ls))}


def candidates(w, index, V):
    ls, out = T.letters(w), {}
    for i, l in enumerate(ls):
        for c in MAY.get(l[0], ()):
            out.setdefault("".join(ls[:i] + [c + l[1:]] + ls[i + 1:]), "confusable")
        if l[0] in IND and len(l) == 1:
            out.setdefault("".join(ls[:i] + [IND[l]] + ls[i + 1:]), "length")
        elif l[1:] in SIGNS and not "அ" <= l[0] <= "ஔ":
            out.setdefault("".join(ls[:i] + [l[0] + SIGNS[l[1:]]] + ls[i + 1:]), "length")
        if len(ls) > 3:
            out.setdefault("".join(ls[:i] + ls[i + 1:]), "delete")
        if i + 1 < len(ls) and ls[i] != ls[i + 1] and len(ls) > 2:
            out.setdefault("".join(ls[:i] + [ls[i + 1], ls[i]] + ls[i + 2:]), "swap")
    if w not in V:
        for k in deletes(ls) | {w}:
            for x in index.get(k, ()):
                if x != w and T.letter_distance(x, w) == 1:
                    out.setdefault(x, "dictionary")
    bad = re.compile(r"^[" + T.PULLI + "ா-ௌ]|^.்(?!$)")
    return {k: v for k, v in out.items() if k != w and not bad.search(k)}


class Scorer:
    def __init__(self):
        import torch
        from transformers import AutoModelForMaskedLM, AutoTokenizer
        snap = next(p for p in (Path.home() / ".cache/huggingface/hub/models--ai4bharat--IndicBERTv2-MLM-only/snapshots").iterdir()
                    if (p / "config.json").exists())
        self.t, self.tok = torch, AutoTokenizer.from_pretrained(str(snap))
        self.m = AutoModelForMaskedLM.from_pretrained(str(snap), dtype=torch.float32, low_cpu_mem_usage=True).eval()

    def scores(self, words, i, cands):
        """Sum of log p(token | rest) over the tokens of word i, each token masked in turn."""
        t, tok, rows, own = self.t, self.tok, [], []
        enc = lambda s: tok(s, add_special_tokens=False)["input_ids"] if s else []
        left, right = enc(" ".join(words[:i])), enc(" ".join(words[i + 1:]))
        for n, c in enumerate(cands):
            ids = enc(c)
            full = [tok.cls_token_id] + left + ids + right + [tok.sep_token_id]
            for j in range(len(ids)):
                p = 1 + len(left) + j
                rows.append((full[:p] + [tok.mask_token_id] + full[p + 1:], p, ids[j]))
                own.append(n)
        tot = [0.0] * len(cands)
        with t.inference_mode():
            for s in range(0, len(rows), 64):
                b = rows[s:s + 64]
                L = max(len(x[0]) for x in b)
                ids = t.tensor([x[0] + [tok.pad_token_id] * (L - len(x[0])) for x in b])
                h = self.m.bert(input_ids=ids, attention_mask=(ids != tok.pad_token_id).long())[0]
                h = h[t.arange(len(b)), t.tensor([x[1] for x in b])]
                lp = self.m.cls(h).log_softmax(-1)[t.arange(len(b)), t.tensor([x[2] for x in b])]
                for k, v in enumerate(lp.tolist()):
                    tot[own[s + k]] += v
        return tot


def items(part):
    """(source, text, reference or the text itself when correct)"""
    rnd, out = random.Random(8), []
    cs = [x for x in D.corpus()[part] if x[2] in ("LETTER_SUBSTITUTION", "TYPOGRAPHICAL_ERROR") and T.letter_distance(x[0], x[1]) <= 2
          and len(x[0].split()) == len(x[1].split()) > 1]
    n = 60
    out += [("corpus_" + l[:6], a, b) for a, b, l in rnd.sample(cs, n)]
    out += [("corpus_correct", b, b) for b in rnd.sample(sorted({b for _, b, _ in D.corpus()[part] if len(b.split()) > 1}), n)]
    rows = [r for r in csv.DictReader(open(D.ROOT / "dataset/splits/tamilspell_v1/validation.csv", encoding="utf-8"))
            if r["source_subset"] == "isolated_errors" and not int(r["SE_VA"]) and not int(r["SE_VD"])] if part == "dev" else []
    out += [("ts_" + r["annotation"], T.normalize(r["incorrect_sentence"]), T.normalize(r["correct_sentence"])) for r in rnd.sample(rows, min(len(rows), n))]
    if part == "test":
        out += [("fresh_" + "|".join(x["expected_categories"] or ["correct"]), x["text"], x["reference"] or x["text"]) for x in D.fresh()]
        out += [("ts_correct", s, s) for s in rnd.sample(D.ts_correct(), n)]
    return out


def main(part, path):
    V = vocab()
    index = {}
    for w in V:
        for k in deletes(T.letters(w)) | {w}:
            index.setdefault(k, []).append(w)
    sc = Scorer()
    with open(path, "w", encoding="utf-8") as f:
        for n, (src, a, b) in enumerate(items(part)):
            ws, res = a.split(), []
            for i, w in enumerate(ws):
                if not WORD.match(w) or len(T.letters(w)) < 2:
                    continue
                c = candidates(w, index, V)
                ks = [w, *c]
                s = sc.scores(ws, i, ks)
                top = sorted(zip(ks[1:], s[1:]), key=lambda x: -x[1])[:6]
                res.append({"i": i, "w": w, "known": w in V, "s0": s[0], "cands": [(k, v - s[0], c[k], k in V) for k, v in top]})
            f.write(json.dumps({"src": src, "text": a, "ref": b, "words": res}, ensure_ascii=False) + "\n")
            f.flush()
            if n % 50 == 0:
                print(n, src, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
