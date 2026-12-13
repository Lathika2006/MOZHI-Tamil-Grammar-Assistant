"""MOZHI Phase 2 (Step 4) - Standardize the TamilSpell master dataset.

Input (read-only) : dataset/master/tamilspell_master.csv
Output            : dataset/standardized/tamilspell/tamilspell_master_standardized.csv
Reports           : dataset/standardized/tamilspell/reports/
Work/checkpoints  : dataset/standardized/tamilspell/_work/

Design decisions (see the report for the full rationale):
  * NO row is dropped and NO column is swapped. Every input row appears once in the output with a stable
    row_id (= 0-based row position in tamilspell_master.csv; identical to the row_id used by Step 3).
  * Text normalization = Unicode NFC, then every run of whitespace (Python `\\s`) -> one ASCII space, then strip.
    This is exactly the Step 3 normalization. U+200B / U+200C / U+200D are NOT whitespace for `\\s` and are kept.
  * Labels are NOT invented or changed: `annotation` is copied verbatim; the 8 binary label columns are
    derived deterministically from the `+`-separated annotation tokens.
  * Problem records are flagged, not removed, via flag columns and a single `record_status`
    (precedence: INVALID_LABEL > EMPTY_TEXT > LABEL_CONFLICT > IDENTICAL_PAIR > EXACT_DUPLICATE > OK).
  * Resumable: phase 1 writes 1,000,000-row parts with a JSON marker per completed part; phases 2-4 are
    skipped if their outputs exist. Final files are written as *.tmp and atomically renamed. Existing
    final outputs are never overwritten.

Usage:  python scripts/step4/step4_standardize_tamilspell.py [--keep-parts]
"""

import argparse
import csv
import hashlib
import json
import os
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
D = lambda *p: os.path.join(BASE, *p)

SRC = D("dataset", "master", "tamilspell_master.csv")
OUT_DIR = D("dataset", "standardized", "tamilspell")
WORK = os.path.join(OUT_DIR, "_work")
REP = os.path.join(OUT_DIR, "reports")
FINAL = os.path.join(OUT_DIR, "tamilspell_master_standardized.csv")
FLAGS = os.path.join(WORK, "global_flags.npz")
REPORT_MD = os.path.join(REP, "tamilspell_standardization_report.md")

# Reference files used ONLY for read-only cross-validation
REF_MAPPED = D("dataset", "processed", "tamilspell_mapped.csv")
REF_S3_NORM = D("dataset", "derived", "step3", "master_normalized.csv")
REF_S3_QUAR = D("dataset", "derived", "step3", "quarantine_conflicts.csv")
REF_S3_UNCH = D("dataset", "derived", "step3", "unchanged_pairs_review.csv")
REF_S3_DUP = D("dataset", "derived", "step3", "duplicates_removed_log.csv")
REF_S3_SPLITS = [D("dataset", "derived", "step3", f"{s}.csv") for s in ("train", "validation", "test")]

EXPECTED_HEADER = ["incorrect_sentence", "correct_sentence", "error_category_id", "annotation"]
LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
LBL_SET = set(LABELS)
WEIGHTS = [128, 64, 32, 16, 8, 4, 2, 1]
EXPECTED_SUBSET_ROWS = {"isolated_errors": 8525121, "rwe_nwe": 650466, "rwe_se": 2699,
                        "se_nwe": 133288, "se_rwe_nwe": 484612}
SUBSET_ORDER = list(EXPECTED_SUBSET_ROWS)
PART_ROWS = 1_000_000

OUT_COLS = (["row_id", "source_subset", "incorrect_sentence", "correct_sentence", "error_category_id",
             "annotation"] + LABELS +
            ["text_modified", "is_identical_pair", "is_exact_duplicate", "duplicate_of_row_id",
             "label_conflict_group", "suspected_reversed", "record_status"])
STATUS_ORDER = ["INVALID_LABEL", "EMPTY_TEXT", "LABEL_CONFLICT", "IDENTICAL_PAIR", "EXACT_DUPLICATE", "OK"]

RE_WS = re.compile(r"\s+")
RE_WS_NON_SPACE = re.compile(r"[^\S ]")          # whitespace other than U+0020 (tab, NBSP, newline, ...)
RE_TAMIL = re.compile(r"[஀-௿]")
# Heuristic only (used for a review flag, never to modify data): a word may not start with a dependent
# vowel sign / virama, nor with a NATIVE consonant+virama+consonant cluster (Grantha clusters such as
# ஸ்ரீ / ஸ்கூல் are legitimate in loanwords and are excluded).
RE_BAD_START = re.compile(r"(?:^|\s)(?:[ா-்]|[க-஛஝-வ]்[க-ஹ])")
ZW = {"U+200B": "​", "U+200C": "‌", "U+200D": "‍", "U+FEFF": "﻿"}


