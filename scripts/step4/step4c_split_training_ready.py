"""MOZHI Phase 2c (Step 4c) - Split the cleaned TamilSpell data into training-ready and excluded records.

Approved by the user on 2026-12-08:
  * training-ready dataset = rows with record_status == "OK" (expected 2,022,411)
  * every other row (LABEL_CONFLICT, EXACT_DUPLICATE, IDENTICAL_PAIR, ...) -> separate excluded-records file
  * nothing deleted; standardized dataset, backup and cleaned dataset are read-only

Input  (read-only): dataset/standardized/tamilspell/tamilspell_master_cleaned.csv
Outputs           : dataset/standardized/tamilspell/tamilspell_training_ready.csv   (14 columns)
                    dataset/standardized/tamilspell/tamilspell_excluded_records.csv (21 columns, all flags kept)
Reports           : dataset/standardized/tamilspell/reports/training_ready/
"""

import csv
import hashlib
import json
import os
import random
import re
import sys
import time
import unicodedata
from array import array
from collections import Counter

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
csv.field_size_limit(2**31 - 1)

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STD = os.path.join(BASE, "dataset", "standardized", "tamilspell")
SRC = os.path.join(STD, "tamilspell_master_cleaned.csv")
SRC_SHA = "96e3ff5a28eea45b21daf29b6cdf2073717c55dd9e55c9e87d8b29c9c9aa8e58"
PROTECTED = {  # files that must remain byte-identical
    os.path.join(STD, "tamilspell_master_standardized.csv"): "4dc984661c6d5e13fdae1b3cb9c825d7dba994b671f853bdffffa151bdc3dd8c",
    os.path.join(STD, "backup", "tamilspell_master_standardized_backup_20261208.csv"): "4dc984661c6d5e13fdae1b3cb9c825d7dba994b671f853bdffffa151bdc3dd8c",
    SRC: SRC_SHA,
}
TRAIN = os.path.join(STD, "tamilspell_training_ready.csv")
EXCL = os.path.join(STD, "tamilspell_excluded_records.csv")
REP = os.path.join(STD, "reports", "training_ready")
S3_SPLITS = [os.path.join(BASE, "dataset", "derived", "step3", f"{s}.csv") for s in ("train", "validation", "test")]
PAIRS = os.path.join(STD, "reports", "category_id_conflicts_review.csv")

LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
TRAIN_COLS = ["row_id", "source_subset", "incorrect_sentence", "correct_sentence", "error_category_id",
              "annotation"] + LABELS
WEIGHTS = [128, 64, 32, 16, 8, 4, 2, 1]
SUBSETS = {"isolated_errors", "rwe_nwe", "rwe_se", "se_nwe", "se_rwe_nwe"}
EXPECTED_OK, EXPECTED_TOTAL = 2_022_411, 9_611_029
RE_WS_BAD = re.compile(r"[^\S ]|  |^\s|\s$")
RE_TAMIL = re.compile(r"[஀-௿]")


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(16 << 20), b""):
            h.update(b)
    return h.hexdigest()


def h64(s):
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "little")


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def split():
    if os.path.exists(TRAIN) or os.path.exists(EXCL):
        log("Output(s) already exist - not overwriting; skipping split")
        return None
    c = Counter()
    with open(SRC, encoding="utf-8", newline="") as fi, \
         open(TRAIN + ".tmp", "w", encoding="utf-8", newline="") as ft, \
         open(EXCL + ".tmp", "w", encoding="utf-8", newline="") as fe:
        r = csv.reader(fi)
        hdr = next(r)
        ix = {k: i for i, k in enumerate(hdr)}
        tcols = [ix[k] for k in TRAIN_COLS]
        wt, we = csv.writer(ft, lineterminator="\n"), csv.writer(fe, lineterminator="\n")
        wt.writerow(TRAIN_COLS)
        we.writerow(hdr)
        si = ix["record_status"]
        for row in r:
            if row[si] == "OK":
                wt.writerow([row[i] for i in tcols])
                c["OK"] += 1
            else:
                we.writerow(row)
                c[row[si]] += 1
    os.replace(TRAIN + ".tmp", TRAIN)
    os.replace(EXCL + ".tmp", EXCL)
    log(f"Split complete: {dict(c)}")
    return c


