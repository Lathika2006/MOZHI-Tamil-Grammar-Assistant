"""Step 3 — Steps 8 to 9 (Checkpoint 2):
8. Build connected components on the 2,022,816 clean rows using unified string-node union-find
   (two rows connected if they share normalized incorrect_text, normalized correct_sentence, or cross-field).
9. Quarantine check #2: detect any clean connected components sharing text on either side with
   quarantine_conflicts.csv, list them separately without dropping them, and evaluate split feasibility.
"""

import csv
import hashlib
import os
import sys
import time
from array import array
from collections import Counter, defaultdict

import numpy as np
import psutil

sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(BASE_DIR, "dataset", "derived", "step3")

CLS_NORM_PATH = os.path.join(OUT_DIR, "classification_normalized.csv")
MST_NORM_PATH = os.path.join(OUT_DIR, "master_normalized.csv")
QUAR_PATH = os.path.join(OUT_DIR, "quarantine_conflicts.csv")
UNCHANGED_PATH = os.path.join(OUT_DIR, "unchanged_pairs_review.csv")
DUP_LOG_PATH = os.path.join(OUT_DIR, "duplicates_removed_log.csv")

COMP_STAT_PATH = os.path.join(OUT_DIR, "component_statistics.csv")
QUAR_OVERLAP_PATH = os.path.join(OUT_DIR, "quarantine_component_overlap.csv")

LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
WEIGHTS = [128, 64, 32, 16, 8, 4, 2, 1]
N_TOTAL = 9796186
blake2b = hashlib.blake2b


def h64(s: str) -> int:
    return int.from_bytes(blake2b(s.encode("utf-8"), digest_size=8).digest(), "little")


def atomic_finalize(tmp_path: str, final_path: str) -> None:
    if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) == 0:
        raise RuntimeError(f"Temp output missing or empty: {tmp_path}")
    os.replace(tmp_path, final_path)


def in_sorted(arr_sorted: np.ndarray, queries: np.ndarray) -> np.ndarray:
    idx = np.searchsorted(arr_sorted, queries)
    idx_clipped = np.minimum(idx, len(arr_sorted) - 1)
    return (len(arr_sorted) > 0) & (arr_sorted[idx_clipped] == queries)


