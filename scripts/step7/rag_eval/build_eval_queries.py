"""Build the DRAFT Phase 7 retrieval-evaluation query set and the annotation review package.

Reads only the TamilSpell VALIDATION split (never test) and KB v1.2. Writes dataset/rag_eval/v1/:
  queries_all_draft.jsonl     every query with draft annotations and its dev/final split
  annotation_review.csv       one row per query for human review (UTF-8 with BOM, opens in Excel)
  annotation_guidelines.md    how to review
  leakage_report.csv          overlap of every query with every KB example string
  build_summary.json          counts, seed, fingerprints, shortfalls
Nothing is frozen here. Freezing (queries_dev/final.jsonl + checksums.json) happens in rag.ipynb Section 15 only after
the review CSV is complete. Refuses to run if the set is already frozen.

    python scripts/step7/rag_eval/build_eval_queries.py            (from the project root)
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from mozhi_rag import config as C  # noqa: E402
from mozhi_rag import eval_queries as EQ  # noqa: E402
from mozhi_rag import knowledge_loader as KL  # noqa: E402
import constructed_v1 as CV  # noqa: E402

GUIDELINES = """# MOZHI Phase 7 - annotation review guidelines (evaluation queries v1)

**Status: DRAFT. Every annotation in `annotation_review.csv` was drafted automatically (validation rows: rule-pattern
heuristics in `mozhi_rag/eval_queries.py`; constructed rows: AI-written in `rag_eval/constructed_v1.py`). None of it
is expert-validated.** The final retrieval evaluation (rag.ipynb Section 22) cannot run until every row is reviewed
and the set is frozen (Section 15).

## What a row is
One query = one Tamil sentence that MOZHI's retriever will receive. `relevant_rule_ids` lists the KB v1.2 rules that a
correct explanation should cite, each with a grade:

