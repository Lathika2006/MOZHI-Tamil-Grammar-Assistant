"""MOZHI Phase 2b (Step 4b) - Remove user-approved unreliable records from the standardized TamilSpell data.

Approved by the user on 2026-12-08:
  1. Remove BOTH rows of each of the 405 error_category_id conflict pairs
     (reports/category_id_conflicts_review.csv: first_row_id + second_row_id = 810 rows).
  2. Remove all rows flagged suspected_reversed == 1 (184,347 rows).
  3. Remove the temporary _work/part_*.csv files (keep the .json/.npz checkpoints, global_flags.npz, run.log).

Input (read-only) : dataset/standardized/tamilspell/tamilspell_master_standardized.csv
Backup            : dataset/standardized/tamilspell/backup/tamilspell_master_standardized_backup_20261208.csv
Output            : dataset/standardized/tamilspell/tamilspell_master_cleaned.csv
Reports           : dataset/standardized/tamilspell/reports/cleanup/

The input file is never modified. Existing outputs are never overwritten. row_id values are kept unchanged
(so they stay traceable to the master and Step 3); after deletion they are no longer contiguous.
"""

import csv
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import time
import unicodedata
from collections import Counter

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
csv.field_size_limit(2**31 - 1)

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STD_DIR = os.path.join(BASE, "dataset", "standardized", "tamilspell")
SRC = os.path.join(STD_DIR, "tamilspell_master_standardized.csv")
SRC_SHA = "4dc984661c6d5e13fdae1b3cb9c825d7dba994b671f853bdffffa151bdc3dd8c"  # from reports/checksums.txt
BACKUP = os.path.join(STD_DIR, "backup", "tamilspell_master_standardized_backup_20261208.csv")
OUT = os.path.join(STD_DIR, "tamilspell_master_cleaned.csv")
PAIRS = os.path.join(STD_DIR, "reports", "category_id_conflicts_review.csv")
REP = os.path.join(STD_DIR, "reports", "cleanup")
WORK = os.path.join(STD_DIR, "_work")
LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
STATUS_ORDER = ["INVALID_LABEL", "EMPTY_TEXT", "LABEL_CONFLICT", "IDENTICAL_PAIR", "EXACT_DUPLICATE", "OK"]
EXPECTED_PAIR_ROWS, EXPECTED_REVERSED = 810, 184347
RE_WS_BAD = re.compile(r"[^\S ]|  |^\s|\s$")


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(16 << 20), b""):
            h.update(b)
    return h.hexdigest()


def step_backup():
    if os.path.exists(BACKUP):
        log("Backup exists - verifying instead of recreating")
    else:
        os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
        shutil.copyfile(SRC, BACKUP + ".tmp")
        os.replace(BACKUP + ".tmp", BACKUP)
    b = sha256(BACKUP)
    if b != SRC_SHA:
        raise RuntimeError(f"Backup checksum mismatch: {b}")
    log(f"Backup verified (SHA-256 {b[:16]}...) -> {BACKUP}")
    return b


def step_filter(pair_ids):
    if os.path.exists(OUT):
        log("Cleaned output exists - not overwriting, skipping filter step")
        return None
    os.makedirs(REP, exist_ok=True)
    deleted = Counter()
    n_in = n_out = 0
    with open(SRC, encoding="utf-8", newline="") as fi, \
         open(OUT + ".tmp", "w", encoding="utf-8", newline="") as fo, \
         open(os.path.join(REP, "deleted_records_log.csv.tmp"), "w", encoding="utf-8", newline="") as fl:
        r = csv.reader(fi)
        w = csv.writer(fo, lineterminator="\n")
        wl = csv.writer(fl, lineterminator="\n")
        header = next(r)
        ix = {c: i for i, c in enumerate(header)}
        w.writerow(header)
        wl.writerow(["row_id", "deletion_reason", "record_status", "source_subset", "annotation",
                     "error_category_id", "incorrect_sentence", "correct_sentence"])
        for row in r:
            n_in += 1
            rid = int(row[ix["row_id"]])
            reason = None
            if rid in pair_ids:
                reason = "CATEGORY_ID_CONFLICT_PAIR"
            elif row[ix["suspected_reversed"]] == "1":
                reason = "SUSPECTED_REVERSED"
            if reason:
                deleted[(reason, row[ix["record_status"]])] += 1
                wl.writerow([rid, reason, row[ix["record_status"]], row[ix["source_subset"]], row[ix["annotation"]],
                             row[ix["error_category_id"]], row[ix["incorrect_sentence"]], row[ix["correct_sentence"]]])
            else:
                w.writerow(row)
                n_out += 1
    os.replace(os.path.join(REP, "deleted_records_log.csv.tmp"), os.path.join(REP, "deleted_records_log.csv"))
    os.replace(OUT + ".tmp", OUT)
    log(f"Filter complete: input={n_in:,} kept={n_out:,} deleted={sum(deleted.values()):,}")
    return deleted