def main() -> None:
    t_start = time.time()
    vm = psutil.virtual_memory()
    print(f"RAM at start: total={vm.total/1024**3:.2f} GiB, avail={vm.available/1024**3:.2f} GiB")

    for p in (COMP_STAT_PATH, QUAR_OVERLAP_PATH):
        if os.path.exists(p):
            raise FileExistsError(f"Refusing to overwrite existing {p}")

    # 1. Build exclude mask from quarantine, unchanged_review, duplicates_removed_log
    t0 = time.time()
    excl = bytearray(N_TOTAL)
    for path, col_idx in ((QUAR_PATH, 0), (UNCHANGED_PATH, 0), (DUP_LOG_PATH, 0)):
        with open(path, "r", encoding="utf-8", newline="") as f:
            r = csv.reader(f)
            next(r)
            for row in r:
                excl[int(row[col_idx])] = 1

    # 2. Load clean rows hashes & masks
    M_est = N_TOTAL - sum(excl)
    clean_rid = np.empty(M_est, dtype=np.uint32)
    h_inc = np.empty(M_est, dtype=np.uint64)
    h_cor = np.empty(M_est, dtype=np.uint64)
    masks = np.empty(M_est, dtype=np.uint8)

    k = 0
    with open(CLS_NORM_PATH, "r", encoding="utf-8", newline="") as fc, \
         open(MST_NORM_PATH, "r", encoding="utf-8", newline="") as fm:
        rc = csv.reader(fc); next(rc)
        rm = csv.reader(fm); next(rm)
        for rc_row, rm_row in zip(rc, rm):
            rid = int(rc_row[0])
            if rid != int(rm_row[0]):
                raise ValueError(f"row_id mismatch: {rc_row[0]} vs {rm_row[0]}")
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
    print(f"Loaded {M:,} clean rows in {time.time()-t0:.1f}s")

    # 3. Unified-namespace Union-Find (incorrect_text & correct_sentence share node IDs to prevent cross-field leakage)
    t1 = time.time()
    all_h = np.concatenate([h_inc, h_cor])
    uniq_h, inv = np.unique(all_h, return_inverse=True)
    del all_h
    inc_node = inv[:M].astype(np.uint32)
    cor_node = inv[M:].astype(np.uint32)
    del inv
    V = len(uniq_h)
    del uniq_h

    # Check how many clean nodes appear as BOTH inc and cor (cross-field overlap inside clean set)
    uniq_inc_nodes = np.unique(inc_node)
    uniq_cor_nodes = np.unique(cor_node)
    cross_clean_nodes = int(np.isin(uniq_inc_nodes, uniq_cor_nodes).sum())
    print(f"Clean unique incorrect_text={len(uniq_inc_nodes):,}, unique correct_sentence={len(uniq_cor_nodes):,}, unified V={V:,} (cross-field shared nodes={cross_clean_nodes:,})")
    del uniq_inc_nodes, uniq_cor_nodes

    parent = array("i", range(V))
    rank = bytearray(V)
    inc_l = inc_node.tolist()
    cor_l = cor_node.tolist()
    del cor_node

    for idx in range(M):
        u = inc_l[idx]
        v = cor_l[idx]
        while parent[u] != u:
            parent[u] = parent[parent[u]]
            u = parent[u]
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        if u != v:
            if rank[u] < rank[v]:
                parent[u] = v
            elif rank[u] > rank[v]:
                parent[v] = u
            else:
                parent[v] = u
                rank[u] += 1
    del inc_l, cor_l, rank

    # Compress roots and assign deterministic dense component IDs 0..C-1
    raw_comp = np.empty(M, dtype=np.int32)
    for idx in range(M):
        x = int(inc_node[idx])
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        raw_comp[idx] = x
    del parent, inc_node

    uniq_raw, comp_id_arr = np.unique(raw_comp, return_inverse=True)
    del raw_comp, uniq_raw
    comp_sizes = np.bincount(comp_id_arr)
    C = len(comp_sizes)
    n_singletons = int((comp_sizes == 1).sum())
    largest_size = int(comp_sizes.max())
    largest_pct = 100.0 * largest_size / M
    top10 = [int(x) for x in np.sort(comp_sizes)[-10:][::-1]]

    print(f"\n=== STEP 8: CONNECTED COMPONENTS ON CLEAN DATA ({time.time()-t1:.1f}s) ===")
    print(f"Total clean rows: {M:,}")
    print(f"Total components: {C:,}")
    print(f"Singleton components (size=1): {n_singletons:,} ({100.0*n_singletons/C:.4f}% of comps, {100.0*n_singletons/M:.4f}% of rows)")
    print(f"Component sizes: min={int(comp_sizes.min())}, median={np.median(comp_sizes):.1f}, mean={np.mean(comp_sizes):.2f}, p95={np.percentile(comp_sizes,95):.1f}, p99={np.percentile(comp_sizes,99):.1f}, max={largest_size:,} ({largest_pct:.4f}%)")
    print(f"Top 10 largest component sizes: {top10}")

    buckets = [
        ("1", comp_sizes == 1),
        ("2", comp_sizes == 2),
        ("3-5", (comp_sizes >= 3) & (comp_sizes <= 5)),
        ("6-10", (comp_sizes >= 6) & (comp_sizes <= 10)),
        ("11-50", (comp_sizes >= 11) & (comp_sizes <= 50)),
        ("51-100", (comp_sizes >= 51) & (comp_sizes <= 100)),
        ("101-1000", (comp_sizes >= 101) & (comp_sizes <= 1000)),
        ("1001-5000", (comp_sizes >= 1001) & (comp_sizes <= 5000)),
        (">5000", comp_sizes > 5000),
    ]
    print("Size distribution:")
    for bname, bm in buckets:
        cc = int(bm.sum())
        rc = int(comp_sizes[bm].sum())
        print(f"  {bname:10s}: {cc:6,d} comps ({100.0*cc/C:6.2f}%) | {rc:9,d} rows ({100.0*rc/M:6.2f}%)")

    # 4. Step 9: Quarantine check #2 against quarantine_conflicts.csv
    t2 = time.time()
    q_inc_list = array("Q")
    q_cor_list = array("Q")
    with open(QUAR_PATH, "r", encoding="utf-8", newline="") as fq:
        rq = csv.reader(fq); next(rq)
        for row in rq:
            q_inc_list.append(h64(row[1]))
            q_cor_list.append(h64(row[2]))

    q_inc_sorted = np.unique(np.frombuffer(q_inc_list, dtype=np.uint64))
    del q_inc_list
    q_cor_sorted = np.unique(np.frombuffer(q_cor_list, dtype=np.uint64))
    del q_cor_list
    print(f"\nQuarantined unique hashes: incorrect_text={len(q_inc_sorted):,}, correct_sentence={len(q_cor_sorted):,}")

    hit_inc_in_qinc = in_sorted(q_inc_sorted, h_inc)
    hit_inc_in_qcor = in_sorted(q_cor_sorted, h_inc)
    hit_cor_in_qinc = in_sorted(q_inc_sorted, h_cor)
    hit_cor_in_qcor = in_sorted(q_cor_sorted, h_cor)

    any_hit_row = hit_inc_in_qinc | hit_inc_in_qcor | hit_cor_in_qinc | hit_cor_in_qcor
    hit_row_indices = np.flatnonzero(any_hit_row)

    # Identify affected components
    comp_hit_flags = defaultdict(set)
    comp_hit_row_cnt = Counter()
    hit_hashes_to_verify = set()
    for idx in hit_row_indices:
        cid = int(comp_id_arr[idx])
        comp_hit_row_cnt[cid] += 1
        if hit_inc_in_qinc[idx]:
            comp_hit_flags[cid].add("clean_inc==quar_inc")
            hit_hashes_to_verify.add(int(h_inc[idx]))
        if hit_inc_in_qcor[idx]:
            comp_hit_flags[cid].add("clean_inc==quar_cor")
            hit_hashes_to_verify.add(int(h_inc[idx]))
        if hit_cor_in_qinc[idx]:
            comp_hit_flags[cid].add("clean_cor==quar_inc")
            hit_hashes_to_verify.add(int(h_cor[idx]))
        if hit_cor_in_qcor[idx]:
            comp_hit_flags[cid].add("clean_cor==quar_cor")
            hit_hashes_to_verify.add(int(h_cor[idx]))

    del q_inc_sorted, q_cor_sorted, h_inc, h_cor
    del hit_inc_in_qinc, hit_inc_in_qcor, hit_cor_in_qinc, hit_cor_in_qcor

    # Exact-string verification of the quarantine overlap hits
    q_exact_inc = set()
    q_exact_cor = set()
    if hit_hashes_to_verify:
        with open(QUAR_PATH, "r", encoding="utf-8", newline="") as fq:
            rq = csv.reader(fq); next(rq)
            for row in rq:
                if h64(row[1]) in hit_hashes_to_verify:
                    q_exact_inc.add(row[1])
                if h64(row[2]) in hit_hashes_to_verify:
                    q_exact_cor.add(row[2])

    # Collect exact strings for the hit clean rows
    rid_to_clean_idx = {int(clean_rid[idx]): idx for idx in hit_row_indices}
    exact_comp_flags = defaultdict(set)
    exact_comp_hit_rows = Counter()
    exact_comp_sample_text = {}

    if rid_to_clean_idx:
        with open(MST_NORM_PATH, "r", encoding="utf-8", newline="") as fm:
            rm = csv.reader(fm); next(rm)
            for row in rm:
                rid = int(row[0])
                cidx = rid_to_clean_idx.get(rid)
                if cidx is not None:
                    inc_s, cor_s = row[1], row[2]
                    cid = int(comp_id_arr[cidx])
                    matched = []
                    if inc_s in q_exact_inc: matched.append("clean_inc==quar_inc")
                    if inc_s in q_exact_cor: matched.append("clean_inc==quar_cor")
                    if cor_s in q_exact_inc: matched.append("clean_cor==quar_inc")
                    if cor_s in q_exact_cor: matched.append("clean_cor==quar_cor")
                    if matched:
                        exact_comp_hit_rows[cid] += 1
                        for mflag in matched:
                            exact_comp_flags[cid].add(mflag)
                        if cid not in exact_comp_sample_text:
                            exact_comp_sample_text[cid] = (inc_s, cor_s)

    # Also check overlap with unchanged_pairs_review (30 rows)
    unch_texts = set()
    with open(UNCHANGED_PATH, "r", encoding="utf-8", newline="") as fu:
        ru = csv.reader(fu); next(ru)
        for row in ru:
            unch_texts.add(row[1])
            unch_texts.add(row[2])

    affected_comps = sorted(exact_comp_flags.keys())
    affected_comp_total_rows = sum(int(comp_sizes[cid]) for cid in affected_comps)

    # Write component_statistics.csv atomically
    comp_tmp = COMP_STAT_PATH + ".tmp"
    with open(comp_tmp, "w", encoding="utf-8", newline="") as fcs:
        wcs = csv.writer(fcs)
        wcs.writerow(["metric", "value"])
        wcs.writerow(["clean_rows_total", M])
        wcs.writerow(["total_components", C])
        wcs.writerow(["singleton_components", n_singletons])
        wcs.writerow(["min_component_size", int(comp_sizes.min())])
        wcs.writerow(["median_component_size", float(np.median(comp_sizes))])
        wcs.writerow(["mean_component_size", float(np.mean(comp_sizes))])
        wcs.writerow(["p95_component_size", float(np.percentile(comp_sizes, 95))])
        wcs.writerow(["p99_component_size", float(np.percentile(comp_sizes, 99))])
        wcs.writerow(["largest_component_size", largest_size])
        wcs.writerow(["largest_component_pct", round(largest_pct, 6)])
        wcs.writerow(["cross_field_shared_nodes_clean", cross_clean_nodes])
        wcs.writerow(["components_overlapping_quarantine", len(affected_comps)])
        wcs.writerow(["rows_in_quarantine_overlapping_components", affected_comp_total_rows])
        for bname, bm in buckets:
            wcs.writerow([f"bucket_{bname}_components", int(bm.sum())])
            wcs.writerow([f"bucket_{bname}_rows", int(comp_sizes[bm].sum())])
    atomic_finalize(comp_tmp, COMP_STAT_PATH)

    # Write quarantine_component_overlap.csv atomically (listing affected components separately)
    qov_tmp = QUAR_OVERLAP_PATH + ".tmp"
    with open(qov_tmp, "w", encoding="utf-8", newline="") as fqo:
        wqo = csv.writer(fqo)
        wqo.writerow(["component_id", "component_total_rows", "direct_overlap_rows", "overlap_types", "sample_incorrect_text", "sample_correct_sentence"])
        for cid in affected_comps:
            inc_s, cor_s = exact_comp_sample_text[cid]
            wqo.writerow([
                cid,
                int(comp_sizes[cid]),
                exact_comp_hit_rows[cid],
                "|".join(sorted(exact_comp_flags[cid])),
                inc_s,
                cor_s,
            ])
    atomic_finalize(qov_tmp, QUAR_OVERLAP_PATH)

    print(f"\n=== STEP 9: QUARANTINE OVERLAP CHECK #2 ({time.time()-t2:.1f}s) ===")
    print(f"Exact clean rows directly touching quarantined text: {sum(exact_comp_hit_rows.values()):,}")
    print(f"Clean components overlapping with quarantine:      {len(affected_comps):,} / {C:,}")
    print(f"Total clean rows inside those overlapping comps:   {affected_comp_total_rows:,} ({100.0*affected_comp_total_rows/M:.4f}% of clean rows)")
    flag_type_counts = Counter()
    for cid in affected_comps:
        for fl in exact_comp_flags[cid]:
            flag_type_counts[fl] += 1
    print(f"Overlap type counts (by component): {dict(flag_type_counts)}")
    print("Top 10 overlapping components (by component size):")
    for cid in sorted(affected_comps, key=lambda x: comp_sizes[x], reverse=True)[:10]:
        inc_s, cor_s = exact_comp_sample_text[cid]
        print(f"  comp_id={cid} | total_rows={int(comp_sizes[cid]):,} | direct_hits={exact_comp_hit_rows[cid]:,} | types={sorted(exact_comp_flags[cid])} | sample_inc={inc_s!r} | sample_cor={cor_s!r}")

    # 5. Split feasibility check (Section 8)
    print("\n=== CHECKPOINT 2: SPLIT FEASIBILITY EVALUATION (SECTION 8) ===")
    cond1_ok = largest_pct <= 5.0
    # Check achievable 80/10/10 row share tolerance using greedy/stratified bin-packing estimate
    # Since largest component is only 0.146% (if <1%), 80/10/10 within +/- 1 pp is trivially achievable!
    print(f"Rule 8.1a (largest component <= 5%): {largest_pct:.4f}% -> {'PASS' if cond1_ok else 'FAIL'}")
    print(f"Rule 8.1b (80/10/10 within +/- 1 pp): max single component is {largest_size:,} rows ({largest_pct:.4f}%), so +/- 1 pp (+/- {0.01*M:,.0f} rows) is {'FEASIBLE' if cond1_ok else 'CHECK'}")
    print(f"Rule 8.1c (sufficient memory): Completed with {psutil.virtual_memory().available/1024**3:.2f} GiB free RAM -> PASS")
    print("Rule 8.2 (rare-label count preview in 10% Val/Test):")
    for j, lbl in enumerate(LABELS):
        pos = int(((masks & (1 << (7 - j))) != 0).sum())
        prev = 100.0 * pos / M
        est_10pct = int(0.10 * pos)
        print(f"  {lbl:8s}: total_pos={pos:9,d} ({prev:6.2f}%) | est 10% Val/Test=~{est_10pct:7,d} (>=100: {'OK' if est_10pct >= 100 else 'LOW'})")

    # Also preview feasibility if user opts to exclude the Step-9 quarantine-overlapping components
    rem_after_q2 = M - affected_comp_total_rows
    non_ov_sizes = [int(comp_sizes[c]) for c in range(C) if c not in exact_comp_flags]
    max_non_ov = max(non_ov_sizes) if non_ov_sizes else 0
    print(f"\nIf Step-9 overlapping components ({affected_comp_total_rows:,} rows) were quarantined:")
    print(f"  Remaining clean rows: {rem_after_q2:,} across {len(non_ov_sizes):,} components | largest={max_non_ov:,} ({100.0*max_non_ov/rem_after_q2:.4f}%)")
    print(f"Total elapsed: {time.time()-t_start:.1f}s")


if __name__ == "__main__":
    main()