* `2` - the rule **directly explains** this error (or, for a valid-alternative row, explains why the form is correct);
* `1` - related background a teacher might also show (the general sandhi entry, the label's taxonomy card, a neighbouring rule).

Format: `MZ-VA-002:2; MZ-SN-004:1` (semicolon-separated, any order). Only eligible KB v1.2 rule IDs are accepted;
MZ-NW-002, MZ-NW-004 and MZ-WG-005 are excluded from retrieval and must not be used.

## Query types
| type | meaning | needs relevant rules? |
|---|---|---|
| single | one of the 8 TamilSpell labels | yes |
| multi | two or more errors | yes (all errors) |
| context_dependent | real-word error or sandhi decision that needs sentence context | yes |
| out_of_label | grammar error outside the 8 classifier labels (agreement, case, tense, marapu, colloquial) | yes |
| valid_alternative | a correct, accepted form that a naive checker might flag | yes (the rule that licenses it) |
| error_free | no error | **no** - leave `relevant_rule_ids` empty |

## How to review a row
1. Read `tamil_sentence` and `corrected_sentence`. If the correction itself is wrong or the sentence is unnatural,
   set `review_status = rejected` and say why in `reviewer_comments` (or fix it via `corrected` + comment).
2. Check `expected_error_categories` (TamilSpell labels, `|`-separated). For validation rows these come from the
   dataset and should normally not change; out-of-label, valid-alternative and error-free rows have none.
3. Check `relevant_rule_ids` against the KB v1.2 PDF/Markdown. `annotation_justification` says why each rule was
   proposed; `annotation_flags` marks drafts the heuristics were unsure about - review those first.
4. Fill `review_status`:
   * `approved` - the draft is right as it stands;
   * `corrected` - write the full corrected list in `corrected_relevant_rule_ids` and/or the full corrected labels in
     `corrected_expected_error_categories` (use `NONE` for no label), and a short `reviewer_comments`;
   * `rejected` - drop the query from the evaluation (give the reason).
5. Put your name or initials in `reviewer` for every row. Do not edit `query_id`, `tamil_sentence`, `split`.

Rules of thumb: grade 2 should usually be 1-3 rules; prefer the most specific rule (e.g. MZ-VA-002 for a missing ப்
after the dative -கு, not only the general MZ-SN-004). For SE_VD drafts many rows fall back to generic candidates
(VD-001/004/008/010 at grade 1) - pick the one that actually applies and raise it to 2. Remember the label semantics
verified in v1.2: SE_VA = the correction **adds** the vallina mei, SE_VD = the correction **deletes** it, NWE_* labels
name the **corruption** applied to the correct word.

## Reviewer independence
State in `reviewer_comments` of the first row whether the reviewer is a Tamil teacher / linguist, a fluent speaker,
or the project author. The report will describe the annotations exactly as reviewed (e.g. "reviewed by the author, a
fluent speaker"), never as expert-validated unless an expert reviewed them.

## After review
Upload the completed `annotation_review.csv` to `MyDrive/MOZHI/data/rag_eval/v1/` (same name) and run rag.ipynb
Section 15 with `APPROVALS.annotations_approved = True`. Section 15 validates every row, then freezes
`queries_dev.jsonl`, `queries_final.jsonl` and `checksums.json`; after that the set cannot be overwritten.
"""


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".", help="project root")
    ap.add_argument("--out", default="dataset/rag_eval/v1")
    ap.add_argument("--kb", default="knowledge_base/v1.2")
    ap.add_argument("--validation", default="dataset/splits/tamilspell_v1/validation.csv")
    ap.add_argument("--error-free", default="dataset/subsets/tamilspell_v1/error_free_validation.csv")
    ap.add_argument("--overwrite-draft", action="store_true", help="replace an existing (unfrozen) draft")
    a = ap.parse_args(argv)
    j = lambda p: os.path.join(a.root, p)  # noqa: E731
    out = j(a.out)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "checksums.json")):
        sys.exit(f"{out} is frozen (checksums.json exists): refusing to rebuild the draft")
    if os.path.exists(os.path.join(out, "annotation_review.csv")) and not a.overwrite_draft:
        sys.exit("a draft already exists (it may contain review work): pass --overwrite-draft to replace it")

    kb = KL.load_kb(j(a.kb), C.KB_SHA256, log=lambda *x: None)
    KL.validate_kb(kb)
    eligible = {e.rule_id for e in kb.eligible()}

    val, shortfall = EQ.sample_validation(j(a.validation), j(a.error_free))
    for q in val:
        EQ.annotate_validation(q)
        q["draft_by"] = "rule-pattern heuristic draft (eval_queries.py), pending human review"
    con = CV.constructed_queries()
    bad = [(q["text"], r) for q in con for r in q["relevance"] if r not in eligible]
    bad += [(q["text"], r) for q in val for r in q["relevance"] if r not in eligible]
    if bad:
        sys.exit(f"relevance uses unknown/ineligible rules: {bad[:10]}")
    for i, q in enumerate(val, 1):
        q["query_id"] = f"QV{i:03d}"
    for i, q in enumerate(con, 1):
        q["query_id"] = f"QC{i:03d}"
    queries = val + con
    assert len({q["query_id"] for q in queries}) == len(queries)

    leak = EQ.leakage_check(queries, KL.kb_example_strings(kb))
    hard = [r for r in leak if r["flag"] in ("exact", "contains_kb_phrase") and r["source"] == CV.VERSION]
    if hard:
        for r in hard:
            print("LEAK", r)
        sys.exit(f"{len(hard)} constructed queries copy KB example text: rewrite them")
    flagged = {r["query_id"] for r in leak if r["flag"]}
    for q in queries:
        if q["query_id"] in flagged:
            q.setdefault("annotation_flags", []).append("KB-overlap: see leakage_report.csv")

    EQ.split_dev_final(queries)
    for q in queries:
        q["kb_version"], q["eval_set"] = C.KB_VERSION, "rag_eval_v1"

    EQ.write_jsonl(os.path.join(out, "queries_all_draft.jsonl"), queries)
    EQ.write_review_csv(queries, os.path.join(out, "annotation_review.csv"))
    with open(os.path.join(out, "annotation_guidelines.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(GUIDELINES)
    with open(os.path.join(out, "leakage_report.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(leak[0]))
        w.writeheader()
        w.writerows(leak)

    cnt = collections.Counter((q["query_type"], q["split"]) for q in queries)
    lab = collections.Counter(l for q in queries for l in q["expected_labels"])
    summary = {
        "eval_set": "rag_eval_v1", "status": "DRAFT - annotations pending human review", "kb_version": C.KB_VERSION,
        "seed": C.SEED, "code_version": C.VERSION, "n_queries": len(queries),
        "by_source": dict(collections.Counter(q["source"] for q in queries)),
        "by_type_split": {f"{t}/{s}": n for (t, s), n in sorted(cnt.items())},
        "by_split": dict(collections.Counter(q["split"] for q in queries)),
        "groups": {s: len({q["group_id"] for q in queries if q["split"] == s}) for s in ("dev", "final")},
        "label_occurrences": dict(sorted(lab.items())),
        "validation_shortfall": shortfall,
        "leakage": {"exact": sum(r["flag"] == "exact" for r in leak),
                    "contains_kb_phrase": sum(r["flag"] == "contains_kb_phrase" for r in leak),
                    "similar": sum(r["flag"] == "similar" for r in leak), "threshold_jaccard5": 0.6,
                    "constructed_hard_leaks": 0},
        "flagged_for_review": sum(bool(q.get("annotation_flags")) for q in queries),
        "rules_with_grade2": len({r for q in queries for r, g in q["relevance"].items() if g == 2}),
        "draft_fingerprint": C.fingerprint([(q["query_id"], q["text"], q["split"], q["relevance"]) for q in queries])[:16],
        "source_files": {"validation": a.validation, "error_free": a.error_free, "test_split_read": False},
    }
    with open(os.path.join(out, "build_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
