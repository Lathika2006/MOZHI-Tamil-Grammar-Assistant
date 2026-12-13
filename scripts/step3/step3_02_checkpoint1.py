"""Step 3 — Steps 2 to 7 (Checkpoint 1):
2. Normalize classification & master copies identically (NFC + collapse/trim spaces; keep U+200B).
3. Apply & verify mapping on normalized texts; inspect U+200B/U+200C/U+200D/U+FEFF.
4. Detect conflicts post-normalization (report pre-existing vs newly created).
5. Quarantine all rows of conflicting normalized incorrect_text groups.
6. Separate unchanged pairs (normalized incorrect == normalized correct).
7. Remove exact duplicates from remaining rows, keeping first occurrence by row_id.
"""

import csv
import hashlib
import os
import re
import sys
import time
import unicodedata
from array import array
from collections import Counter, defaultdict

import numpy as np
import psutil

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ORIG_CLS = os.path.join(BASE_DIR, "dataset", "processed", "classification", "tamilspell_classification.csv")
ORIG_MST = os.path.join(BASE_DIR, "dataset", "master", "tamilspell_master.csv")
OUT_DIR = os.path.join(BASE_DIR, "dataset", "derived", "step3")

CLS_NORM_PATH = os.path.join(OUT_DIR, "classification_normalized.csv")
MST_NORM_PATH = os.path.join(OUT_DIR, "master_normalized.csv")
QUAR_PATH = os.path.join(OUT_DIR, "quarantine_conflicts.csv")
UNCHANGED_PATH = os.path.join(OUT_DIR, "unchanged_pairs_review.csv")
DUP_LOG_PATH = os.path.join(OUT_DIR, "duplicates_removed_log.csv")
DUP_STAT_PATH = os.path.join(OUT_DIR, "duplicate_statistics.csv")
U200B_PATH = os.path.join(OUT_DIR, "u200b_inspection_report.csv")

LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
LBL_IDX = {lbl: idx for idx, lbl in enumerate(LABELS)}
WEIGHTS = [128, 64, 32, 16, 8, 4, 2, 1]
RE_SPACES = re.compile(r"\s+")
blake2b = hashlib.blake2b


def h64(s: str) -> int:
    return int.from_bytes(blake2b(s.encode("utf-8"), digest_size=8).digest(), "little")


def h64_hex(s: str) -> str:
    return blake2b(s.encode("utf-8"), digest_size=8).hexdigest()


def normalize_text(s: str) -> str:
    nfc = unicodedata.normalize("NFC", s)
    return RE_SPACES.sub(" ", nfc).strip()


def mask_from_row(row_labels) -> int:
    m = 0
    for j, val in enumerate(row_labels):
        if val == "1":
            m |= WEIGHTS[j]
    return m


def atomic_finalize(tmp_path: str, final_path: str) -> None:
    if not os.path.exists(tmp_path):
        raise RuntimeError(f"Temp output missing: {tmp_path}")
    if os.path.getsize(tmp_path) == 0:
        raise RuntimeError(f"Temp output empty: {tmp_path}")
    os.replace(tmp_path, final_path)


def check_no_existing_targets(paths) -> None:
    for p in paths:
        if os.path.exists(p):
            raise FileExistsError(f"Refusing to overwrite existing output: {p}")


def find_conflicting_hashes(csv_path: str, text_col_idx: int, label_start_idx: int, total_rows: int) -> tuple[set[int], int, int]:
    """Return (conflicting_64bit_hashes, unique_texts, repeated_groups) using uint64 sorting."""
    hashes = np.empty(total_rows, dtype=np.uint64)
    masks = np.empty(total_rows, dtype=np.uint8)
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        next(r)
        for i, row in enumerate(r):
            hashes[i] = h64(row[text_col_idx])
            masks[i] = mask_from_row(row[label_start_idx:label_start_idx + 8])

    order = np.argsort(hashes, kind="mergesort")
    sh = hashes[order]
    sm = masks[order]
    del hashes, masks, order

    diff = np.empty(total_rows, dtype=bool)
    diff[0] = True
    diff[1:] = sh[1:] != sh[:-1]
    starts = np.flatnonzero(diff)
    ends = np.empty_like(starts)
    ends[:-1] = starts[1:]
    ends[-1] = total_rows
    counts = ends - starts

    same_h = np.zeros(total_rows, dtype=bool)
    same_h[1:] = sh[1:] == sh[:-1]
    mdiff = np.zeros(total_rows, dtype=bool)
    mdiff[1:] = same_h[1:] & (sm[1:] != sm[:-1])
    cs = np.cumsum(mdiff, dtype=np.int64)
    conf_grp = (cs[ends - 1] - cs[starts]) > 0

    conf_hashes = set(int(x) for x in sh[starts[conf_grp]])
    unique_cnt = len(starts)
    rep_cnt = int((counts > 1).sum())
    return conf_hashes, unique_cnt, rep_cnt


