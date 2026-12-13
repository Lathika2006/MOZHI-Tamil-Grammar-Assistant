"""Step 3 — Checkpoint 0: Re-measure audit findings, record SHA-256 checksums, and confirm mapping rule."""

import csv
import hashlib
import os
import sys
from collections import Counter, defaultdict

import numpy as np
import psutil

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CLS_PATH = os.path.join(BASE_DIR, "dataset", "processed", "classification", "tamilspell_classification.csv")
MST_PATH = os.path.join(BASE_DIR, "dataset", "master", "tamilspell_master.csv")
OUT_DIR = os.path.join(BASE_DIR, "dataset", "derived", "step3")
CHECKSUM_PATH = os.path.join(OUT_DIR, "checksums.txt")

EXPECTED_CLS_COLS = [
    "incorrect_text",
    "RWE_M", "RWE_KN", "SE_VA", "SE_VD",
    "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN",
]
EXPECTED_MST_COLS = [
    "incorrect_sentence", "correct_sentence", "error_category_id", "annotation"
]
LABELS = EXPECTED_CLS_COLS[1:]
LBL_IDX = {lbl: idx for idx, lbl in enumerate(LABELS)}
WEIGHTS = [128, 64, 32, 16, 8, 4, 2, 1]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def atomic_write_text(target_path: str, content: str) -> None:
    tmp_path = target_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) == 0:
        raise RuntimeError(f"Failed verifying temp file: {tmp_path}")
    os.replace(tmp_path, target_path)


