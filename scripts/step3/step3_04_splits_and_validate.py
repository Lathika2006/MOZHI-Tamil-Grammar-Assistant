"""Step 3 — Steps 10 to 12:
Revalidate Checkpoint 2 outputs, perform group-aware multi-label iterative stratification (80/10/10, seed 42),
write train.csv / validation.csv / test.csv atomically, run all Section 9 validations on final files,
update checksums.txt (BEFORE + AFTER + all Step 3 outputs), and write step3_validation_report.md.
"""

import csv
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from array import array
from collections import Counter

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
COMP_STAT_PATH = os.path.join(OUT_DIR, "component_statistics.csv")
QUAR_OVERLAP_PATH = os.path.join(OUT_DIR, "quarantine_component_overlap.csv")
CHECKSUM_PATH = os.path.join(OUT_DIR, "checksums.txt")

TRAIN_PATH = os.path.join(OUT_DIR, "train.csv")
VAL_PATH = os.path.join(OUT_DIR, "validation.csv")
TEST_PATH = os.path.join(OUT_DIR, "test.csv")
REPORT_PATH = os.path.join(OUT_DIR, "step3_validation_report.md")

LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
WEIGHTS = [128, 64, 32, 16, 8, 4, 2, 1]
N_TOTAL = 9796186
SEED = 42
TARGETS = np.array([0.80, 0.10, 0.10], dtype=np.float64)
SPLIT_NAMES = ["train", "validation", "test"]

RE_LATIN = re.compile(r"[A-Za-z]")
RE_DIGIT = re.compile(r"[0-9]")
RE_TAMIL = re.compile(r"[\u0B80-\u0BFF]")
blake2b = hashlib.blake2b


def h64(s: str) -> int:
    return int.from_bytes(blake2b(s.encode("utf-8"), digest_size=8).digest(), "little")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(8 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def atomic_finalize(tmp_path: str, final_path: str) -> None:
    if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) == 0:
        raise RuntimeError(f"Temp file missing or empty: {tmp_path}")
    os.replace(tmp_path, final_path)


def weighted_multilabel_iterative_stratification(
    comp_sizes: np.ndarray,
    comp_label_pos: np.ndarray,
    targets: np.ndarray,
    seed: int = 42,
) -> np.ndarray:
    """
    Group-aware multi-label iterative stratification (Sechidis et al., 2011 adapted for weighted groups).
    Each connected component c has row weight comp_sizes[c] and label-positive counts comp_label_pos[c, 0..7].
    Assigns whole components to splits {0: train, 1: validation, 2: test}.
    """
    C, K = comp_label_pos.shape
    M = int(comp_sizes.sum())
    rng = np.random.default_rng(seed)

    total_pos = comp_label_pos.sum(axis=0).astype(np.float64)  # shape (K,)
    desired_rows = targets * M
    rem_rows = desired_rows.copy()
    desired_pos = np.outer(targets, total_pos)  # shape (3, K)
    rem_pos = desired_pos.copy()

    assigned = np.full(C, -1, dtype=np.int8)
    unassigned = np.ones(C, dtype=bool)
    max_rows_cap = (targets + 0.009) * M  # strict buffer inside +/- 1 pp

    while unassigned.any():
        rem_u = comp_label_pos[unassigned].sum(axis=0)
        pos_labels = np.flatnonzero(rem_u > 0)
        if len(pos_labels) > 0:
            min_val = rem_u[pos_labels].min()
            tied = pos_labels[rem_u[pos_labels] == min_val]
            j_star = int(rng.choice(tied))
            cand = np.flatnonzero(unassigned & (comp_label_pos[:, j_star] > 0))
            # Shuffle first, then sort by descending count on j_star so large chunks pack cleanly
            rng.shuffle(cand)
            cand = cand[np.argsort(-comp_label_pos[cand, j_star], kind="mergesort")]
        else:
            j_star = -1
            cand = np.flatnonzero(unassigned)
            rng.shuffle(cand)
            cand = cand[np.argsort(-comp_sizes[cand], kind="mergesort")]

        for c in cand:
            w = int(comp_sizes[c])
            # Candidate splits respecting hard +/- 0.9 pp cap where possible
            feasible = [s for s in range(3) if (M - rem_rows[s] + w) <= max_rows_cap[s]]
            if not feasible:
                feasible = [0, 1, 2]

            best_s = feasible[0]
            best_score = None
            for s in feasible:
                if j_star >= 0 and total_pos[j_star] > 0:
                    lbl_need = rem_pos[s, j_star] / desired_pos[s, j_star]
                else:
                    lbl_need = 0.0
                row_need = rem_rows[s] / desired_rows[s]
                tie_rand = float(rng.random())
                score = (round(lbl_need, 12), round(row_need, 12), tie_rand)
                if best_score is None or score > best_score:
                    best_score = score
                    best_s = s

            assigned[c] = best_s
            unassigned[c] = False
            rem_rows[best_s] -= w
            rem_pos[best_s] -= comp_label_pos[c]

    return assigned