def h64(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "little")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(16 << 20), b""):
            h.update(b)
    return h.hexdigest()


def normalize(s: str) -> str:
    return RE_WS.sub(" ", unicodedata.normalize("NFC", s)).strip()


def atomic_json(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def subset_of(tokens):
    fam = {t.split("_")[0] for t in tokens}
    if len(tokens) == 1:
        return "isolated_errors"
    return {frozenset({"RWE", "NWE"}): "rwe_nwe", frozenset({"RWE", "SE"}): "rwe_se",
            frozenset({"SE", "NWE"}): "se_nwe", frozenset({"RWE", "SE", "NWE"}): "se_rwe_nwe"}.get(
        frozenset(fam), "UNKNOWN")


# ----------------------------------------------------------------------------------------------------
# Phase 1: row-local standardization, written in resumable parts
# ----------------------------------------------------------------------------------------------------
def phase1():
    os.makedirs(WORK, exist_ok=True)
    done = {int(f[5:9]) for f in os.listdir(WORK) if re.fullmatch(r"part_\d{4}\.json", f)}
    if done:
        log(f"Phase 1: resuming; {len(done)} part(s) already complete: {sorted(done)}")
    with open(SRC, "r", encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        header = next(r)
        if header != EXPECTED_HEADER:
            raise RuntimeError(f"Unexpected master header: {header}")
        part, rid = 0, 0
        while True:
            if part in done:
                n = 0
                for _ in r:
                    n += 1
                    if n == PART_ROWS:
                        break
                rid += n
                part += 1
                if n < PART_ROWS:
                    break
                continue
            n = _write_part(r, part, rid)
            if n == 0:
                break
            rid += n
            part += 1
            if n < PART_ROWS:
                break
    parts = sorted(int(f[5:9]) for f in os.listdir(WORK) if re.fullmatch(r"part_\d{4}\.json", f))
    total = sum(json.load(open(os.path.join(WORK, f"part_{p:04d}.json")))["rows"] for p in parts)
    log(f"Phase 1 complete: {len(parts)} parts, {total:,} rows")
    return parts


def _write_part(reader, part, start_rid):
    t0 = time.time()
    base = os.path.join(WORK, f"part_{part:04d}")
    st = Counter()
    ann = Counter()
    cat = Counter()
    subset = Counter()
    h_inc, h_rec = array("Q"), array("Q")
    mask, flags = array("B"), array("B")  # flags bits: 1 identical, 2 empty, 4 invalid, 8 suspected_reversed
    n = 0
    with open(base + ".csv.tmp", "w", encoding="utf-8", newline="") as fo, \
         open(base + "_changes.csv.tmp", "w", encoding="utf-8", newline="") as fc:
        w = csv.writer(fo, lineterminator="\n")
        wc = csv.writer(fc, lineterminator="\n")
        for row in reader:
            rid = start_rid + n
            n += 1
            if len(row) != 4:
                st["malformed_rows"] += 1
                row = (row + [""] * 4)[:4]
            inc0, cor0, cat0, ann0 = row
            out_text = []
            modified = 0
            for field, t0_ in (("incorrect_sentence", inc0), ("correct_sentence", cor0)):
                nfc = unicodedata.normalize("NFC", t0_)
                t1 = RE_WS.sub(" ", nfc).strip()
                if t0_ == "" or t0_.strip() == "":
                    st[f"{field}.empty_before"] += 1
                if t1 == "":
                    st[f"{field}.empty_after"] += 1
                if nfc != t0_:
                    st[f"{field}.nfc_changed"] += 1
                if t1 != nfc:
                    st[f"{field}.whitespace_changed"] += 1
                    if t0_ != t0_.strip():
                        st[f"{field}.had_leading_trailing_ws"] += 1
                    if "  " in t0_:
                        st[f"{field}.had_repeated_spaces"] += 1
                    if RE_WS_NON_SPACE.search(t0_):
                        st[f"{field}.had_non_space_whitespace"] += 1
                if t1 != t0_:
                    modified = 1
                    st[f"{field}.changed"] += 1
                    # integrity: only canonical (NFC) and whitespace changes are allowed
                    if unicodedata.normalize("NFD", t1) != RE_WS.sub(" ", unicodedata.normalize("NFD", t0_)).strip():
                        st[f"{field}.NON_CANONICAL_CHANGE"] += 1
                    wc.writerow([rid, field, int(nfc != t0_), int(t1 != nfc), t0_, t1])
                for code, ch in ZW.items():
                    b, a = t0_.count(ch), t1.count(ch)
                    if b:
                        st[f"{field}.{code}.rows_before"] += 1
                        st[f"{field}.{code}.chars_before"] += b
                    if a:
                        st[f"{field}.{code}.rows_after"] += 1
                        st[f"{field}.{code}.chars_after"] += a
                if t1 and not RE_TAMIL.search(t1):
                    st[f"{field}.no_tamil_script"] += 1
                out_text.append(t1)
            inc, cor = out_text

            # labels / annotation validation (verbatim copy, never altered)
            valid = True
            tokens = ann0.split("+") if ann0 else []
            if ann0 != ann0.strip() or not tokens or any(t not in LBL_SET for t in tokens) \
                    or len(set(tokens)) != len(tokens):
                valid = False
                st["invalid_annotation"] += 1
            cat_s = cat0.strip()
            if not cat_s.isdigit():
                valid = False
                st["invalid_error_category_id"] += 1
            labs = [1 if l in tokens else 0 for l in LABELS]
            m = sum(wt for wt, v in zip(WEIGHTS, labs) if v)
            if valid and m == 0:
                valid = False
                st["zero_label_rows"] += 1
            sub = subset_of(tokens) if valid else "UNKNOWN"

            fl = 0
            if inc == cor and inc != "":
                fl |= 1
            if inc == "" or cor == "":
                fl |= 2
            if not valid:
                fl |= 4
            if RE_BAD_START.search(cor) and not RE_BAD_START.search(inc):
                fl |= 8
            elif RE_BAD_START.search(inc) and not RE_BAD_START.search(cor):
                st["invalid_word_start_in_incorrect_only"] += 1

            ann[ann0] += 1
            cat[cat_s] += 1
            subset[sub] += 1
            h_inc.append(h64(inc))
            h_rec.append(h64("\x1f".join((inc, cor, cat_s, ann0))))
            mask.append(m)
            flags.append(fl)
            w.writerow([rid, sub, inc, cor, cat_s, ann0] + labs + [modified])
            if n == PART_ROWS:
                break
    if n == 0:
        os.remove(base + ".csv.tmp")
        os.remove(base + "_changes.csv.tmp")
        return 0
    np.savez(base + ".npz.tmp.npz", h_inc=np.frombuffer(h_inc, dtype=np.uint64),
             h_rec=np.frombuffer(h_rec, dtype=np.uint64), mask=np.frombuffer(mask, dtype=np.uint8),
             flags=np.frombuffer(flags, dtype=np.uint8))
    os.replace(base + ".csv.tmp", base + ".csv")
    os.replace(base + "_changes.csv.tmp", base + "_changes.csv")
    os.replace(base + ".npz.tmp.npz", base + ".npz")
    atomic_json({"part": part, "first_row_id": start_rid, "rows": n, "stats": dict(st),
                 "annotation": dict(ann), "error_category_id": dict(cat), "source_subset": dict(subset)},
                base + ".json")  # marker written last => part is complete
    log(f"  part {part:04d}: rows {start_rid:,}-{start_rid + n - 1:,} done in {time.time() - t0:.1f}s")
    return n


# ----------------------------------------------------------------------------------------------------
# Phase 2: dataset-wide flags (label conflicts on incorrect text, exact duplicates)
# ----------------------------------------------------------------------------------------------------
def _group_bounds(sorted_keys):
    n = len(sorted_keys)
    new = np.empty(n, dtype=bool)
    new[0] = True
    new[1:] = sorted_keys[1:] != sorted_keys[:-1]
    starts = np.flatnonzero(new)
    return new, starts


def phase2(parts):
    if os.path.exists(FLAGS):
        log("Phase 2: global_flags.npz exists - skipping")
        return
    t0 = time.time()
    load = lambda key: np.concatenate([np.load(os.path.join(WORK, f"part_{p:04d}.npz"))[key] for p in parts])
    N = sum(len(np.load(os.path.join(WORK, f"part_{p:04d}.npz"))["mask"]) for p in parts)

    # 2a. label conflicts: same normalized incorrect text with >1 distinct 8-label mask (Step 3 definition)
    h_inc = load("h_inc")
    mask = load("mask")
    order = np.argsort(h_inc, kind="stable")
    sh = h_inc[order]
    del h_inc
    sm = mask[order]
    new, starts = _group_bounds(sh)
    gid = np.cumsum(new) - 1
    del new, sh
    gmin = np.minimum.reduceat(sm, starts)
    gmax = np.maximum.reduceat(sm, starts)
    conf_group = gmin != gmax
    conflict = np.zeros(N, dtype=np.uint8)
    conflict[order] = conf_group[gid].astype(np.uint8)
    n_conf_groups = int(conf_group.sum())
    del order, sm, gid, gmin, gmax, conf_group, starts

    # 2b. exact duplicates over the full normalized record (incorrect, correct, error_category_id, annotation)
    h_rec = load("h_rec")
    order = np.argsort(h_rec, kind="stable")  # stable => first element of each group = smallest row_id
    sr = h_rec[order]
    del h_rec
    new, starts = _group_bounds(sr)
    del sr
    gid = np.cumsum(new) - 1
    first_rid = order[starts]
    dup_of = np.full(N, -1, dtype=np.int64)
    is_dup = ~new
    dup_of[order[is_dup]] = first_rid[gid[is_dup]]
    del order, new, gid, first_rid, is_dup, starts

    flags = load("flags")
    np.savez(FLAGS + ".tmp.npz", conflict=conflict, dup_of=dup_of, flags=flags, mask=mask,
             meta=np.array([N, n_conf_groups], dtype=np.int64))
    os.replace(FLAGS + ".tmp.npz", FLAGS)
    log(f"Phase 2 complete in {time.time() - t0:.1f}s: conflict groups={n_conf_groups:,}, "
        f"rows in conflict groups={int(conflict.sum()):,}, hash-duplicate rows={int((dup_of >= 0).sum()):,}")


def verify_duplicates_exactly(parts, dup_of):
    """64-bit hashes can collide in theory: confirm every flagged duplicate against its kept row, as text."""
    need = set(int(x) for x in np.unique(dup_of[dup_of >= 0])) | set(int(x) for x in np.flatnonzero(dup_of >= 0))
    recs = {}
    for p in parts:
        with open(os.path.join(WORK, f"part_{p:04d}.csv"), encoding="utf-8", newline="") as f:
            for row in csv.reader(f):
                rid = int(row[0])
                if rid in need:
                    recs[rid] = (row[2], row[3], row[4], row[5])
    bad = [int(r) for r in np.flatnonzero(dup_of >= 0) if recs[int(r)] != recs[int(dup_of[r])]]
    return bad


# ----------------------------------------------------------------------------------------------------
# Phase 3: assemble the final standardized CSV
# ----------------------------------------------------------------------------------------------------
def phase3(parts):
    if os.path.exists(FINAL):
        log("Phase 3: final output already exists - not overwriting, skipping")
        return
    t0 = time.time()
    g = np.load(FLAGS)
    conflict, dup_of, flags = g["conflict"], g["dup_of"], g["flags"]
    bad = verify_duplicates_exactly(parts, dup_of)
    if bad:
        raise RuntimeError(f"Hash collision: {len(bad)} flagged duplicates are not textually equal: {bad[:10]}")
    log(f"  exact-text verification of {int((dup_of >= 0).sum()):,} duplicate flags: OK")
    tmp = FINAL + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fo:
        w = csv.writer(fo, lineterminator="\n")
        w.writerow(OUT_COLS)
        for p in parts:
            with open(os.path.join(WORK, f"part_{p:04d}.csv"), encoding="utf-8", newline="") as f:
                for row in csv.reader(f):
                    rid = int(row[0])
                    fl = int(flags[rid])
                    cf = int(conflict[rid])
                    dp = int(dup_of[rid])
                    if fl & 4:
                        status = "INVALID_LABEL"
                    elif fl & 2:
                        status = "EMPTY_TEXT"
                    elif cf:
                        status = "LABEL_CONFLICT"
                    elif fl & 1:
                        status = "IDENTICAL_PAIR"
                    elif dp >= 0:
                        status = "EXACT_DUPLICATE"
                    else:
                        status = "OK"
                    w.writerow(row + [fl & 1, int(dp >= 0), dp, cf, (fl >> 3) & 1, status])
    os.replace(tmp, FINAL)
    log(f"Phase 3 complete in {time.time() - t0:.1f}s -> {FINAL}")


# ----------------------------------------------------------------------------------------------------
# Phase 4: independent validation (re-open with pandas) + cross-checks + report
# ----------------------------------------------------------------------------------------------------
def _ids_from(path, col, chunks=1_000_000):
    import pandas as pd
    out = [c[col].to_numpy(dtype=np.int64) for c in pd.read_csv(path, usecols=[col], chunksize=chunks,
                                                                   encoding="utf-8")]
    return np.concatenate(out) if out else np.array([], dtype=np.int64)


def phase4(parts, keep_parts):
    import pandas as pd
    if os.path.exists(os.path.join(REP, "standardization_summary.json")):
        log("Phase 4: standardization_summary.json already exists - not overwriting, skipping")
        return None
    os.makedirs(REP, exist_ok=True)
    t0 = time.time()
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, "PASS" if ok else "FAIL", str(detail)))
        log(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

    src_sha = sha256(SRC)
    out_sha = sha256(FINAL)
    pj = [json.load(open(os.path.join(WORK, f"part_{p:04d}.json"), encoding="utf-8")) for p in parts]
    S = Counter()
    for j in pj:
        S.update(j["stats"])
    ann_in = Counter()
    for j in pj:
        ann_in.update(j["annotation"])
    N_in = sum(j["rows"] for j in pj)
    g = np.load(FLAGS)
    n_conf_groups = int(g["meta"][1])

    # --- re-open the output with pandas and validate every row; lockstep with source & references ---
    dtypes = {c: "string" for c in ["source_subset", "incorrect_sentence", "correct_sentence", "annotation",
                                    "record_status"]}
    dtypes.update({c: "int64" for c in ["row_id", "error_category_id", "duplicate_of_row_id"]})
    dtypes.update({c: "int8" for c in LABELS + ["text_modified", "is_identical_pair", "is_exact_duplicate",
                                                "label_conflict_group", "suspected_reversed"]})
    src_f = open(SRC, encoding="utf-8-sig", newline="")
    s3_f = open(REF_S3_NORM, encoding="utf-8", newline="")
    mp_f = open(REF_MAPPED, encoding="utf-8-sig", newline="")
    src_r, s3_r, mp_r = csv.reader(src_f), csv.reader(s3_f), csv.reader(mp_f)
    next(src_r); next(s3_r)
    mp_h = next(mp_r)
    mp_lab_idx = [mp_h.index(l) for l in LABELS]

    V = Counter()
    status_by = Counter()
    lab_by_status = {s: np.zeros(8, dtype=np.int64) for s in STATUS_ORDER}
    ann_by_status = Counter()
    subset_ranges = {}
    cat_out = Counter()
    ann_out = Counter()
    ok_hashes = array("Q")
    expect_rid = 0
    header = pd.read_csv(FINAL, nrows=0).columns.tolist()
    check("Output header / column order", header == OUT_COLS, f"{len(header)} columns")
    for ch in pd.read_csv(FINAL, dtype=dtypes, chunksize=250_000, encoding="utf-8",
                          keep_default_na=False, na_values=[]):
        n = len(ch)
        V["rows"] += n
        rid = ch["row_id"].to_numpy()
        V["row_id_out_of_sequence"] += int((rid != np.arange(expect_rid, expect_rid + n)).sum())
        expect_rid += n
        for col in OUT_COLS:
            V[f"missing.{col}"] += int(ch[col].isna().sum())
        for col in ["source_subset", "incorrect_sentence", "correct_sentence", "annotation", "record_status"]:
            V[f"empty.{col}"] += int((ch[col] == "").sum())
        inc = ch["incorrect_sentence"].tolist()
        cor = ch["correct_sentence"].tolist()
        annl = ch["annotation"].tolist()
        catl = ch["error_category_id"].tolist()
        stl = ch["record_status"].tolist()
        subl = ch["source_subset"].tolist()
        labs = ch[LABELS].to_numpy()
        for i in range(n):
            a, b = inc[i], cor[i]
            for tag, t in (("incorrect", a), ("correct", b)):
                if not unicodedata.is_normalized("NFC", t): V[f"{tag}.non_nfc"] += 1
                if t != t.strip(): V[f"{tag}.leading_trailing_ws"] += 1
                if "  " in t: V[f"{tag}.repeated_spaces"] += 1
                if RE_WS_NON_SPACE.search(t): V[f"{tag}.non_space_whitespace"] += 1
                if "​" in t:
                    V[f"{tag}.U+200B.rows"] += 1
                    V[f"{tag}.U+200B.chars"] += t.count("​")
            # lockstep: original master
            s = next(src_r)
            if normalize(s[0]) != a or normalize(s[1]) != b: V["mismatch_vs_master_text"] += 1
            if s[3] != annl[i]: V["mismatch_vs_master_annotation"] += 1
            if int(s[2]) != catl[i]: V["mismatch_vs_master_category_id"] += 1
            # lockstep: Step 3 normalized master (same normalization rule => must be identical)
            s3 = next(s3_r)
            if int(s3[0]) != rid[i] or s3[1] != a or s3[2] != b: V["mismatch_vs_step3_master_normalized"] += 1
            # lockstep: previously mapped labels
            mp = next(mp_r)
            if any(int(mp[k]) != labs[i, j] for j, k in enumerate(mp_lab_idx)): V["mismatch_vs_mapped_labels"] += 1
            # labels consistent with annotation
            toks = annl[i].split("+")
            if any((LABELS[j] in toks) != bool(labs[i, j]) for j in range(8)): V["label_vs_annotation_mismatch"] += 1
            st_ = stl[i]
            status_by[st_] += 1
            lab_by_status[st_] += labs[i]
            ann_by_status[(st_, annl[i])] += 1
            ann_out[annl[i]] += 1
            cat_out[catl[i]] += 1
            sub = subl[i]
            lo, hi = subset_ranges.get(sub, (rid[i], rid[i]))
            subset_ranges[sub] = (min(lo, rid[i]), max(hi, rid[i]))
            if st_ == "OK":
                ok_hashes.append(h64("\x1f".join((a, b, str(catl[i]), annl[i]))))
        # status / flag consistency
        V["status_flag_inconsistent"] += int(((ch["record_status"] == "LABEL_CONFLICT") & (ch["label_conflict_group"] != 1)).sum())
        V["status_flag_inconsistent"] += int(((ch["record_status"] == "EXACT_DUPLICATE") & (ch["is_exact_duplicate"] != 1)).sum())
        V["status_flag_inconsistent"] += int(((ch["record_status"] == "OK") & ((ch["is_exact_duplicate"] == 1) | (ch["label_conflict_group"] == 1) | (ch["is_identical_pair"] == 1))).sum())
        V["dup_of_not_earlier"] += int(((ch["duplicate_of_row_id"] >= 0) & (ch["duplicate_of_row_id"] >= ch["row_id"])).sum())
        V["suspected_reversed"] += int(ch["suspected_reversed"].sum())
        for s_ in STATUS_ORDER:
            V[f"suspected_reversed.{s_}"] += int(((ch["record_status"] == s_) & (ch["suspected_reversed"] == 1)).sum())
        V["text_modified"] += int(ch["text_modified"].sum())
    trailing = sum(1 for _ in src_r) + sum(1 for _ in s3_r) + sum(1 for _ in mp_r)
    src_f.close(); s3_f.close(); mp_f.close()
    N_out = V["rows"]

    check("Output re-opened with pandas (all chunks parsed)", N_out > 0, f"{N_out:,} rows")
    check("Total input rows == total output rows", N_in == N_out, f"in={N_in:,} out={N_out:,}")
    check("Reference files fully consumed in lockstep (same row count)", trailing == 0, f"leftover={trailing}")
    check("row_id contiguous 0..N-1 and unique", V["row_id_out_of_sequence"] == 0)
    check("No missing values (NaN) in any column", sum(v for k, v in V.items() if k.startswith("missing.")) == 0)
    check("No empty text / annotation / status", sum(v for k, v in V.items() if k.startswith("empty.")) == 0)
    for tag in ("incorrect", "correct"):
        check(f"{tag}: all text NFC", V[f"{tag}.non_nfc"] == 0, V[f"{tag}.non_nfc"])
        check(f"{tag}: no leading/trailing whitespace", V[f"{tag}.leading_trailing_ws"] == 0)
        check(f"{tag}: no repeated spaces", V[f"{tag}.repeated_spaces"] == 0)
        check(f"{tag}: no tab/NBSP/newline/other whitespace", V[f"{tag}.non_space_whitespace"] == 0)
    fmap = {"incorrect": "incorrect_sentence", "correct": "correct_sentence"}
    for tag, field in fmap.items():
        b, a = S.get(f"{field}.U+200B.chars_before", 0), V[f"{tag}.U+200B.chars"]
        check(f"{tag}: U+200B preserved (chars before == after)", a == b == S.get(f"{field}.U+200B.chars_after", 0), f"{a:,}")
        for code in ("U+200C", "U+200D"):
            check(f"{tag}: {code} preserved", S.get(f"{field}.{code}.chars_before", 0) == S.get(f"{field}.{code}.chars_after", 0),
                  S.get(f"{field}.{code}.chars_before", 0))
        check(f"{tag}: only canonical-equivalent (NFC) + whitespace changes",
              S.get(f"{field}.NON_CANONICAL_CHANGE", 0) == 0)
    check("Text identical to normalize(original master) for every row", V["mismatch_vs_master_text"] == 0, V["mismatch_vs_master_text"])
    check("annotation copied verbatim from master", V["mismatch_vs_master_annotation"] == 0)
    check("error_category_id identical to master", V["mismatch_vs_master_category_id"] == 0)
    check("Text identical to Step 3 master_normalized (row_id aligned)", V["mismatch_vs_step3_master_normalized"] == 0,
          V["mismatch_vs_step3_master_normalized"])
    check("8 label columns identical to processed/tamilspell_mapped.csv", V["mismatch_vs_mapped_labels"] == 0)
    check("8 label columns consistent with annotation tokens", V["label_vs_annotation_mismatch"] == 0)
    check("Annotation distribution unchanged (input vs output)", ann_in == ann_out, f"{len(ann_out)} combinations")
    check("No invalid annotations / category ids / zero-label rows",
          S.get("invalid_annotation", 0) + S.get("invalid_error_category_id", 0) + S.get("zero_label_rows", 0) == 0)
    check("record_status consistent with flag columns", V["status_flag_inconsistent"] == 0)
    check("duplicate_of_row_id always points to an earlier row", V["dup_of_not_earlier"] == 0)
    okh = np.frombuffer(ok_hashes, dtype=np.uint64)
    check("No exact duplicates among OK rows", len(np.unique(okh)) == len(okh), f"{len(okh):,} OK rows")
    sub_ok = True
    for s_, exp in EXPECTED_SUBSET_ROWS.items():
        lo, hi = subset_ranges.get(s_, (-1, -2))
        sub_ok &= (hi - lo + 1) == exp
    exp_lo = 0
    for s_ in SUBSET_ORDER:
        sub_ok &= subset_ranges.get(s_, (-1, -1))[0] == exp_lo
        exp_lo += EXPECTED_SUBSET_ROWS[s_]
    check("source_subset forms contiguous blocks matching deduplicated file sizes", sub_ok and "UNKNOWN" not in subset_ranges,
          {k: v for k, v in subset_ranges.items()})

    # --- cross-check against Step 3 row-level outcomes (read-only) ---
    st_arr = np.empty(N_out, dtype=np.uint8)
    code = {s: i for i, s in enumerate(STATUS_ORDER)}
    pos = 0
    for ch in pd.read_csv(FINAL, usecols=["record_status"], dtype="string", chunksize=1_000_000):
        v = ch["record_status"].map(code).to_numpy(dtype=np.uint8)
        st_arr[pos:pos + len(v)] = v
        pos += len(v)
    q_ids = _ids_from(REF_S3_QUAR, "row_id")
    u_ids = _ids_from(REF_S3_UNCH, "row_id")
    d_ids = _ids_from(REF_S3_DUP, "removed_row_id")
    sp_ids = np.concatenate([_ids_from(p, "row_id") for p in REF_S3_SPLITS])
    mine = {s: np.flatnonzero(st_arr == code[s]) for s in STATUS_ORDER}
    cmp = lambda a, b: (len(a), len(b), len(np.intersect1d(a, b, assume_unique=True)))
    x3 = {"LABEL_CONFLICT vs step3 quarantine_conflicts": cmp(mine["LABEL_CONFLICT"], np.sort(q_ids)),
          "IDENTICAL_PAIR vs step3 unchanged_pairs_review": cmp(mine["IDENTICAL_PAIR"], np.sort(u_ids)),
          "EXACT_DUPLICATE vs step3 duplicates_removed_log": cmp(mine["EXACT_DUPLICATE"], np.sort(d_ids)),
          "OK vs step3 train+validation+test": cmp(mine["OK"], np.sort(sp_ids))}
    for k, (a, b, c) in x3.items():
        check(f"Step 3 cross-check: {k}", a == b == c, f"mine={a:,} step3={b:,} common={c:,}")

    # --- source files untouched ---
    check("Source master unchanged (SHA-256 matches Step 3 checksums BEFORE value)",
          src_sha == "7e948053c663ff7b2003856ba1f072819d2a0c4f55abff85c33bc5ae112a0323", src_sha[:16])

    # --- write report artefacts (tmp + rename) ---
    def write_csv(name, header_, rows):
        p = os.path.join(REP, name)
        with open(p + ".tmp", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header_)
            w.writerows(rows)
        os.replace(p + ".tmp", p)
        return p

    write_csv("validation_checks.csv", ["check", "result", "detail"], checks)
    write_csv("record_status_summary.csv", ["record_status", "rows", "pct"],
              [(s, status_by[s], f"{100 * status_by[s] / N_out:.4f}") for s in STATUS_ORDER])
    lab_rows = []
    tot = sum(lab_by_status.values())
    for j, l in enumerate(LABELS):
        lab_rows.append([l, int(tot[j]), f"{100 * tot[j] / N_out:.4f}"] +
                        [int(lab_by_status[s][j]) for s in STATUS_ORDER])
    write_csv("class_distribution_labels.csv", ["label", "positives_all", "prevalence_all_pct"] +
              [f"positives_{s}" for s in STATUS_ORDER], lab_rows)
    write_csv("class_distribution_annotation.csv", ["annotation", "rows_input", "rows_output"] + STATUS_ORDER,
              [[a, ann_in[a], ann_out[a]] + [ann_by_status[(s, a)] for s in STATUS_ORDER]
               for a, _ in ann_out.most_common()])
    write_csv("error_category_id_distribution.csv", ["error_category_id", "rows"], sorted(cat_out.items()))
    # merge change logs
    chg_path = os.path.join(REP, "normalization_changes_log.csv")
    n_chg = 0
    with open(chg_path + ".tmp", "w", encoding="utf-8", newline="") as fo:
        w = csv.writer(fo, lineterminator="\n")
        w.writerow(["row_id", "field", "nfc_changed", "whitespace_changed", "before", "after"])
        for p in parts:
            with open(os.path.join(WORK, f"part_{p:04d}_changes.csv"), encoding="utf-8", newline="") as f:
                for row in csv.reader(f):
                    w.writerow(row)
                    n_chg += 1
    os.replace(chg_path + ".tmp", chg_path)
    with open(os.path.join(REP, "checksums.txt.tmp"), "w", encoding="utf-8") as f:
        f.write("# MOZHI Step 4 checksums (SHA-256)\n")
        f.write(f"INPUT  | {src_sha} | {os.path.getsize(SRC)} | dataset/master/tamilspell_master.csv\n")
        f.write(f"OUTPUT | {out_sha} | {os.path.getsize(FINAL)} | dataset/standardized/tamilspell/tamilspell_master_standardized.csv\n")
    os.replace(os.path.join(REP, "checksums.txt.tmp"), os.path.join(REP, "checksums.txt"))
    summary = {"input_rows": N_in, "output_rows": N_out, "conflict_groups": n_conf_groups,
               "status": dict(status_by), "phase1_stats": dict(S), "validation_counters": dict(V),
               "step3_crosscheck": {k: list(v) for k, v in x3.items()}, "subset_ranges": {k: [int(a), int(b)] for k, (a, b) in subset_ranges.items()},
               "checks_failed": [c for c in checks if c[1] == "FAIL"], "normalization_changes_logged": n_chg,
               "input_sha256": src_sha, "output_sha256": out_sha, "output_bytes": os.path.getsize(FINAL)}
    atomic_json(summary, os.path.join(REP, "standardization_summary.json"))
    n_fail = sum(1 for c in checks if c[1] == "FAIL")
    log(f"Phase 4 complete in {time.time() - t0:.1f}s: {len(checks) - n_fail} PASS, {n_fail} FAIL")
    if n_fail == 0 and not keep_parts:
        for p in parts:
            os.remove(os.path.join(WORK, f"part_{p:04d}.csv"))
            os.remove(os.path.join(WORK, f"part_{p:04d}_changes.csv"))
        log("  removed this run's part CSVs from _work (checkpoint .json/.npz kept)")
    return n_fail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep-parts", action="store_true", help="keep _work part CSVs after successful validation")
    args = ap.parse_args()
    t0 = time.time()
    if not os.path.exists(SRC):
        raise FileNotFoundError(SRC)
    os.makedirs(OUT_DIR, exist_ok=True)
    log(f"Source: {SRC}")
    parts = phase1()
    phase2(parts)
    phase3(parts)
    n_fail = phase4(parts, args.keep_parts)
    log(f"ALL DONE in {(time.time() - t0) / 60:.1f} min; failures={n_fail}")


if __name__ == "__main__":
    main()
