"""Phase 8 evaluation inputs: the frozen Phase 7 queries (reused unchanged) plus new inputs built locally
(scripts/step8/llm_eval/build_llm_eval.py): a sample of the TamilSpell TEST split (final only) and new learner-style
sentences (AI-drafted, pending human check). Dev and final are disjoint by group; final inputs are never used for
model, prompt or parameter choices. The set is frozen with SHA-256 checksums, like Phase 7.

Input record (`mozhi.llm.input/1`):
  input_id, text, reference (corrected sentence), expected_labels, expected_categories (labels, or [OTHER] for an
  error outside the eight labels, [] for a correct sentence), relevance {rule_id: grade}, relevance_status,
  query_type, source, group_id, split, origin_id
"""
from __future__ import annotations

import collections
import csv
import gzip
import json
import os
import random
import re

from . import config as C
from . import tamil_text as T

INPUT_SCHEMA = "mozhi.llm.input/1"
TEST_PLAN = {"single_per_label": 12, "multi": 34, "error_free": 20, "max_words": 12}


def categories_for(labels, text, reference):
    if labels:
        return list(labels)
    return [C.OTHER] if T.normalize(reference) != T.normalize(text) else []


def from_rag_query(q: dict) -> dict:
    text, ref = T.normalize(q["text"]), T.normalize(q.get("corrected_text") or q["text"])
    return {"schema": INPUT_SCHEMA, "input_id": q["query_id"], "text": text, "reference": ref,
            "expected_labels": list(q.get("expected_labels") or []),
            "expected_categories": categories_for(q.get("expected_labels"), text, ref),
            "relevance": dict(q.get("relevance") or {}),
            "relevance_status": "phase7_reviewed_ai_assisted", "query_type": q["query_type"],
            "source": f"rag_eval_v1/{q['source']}", "group_id": f"RAG:{q['group_id']}", "split": q["split"],
            "origin_id": q["query_id"]}


def word_count(s: str) -> int:
    return len(s.split())