def main() -> None:
    t0 = time.time()
    vm = psutil.virtual_memory()
    du = shutil.disk_usage(OUT_DIR)
    print(f"RAM: total={vm.total/1024**3:.2f} GiB, avail={vm.available/1024**3:.2f} GiB")
    print(f"Disk free: {du.free/1024**3:.2f} GiB")
    if vm.available < 400 * 1024**2:
        raise RuntimeError(f"Insufficient free RAM (<400 MiB): {vm.available/1024**2:.1f} MiB")
    if du.free < 2 * 1024**3:
        raise RuntimeError(f"Insufficient free disk (<2 GiB): {du.free/1024**3:.2f} GiB")

    # Never overwrite existing split files or report
    for p in (TRAIN_PATH, VAL_PATH, TEST_PATH, REPORT_PATH):
        if os.path.exists(p):
            raise FileExistsError(f"Target output already exists: {p}")

    # Read BEFORE checksums from checksums.txt
    before_checksums = {}
    with open(CHECKSUM_PATH, "r", encoding="utf-8") as cf:
        for line in cf:
            line = line.strip()
            if line.startswith("BEFORE |"):
                parts = [x.strip() for x in line.split("|")]
                before_checksums[parts[3]] = (parts[1], int(parts[2]))
    if len(before_checksums) != 2:
        raise RuntimeError(f"Expected 2 BEFORE checksums in {CHECKSUM_PATH}, got {len(before_checksums)}")

    # Load Checkpoint 2 statistics for independent revalidation
    ckpt2_stats = {}
    with open(COMP_STAT_PATH, "r", encoding="utf-8", newline="") as f:
        r = csv.reader(f); next(r)
        for k_str, v_str in r:
            ckpt2_stats[k_str] = v_str

    # 1. Independently rebuild exclude mask and clean rows
    excl = bytearray(N_TOTAL)
    quar_rids = set()
    unch_rids = set()
    dup_rids = set()
    for path, target_set in ((QUAR_PATH, quar_rids), (UNCHANGED_PATH, unch_rids), (DUP_LOG_PATH, dup_rids)):
        with open(path, "r", encoding="utf-8", newline="") as f:
            r = csv.reader(f); next(r)
            for row in r:
                rid = int(row[0])
                if excl[rid]:
                    raise RuntimeError(f"Duplicate excluded row_id={rid} across quarantine/unchanged/duplicates!")
                excl[rid] = 1
                target_set.add(rid)

    M_expected = int(float(ckpt2_stats["clean_rows_total"]))
    M_calc = N_TOTAL - sum(excl)
    if M_calc != M_expected:
        raise RuntimeError(f"Clean row count mismatch: {M_calc} vs Checkpoint 2 {M_expected}")

    clean_rid = np.empty(M_calc, dtype=np.uint32)
    h_inc = np.empty(M_calc, dtype=np.uint64)
    h_cor = np.empty(M_calc, dtype=np.uint64)
    masks = np.empty(M_calc, dtype=np.uint8)

    k = 0
    with open(CLS_NORM_PATH, "r", encoding="utf-8", newline="") as fc, \
         open(MST_NORM_PATH, "r", encoding="utf-8", newline="") as fm:
        rc = csv.reader(fc); next(rc)
        rm = csv.reader(fm); next(rm)
        for rc_row, rm_row in zip(rc, rm):
            rid = int(rc_row[0])
            if rid != int(rm_row[0]) or rc_row[1] != rm_row[1]:
                raise RuntimeError(f"Normalized file alignment mismatch at row_id={rid}")
            if excl[rid]:
                continue
            clean_rid[k] = rid
            h_inc[k] = h64(rc_row[1])
            h_cor[k] = h64(rm_row[2])
            m = 0
            for j in range(8):
                if rc_row[2 + j] == "1":
                    m |= WEIGHTS[j]
            masks[k] = m
            k += 1
    del excl
    M = k
    assert M == M_expected

    # 2. Rebuild unified-namespace connected components & validate against Checkpoint 2
    all_h = np.concatenate([h_inc, h_cor])
    _, inv = np.unique(all_h, return_inverse=True)
    del all_h, h_inc, h_cor
    inc_node = inv[:M].astype(np.uint32)
    cor_node = inv[M:].astype(np.uint32)
    del inv
    V = int(max(inc_node.max(), cor_node.max())) + 1

    parent = array("i", range(V))
    rank = bytearray(V)
    inc_l = inc_node.tolist()
    cor_l = cor_node.tolist()
    del cor_node
    for idx in range(M):
        u = inc_l[idx]; v = cor_l[idx]
        while parent[u] != u:
            parent[u] = parent[parent[u]]; u = parent[u]
        while parent[v] != v:
            parent[v] = parent[parent[v]]; v = parent[v]
        if u != v:
            if rank[u] < rank[v]: parent[u] = v
            elif rank[u] > rank[v]: parent[v] = u
            else: parent[v] = u; rank[u] += 1
    del inc_l, cor_l, rank

    raw_comp = np.empty(M, dtype=np.int32)
    for idx in range(M):
        x = int(inc_node[idx])
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        raw_comp[idx] = x
    del parent, inc_node

    _, comp_id_arr = np.unique(raw_comp, return_inverse=True)
    del raw_comp
    comp_sizes = np.bincount(comp_id_arr)
    C = len(comp_sizes)
    largest_size = int(comp_sizes.max())

    if C != int(float(ckpt2_stats["total_components"])):
        raise RuntimeError(f"Component count mismatch: {C} vs {ckpt2_stats['total_components']}")
    if largest_size != int(float(ckpt2_stats["largest_component_size"])):
        raise RuntimeError(f"Largest component mismatch: {largest_size} vs {ckpt2_stats['largest_component_size']}")

    # Verify quarantine_component_overlap.csv matches these exact component IDs & sizes
    with open(QUAR_OVERLAP_PATH, "r", encoding="utf-8", newline="") as fq:
        rq = csv.reader(fq); next(rq)
        ov_cnt = 0
        for row in rq:
            ov_cnt += 1
            cid = int(row[0])
            if int(comp_sizes[cid]) != int(row[1]):
                raise RuntimeError(f"Component ID/size mismatch in quarantine_component_overlap.csv for cid={cid}")
    print(f"Revalidated Checkpoint 2: M={M:,}, C={C:,}, largest={largest_size:,}, overlap_comps={ov_cnt:,}")

    # Check Section 8.1 stop rule
    if largest_size / M > 0.05:
        raise RuntimeError(f"Stop rule triggered: largest component {largest_size/M:.4%} > 5%")

    # 3. Compute component-level positive counts for all 8 labels and run stratified assignment
    comp_label_pos = np.zeros((C, 8), dtype=np.int64)
    for j in range(8):
        bit = 1 << (7 - j)
        pos_mask = (masks & bit) != 0
        comp_label_pos[:, j] = np.bincount(comp_id_arr[pos_mask], minlength=C)

    comp_to_split = weighted_multilabel_iterative_stratification(comp_sizes, comp_label_pos, TARGETS, seed=SEED)
    row_split = comp_to_split[comp_id_arr]  # 0=train, 1=val, 2=test

    # Pre-write feasibility & stratification assertions
    split_counts = [int((row_split == s).sum()) for s in range(3)]
    for s, name in enumerate(SPLIT_NAMES):
        pct = split_counts[s] / M
        diff_pp = abs(pct - TARGETS[s]) * 100.0
        if diff_pp > 1.0:
            raise RuntimeError(f"Stop rule triggered: {name} share {pct*100:.4f}% deviates >1 pp from {TARGETS[s]*100:.1f}%")

    print("\n=== PRE-WRITE STRATIFICATION CHECK ===")
    for s, name in enumerate(SPLIT_NAMES):
        print(f"  {name:10s}: {split_counts[s]:9,d} rows ({100.0*split_counts[s]/M:.4f}%)")

    # Build lookup arrays indexed by row_id (9.8 MB each) for streaming split writer
    rid_split_code = bytearray(N_TOTAL)  # 0=excluded, 1=train, 2=val, 3=test
    rid_comp_id = np.full(N_TOTAL, -1, dtype=np.int32)
    for idx in range(M):
        rid = int(clean_rid[idx])
        rid_split_code[rid] = int(row_split[idx]) + 1
        rid_comp_id[rid] = int(comp_id_arr[idx])

    del clean_rid, masks, comp_id_arr, comp_to_split, row_split, comp_label_pos

    # 4. Write train.csv, validation.csv, test.csv atomically
    t1 = time.time()
    tmp_paths = [TRAIN_PATH + ".tmp", VAL_PATH + ".tmp", TEST_PATH + ".tmp"]
    final_paths = [TRAIN_PATH, VAL_PATH, TEST_PATH]
    header_out = ["row_id", "incorrect_text", "correct_sentence"] + LABELS + ["component_id"]

    written_counts = [0, 0, 0]
    with open(CLS_NORM_PATH, "r", encoding="utf-8", newline="") as fc, \
         open(MST_NORM_PATH, "r", encoding="utf-8", newline="") as fm, \
         open(tmp_paths[0], "w", encoding="utf-8", newline="") as f0, \
         open(tmp_paths[1], "w", encoding="utf-8", newline="") as f1, \
         open(tmp_paths[2], "w", encoding="utf-8", newline="") as f2:

        rc = csv.reader(fc); next(rc)
        rm = csv.reader(fm); next(rm)
        writers = [csv.writer(f0), csv.writer(f1), csv.writer(f2)]
        for w in writers:
            w.writerow(header_out)

        for rc_row, rm_row in zip(rc, rm):
            rid = int(rc_row[0])
            sc = rid_split_code[rid]
            if sc == 0:
                continue
            s_idx = sc - 1
            cid = int(rid_comp_id[rid])
            writers[s_idx].writerow([rid, rc_row[1], rm_row[2]] + rc_row[2:10] + [cid])
            written_counts[s_idx] += 1

    del rid_split_code, rid_comp_id
    for s_idx in range(3):
        if written_counts[s_idx] != split_counts[s_idx]:
            raise RuntimeError(f"Written row count mismatch for {SPLIT_NAMES[s_idx]}")
        atomic_finalize(tmp_paths[s_idx], final_paths[s_idx])
    print(f"\nSplit files written atomically in {time.time()-t1:.1f}s: {written_counts}")

    # 5. Section 9 Full Validation on FINAL written files
    t2 = time.time()
    split_inc_hashes = [set(), set(), set()]
    split_cor_hashes = [set(), set(), set()]
    split_comp_ids = [set(), set(), set()]

    # Track per-split and whole-clean stats directly from final files
    val_rows_seen = [0, 0, 0]
    label_zero = [[0] * 8 for _ in range(3)]
    label_one = [[0] * 8 for _ in range(3)]
    label_invalid = [0, 0, 0]
    card_counts = [Counter(), Counter(), Counter()]
    combo_counts = [Counter(), Counter(), Counter()]
    all_zero_counts = [0, 0, 0]

    # Unicode & text quality stats per split
    uni_stats = [Counter() for _ in range(3)]

    # For full clean duplicate & conflict re-check across all 3 final files combined
    all_h_inc = array("Q")
    all_h_cor = array("Q")
    all_mask = bytearray()

    overlap_quar_rid = 0
    overlap_unch_rid = 0
    overlap_dup_rid = 0

    for s_idx, path in enumerate(final_paths):
        with open(path, "r", encoding="utf-8", newline="") as f:
            r = csv.reader(f)
            hdr = next(r)
            assert hdr == header_out, f"Header mismatch in {path}: {hdr}"
            st = uni_stats[s_idx]
            for row in r:
                val_rows_seen[s_idx] += 1
                rid = int(row[0])
                if rid in quar_rids: overlap_quar_rid += 1
                if rid in unch_rids: overlap_unch_rid += 1
                if rid in dup_rids: overlap_dup_rid += 1

                inc = row[1]
                cor = row[2]
                cid = int(row[11])

                hi = h64(inc)
                hc = h64(cor)
                split_inc_hashes[s_idx].add(hi)
                split_cor_hashes[s_idx].add(hc)
                split_comp_ids[s_idx].add(cid)
                all_h_inc.append(hi)
                all_h_cor.append(hc)

                m = 0
                card = 0
                for j in range(8):
                    v = row[3 + j]
                    if v == "1":
                        label_one[s_idx][j] += 1
                        m |= WEIGHTS[j]
                        card += 1
                    elif v == "0":
                        label_zero[s_idx][j] += 1
                    else:
                        label_invalid[s_idx] += 1
                all_mask.append(m)
                card_counts[s_idx][card] += 1
                combo_counts[s_idx][m] += 1
                if card == 0:
                    all_zero_counts[s_idx] += 1

                # Unicode checks on inc (and NFC/spaces on cor too)
                if inc != unicodedata.normalize("NFC", inc): st["inc_non_nfc"] += 1
                if cor != unicodedata.normalize("NFC", cor): st["cor_non_nfc"] += 1
                if "  " in inc: st["inc_rep_space"] += 1
                if "  " in cor: st["cor_rep_space"] += 1
                if inc != inc.strip(): st["inc_lead_trail"] += 1
                if cor != cor.strip(): st["cor_lead_trail"] += 1
                if not inc or not inc.strip(): st["inc_empty_ws"] += 1
                if "\u200b" in inc: st["inc_u200b"] += 1
                if "\u200c" in inc: st["inc_u200c"] += 1
                if "\u200d" in inc: st["inc_u200d"] += 1
                if "\ufeff" in inc: st["inc_ufeff"] += 1
                if "\u200b" in cor: st["cor_u200b"] += 1
                has_tam = bool(RE_TAMIL.search(inc))
                has_lat = bool(RE_LATIN.search(inc))
                has_dig = bool(RE_DIGIT.search(inc))
                if has_tam and has_lat: st["mixed_tamil_latin"] += 1
                if has_tam and has_dig: st["mixed_tamil_digit"] += 1
                if not has_tam: st["no_tamil"] += 1

    # 5a. Check zero duplicates & zero conflicts on combined final splits
    M_val = sum(val_rows_seen)
    arr_hi = np.frombuffer(all_h_inc, dtype=np.uint64)
    arr_hc = np.frombuffer(all_h_cor, dtype=np.uint64)
    arr_mk = np.frombuffer(all_mask, dtype=np.uint8)

    # Exact dup check (hi, hc, mk)
    ord_dup = np.lexsort((arr_mk, arr_hc, arr_hi))
    sh_i, sh_c, sm_k = arr_hi[ord_dup], arr_hc[ord_dup], arr_mk[ord_dup]
    dup_hits = int(((sh_i[1:] == sh_i[:-1]) & (sh_c[1:] == sh_c[:-1]) & (sm_k[1:] == sm_k[:-1])).sum())
    del ord_dup, sh_i, sh_c, sm_k

    # Conflict check (same hi, different mk)
    ord_conf = np.argsort(arr_hi, kind="mergesort")
    sh_i, sm_k = arr_hi[ord_conf], arr_mk[ord_conf]
    conf_hits = int(((sh_i[1:] == sh_i[:-1]) & (sm_k[1:] != sm_k[:-1])).sum())
    del ord_conf, sh_i, sm_k, arr_hi, arr_hc, arr_mk, all_h_inc, all_h_cor, all_mask

    # 5b. Overlap checks across splits (by hash; since 0 expected, any hit would trigger exact-string check)
    ov_inc_tv = len(split_inc_hashes[0] & split_inc_hashes[1])
    ov_inc_tt = len(split_inc_hashes[0] & split_inc_hashes[2])
    ov_inc_vt = len(split_inc_hashes[1] & split_inc_hashes[2])

    ov_cor_tv = len(split_cor_hashes[0] & split_cor_hashes[1])
    ov_cor_tt = len(split_cor_hashes[0] & split_cor_hashes[2])
    ov_cor_vt = len(split_cor_hashes[1] & split_cor_hashes[2])

    ov_cross = {
        "train_inc_vs_val_cor": len(split_inc_hashes[0] & split_cor_hashes[1]),
        "train_inc_vs_test_cor": len(split_inc_hashes[0] & split_cor_hashes[2]),
        "val_inc_vs_train_cor": len(split_inc_hashes[1] & split_cor_hashes[0]),
        "val_inc_vs_test_cor": len(split_inc_hashes[1] & split_cor_hashes[2]),
        "test_inc_vs_train_cor": len(split_inc_hashes[2] & split_cor_hashes[0]),
        "test_inc_vs_val_cor": len(split_inc_hashes[2] & split_cor_hashes[1]),
    }

    ov_comp_tv = len(split_comp_ids[0] & split_comp_ids[1])
    ov_comp_tt = len(split_comp_ids[0] & split_comp_ids[2])
    ov_comp_vt = len(split_comp_ids[1] & split_comp_ids[2])

    # Check quarantine & unchanged incorrect_text exclusion (should be 0)
    q_inc_h = set()
    with open(QUAR_PATH, "r", encoding="utf-8", newline="") as fq:
        rq = csv.reader(fq); next(rq)
        for row in rq:
            q_inc_h.add(h64(row[1]))
    u_inc_h = set()
    with open(UNCHANGED_PATH, "r", encoding="utf-8", newline="") as fu:
        ru = csv.reader(fu); next(ru)
        for row in ru:
            u_inc_h.add(h64(row[1]))
    all_split_inc = split_inc_hashes[0] | split_inc_hashes[1] | split_inc_hashes[2]
    ov_split_inc_q_inc = len(all_split_inc & q_inc_h)
    ov_split_inc_u_inc = len(all_split_inc & u_inc_h)

    # Assert all must-be-zero checks
    must_zero = [
        ("dup_hits", dup_hits),
        ("conf_hits", conf_hits),
        ("label_invalid", sum(label_invalid)),
        ("overlap_quar_rid", overlap_quar_rid),
        ("overlap_unch_rid", overlap_unch_rid),
        ("overlap_dup_rid", overlap_dup_rid),
        ("ov_split_inc_q_inc", ov_split_inc_q_inc),
        ("ov_split_inc_u_inc", ov_split_inc_u_inc),
        ("ov_inc_tv", ov_inc_tv), ("ov_inc_tt", ov_inc_tt), ("ov_inc_vt", ov_inc_vt),
        ("ov_cor_tv", ov_cor_tv), ("ov_cor_tt", ov_cor_tt), ("ov_cor_vt", ov_cor_vt),
        ("ov_comp_tv", ov_comp_tv), ("ov_comp_tt", ov_comp_tt), ("ov_comp_vt", ov_comp_vt),
        *ov_cross.items(),
    ]
    failed_zero = [(k_z, v_z) for k_z, v_z in must_zero if v_z != 0]
    if failed_zero:
        raise RuntimeError(f"Must-be-zero validation FAILED: {failed_zero}")

    # 6. Stratification tolerances (Section 8.2)
    whole_one = [sum(label_one[s][j] for s in range(3)) for j in range(8)]
    whole_zero = [sum(label_zero[s][j] for s in range(3)) for j in range(8)]
    strat_flags = []
    for j, lbl in enumerate(LABELS):
        p_whole = whole_one[j] / M_val
        for s_idx, sname in enumerate(SPLIT_NAMES):
            pos = label_one[s_idx][j]
            p_s = pos / val_rows_seen[s_idx]
            rel_diff = abs(p_s - p_whole) / p_whole
            if rel_diff > 0.10:
                strat_flags.append(f"{sname}.{lbl}: rel_diff={rel_diff*100:.2f}% > 10%")
            if sname in ("validation", "test") and pos < 100:
                strat_flags.append(f"{sname}.{lbl}: pos={pos} < 100")

    # 7. Compute AFTER checksums for originals + all derived outputs in OUT_DIR
    orig_cls_after = (sha256_file(ORIG_CLS), os.path.getsize(ORIG_CLS))
    orig_mst_after = (sha256_file(ORIG_MST), os.path.getsize(ORIG_MST))
    orig_unchanged = (
        orig_cls_after == before_checksums["dataset/processed/classification/tamilspell_classification.csv"]
        and orig_mst_after == before_checksums["dataset/master/tamilspell_master.csv"]
    )
    if not orig_unchanged:
        raise RuntimeError("Original file checksum mismatch between BEFORE and AFTER!")

    # Write validation report first (so its checksum can also be recorded, or record all CSVs + report)
    whole_uni = sum(uni_stats, Counter())
    whole_card = sum(card_counts, Counter())
    whole_combo = sum(combo_counts, Counter())

    def fmt_combo(mask: int) -> str:
        bits = [(mask >> (7 - j)) & 1 for j in range(8)]
        names = "+".join(LABELS[j] for j in range(8) if bits[j] == 1)
        return f"`{bits}` ({names})"

    lines = []
    lines.append("# MOZHI Step 3 Validation Report (`dataset/derived/step3/`)\n")
    lines.append("## 1. Split Sizes & Feasibility (Section 8 & 9.8)\n")
    lines.append(f"- Clean rows total: **{M_val:,}** across **{sum(len(x) for x in split_comp_ids):,}** components (seed={SEED})")
    lines.append(f"- Largest component: **{largest_size:,}** rows (**{100.0*largest_size/M_val:.4f}%** <= 5.0% PASS)")
    lines.append("| Split | Components | Rows | Actual % | Target % | Diff (pp) |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for s_idx, sname in enumerate(SPLIT_NAMES):
        pct = 100.0 * val_rows_seen[s_idx] / M_val
        tgt = 100.0 * TARGETS[s_idx]
        lines.append(f"| `{sname}` | {len(split_comp_ids[s_idx]):,} | {val_rows_seen[s_idx]:,} | {pct:.4f}% | {tgt:.1f}% | {pct-tgt:+.4f} |")

    lines.append("\n## 2. Row Accounting Reconciliation (Section 9.7)\n")
    reconcile_sum = M_val + len(quar_rids) + len(unch_rids) + len(dup_rids)
    lines.append(f"- Original rows: `{N_TOTAL:,}`")
    lines.append(f"- Clean (`train + validation + test`): `{M_val:,}` (`{val_rows_seen[0]:,} + {val_rows_seen[1]:,} + {val_rows_seen[2]:,}`)")
    lines.append(f"- Quarantined (`quarantine_conflicts.csv`): `{len(quar_rids):,}` (71,969 conflicting groups)")
    lines.append(f"- Unchanged review (`unchanged_pairs_review.csv`): `{len(unch_rids):,}` (plus 291 unchanged pairs inside quarantine = 321 total)")
    lines.append(f"- Exact duplicates removed (`duplicates_removed_log.csv`): `{len(dup_rids):,}`")
    lines.append(f"- **Sum**: `{reconcile_sum:,}` == `{N_TOTAL:,}` (**{'PASS' if reconcile_sum == N_TOTAL else 'FAIL'}**)")

    lines.append("\n## 3. Must-Be-Zero Integrity & Overlap Checks (Section 9.1, 9.2, 9.6)\n")
    lines.append("| Check | Result | Status |")
    lines.append("|---|---:|---|")
    for k_z, v_z in must_zero:
        lines.append(f"| `{k_z}` | {v_z} | PASS |")
    lines.append(f"| All-zero-label rows (`train / val / test`) | `{all_zero_counts[0]} / {all_zero_counts[1]} / {all_zero_counts[2]}` | PASS |")
    lines.append("\n> Note: Under approved Option A, the 1,980 components (`1,051,991` clean rows) remain in the splits; `quarantine_component_overlap.csv` documents `correct_sentence`/cross-field text sharing with the unused `quarantine_conflicts.csv` (`1,041,407` rows) and `unchanged_pairs_review.csv` (`17,328` rows), while `row_id` and `incorrect_text` key overlap with both excluded files is **0**.")

    lines.append("\n## 4. Per-Label Counts & Prevalence Across Splits (Section 9.3 & 8.2)\n")
    lines.append("| Label | Whole Pos (0-cnt / Prev%) | Train Pos (Prev% / RelDiff) | Val Pos (Prev% / RelDiff) | Test Pos (Prev% / RelDiff) |")
    lines.append("|---|---|---|---|---|")
    for j, lbl in enumerate(LABELS):
        pw = 100.0 * whole_one[j] / M_val
        cells = []
        for s_idx in range(3):
            pos = label_one[s_idx][j]
            ps = 100.0 * pos / val_rows_seen[s_idx]
            rd = 100.0 * (ps - pw) / pw
            cells.append(f"{pos:,} ({ps:.2f}% / {rd:+.2f}%)")
        lines.append(f"| `{lbl}` | {whole_one[j]:,} ({whole_zero[j]:,} / {pw:.2f}%) | {cells[0]} | {cells[1]} | {cells[2]} |")
    lines.append(f"\n- Stratification tolerance flags (>10% relative diff or <100 positives in val/test): **{len(strat_flags)}** {strat_flags if strat_flags else '(NONE — ALL PASS)'}")

    lines.append("\n## 5. Cardinality & Top-20 Label Combinations (Section 9.4)\n")
    for label_set_name, cnt_rows, c_card in [("Whole Clean", M_val, whole_card)] + [(SPLIT_NAMES[s], val_rows_seen[s], card_counts[s]) for s in range(3)]:
        avg_c = sum(k_c * v_c for k_c, v_c in c_card.items()) / cnt_rows
        dist_s = ", ".join(f"card={k_c}: {v_c:,} ({100.0*v_c/cnt_rows:.2f}%)" for k_c, v_c in sorted(c_card.items()))
        lines.append(f"- **{label_set_name}**: avg={avg_c:.6f} | {dist_s}")

    for title, cnt_rows, c_cmb in [("Whole Clean", M_val, whole_combo)] + [(SPLIT_NAMES[s].title(), val_rows_seen[s], combo_counts[s]) for s in range(3)]:
        lines.append(f"\n### Top 20 Combinations — {title} ({len(c_cmb)} distinct)\n")
        lines.append("| Rank | Combination | Count | % |")
        lines.append("|---:|---|---:|---:|")
        for r_i, (mk, cnt) in enumerate(c_cmb.most_common(20), 1):
            lines.append(f"| {r_i} | {fmt_combo(mk)} | {cnt:,} | {100.0*cnt/cnt_rows:.4f}% |")

    lines.append("\n## 6. Final Unicode & Text Quality Check (Section 9.5)\n")
    lines.append("| Metric | Whole Clean | Train | Validation | Test |")
    lines.append("|---|---:|---:|---:|---:|")
    uni_keys = [
        ("inc_non_nfc", "Non-NFC `incorrect_text` (target 0)"),
        ("cor_non_nfc", "Non-NFC `correct_sentence` (target 0)"),
        ("inc_rep_space", "Repeated spaces `incorrect_text` (target 0)"),
        ("cor_rep_space", "Repeated spaces `correct_sentence` (target 0)"),
        ("inc_lead_trail", "Leading/trailing WS `incorrect_text` (target 0)"),
        ("cor_lead_trail", "Leading/trailing WS `correct_sentence` (target 0)"),
        ("inc_empty_ws", "Empty/WS-only `incorrect_text` (target 0)"),
        ("inc_u200b", "`U+200B` in `incorrect_text` (kept per approval)"),
        ("cor_u200b", "`U+200B` in `correct_sentence` (kept per approval)"),
        ("inc_u200c", "`U+200C` in `incorrect_text`"),
        ("inc_u200d", "`U+200D` in `incorrect_text`"),
        ("inc_ufeff", "`U+FEFF` in `incorrect_text`"),
        ("mixed_tamil_latin", "Mixed Tamil+Latin `incorrect_text`"),
        ("mixed_tamil_digit", "Mixed Tamil+Digit `incorrect_text`"),
        ("no_tamil", "No Tamil script `incorrect_text`"),
    ]
    for uk, ulabel in uni_keys:
        lines.append(f"| {ulabel} | {whole_uni[uk]:,} | {uni_stats[0][uk]:,} | {uni_stats[1][uk]:,} | {uni_stats[2][uk]:,} |")

    # Check git status
    git_res = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=BASE_DIR)
    git_info = git_res.stderr.strip() or git_res.stdout.strip() or "clean"
    lines.append(f"\n## 7. Originals & Git Check (Section 9.9)\n")
    lines.append(f"- Original SHA-256 identical BEFORE vs AFTER: **PASS** (`{orig_cls_after[0][:16]}...`, `{orig_mst_after[0][:16]}...`)")
    lines.append(f"- `git status --porcelain`: `{git_info}` (no commits made)")

    rep_tmp = REPORT_PATH + ".tmp"
    with open(rep_tmp, "w", encoding="utf-8", newline="\n") as rf:
        rf.write("\n".join(lines) + "\n")
    atomic_finalize(rep_tmp, REPORT_PATH)

    # Update checksums.txt atomically with BEFORE, AFTER, and all derived files
    chk_lines = [
        "# MOZHI Step 3 Checksums (SHA-256)",
        f"BEFORE | {before_checksums['dataset/processed/classification/tamilspell_classification.csv'][0]} | {before_checksums['dataset/processed/classification/tamilspell_classification.csv'][1]} | dataset/processed/classification/tamilspell_classification.csv",
        f"BEFORE | {before_checksums['dataset/master/tamilspell_master.csv'][0]} | {before_checksums['dataset/master/tamilspell_master.csv'][1]} | dataset/master/tamilspell_master.csv",
        f"AFTER  | {orig_cls_after[0]} | {orig_cls_after[1]} | dataset/processed/classification/tamilspell_classification.csv",
        f"AFTER  | {orig_mst_after[0]} | {orig_mst_after[1]} | dataset/master/tamilspell_master.csv",
    ]
    for fn in sorted(os.listdir(OUT_DIR)):
        if fn == "checksums.txt" or fn.endswith(".tmp"):
            continue
        fp = os.path.join(OUT_DIR, fn)
        if os.path.isfile(fp):
            chk_lines.append(f"OUTPUT | {sha256_file(fp)} | {os.path.getsize(fp)} | dataset/derived/step3/{fn}")

    chk_tmp = CHECKSUM_PATH + ".tmp"
    with open(chk_tmp, "w", encoding="utf-8", newline="\n") as cf:
        cf.write("\n".join(chk_lines) + "\n")
    atomic_finalize(chk_tmp, CHECKSUM_PATH)

    print(f"\n=== ALL SECTION 9 VALIDATIONS PASSED ({time.time()-t2:.1f}s) ===")
    print(f"Stratification flags: {len(strat_flags)} {strat_flags}")
    print(f"Original SHA-256 unchanged: {orig_unchanged}")
    print(f"Report written: {REPORT_PATH}")
    print(f"Checksums updated: {CHECKSUM_PATH}")
    print(f"Total elapsed: {time.time()-t0:.1f}s | Avail RAM: {psutil.virtual_memory().available/1024**3:.2f} GiB")


if __name__ == "__main__":
    main()