def main() -> None:
    vm = psutil.virtual_memory()
    print(f"RAM before Checkpoint 0: total={vm.total/1024**3:.2f} GiB, avail={vm.available/1024**3:.2f} GiB")

    if not os.path.exists(CLS_PATH):
        raise FileNotFoundError(f"Missing classification file: {CLS_PATH}")
    if not os.path.exists(MST_PATH):
        raise FileNotFoundError(f"Missing master file: {MST_PATH}")

    os.makedirs(OUT_DIR, exist_ok=True)
    if os.path.exists(CHECKSUM_PATH):
        raise FileExistsError(f"Refusing to overwrite existing {CHECKSUM_PATH}")

    cls_size = os.path.getsize(CLS_PATH)
    mst_size = os.path.getsize(MST_PATH)
    cls_sha = sha256_file(CLS_PATH)
    mst_sha = sha256_file(MST_PATH)

    checksum_text = (
        "# MOZHI Step 3 Original Input Checksums (SHA-256)\n"
        f"BEFORE | {cls_sha} | {cls_size} | dataset/processed/classification/tamilspell_classification.csv\n"
        f"BEFORE | {mst_sha} | {mst_size} | dataset/master/tamilspell_master.csv\n"
    )
    atomic_write_text(CHECKSUM_PATH, checksum_text)

    print("\n=== CHECKPOINT 0: INPUT FILES & SHA-256 (BEFORE) ===")
    print(f"Classification: {CLS_PATH} ({cls_size:,} bytes) | SHA-256: {cls_sha}")
    print(f"Master:         {MST_PATH} ({mst_size:,} bytes) | SHA-256: {mst_sha}")
    print(f"Checksums saved atomically to: {CHECKSUM_PATH}")

    # Pass 1: Verify schemas, row counts, null/invalid values, all-zero count, unchanged pairs, and row-order alignment
    cls_rows = 0
    mst_rows = 0
    all_zero_rows = 0
    invalid_label_rows = 0
    empty_cls_text = 0
    empty_mst_fields = 0
    unchanged_pairs = 0
    row_text_matches = 0
    row_text_mismatches = 0
    row_label_matches = 0
    row_label_mismatches = 0
    unknown_ann_tokens = Counter()

    with open(CLS_PATH, "r", encoding="utf-8-sig", newline="") as fc, \
         open(MST_PATH, "r", encoding="utf-8-sig", newline="") as fm:
        rc = csv.reader(fc)
        rm = csv.reader(fm)
        cls_header = next(rc)
        mst_header = next(rm)
        print(f"\nClassification columns ({len(cls_header)}): {cls_header}")
        print(f"Master columns ({len(mst_header)}): {mst_header}")
        if cls_header != EXPECTED_CLS_COLS:
            raise ValueError(f"Classification schema mismatch: {cls_header}")
        if mst_header != EXPECTED_MST_COLS:
            raise ValueError(f"Master schema mismatch: {mst_header}")

        for row_c, row_m in zip(rc, rm):
            cls_rows += 1
            mst_rows += 1
            c_txt = row_c[0]
            if c_txt == "":
                empty_cls_text += 1

            c_mask = 0
            valid = True
            for j in range(1, 9):
                val = row_c[j]
                if val == "1":
                    c_mask |= WEIGHTS[j - 1]
                elif val != "0":
                    valid = False
            if not valid:
                invalid_label_rows += 1
            if c_mask == 0:
                all_zero_rows += 1

            m_inc, m_cor, m_cat, m_ann = row_m[0], row_m[1], row_m[2], row_m[3]
            if m_inc == "" or m_cor == "" or m_cat == "" or m_ann == "":
                empty_mst_fields += 1
            if m_inc == m_cor:
                unchanged_pairs += 1
            if c_txt == m_inc:
                row_text_matches += 1
            else:
                row_text_mismatches += 1

            m_mask = 0
            for tok in m_ann.split("+"):
                idx = LBL_IDX.get(tok)
                if idx is not None:
                    m_mask |= WEIGHTS[idx]
                else:
                    unknown_ann_tokens[tok] += 1
            if c_mask == m_mask:
                row_label_matches += 1
            else:
                row_label_mismatches += 1

        # Check trailing rows in either file if lengths differ
        for _ in rc:
            cls_rows += 1
        for _ in rm:
            mst_rows += 1

    print("\n=== CHECKPOINT 0: RE-MEASURED COUNTS & MAPPING ===")
    print(f"Classification rows:        {cls_rows:,}")
    print(f"Master rows:                {mst_rows:,}")
    print(f"Empty cls text / mst field: {empty_cls_text:,} / {empty_mst_fields:,}")
    print(f"Invalid label rows:         {invalid_label_rows:,}")
    print(f"All-zero-label rows:        {all_zero_rows:,}")
    print(f"Unchanged pairs (inc==cor): {unchanged_pairs:,}")
    print(f"Row-order alignment text:   {row_text_matches:,} match / {row_text_mismatches:,} mismatch")
    print(f"Row-order alignment labels: {row_label_matches:,} match / {row_label_mismatches:,} mismatch")
    print(f"Unknown master annotations: {dict(unknown_ann_tokens)}")

    # Pass 2: Re-measure conflicting incorrect_text groups using 64-bit blake2b + exact verification
    blake2b = hashlib.blake2b
    hashes = np.empty(cls_rows, dtype=np.uint64)
    masks = np.empty(cls_rows, dtype=np.uint8)
    with open(CLS_PATH, "r", encoding="utf-8-sig", newline="") as fc:
        rc = csv.reader(fc)
        next(rc)
        for i, row in enumerate(rc):
            hashes[i] = int.from_bytes(blake2b(row[0].encode("utf-8"), digest_size=8).digest(), "little")
            masks[i] = (
                (128 if row[1] == "1" else 0) | (64 if row[2] == "1" else 0) |
                (32 if row[3] == "1" else 0) | (16 if row[4] == "1" else 0) |
                (8 if row[5] == "1" else 0) | (4 if row[6] == "1" else 0) |
                (2 if row[7] == "1" else 0) | (1 if row[8] == "1" else 0)
            )

    order = np.argsort(hashes, kind="mergesort")
    sh = hashes[order]
    sm = masks[order]
    del hashes, masks, order

    diff = np.empty(cls_rows, dtype=bool)
    diff[0] = True
    diff[1:] = sh[1:] != sh[:-1]
    starts = np.flatnonzero(diff)
    ends = np.empty_like(starts)
    ends[:-1] = starts[1:]
    ends[-1] = cls_rows
    counts = ends - starts

    same_h = np.zeros(cls_rows, dtype=bool)
    same_h[1:] = sh[1:] == sh[:-1]
    mdiff = np.zeros(cls_rows, dtype=bool)
    mdiff[1:] = same_h[1:] & (sm[1:] != sm[:-1])
    cs = np.cumsum(mdiff, dtype=np.int64)
    conf_grp_mask = (cs[ends - 1] - cs[starts]) > 0
    conf_hashes = set(int(x) for x in sh[starts[conf_grp_mask]])
    unique_inc = len(starts)
    rep_groups = int((counts > 1).sum())
    del sh, sm, diff, starts, ends, counts, same_h, mdiff, cs, conf_grp_mask

    # Exact-string verification of conflicting groups
    exact_vecs = defaultdict(set)
    exact_counts = Counter()
    with open(CLS_PATH, "r", encoding="utf-8-sig", newline="") as fc:
        rc = csv.reader(fc)
        next(rc)
        for row in rc:
            txt = row[0]
            hv = int.from_bytes(blake2b(txt.encode("utf-8"), digest_size=8).digest(), "little")
            if hv in conf_hashes:
                exact_vecs[txt].add(tuple(row[1:]))
                exact_counts[txt] += 1

    conf_texts = {t for t, v in exact_vecs.items() if len(v) > 1}
    conf_rows = sum(exact_counts[t] for t in conf_texts)
    print(f"Unique incorrect_text:      {unique_inc:,}")
    print(f"Repeated groups (>1 row):   {rep_groups:,}")
    print(f"Conflicting groups (exact): {len(conf_texts):,} ({conf_rows:,} rows)")

    vm_end = psutil.virtual_memory()
    print(f"\nRAM after Checkpoint 0: avail={vm_end.available/1024**3:.2f} GiB")


if __name__ == "__main__":
    main()