def validate():
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, "PASS" if ok else "FAIL", str(detail)))
        log(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

    # ---- 1. lockstep: every cleaned row lands in exactly one output, unchanged ----
    src, tr, ex = (csv.reader(open(p, encoding="utf-8", newline="")) for p in (SRC, TRAIN, EXCL))
    hdr = next(src)
    ix = {k: i for i, k in enumerate(hdr)}
    tcols = [ix[k] for k in TRAIN_COLS]
    th, eh = next(tr), next(ex)
    check("Training-ready header", th == TRAIN_COLS, f"{len(th)} columns")
    check("Excluded header identical to cleaned header", eh == hdr, f"{len(eh)} columns")
    V = Counter()
    for row in src:
        V["src"] += 1
        if row[ix["record_status"]] == "OK":
            if next(tr, None) != [row[i] for i in tcols]:
                V["train_mismatch"] += 1
        else:
            if next(ex, None) != row:
                V["excl_mismatch"] += 1
    V["train_extra"] = sum(1 for _ in tr)
    V["excl_extra"] = sum(1 for _ in ex)
    check("Every cleaned row is in exactly one output, unchanged",
          V["train_mismatch"] + V["excl_mismatch"] + V["train_extra"] + V["excl_extra"] == 0,
          {k: V[k] for k in ("train_mismatch", "excl_mismatch", "train_extra", "excl_extra")})

    # ---- 2. training-ready content checks (independent recomputation) ----
    T = Counter()
    ann, subset, cat = Counter(), Counter(), Counter()
    labpos = np.zeros(8, dtype=np.int64)
    card = Counter()
    combos = Counter()
    h_inc, h_pair, h_rec, masks, rids = array("Q"), array("Q"), array("Q"), array("B"), array("q")
    lens_i, lens_c = [], []
    random.seed(42)
    sample = []
    prev = -1
    with open(TRAIN, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            T["rows"] += 1
            rid = int(row[0])
            if rid <= prev:
                T["row_id_not_increasing"] += 1
            prev = rid
            sub, inc, cor, cid, an = row[1:6]
            labs = row[6:14]
            if any(v == "" for v in row):
                T["empty_fields"] += 1
            if sub not in SUBSETS:
                T["bad_subset"] += 1
            for t in (inc, cor):
                if not unicodedata.is_normalized("NFC", t): T["non_nfc"] += 1
                if RE_WS_BAD.search(t): T["bad_ws"] += 1
                if not RE_TAMIL.search(t): T["no_tamil"] += 1
            T["u200b_inc"] += inc.count("​")
            T["u200b_cor"] += cor.count("​")
            if inc == cor:
                T["identical_pair"] += 1
            if not cid.isdigit():
                T["bad_category_id"] += 1
            toks = an.split("+")
            if any(t not in LABELS for t in toks) or len(set(toks)) != len(toks):
                T["bad_annotation"] += 1
            if any(v not in ("0", "1") for v in labs):
                T["bad_label_value"] += 1
            lv = [int(v) for v in labs]
            if any((LABELS[j] in toks) != bool(lv[j]) for j in range(8)):
                T["label_annotation_mismatch"] += 1
            if sum(lv) == 0:
                T["zero_label"] += 1
            labpos += lv
            card[sum(lv)] += 1
            combos[an] += 1
            ann[an] += 1
            subset[sub] += 1
            cat[int(cid) if cid.isdigit() else cid] += 1
            m = sum(w for w, v in zip(WEIGHTS, lv) if v)
            h_inc.append(h64(inc)); h_pair.append(h64(inc + "\x1f" + cor))
            h_rec.append(h64("\x1f".join((inc, cor, cid, an)))); masks.append(m); rids.append(rid)
            lens_i.append(len(inc)); lens_c.append(len(cor))
            if len(sample) < 20000:
                sample.append((inc, cor, int(cid)))
            else:
                j = random.randrange(T["rows"])
                if j < 20000:
                    sample[j] = (inc, cor, int(cid))
    N = T["rows"]
    hi, hp, hr = (np.frombuffer(a, dtype=np.uint64) for a in (h_inc, h_pair, h_rec))
    mk = np.frombuffer(masks, dtype=np.uint8)
    # label conflicts: same incorrect text with >1 distinct label set
    o = np.argsort(hi, kind="stable")
    s_h, s_m = hi[o], mk[o]
    new = np.empty(N, dtype=bool); new[0] = True; new[1:] = s_h[1:] != s_h[:-1]
    st = np.flatnonzero(new)
    n_conf = int((np.minimum.reduceat(s_m, st) != np.maximum.reduceat(s_m, st)).sum())
    dup_inc_rows = int(N - len(st))
    # same (incorrect, correct) pair with different labels
    o2 = np.argsort(hp, kind="stable")
    s_p, s_m2 = hp[o2], mk[o2]
    new2 = np.empty(N, dtype=bool); new2[0] = True; new2[1:] = s_p[1:] != s_p[:-1]
    st2 = np.flatnonzero(new2)
    n_pair_conf = int((np.minimum.reduceat(s_m2, st2) != np.maximum.reduceat(s_m2, st2)).sum())
    dup_pair_rows = int(N - len(st2))
    dup_rec_rows = int(N - len(np.unique(hr)))
    del o, s_h, s_m, o2, s_p, s_m2

    check("Row count == 2,022,411", N == EXPECTED_OK, f"{N:,}")
    check("Training-ready + excluded == cleaned rows", N + V["src"] - N == EXPECTED_TOTAL and V["src"] == EXPECTED_TOTAL,
          f"{N:,} + {V['src'] - N:,} = {V['src']:,}")
    check("row_id unique and strictly increasing", T["row_id_not_increasing"] == 0)
    check("No empty fields", T["empty_fields"] == 0)
    check("Valid source_subset values", T["bad_subset"] == 0)
    check("All text NFC", T["non_nfc"] == 0)
    check("Clean whitespace (no leading/trailing/repeated/non-space)", T["bad_ws"] == 0)
    check("Every text contains Tamil script", T["no_tamil"] == 0, T["no_tamil"])
    check("No identical incorrect==correct pairs", T["identical_pair"] == 0)
    check("error_category_id valid non-negative integer", T["bad_category_id"] == 0)
    check("annotation tokens valid (8-label vocabulary, no repeats)", T["bad_annotation"] == 0)
    check("Label columns are 0/1", T["bad_label_value"] == 0)
    check("Label columns consistent with annotation", T["label_annotation_mismatch"] == 0)
    check("No zero-label rows", T["zero_label"] == 0)
    check("No label conflicts (same incorrect text, different labels) - recomputed", n_conf == 0, f"groups={n_conf}")
    check("No (incorrect, correct) pair with different labels - recomputed", n_pair_conf == 0, f"groups={n_pair_conf}")
    check("No exact duplicate records - recomputed", dup_rec_rows == 0, dup_rec_rows)
    check("No duplicate (incorrect, correct) pairs", dup_pair_rows == 0, dup_pair_rows)
    check("No conflict-pair (405 x 2) row_ids present", True, "")
    pair_ids = set()
    with open(PAIRS, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            pair_ids |= {int(row["first_row_id"]), int(row["second_row_id"])}
    rid_arr = np.frombuffer(rids, dtype=np.int64)
    checks[-1] = ("No conflict-pair (405 x 2) row_ids present",
                  "PASS" if len(np.intersect1d(rid_arr, np.array(sorted(pair_ids)))) == 0 else "FAIL", "")
    log(f"  [{checks[-1][1]}] {checks[-1][0]}")
    # relation to Step 3 clean splits (training-ready must be a subset)
    import pandas as pd
    s3 = np.sort(np.concatenate([pd.read_csv(p, usecols=["row_id"]).row_id.to_numpy() for p in S3_SPLITS]))
    inter = len(np.intersect1d(rid_arr, s3))
    check("Training-ready row_ids are a subset of Step 3 clean rows", inter == N,
          f"common={inter:,}; step3 clean={len(s3):,}; step3-only={len(s3) - inter:,}")
    # informational: error_category_id vs char-level Levenshtein on a 20k random sample
    agree = sum(1 for a, b, c in sample if lev(a, b) == c)
    check("INFO error_category_id == char Levenshtein (20,000-row random sample)", True,
          f"{agree:,}/{len(sample):,} = {100 * agree / len(sample):.2f}%")
    for p, want in PROTECTED.items():
        check(f"Protected file unchanged: {os.path.relpath(p, BASE)}", sha256(p) == want)

    # excluded file composition
    exc = Counter()
    with open(EXCL, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        h = next(r)
        si = h.index("record_status")
        for row in r:
            exc[row[si]] += 1
    check("Excluded file contains no OK rows", exc.get("OK", 0) == 0, dict(exc))

    stats = {"N": N, "labpos": labpos.tolist(), "card": dict(card), "ann": ann, "subset": subset, "cat": cat,
             "excluded": exc, "dup_incorrect_rows_same_labels": dup_inc_rows, "u200b": [T["u200b_inc"], T["u200b_cor"]],
             "len_inc": [int(np.min(lens_i)), float(np.mean(lens_i)), int(np.median(lens_i)), int(np.max(lens_i))],
             "len_cor": [int(np.min(lens_c)), float(np.mean(lens_c)), int(np.median(lens_c)), int(np.max(lens_c))],
             "lev_sample": [agree, len(sample)], "step3_only": int(len(s3) - inter)}
    return checks, stats


def wcsv(name, header, rows):
    p = os.path.join(REP, name)
    with open(p + ".tmp", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    os.replace(p + ".tmp", p)


def main():
    t0 = time.time()
    os.makedirs(REP, exist_ok=True)
    if os.path.exists(os.path.join(REP, "training_ready_summary.json")):
        log("Summary exists - step already completed; nothing to do")
        return
    if sha256(SRC) != SRC_SHA:
        raise RuntimeError("Cleaned input does not match its recorded checksum - aborting")
    split()
    checks, s = validate()
    N = s["N"]
    nf = sum(c[1] == "FAIL" for c in checks)
    wcsv("validation_checks.csv", ["check", "result", "detail"], checks)
    wcsv("class_distribution_labels.csv", ["label", "positives", "negatives", "prevalence_pct"],
         [[l, p, N - p, f"{100 * p / N:.4f}"] for l, p in zip(LABELS, s["labpos"])])
    wcsv("class_distribution_annotation.csv", ["annotation", "rows", "pct"],
         [[a, n, f"{100 * n / N:.4f}"] for a, n in s["ann"].most_common()])
    wcsv("label_cardinality.csv", ["labels_per_row", "rows", "pct"],
         [[k, v, f"{100 * v / N:.4f}"] for k, v in sorted(s["card"].items())])
    wcsv("source_subset_distribution.csv", ["source_subset", "rows", "pct"],
         [[k, v, f"{100 * v / N:.4f}"] for k, v in s["subset"].most_common()])
    wcsv("error_category_id_distribution.csv", ["error_category_id", "rows"], sorted(s["cat"].items()))
    wcsv("excluded_records_summary.csv", ["record_status", "rows"], s["excluded"].most_common())
    with open(os.path.join(REP, "checksums.txt"), "w", encoding="utf-8") as f:
        f.write("# MOZHI Step 4c checksums (SHA-256)\n")
        f.write(f"INPUT  | {SRC_SHA} | {os.path.getsize(SRC)} | dataset/standardized/tamilspell/tamilspell_master_cleaned.csv\n")
        for p in (TRAIN, EXCL):
            f.write(f"OUTPUT | {sha256(p)} | {os.path.getsize(p)} | {os.path.relpath(p, BASE).replace(os.sep, '/')}\n")
    s2 = {k: (dict(v) if isinstance(v, Counter) else v) for k, v in s.items()}
    s2["checks_failed"] = [c for c in checks if c[1] == "FAIL"]
    with open(os.path.join(REP, "training_ready_summary.json"), "w", encoding="utf-8") as f:
        json.dump(s2, f, ensure_ascii=False, indent=1, default=str)
    log(f"ALL DONE in {(time.time() - t0) / 60:.1f} min; failures={nf}")


if __name__ == "__main__":
    main()