def verify_exact_conflicts(csv_path: str, text_col_idx: int, label_start_idx: int, cand_hashes: set[int]) -> set[str]:
    vecs = defaultdict(set)
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            txt = row[text_col_idx]
            if h64(txt) in cand_hashes:
                vecs[txt].add(tuple(row[label_start_idx:label_start_idx + 8]))
    return {t for t, v in vecs.items() if len(v) > 1}


def short_context(s: str, char: str, radius: int = 20) -> str:
    idx = s.find(char)
    if idx < 0:
        return s[:60]
    lo = max(0, idx - radius)
    hi = min(len(s), idx + radius + 1)
    frag = s[lo:hi].replace("\u200b", "<ZWSP>").replace("\u200c", "<ZWNJ>").replace("\u200d", "<ZWJ>").replace("\ufeff", "<FEFF>")
    return ("..." if lo > 0 else "") + frag + ("..." if hi < len(s) else "")


def main() -> None:
    t_start = time.time()
    vm = psutil.virtual_memory()
    print(f"RAM at start: total={vm.total/1024**3:.2f} GiB, avail={vm.available/1024**3:.2f} GiB")

    targets = [CLS_NORM_PATH, MST_NORM_PATH, QUAR_PATH, UNCHANGED_PATH, DUP_LOG_PATH, DUP_STAT_PATH, U200B_PATH]
    check_no_existing_targets(targets)

    # ---------------------------------------------------------
    # Step 2 & U+200B/special char inspection (streaming)
    # ---------------------------------------------------------
    t0 = time.time()
    cls_tmp = CLS_NORM_PATH + ".tmp"
    mst_tmp = MST_NORM_PATH + ".tmp"
    u200b_tmp = U200B_PATH + ".tmp"

    N = 0
    cls_changed = 0
    cls_nfc_changed = 0
    cls_ws_changed = 0
    mst_inc_changed = 0
    mst_cor_changed = 0
    mst_cor_nfc_changed = 0
    mst_cor_ws_changed = 0

    zw_counts = Counter()  # counts of rows & occurrences
    u200b_samples = []

    with open(ORIG_CLS, "r", encoding="utf-8-sig", newline="") as fc_in, \
         open(ORIG_MST, "r", encoding="utf-8-sig", newline="") as fm_in, \
         open(cls_tmp, "w", encoding="utf-8", newline="") as fc_out, \
         open(mst_tmp, "w", encoding="utf-8", newline="") as fm_out, \
         open(u200b_tmp, "w", encoding="utf-8", newline="") as fu_out:

        rc = csv.reader(fc_in)
        rm = csv.reader(fm_in)
        next(rc)
        next(rm)

        wc = csv.writer(fc_out)
        wm = csv.writer(fm_out)
        wu = csv.writer(fu_out)

        wc.writerow(["row_id", "incorrect_text"] + LABELS)
        wm.writerow(["row_id", "incorrect_sentence", "correct_sentence", "error_category_id", "annotation"])
        wu.writerow(["row_id", "field", "char_code", "count", "short_context"])

        for row_id, (row_c, row_m) in enumerate(zip(rc, rm)):
            N += 1
            orig_c_inc = row_c[0]
            nfc_c_inc = unicodedata.normalize("NFC", orig_c_inc)
            norm_c_inc = RE_SPACES.sub(" ", nfc_c_inc).strip()
            if norm_c_inc != orig_c_inc:
                cls_changed += 1
                if nfc_c_inc != orig_c_inc:
                    cls_nfc_changed += 1
                if norm_c_inc != nfc_c_inc:
                    cls_ws_changed += 1

            orig_m_inc = row_m[0]
            orig_m_cor = row_m[1]
            norm_m_inc = normalize_text(orig_m_inc)
            nfc_m_cor = unicodedata.normalize("NFC", orig_m_cor)
            norm_m_cor = RE_SPACES.sub(" ", nfc_m_cor).strip()
            if norm_m_inc != orig_m_inc:
                mst_inc_changed += 1
            if norm_m_cor != orig_m_cor:
                mst_cor_changed += 1
                if nfc_m_cor != orig_m_cor:
                    mst_cor_nfc_changed += 1
                if norm_m_cor != nfc_m_cor:
                    mst_cor_ws_changed += 1

            wc.writerow([row_id, norm_c_inc] + row_c[1:])
            wm.writerow([row_id, norm_m_inc, norm_m_cor, row_m[2], row_m[3]])

            # Inspect U+200B, U+200C, U+200D, U+FEFF on normalized texts
            for field_name, txt in (("incorrect_text", norm_c_inc), ("correct_sentence", norm_m_cor)):
                for ch, code in (("\u200b", "U+200B"), ("\u200c", "U+200C"), ("\u200d", "U+200D"), ("\ufeff", "U+FEFF")):
                    cnt = txt.count(ch)
                    if cnt > 0:
                        zw_counts[(field_name, code, "rows")] += 1
                        zw_counts[(field_name, code, "total_chars")] += cnt
                        ctx = short_context(txt, ch)
                        wu.writerow([row_id, field_name, code, cnt, ctx])
                        if code == "U+200B" and field_name == "incorrect_text" and len(u200b_samples) < 10:
                            u200b_samples.append((row_id, cnt, ctx, norm_m_cor))

    atomic_finalize(cls_tmp, CLS_NORM_PATH)
    atomic_finalize(mst_tmp, MST_NORM_PATH)
    atomic_finalize(u200b_tmp, U200B_PATH)
    print(f"\n=== STEP 2: NORMALIZATION EFFECTS ({time.time()-t0:.1f}s) ===")
    print(f"Total rows written: {N:,}")
    print(f"classification.incorrect_text changed: {cls_changed:,} (NFC changed: {cls_nfc_changed:,}, whitespace changed: {cls_ws_changed:,})")
    print(f"master.incorrect_sentence changed:     {mst_inc_changed:,}")
    print(f"master.correct_sentence changed:       {mst_cor_changed:,} (NFC changed: {mst_cor_nfc_changed:,}, whitespace changed: {mst_cor_ws_changed:,})")
    print("Zero-width / BOM inspection (normalized text):")
    for field_name in ("incorrect_text", "correct_sentence"):
        for code in ("U+200B", "U+200C", "U+200D", "U+FEFF"):
            r_cnt = zw_counts[(field_name, code, "rows")]
            c_cnt = zw_counts[(field_name, code, "total_chars")]
            flag = " [NEEDS REVIEW]" if r_cnt > 0 else ""
            print(f"  {field_name:16s} | {code}: {r_cnt:,} rows ({c_cnt:,} chars){flag}")

    # ---------------------------------------------------------
    # Step 3: Mapping check on normalized files
    # ---------------------------------------------------------
    t1 = time.time()
    norm_text_matches = 0
    norm_text_mismatches = 0
    norm_label_matches = 0
    norm_label_mismatches = 0
    norm_unchanged_total = 0

    with open(CLS_NORM_PATH, "r", encoding="utf-8", newline="") as fc, \
         open(MST_NORM_PATH, "r", encoding="utf-8", newline="") as fm:
        rc = csv.reader(fc); next(rc)
        rm = csv.reader(fm); next(rm)
        for rc_row, rm_row in zip(rc, rm):
            if rc_row[1] == rm_row[1]:
                norm_text_matches += 1
            else:
                norm_text_mismatches += 1
            if rm_row[1] == rm_row[2]:
                norm_unchanged_total += 1
            cm = mask_from_row(rc_row[2:10])
            mm = 0
            for tok in rm_row[4].split("+"):
                mm |= WEIGHTS[LBL_IDX[tok]]
            if cm == mm:
                norm_label_matches += 1
            else:
                norm_label_mismatches += 1

    print(f"\n=== STEP 3: NORMALIZED MAPPING CHECK ({time.time()-t1:.1f}s) ===")
    print(f"Positional row_id alignment text:   {norm_text_matches:,} match / {norm_text_mismatches:,} mismatch")
    print(f"Positional row_id alignment labels: {norm_label_matches:,} match / {norm_label_mismatches:,} mismatch")
    print(f"Unchanged normalized pairs (inc==cor): {norm_unchanged_total:,}")

    # ---------------------------------------------------------
    # Step 4: Detect conflicts BEFORE vs AFTER normalization
    # ---------------------------------------------------------
    t2 = time.time()
    orig_conf_hashes, orig_unique_inc, orig_rep_groups = find_conflicting_hashes(ORIG_CLS, 0, 1, N)
    orig_conf_texts = verify_exact_conflicts(ORIG_CLS, 0, 1, orig_conf_hashes)

    norm_conf_hashes, norm_unique_inc, norm_rep_groups = find_conflicting_hashes(CLS_NORM_PATH, 1, 2, N)
    norm_conf_texts = verify_exact_conflicts(CLS_NORM_PATH, 1, 2, norm_conf_hashes)

    # Check which normalized conflicting texts were already conflicting in original vs newly created
    # Map original conflicting texts through normalize_text to see which norm conflicts came from original conflicts
    orig_conf_normalized = {normalize_text(t) for t in orig_conf_texts}
    preexisting_norm_conf = norm_conf_texts & orig_conf_normalized
    newly_created_norm_conf = norm_conf_texts - orig_conf_normalized

    print(f"\n=== STEP 4: CONFLICT DETECTION POST-NORMALIZATION ({time.time()-t2:.1f}s) ===")
    print(f"Original unique incorrect_text:   {orig_unique_inc:,} | repeated groups: {orig_rep_groups:,} | conflicting groups: {len(orig_conf_texts):,}")
    print(f"Normalized unique incorrect_text: {norm_unique_inc:,} | repeated groups: {norm_rep_groups:,} | conflicting groups: {len(norm_conf_texts):,}")
    print(f"  -> Pre-existing conflicting groups (post-norm): {len(preexisting_norm_conf):,}")
    print(f"  -> Newly created conflicting groups by norm:    {len(newly_created_norm_conf):,}")

    del orig_conf_hashes, orig_conf_texts, orig_conf_normalized, norm_conf_hashes

    # ---------------------------------------------------------
    # Step 5 & 6: Quarantine conflicts & separate unchanged pairs
    # ---------------------------------------------------------
    t3 = time.time()
    quar_tmp = QUAR_PATH + ".tmp"
    unch_tmp = UNCHANGED_PATH + ".tmp"

    quar_rows = 0
    quar_pre_rows = 0
    quar_new_rows = 0
    unchanged_kept_rows = 0
    unchanged_in_quarantine = 0

    # Collect remaining rows metadata for Step 7 (exact deduplication) in compact C-arrays (~42 MB for ~2.02M rows)
    rem_row_ids = array("I")
    rem_h_inc = array("Q")
    rem_h_cor = array("Q")
    rem_masks = bytearray()

    with open(CLS_NORM_PATH, "r", encoding="utf-8", newline="") as fc, \
         open(MST_NORM_PATH, "r", encoding="utf-8", newline="") as fm, \
         open(quar_tmp, "w", encoding="utf-8", newline="") as fq, \
         open(unch_tmp, "w", encoding="utf-8", newline="") as fu:

        rc = csv.reader(fc); next(rc)
        rm = csv.reader(fm); next(rm)
        wq = csv.writer(fq)
        wu_p = csv.writer(fu)

        wq.writerow(["row_id", "incorrect_text", "correct_sentence", "error_category_id", "annotation"] + LABELS + ["conflict_group_hash", "newly_created_by_norm"])
        wu_p.writerow(["row_id", "incorrect_text", "correct_sentence", "error_category_id", "annotation"] + LABELS + ["newly_created_by_norm"])

        for rc_row, rm_row in zip(rc, rm):
            rid = int(rc_row[0])
            inc = rc_row[1]
            cor = rm_row[2]
            cat_id = rm_row[3]
            ann = rm_row[4]
            lbls = rc_row[2:10]

            if inc in norm_conf_texts:
                quar_rows += 1
                is_new = 1 if inc in newly_created_norm_conf else 0
                if is_new:
                    quar_new_rows += 1
                else:
                    quar_pre_rows += 1
                if inc == cor:
                    unchanged_in_quarantine += 1
                wq.writerow([rid, inc, cor, cat_id, ann] + lbls + [h64_hex(inc), is_new])
            elif inc == cor:
                unchanged_kept_rows += 1
                # Note: check if it was unchanged before norm? cat_id=='0' was unchanged before norm
                is_new_unch = 0 if cat_id == "0" else 1
                wu_p.writerow([rid, inc, cor, cat_id, ann] + lbls + [is_new_unch])
            else:
                rem_row_ids.append(rid)
                rem_h_inc.append(h64(inc))
                rem_h_cor.append(h64(cor))
                rem_masks.append(mask_from_row(lbls))

    atomic_finalize(quar_tmp, QUAR_PATH)
    atomic_finalize(unch_tmp, UNCHANGED_PATH)
    del norm_conf_texts, preexisting_norm_conf, newly_created_norm_conf

    M = len(rem_row_ids)
    print(f"\n=== STEP 5 & 6: QUARANTINE & UNCHANGED PAIRS ({time.time()-t3:.1f}s) ===")
    print(f"Quarantined rows total: {quar_rows:,} (pre-existing groups: {quar_pre_rows:,} rows, newly created: {quar_new_rows:,} rows)")
    print(f"Unchanged pairs total (normalized inc==cor): {norm_unchanged_total:,}")
    print(f"  -> Separated to unchanged_pairs_review.csv: {unchanged_kept_rows:,}")
    print(f"  -> Also inside quarantine (not double-counted): {unchanged_in_quarantine:,}")
    print(f"Remaining rows entering exact deduplication: {M:,}")

    # ---------------------------------------------------------
    # Step 7: Exact duplicate removal on remaining M rows
    # Exact duplicate = identical norm incorrect_text AND identical norm correct_sentence AND identical 8-label vector
    # ---------------------------------------------------------
    t4 = time.time()
    arr_rid = np.frombuffer(rem_row_ids, dtype=np.uint32).copy(); del rem_row_ids
    arr_hi = np.frombuffer(rem_h_inc, dtype=np.uint64).copy(); del rem_h_inc
    arr_hc = np.frombuffer(rem_h_cor, dtype=np.uint64).copy(); del rem_h_cor
    arr_mk = np.frombuffer(rem_masks, dtype=np.uint8).copy(); del rem_masks

    order = np.lexsort((arr_rid, arr_mk, arr_hc, arr_hi))
    s_hi = arr_hi[order]
    s_hc = arr_hc[order]
    s_mk = arr_mk[order]
    s_rid = arr_rid[order]
    del arr_hi, arr_hc, arr_mk, arr_rid, order

    same_key = np.zeros(M, dtype=bool)
    same_key[1:] = (s_hi[1:] == s_hi[:-1]) & (s_hc[1:] == s_hc[:-1]) & (s_mk[1:] == s_mk[:-1])
    grp_start_mask = ~same_key
    starts = np.flatnonzero(grp_start_mask)
    ends = np.empty_like(starts)
    ends[:-1] = starts[1:]
    ends[-1] = M
    counts = ends - starts

    dup_grp_indices = np.flatnonzero(counts > 1)
    print(f"\nCandidate duplicate (inc, cor, mask) hash groups: {len(dup_grp_indices):,}")

    # Collect row_ids belonging to candidate duplicate groups for exact-string verification
    cand_rids = {}  # rid -> (kept_rid_est, grp_count)
    for g_idx in dup_grp_indices:
        s_i, e_i = int(starts[g_idx]), int(ends[g_idx])
        for pos in range(s_i, e_i):
            cand_rids[int(s_rid[pos])] = g_idx

    # Also compute per-label counts BEFORE deduplication (over all M remaining rows)
    before_lbl_counts = {}
    for j, lbl in enumerate(LABELS):
        bit = 1 << (7 - j)
        before_lbl_counts[lbl] = int(((s_mk & bit) != 0).sum())

    del s_hi, s_hc, s_mk, s_rid, same_key, grp_start_mask, starts, ends, counts, dup_grp_indices

    # Exact-string verification pass for candidate duplicate groups
    cand_groups = defaultdict(list)  # (inc, cor, lbl_tuple) -> list of (rid, mask_str)
    with open(CLS_NORM_PATH, "r", encoding="utf-8", newline="") as fc, \
         open(MST_NORM_PATH, "r", encoding="utf-8", newline="") as fm:
        rc = csv.reader(fc); next(rc)
        rm = csv.reader(fm); next(rm)
        for rc_row, rm_row in zip(rc, rm):
            rid = int(rc_row[0])
            if rid in cand_rids:
                key = (rc_row[1], rm_row[2], tuple(rc_row[2:10]))
                cand_groups[key].append(rid)

    # Build exact removal log and repetition distribution
    rep_freq_dist = Counter()
    removed_lbl_counts = Counter()
    dup_groups_exact = 0
    dup_rows_removed = 0

    dup_log_tmp = DUP_LOG_PATH + ".tmp"
    with open(dup_log_tmp, "w", encoding="utf-8", newline="") as fdl:
        wdl = csv.writer(fdl)
        wdl.writerow(["removed_row_id", "kept_row_id", "group_key_hash", "duplicate_count", "incorrect_text", "correct_sentence", "labels"])
        # Sort groups deterministically by kept_row_id
        exact_dup_list = []
        for (inc, cor, lbls), rids in cand_groups.items():
            rids.sort()
            cnt = len(rids)
            if cnt > 1:
                dup_groups_exact += 1
                rep_freq_dist[cnt] += 1
                kept_rid = rids[0]
                key_hash = blake2b(f"{inc}\x00{cor}\x00{''.join(lbls)}".encode("utf-8"), digest_size=8).hexdigest()
                lbl_str = "".join(lbls)
                for rem_rid in rids[1:]:
                    dup_rows_removed += 1
                    for j, lbl in enumerate(LABELS):
                        if lbls[j] == "1":
                            removed_lbl_counts[lbl] += 1
                    exact_dup_list.append((rem_rid, kept_rid, key_hash, cnt, inc, cor, lbl_str))
        exact_dup_list.sort(key=lambda x: x[0])
        for item in exact_dup_list:
            wdl.writerow(item)
    atomic_finalize(dup_log_tmp, DUP_LOG_PATH)

    clean_rows = M - dup_rows_removed
    unique_clean_groups = clean_rows  # since exact duplicates removed

    # Write duplicate_statistics.csv atomically
    dup_stat_tmp = DUP_STAT_PATH + ".tmp"
    with open(dup_stat_tmp, "w", encoding="utf-8", newline="") as fds:
        wds = csv.writer(fds)
        wds.writerow(["section", "metric", "before_dedup", "removed", "after_dedup"])
        wds.writerow(["summary", "remaining_rows_before_dedup", M, dup_rows_removed, clean_rows])
        wds.writerow(["summary", "exact_duplicate_groups", dup_groups_exact, "-", "-"])
        for freq, gcnt in sorted(rep_freq_dist.items()):
            wds.writerow(["repetition_freq", f"freq={freq}_groups", gcnt, gcnt * (freq - 1), gcnt])
        for lbl in LABELS:
            b = before_lbl_counts[lbl]
            rem = removed_lbl_counts[lbl]
            wds.writerow(["per_label_positive", lbl, b, rem, b - rem])
    atomic_finalize(dup_stat_tmp, DUP_STAT_PATH)

    print(f"\n=== STEP 7: EXACT DUPLICATE REMOVAL ({time.time()-t4:.1f}s) ===")
    print(f"Exact duplicate groups found: {dup_groups_exact:,}")
    print(f"Exact duplicate rows removed: {dup_rows_removed:,}")
    print(f"Clean rows remaining after dedup: {clean_rows:,}")
    print(f"Repetition frequency distribution (groups): {dict(sorted(rep_freq_dist.items()))}")
    print("Per-label effect of exact deduplication:")
    for lbl in LABELS:
        b = before_lbl_counts[lbl]
        rem = removed_lbl_counts[lbl]
        print(f"  {lbl:8s}: before={b:9,d} | removed={rem:5,d} | after={b-rem:9,d}")

    print("\n=== CHECKPOINT 1: 10 SAMPLE U+200B CONTEXTS (incorrect_text) ===")
    for rid, cnt, ctx, cor in u200b_samples:
        print(f"  row_id={rid} | count={cnt} | context={ctx!r} | cor={cor!r}")

    print("\n=== ROW ACCOUNTING PREVIEW ===")
    print(f"Original rows: {N:,}")
    print(f"  clean + quarantined + unchanged_review + dup_removed = {clean_rows:,} + {quar_rows:,} + {unchanged_kept_rows:,} + {dup_rows_removed:,} = {clean_rows + quar_rows + unchanged_kept_rows + dup_rows_removed:,}")
    print(f"Total elapsed: {time.time()-t_start:.1f}s | Avail RAM: {psutil.virtual_memory().available/1024**3:.2f} GiB")


if __name__ == "__main__":
    main()
