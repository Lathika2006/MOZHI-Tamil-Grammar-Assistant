"""Data for the feasibility study. No Phase 7/8 evaluation input is used."""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / d) for d in ("step8", "step7", "step6")]
from mozhi_llm import eval_data as ED, tamil_text as T  # noqa: E402


def corpus():
    """Error Annotated Corpus (real text, word/phrase pairs; never used before). Split in halves by hash of the correct text."""
    out = {"dev": [], "test": []}
    for r in csv.DictReader(open(ROOT / "dataset/processed/prepared/error_annotated_corpus_prepared.csv", encoding="utf-8-sig")):
        a, b = T.normalize(r["incorrect_text"]), T.normalize(r["correct_text"])
        if not a or not b or a == b or "," in b or "(" in b:
            continue
        h = int(hashlib.sha256(" ".join(b.split()[:1]).encode()).hexdigest(), 16) % 2
        out["test" if h else "dev"].append((a, b, r["standard_label"]))
    return {k: sorted(set(v)) for k, v in out.items()}


def ts_correct(split="validation"):
    s = {T.normalize(r["correct_sentence"]) for r in csv.DictReader(open(ROOT / f"dataset/splits/tamilspell_v1/{split}.csv", encoding="utf-8"))}
    return sorted(s | {T.normalize(r["text"]) for r in csv.DictReader(open(ROOT / f"dataset/subsets/tamilspell_v1/error_free_{split}.csv", encoding="utf-8"))})


def fresh():
    return ED.read_jsonl(ROOT / "dataset/prototype_eval/v1/fresh_examples.jsonl")


def lexicon():
    return ED.load_lexicon(str(ROOT / "dataset/llm_eval/v1/lexicon_train_v1.txt.gz"))


def ottru_only(a, b):
    """True if a and b differ only by a final hard mei on a non-final word."""
    x, y = a.split(), b.split()
    if len(x) != len(y) or len(x) < 2 or x[-1] != y[-1]:
        return False
    d = [(p, q) for p, q in zip(x, y) if p != q]
    return bool(d) and all((q[:-2] == p and q[-2:] in T.HARD_OTTRU) or (p[:-2] == q and p[-2:] in T.HARD_OTTRU) for p, q in d)