def step_validate(pair_ids):
    import pandas as pd
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, "PASS" if ok else "FAIL", str(detail)))
        log(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

    dtypes = {c: "string" for c in ["source_subset", "incorrect_sentence", "correct_sentence", "annotation", "record_status"]}
    dtypes.update({c: "int64" for c in ["row_id", "error_category_id", "duplicate_of_row_id"]})
    int8 = LABELS + ["text_modified", "is_identical_pair", "is_exact_duplicate", "label_conflict_group", "suspected_reversed"]
    dtypes.update({c: "int8" for c in int8})
    # deleted-log ids
    dl = pd.read_csv(os.path.join(REP, "deleted_records_log.csv"), usecols=["row_id", "deletion_reason"], encoding="utf-8")
    del_ids = np.sort(dl.row_id.to_numpy())
    reasons = dl.deletion_reason.value_counts().to_dict()

    # lockstep: every kept row must equal the corresponding source row byte-for-byte
    V = Counter()
    status, lab = Counter(), {s: np.zeros(8, dtype=np.int64) for s in STATUS_ORDER}
    ann, subset = Counter(), Counter()
    kept_ids = []
    src = csv.reader(open(SRC, encoding="utf-8", newline=""))
    hdr = next(src)
    cl = csv.reader(open(OUT, encoding="utf-8", newline=""))
    check("Cleaned header identical to standardized header", next(cl) == hdr, f"{len(hdr)} columns")
    del_set = set(int(x) for x in del_ids)
    for srow in src:
        if int(srow[0]) in del_set:
            continue
        crow = next(cl, None)
        if crow != srow:
            V["kept_row_mismatch"] += 1
    V["cleaned_extra_rows"] = sum(1 for _ in cl)
    prev = -1
    for ch in pd.read_csv(OUT, dtype=dtypes, chunksize=250_000, encoding="utf-8", keep_default_na=False, na_values=[]):
        V["rows"] += len(ch)
        rid = ch.row_id.to_numpy()
        kept_ids.append(rid)
        V["row_id_not_increasing"] += int((np.diff(np.concatenate([[prev], rid])) <= 0).sum())
        prev = rid[-1]
        V["nan"] += int(ch.isna().sum().sum())
        for c in ["incorrect_sentence", "correct_sentence", "annotation", "record_status"]:
            V["empty"] += int((ch[c] == "").sum())
        V["suspected_reversed_remaining"] += int(ch.suspected_reversed.sum())
        for c in ("incorrect_sentence", "correct_sentence"):
            for t in ch[c].tolist():
                if not unicodedata.is_normalized("NFC", t): V["non_nfc"] += 1
                if RE_WS_BAD.search(t): V["bad_ws"] += 1
                V[f"u200b.{c}"] += t.count("​")
        labs = ch[LABELS].to_numpy()
        for s, grp in ch.groupby("record_status"):
            status[s] += len(grp)
            lab[s] += grp[LABELS].to_numpy().sum(axis=0)
        ann.update(ch.annotation.value_counts().to_dict())
        subset.update(ch.source_subset.value_counts().to_dict())
        V["zero_label"] += int((labs.sum(axis=1) == 0).sum())
    kept = np.concatenate(kept_ids)
    N_src = 9796186
    check("Cleaned file re-opened with pandas", V["rows"] > 0, f"{V['rows']:,} rows")
    check("kept + deleted == standardized rows", V["rows"] + len(del_ids) == N_src,
          f"{V['rows']:,} + {len(del_ids):,} = {V['rows'] + len(del_ids):,}")
    check("Deleted: category-id conflict pair rows == 810", reasons.get("CATEGORY_ID_CONFLICT_PAIR", 0) == EXPECTED_PAIR_ROWS,
          reasons.get("CATEGORY_ID_CONFLICT_PAIR", 0))
    check("Deleted: suspected_reversed rows == 184,347", reasons.get("SUSPECTED_REVERSED", 0) == EXPECTED_REVERSED,
          reasons.get("SUSPECTED_REVERSED", 0))
    check("No deleted row_id present in cleaned file", len(np.intersect1d(kept, del_ids)) == 0)
    check("No conflict-pair row_id present in cleaned file", len(np.intersect1d(kept, np.array(sorted(pair_ids)))) == 0)
    check("No suspected_reversed rows remain", V["suspected_reversed_remaining"] == 0)
    check("Every kept row identical to its standardized source row", V["kept_row_mismatch"] == 0 and V["cleaned_extra_rows"] == 0,
          f"mismatch={V['kept_row_mismatch']} extra={V['cleaned_extra_rows']}")
    check("row_id unique and strictly increasing (original IDs retained)", V["row_id_not_increasing"] == 0)
    check("No missing (NaN) values", V["nan"] == 0)
    check("No empty text / annotation / status", V["empty"] == 0)
    check("All text NFC", V["non_nfc"] == 0)
    check("No leading/trailing/repeated/non-space whitespace", V["bad_ws"] == 0)
    check("No zero-label rows", V["zero_label"] == 0)
    check("Standardized source unchanged (SHA-256)", sha256(SRC) == SRC_SHA)
    return checks, V, status, lab, ann, subset, reasons


def write_csv(name, header, rows):
    p = os.path.join(REP, name)
    with open(p + ".tmp", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    os.replace(p + ".tmp", p)


def main():
    t0 = time.time()
    if os.path.exists(os.path.join(REP, "cleanup_summary.json")):
        log("cleanup_summary.json exists - cleanup already completed; nothing to do")
        return
    if sha256(SRC) != SRC_SHA:
        raise RuntimeError("Standardized input does not match its recorded checksum - aborting")
    with open(PAIRS, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        pair_ids = set()
        for row in r:
            pair_ids.add(int(row["first_row_id"]))
            pair_ids.add(int(row["second_row_id"]))
    if len(pair_ids) != EXPECTED_PAIR_ROWS:
        raise RuntimeError(f"Expected {EXPECTED_PAIR_ROWS} pair row_ids, got {len(pair_ids)}")
    backup_sha = step_backup()
    deleted = step_filter(pair_ids)
    checks, V, status, lab, ann, subset, reasons = step_validate(pair_ids)
    n_fail = sum(c[1] == "FAIL" for c in checks)
    write_csv("validation_checks.csv", ["check", "result", "detail"], checks)
    if deleted is not None:
        write_csv("deletion_summary.csv", ["deletion_reason", "record_status_before", "rows"],
                  [(a, b, n) for (a, b), n in sorted(deleted.items())])
    write_csv("record_status_after_cleanup.csv", ["record_status", "rows"], [(s, status[s]) for s in STATUS_ORDER])
    tot = sum(lab.values())
    write_csv("class_distribution_after_cleanup.csv", ["label", "positives_all", "prevalence_pct"] + [f"positives_{s}" for s in STATUS_ORDER],
              [[l, int(tot[j]), f"{100 * tot[j] / V['rows']:.4f}"] + [int(lab[s][j]) for s in STATUS_ORDER] for j, l in enumerate(LABELS)])
    write_csv("annotation_distribution_after_cleanup.csv", ["annotation", "rows"], ann.most_common())
    write_csv("source_subset_after_cleanup.csv", ["source_subset", "rows"], subset.most_common())
    out_sha = sha256(OUT)
    with open(os.path.join(REP, "checksums.txt"), "w", encoding="utf-8") as f:
        f.write("# MOZHI Step 4b checksums (SHA-256)\n")
        f.write(f"INPUT  | {SRC_SHA} | {os.path.getsize(SRC)} | dataset/standardized/tamilspell/tamilspell_master_standardized.csv\n")
        f.write(f"BACKUP | {backup_sha} | {os.path.getsize(BACKUP)} | dataset/standardized/tamilspell/backup/{os.path.basename(BACKUP)}\n")
        f.write(f"OUTPUT | {out_sha} | {os.path.getsize(OUT)} | dataset/standardized/tamilspell/tamilspell_master_cleaned.csv\n")
    removed = []
    if n_fail == 0:
        for p in sorted(glob.glob(os.path.join(WORK, "part_*.csv"))):
            removed.append((os.path.basename(p), os.path.getsize(p)))
            os.remove(p)
        log(f"Removed {len(removed)} temporary part CSVs ({sum(s for _, s in removed) / 2**30:.2f} GiB); checkpoints kept")
    else:
        log("Validation failures - temporary part files NOT removed")
    write_csv("removed_temporary_files.csv", ["file", "bytes"], removed)
    json.dump({"rows_kept": V["rows"], "rows_deleted": int(sum(reasons.values())), "deleted_by_reason": reasons,
               "status_after": dict(status), "checks_failed": [c for c in checks if c[1] == "FAIL"],
               "output_sha256": out_sha, "output_bytes": os.path.getsize(OUT),
               "u200b_chars": {k: v for k, v in V.items() if k.startswith("u200b")},
               "temporary_files_removed": len(removed), "temporary_bytes_freed": sum(s for _, s in removed)},
              open(os.path.join(REP, "cleanup_summary.json"), "w", encoding="utf-8"), indent=1)
    log(f"ALL DONE in {(time.time() - t0) / 60:.1f} min; failures={n_fail}")


if __name__ == "__main__":
    main()