# ------------------------------------------------------------------------------------------ test-split sample
def sample_test(test_csv: str, error_free_csv: str, seed=C.SEED, plan=TEST_PLAN) -> tuple:
    """Stratified sample of the TamilSpell TEST split for final LLM evaluation only (approved, decision D3).
    One row per component; single-target rows only; at most plan['max_words'] words."""
    rng = random.Random(seed)
    single, multi = collections.defaultdict(list), []
    with open(test_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("num_acceptable_targets") not in ("1", "1.0") or word_count(r["incorrect_sentence"]) > plan["max_words"]:
                continue
            labs = [l for l in C.LABELS if r[l] == "1"]
            if len(labs) == 1:
                single[labs[0]].append(r)
            elif len(labs) > 1:
                multi.append(r)
    with open(error_free_csv, encoding="utf-8") as f:
        ef = [r for r in csv.DictReader(f) if word_count(r["text"]) <= plan["max_words"]]
    used, out, shortfall = set(), [], {}

    def take(rows, n, key):
        rows = sorted(rows, key=lambda r: int(r["row_id"]) if r.get("row_id", "-1").lstrip("-").isdigit() else 0)
        rng.shuffle(rows)
        got = 0
        for r in rows:
            if got == n:
                break
            if r["component_id"] in used:
                continue
            used.add(r["component_id"])
            out.append((key, r))
            got += 1
        if got < n:
            shortfall[key] = n - got

    for l in C.LABELS:
        take(single[l], plan["single_per_label"], l)
    take(multi, plan["multi"], "multi")
    take(ef, plan["error_free"], "error_free")
    return out, shortfall


def test_item(key: str, r: dict, n: int) -> dict:
    from mozhi_rag import eval_queries as EQ
    if key == "error_free":
        text = ref = T.normalize(r["text"])
        labels, qt = [], "error_free"
    else:
        text, ref = T.normalize(r["incorrect_sentence"]), T.normalize(r["correct_sentence"])
        labels = [l for l in C.LABELS if r[l] == "1"]
        qt = "multi" if key == "multi" else "single"
    rel = EQ.draft_relevance(text, ref, labels)[0] if labels else {}
    return {"schema": INPUT_SCHEMA, "input_id": f"TS{n:03d}", "text": text, "reference": ref,
            "expected_labels": labels, "expected_categories": categories_for(labels, text, ref), "relevance": rel,
            "relevance_status": "draft_heuristic" if rel else "none", "query_type": qt,
            "source": "tamilspell_test", "group_id": f"TS:{r['component_id']}", "split": "final",
            "origin_id": f"test_row:{r.get('row_id')}|{r.get('example_id', '')}"}


# --------------------------------------------------------------------------------------- learner sentences
def constructed_item(c: dict) -> dict:
    from mozhi_rag import eval_queries as EQ
    text, ref = T.normalize(c["text"]), T.normalize(c["reference"])
    labels = [l for l in c["labels"] if l in C.LABELS]
    rel = EQ.draft_relevance(text, ref, labels)[0] if labels else {}
    return {"schema": INPUT_SCHEMA, "input_id": c["id"], "text": text, "reference": ref, "expected_labels": labels,
            "expected_categories": categories_for(labels, text, ref) if C.OTHER not in c["labels"] else [C.OTHER],
            "relevance": rel, "relevance_status": "draft_heuristic" if rel else "none", "query_type": c["type"],
            "source": "constructed_learner_v1", "group_id": f"CL:{c['family']}", "split": c["split"],
            "origin_id": c["id"], "other_category": c.get("other"), "note": c.get("note", "")}


# ----------------------------------------------------------------------------------------- merge + checks
def check_inputs(dev: list, final: list, forbidden_texts=()) -> list:
    """Problems (empty = valid)."""
    p = []
    allx = dev + final
    ids = [x["input_id"] for x in allx]
    if len(set(ids)) != len(ids):
        p.append("duplicate input IDs")
    gd, gf = {x["group_id"] for x in dev}, {x["group_id"] for x in final}
    if gd & gf:
        p.append(f"groups in both dev and final: {sorted(gd & gf)[:5]}")
    if any(x["source"] == "tamilspell_test" for x in dev):
        p.append("test-split inputs in dev")
    if any(x["split"] != "dev" for x in dev) or any(x["split"] != "final" for x in final):
        p.append("split field does not match the file")
    td, tf = {x["text"] for x in dev}, {x["text"] for x in final}
    if td & tf:
        p.append(f"{len(td & tf)} identical sentences in dev and final")
    for x in allx:
        if x["text"] != T.normalize(x["text"]) or x["reference"] != T.normalize(x["reference"]):
            p.append(f"{x['input_id']}: text not normalised")
        if x["expected_categories"] and x["text"] == x["reference"]:
            p.append(f"{x['input_id']}: has an error category but reference == text")
        if not x["expected_categories"] and x["text"] != x["reference"]:
            p.append(f"{x['input_id']}: no category but reference differs")
        if x["text"] in forbidden_texts or x["reference"] in forbidden_texts:
            p.append(f"{x['input_id']}: equals a prompt example sentence")
    return p


def merge(rag_dev: list, rag_final: list, new_items: list) -> tuple:
    dev = [from_rag_query(q) for q in rag_dev] + [x for x in new_items if x["split"] == "dev"]
    final = [from_rag_query(q) for q in rag_final] + [x for x in new_items if x["split"] == "final"]
    return sorted(dev, key=lambda x: x["input_id"]), sorted(final, key=lambda x: x["input_id"])


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")


def read_jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def freeze(dev: list, final: list, out_dir: str, meta: dict) -> dict:
    ck = os.path.join(out_dir, "checksums.json")
    if os.path.exists(ck):
        raise FileExistsError(f"{ck} exists: the Phase 8 evaluation set is already frozen")
    write_jsonl(os.path.join(out_dir, "inputs_dev.jsonl"), dev)
    write_jsonl(os.path.join(out_dir, "inputs_final.jsonl"), final)
    by = collections.Counter((x["split"], x["source"].split("/")[0]) for x in dev + final)
    rec = {"frozen": True, "n_dev": len(dev), "n_final": len(final),
           "by_split_source": {f"{a}/{b}": n for (a, b), n in sorted(by.items())}, "meta": meta,
           "files": {n: C.sha256_file(os.path.join(out_dir, n)) for n in ("inputs_dev.jsonl", "inputs_final.jsonl")},
           "code_version": C.VERSION}
    rec["fingerprint"] = C.fingerprint(rec["files"])[:16]
    with open(ck, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1, ensure_ascii=False)
    return rec


def load_frozen(out_dir: str) -> tuple:
    ck = json.load(open(os.path.join(out_dir, "checksums.json"), encoding="utf-8"))
    for n, h in ck["files"].items():
        if C.sha256_file(os.path.join(out_dir, n)) != h:
            raise ValueError(f"{n} changed after freezing (checksum mismatch)")
    return read_jsonl(os.path.join(out_dir, "inputs_dev.jsonl")), read_jsonl(
        os.path.join(out_dir, "inputs_final.jsonl")), ck


# ------------------------------------------------------------------------------------------------ lexicon
_TOKEN = re.compile(r"[஀-௿]+")


def build_lexicon(train_csv: str, error_free_train_csv: str | None = None, min_count=1) -> tuple:
    """Words of the CORRECT sentences of the TamilSpell TRAINING split only (decision D7). A support signal for
    validators: absence never rejects a word."""
    cnt = collections.Counter()
    n = 0
    with open(train_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cnt.update(_TOKEN.findall(T.normalize(r["correct_sentence"])))
            n += 1
    if error_free_train_csv:
        with open(error_free_train_csv, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                cnt.update(_TOKEN.findall(T.normalize(r["text"])))
                n += 1
    words = sorted(w for w, c in cnt.items() if c >= min_count)
    return words, {"rows": n, "types": len(words), "tokens": sum(cnt.values()), "min_count": min_count,
                   "source": "TamilSpell train split, correct sentences + error-free train subset"}


def save_lexicon(words: list, path: str):
    with gzip.open(path, "wt", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(words) + "\n")


def load_lexicon(path: str) -> frozenset:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return frozenset(l.strip() for l in f if l.strip())
