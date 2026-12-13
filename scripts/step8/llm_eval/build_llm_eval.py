"""Build the NEW Phase 8 evaluation inputs locally (CPU, no model): a stratified TamilSpell TEST-split sample
(final evaluation only; approved under decision D3) and the AI-drafted learner sentences; plus the training-split
word list (decision D7). The frozen Phase 7 queries are merged in llm.ipynb §7 from their verified Drive copies.

    python scripts/step8/llm_eval/build_llm_eval.py            -> dataset/llm_eval/v1/ (refuses to overwrite)

Outputs: inputs_new_draft.jsonl, review_new_inputs.csv (UTF-8 BOM; opens in Excel), build_summary.json,
lexicon_train_v1.txt.gz, lexicon_summary.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "step8"), str(ROOT / "scripts" / "step7"), str(ROOT / "scripts" / "step6")]

from mozhi_llm import config as C  # noqa: E402
from mozhi_llm import eval_data as ED  # noqa: E402
from mozhi_llm import prompts as PR  # noqa: E402
from mozhi_llm import tamil_text as T  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from constructed_learner_v1 import ITEMS  # noqa: E402

REVIEW_COLUMNS = ["input_id", "source", "split", "query_type", "text", "reference", "expected_labels",
                  "other_category", "note", "auto_checks", "review_status", "corrected_text", "corrected_reference",
                  "corrected_labels", "reviewer", "review_comment"]


def label_check(x: dict) -> str:
    """Do the expected labels fit the edits between text and reference (tamil_text.edit_types)?"""
    if not x["expected_labels"]:
        return "ok" if x["text"] == x["reference"] or x["expected_categories"] == [C.OTHER] else "MISMATCH"
    plaus = set()
    for e in T.word_edits(x["text"], x["reference"]):
        plaus |= T.edit_types(e.orig_text, e.corr_text)
    miss = [l for l in x["expected_labels"] if l not in plaus]
    return "ok" if not miss else f"labels {miss} not typical for the edit"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dataset/llm_eval/v1")
    ap.add_argument("--test", default="dataset/splits/tamilspell_v1/test.csv")
    ap.add_argument("--error-free-test", default="dataset/subsets/tamilspell_v1/error_free_test.csv")
    ap.add_argument("--train", default="dataset/splits/tamilspell_v1/train.csv")
    ap.add_argument("--error-free-train", default="dataset/subsets/tamilspell_v1/error_free_train.csv")
    ap.add_argument("--rag-draft", default="dataset/rag_eval/v1/queries_all_draft.jsonl")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    j = lambda p: str(ROOT / p)  # noqa: E731
    out = j(a.out)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "inputs_new_draft.jsonl")) and not a.overwrite:
        sys.exit(f"{out}/inputs_new_draft.jsonl exists: pass --overwrite to rebuild the draft")
    if os.path.exists(os.path.join(out, "checksums.json")):
        sys.exit("the Phase 8 evaluation set is frozen: refusing to rebuild")

    t0 = time.time()
    sample, shortfall = ED.sample_test(j(a.test), j(a.error_free_test))
    items = [ED.test_item(k, r, n) for n, (k, r) in enumerate(sample, 1)]
    items += [ED.constructed_item(c) for c in ITEMS]

    # leakage: against KB example strings, the Phase 7 queries and the prompt example
    from mozhi_rag import config as RC
    from mozhi_rag import eval_queries as EQ
    from mozhi_rag import knowledge_loader as KL
    kb = KL.load_kb(j("knowledge_base/v1.2"), RC.KB_SHA256, log=lambda *x: None)
    qs = [{"query_id": x["input_id"], "source": x["source"], "text": x["text"], "corrected_text": x["reference"]}
          for x in items]
    leak = {(r["query_id"], r["field"]): r for r in EQ.leakage_check(qs, KL.kb_example_strings(kb))}
    rag = [json.loads(l) for l in open(j(a.rag_draft), encoding="utf-8")]
    rag_texts = {T.normalize(q[f]) for q in rag for f in ("text", "corrected_text")}
    rag_grams = [(q["query_id"], EQ._grams(T.normalize(q["text"]))) for q in rag]
    prompt_ex = {T.normalize(json.loads(PR.EXAMPLE)["sentence"])}
    rows, flags = [], {}
    for x in items:
        f = []
        lc = label_check(x)
        if lc != "ok":
            f.append(lc)
        for fld in ("text", "corrected_text"):
            r = leak.get((x["input_id"], fld))
            if r and r["flag"]:
                f.append(f"KB-{r['flag']}({fld}: {r['closest_kb'] or r['exact']})")
        if x["text"] in rag_texts:
            f.append("identical to a Phase 7 query")
        g = EQ._grams(x["text"])
        best = max(((len(g & h) / len(g | h), qid) for qid, h in rag_grams), default=(0, None))
        if best[0] >= 0.6:
            f.append(f"similar to Phase 7 {best[1]} (jaccard {best[0]:.2f})")
        if x["text"] in prompt_ex or x["reference"] in prompt_ex:
            f.append("equals the prompt example")
        flags[x["input_id"]] = f
        rows.append({"input_id": x["input_id"], "source": x["source"], "split": x["split"],
                     "query_type": x["query_type"], "text": x["text"], "reference": x["reference"],
                     "expected_labels": "|".join(x["expected_labels"]), "other_category": x.get("other_category") or "",
                     "note": x.get("note", ""), "auto_checks": "; ".join(f) or "ok", "review_status": "",
                     "corrected_text": "", "corrected_reference": "", "corrected_labels": "", "reviewer": "",
                     "review_comment": ""})
    hard = {k: v for k, v in flags.items() if any(s.startswith(("KB-exact", "KB-contains", "identical", "equals"))
                                                 for s in v)}
    # A test-split row that contains a KB example phrase would let retrieval show the answer: excluded, recorded.
    excluded = {k: v for k, v in hard.items() if k.startswith("TS")}
    hard = {k: v for k, v in hard.items() if k not in excluded}
    if hard:
        sys.exit(f"leakage in constructed inputs (rewrite them): {hard}")
    items = [x for x in items if x["input_id"] not in excluded]
    rows = [r for r in rows if r["input_id"] not in excluded]
    problems = ED.check_inputs([x for x in items if x["split"] == "dev"], [x for x in items if x["split"] == "final"],
                               prompt_ex)
    if problems:
        sys.exit("input checks failed: " + "; ".join(problems))

    ED.write_jsonl(os.path.join(out, "inputs_new_draft.jsonl"), items)
    with open(os.path.join(out, "review_new_inputs.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REVIEW_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    words, lsum = ED.build_lexicon(j(a.train), j(a.error_free_train))
    ED.save_lexicon(words, os.path.join(out, "lexicon_train_v1.txt.gz"))
    lsum["sha256"] = C.sha256_file(os.path.join(out, "lexicon_train_v1.txt.gz"))
    json.dump(lsum, open(os.path.join(out, "lexicon_summary.json"), "w", encoding="utf-8"), indent=1)

    import collections
    summ = {
        "status": "DRAFT: learner sentences are AI-drafted (Claude, Anthropic) and not yet checked by a person",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "code_version": C.VERSION,
        "n_new": len(items), "by_split_source": dict(collections.Counter(f"{x['split']}/{x['source']}" for x in items)),
        "by_type": dict(collections.Counter(f"{x['source']}/{x['query_type']}" for x in items)),
        "test_sample_plan": ED.TEST_PLAN, "test_sample_shortfall": shortfall,
        "test_excluded_kb_overlap": excluded,
        "test_split_use": "approved by the user for Phase 8 LLM evaluation (decision D3, 2026-12-11): final split "
                          "only, inputs and references only; the Phase 6 classification evaluation is not repeated",
        "auto_check_flags": {k: v for k, v in flags.items() if v},
        "relevance": "draft_heuristic (mozhi_rag.eval_queries.draft_relevance) for new inputs; secondary metric only",
        "source_sha256": {p: C.sha256_file(j(p)) for p in (a.test, a.error_free_test, a.train, a.error_free_train)},
        "lexicon": lsum, "seconds": round(time.time() - t0, 1)}
    json.dump(summ, open(os.path.join(out, "build_summary.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps({k: summ[k] for k in ("n_new", "by_split_source", "test_sample_shortfall")}, ensure_ascii=False))
    print(f"lexicon: {lsum['types']} word types from {lsum['rows']} training sentences")
    print(f"flags: {sum(bool(v) for v in flags.values())} inputs have auto-check notes (see review_new_inputs.csv)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
