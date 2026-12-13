"""MOZHI Phase 2d (Step 4d) - Read-only data-quality review of the training-ready TamilSpell dataset.

Tasks (approved 2026-12-08; NO records modified, NO splits written, NO training):
  1. Incorrect sentences with multiple correction targets  -> multi_target_incorrect_sentences.csv
  2. error_category_id vs edit-distance mismatch analysis    -> category_id_mismatch_*.csv
  3. Rare-label analysis (NWE_TPN, NWE_DEL)                  -> rare_label_*.csv
  4. Split-strategy feasibility (group / component analysis + in-memory simulation only)
                                                             -> split_*.csv
Inputs (read-only): tamilspell_training_ready.csv, tamilspell_master.csv (raw text for mismatches),
                    tamilspell_excluded_records.csv (rare-label loss analysis)
Outputs           : dataset/standardized/tamilspell/reports/quality_review/
"""

import csv
import hashlib
import json
import os
import random
import re
import sys
import time
from array import array
from collections import Counter, defaultdict

import numpy as np
import regex
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.stdout.reconfigure(encoding="utf-8")
csv.field_size_limit(2**31 - 1)

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STD = os.path.join(BASE, "dataset", "standardized", "tamilspell")
TR = os.path.join(STD, "tamilspell_training_ready.csv")
TR_SHA = "ad8f100faabdc090c6ef102ee431594c899d12424319e49b865610a1c863568d"
EXCL = os.path.join(STD, "tamilspell_excluded_records.csv")
MASTER = os.path.join(BASE, "dataset", "master", "tamilspell_master.csv")
OUT = os.path.join(STD, "reports", "quality_review")
LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
RARE = ["NWE_TPN", "NWE_DEL"]
SUBSETS = ["isolated_errors", "rwe_nwe", "rwe_se", "se_nwe", "se_rwe_nwe"]
GRAPH = regex.compile(r"\X")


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
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def osa(a, b):
    """Optimal string alignment (Levenshtein + adjacent transposition = 1)."""
    la, lb = len(a), len(b)
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            c = a[i - 1] != b[j - 1]
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[la][lb]


def loose(s):
    return s.replace("​", "").replace(" ", "")


def wcsv(name, header, rows):
    p = os.path.join(OUT, name)
    with open(p + ".tmp", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    os.replace(p + ".tmp", p)


def diff_type(a, b):
    if a == b:
        return "identical"
    if a.replace("​", "") == b.replace("​", ""):
        return "differ_only_by_U+200B"
    if loose(a) == loose(b):
        return "differ_only_by_spaces/U+200B"
    wa, wb = a.split(), b.split()
    if len(wa) == len(wb) and sum(x != y for x, y in zip(wa, wb)) == 1:
        return "differ_in_one_word"
    return "different_sentences"


def main():
    t0 = time.time()
    if os.path.exists(os.path.join(OUT, "quality_review_summary.json")):
        log("quality_review_summary.json exists - review already completed; not overwriting")
        return
    os.makedirs(OUT, exist_ok=True)
    sha_before = sha256(TR)
    if sha_before != TR_SHA:
        raise RuntimeError("training-ready file does not match its recorded checksum")

    # ------------------------------------------------------------------ pass 1 over training-ready
    N = 0
    rid_a, hinc, hcor, hlinc, hlcor = array("q"), array("Q"), array("Q"), array("Q"), array("Q")
    mask_a, sub_a, cat_a, lev_a = array("B"), array("B"), array("h"), array("h")
    mism = {}           # row_id -> (inc, cor, cat, annotation, subset, cp_lev)
    rare = {l: {"rows": 0, "subset": Counter(), "ann": Counter(), "cat": Counter(), "cor": set(), "inc_len": [],
                "single": 0, "examples": []} for l in RARE}
    random.seed(42)
    with open(TR, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        hdr = next(r)
        assert hdr[:6] == ["row_id", "source_subset", "incorrect_sentence", "correct_sentence", "error_category_id", "annotation"]
        for row in r:
            rid, sub, inc, cor, cat, ann = int(row[0]), row[1], row[2], row[3], int(row[4]), row[5]
            labs = [int(x) for x in row[6:14]]
            m = sum(w for w, v in zip([128, 64, 32, 16, 8, 4, 2, 1], labs) if v)
            d = lev(inc, cor)
            rid_a.append(rid); hinc.append(h64(inc)); hcor.append(h64(cor))
            hlinc.append(h64(loose(inc))); hlcor.append(h64(loose(cor)))
            mask_a.append(m); sub_a.append(SUBSETS.index(sub)); cat_a.append(cat); lev_a.append(d)
            if d != cat:
                mism[rid] = (inc, cor, cat, ann, sub, d)
            for l in RARE:
                if labs[LABELS.index(l)]:
                    R = rare[l]
                    R["rows"] += 1; R["subset"][sub] += 1; R["ann"][ann] += 1; R["cat"][cat] += 1
                    R["cor"].add(h64(cor)); R["inc_len"].append(len(inc))
                    if sum(labs) == 1: R["single"] += 1
                    if len(R["examples"]) < 8 and random.random() < 0.0005:
                        R["examples"].append((rid, sub, inc, cor, cat, ann))
            N += 1
            if N % 500_000 == 0:
                log(f"  pass 1: {N:,} rows")
    log(f"Pass 1 complete: {N:,} rows; category-id != codepoint Levenshtein: {len(mism):,}")
    rid_np = np.frombuffer(rid_a, dtype=np.int64)
    H = {k: np.frombuffer(v, dtype=np.uint64) for k, v in (("inc", hinc), ("cor", hcor), ("linc", hlinc), ("lcor", hlcor))}
    MASK = np.frombuffer(mask_a, dtype=np.uint8)
    SUB = np.frombuffer(sub_a, dtype=np.uint8)
    CAT = np.frombuffer(cat_a, dtype=np.int16)
    LEVA = np.frombuffer(lev_a, dtype=np.int16)

    # ------------------------------------------------------------------ Task 1: multi-target incorrect sentences
    u, inv, cnt = np.unique(H["inc"], return_inverse=True, return_counts=True)
    multi_idx = np.flatnonzero(cnt[inv] > 1)
    multi_rids = set(int(rid_np[i]) for i in multi_idx)
    groups = defaultdict(list)
    with open(TR, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            if int(row[0]) in multi_rids:
                groups[row[2]].append(row)
    t1_rows, t1_types, t1_sub = [], Counter(), Counter()
    for gid, (inc, rows) in enumerate(sorted(groups.items(), key=lambda kv: int(kv[1][0][0]))):
        targets = [x[3] for x in rows]
        dt = diff_type(targets[0], targets[1]) if len(set(targets)) > 1 else "identical"
        t1_types[dt] += 1
        t1_sub["+".join(sorted({x[1] for x in rows}))] += 1
        for k, x in enumerate(rows):
            t1_rows.append([gid, len(rows), k + 1, x[0], x[1], x[2], x[3], x[4], x[5]] + x[6:14] +
                           [lev(x[2], x[3]), dt])
    wcsv("multi_target_incorrect_sentences.csv",
         ["group_id", "rows_in_group", "target_no", "row_id", "source_subset", "incorrect_sentence",
          "correction_target", "error_category_id", "annotation"] + LABELS + ["codepoint_levenshtein", "group_difference_type"],
         t1_rows)
    log(f"Task 1: {len(groups)} incorrect sentences, {len(t1_rows)} rows, extra rows={len(t1_rows) - len(groups)}")

    # ------------------------------------------------------------------ Task 2: category-id mismatch explanation
    raw = {}
    with open(MASTER, encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        next(r)
        for i, row in enumerate(r):
            if i in mism:
                raw[i] = (row[0], row[1])
    expl = Counter(); expl_by = Counter(); expl_dir = Counter(); examples = defaultdict(list); gap = Counter()
    per_row = []
    for rid, (inc, cor, cat, ann, sub, d) in mism.items():
        ri, rc = raw[rid]
        d_raw = lev(ri, rc)
        d_zw = lev(inc.replace("​", ""), cor.replace("​", ""))
        gi, gc = GRAPH.findall(inc), GRAPH.findall(cor)
        g_lev = lev(gi, gc)
        c_osa = osa(inc, cor)
        g_osa = osa(gi, gc)
        if d_raw == cat:
            e = "A_RAW_TEXT_DISTANCE (whitespace/Unicode changed by normalization)"
        elif d_zw == cat:
            e = "B_ZERO_WIDTH_U+200B (distance matches when U+200B ignored)"
        elif c_osa == cat:
            e = "C_TRANSPOSITION (adjacent swap counted as 1 edit)"
        elif g_lev == cat or g_osa == cat:
            e = "D_TAMIL_GRAPHEME (distance matches on grapheme clusters)"
        elif cat > d:
            e = "E_CATEGORY_GT_MIN_DISTANCE (recorded edits exceed minimal distance)"
        else:
            e = "F_CATEGORY_LT_MIN_DISTANCE (recorded edits below minimal distance)"
        expl[e] += 1
        expl_by[(e, ann)] += 1
        expl_by[(e, "subset=" + sub)] += 1
        expl_dir["cat>lev" if cat > d else "cat<lev"] += 1
        gap[cat - d] += 1
        if len(examples[e]) < 15:
            examples[e].append([rid, sub, ann, inc, cor, cat, d, c_osa, g_lev, g_osa, d_raw, d_zw])
        per_row.append([rid, sub, ann, cat, d, c_osa, g_lev, g_osa, d_raw, d_zw, e[0]])
    # mismatch rate per label / subset over the full training-ready set
    sub_tot = Counter(SUBSETS[s] for s in SUB.tolist()); sub_mis = Counter(v[4] for v in mism.values())
    lab_tot = np.zeros(8, dtype=np.int64); lab_mis = np.zeros(8, dtype=np.int64)
    mis_mask = (CAT != LEVA)
    for j, w in enumerate([128, 64, 32, 16, 8, 4, 2, 1]):
        has = (MASK & w) > 0
        lab_tot[j] = int(has.sum()); lab_mis[j] = int((has & mis_mask).sum())
    wcsv("category_id_mismatch_summary.csv", ["explanation", "rows", "pct_of_mismatches", "pct_of_dataset"],
         [[e, n, f"{100 * n / len(mism):.2f}", f"{100 * n / N:.3f}"] for e, n in sorted(expl.items())])
    wcsv("category_id_mismatch_by_group.csv", ["explanation", "group", "rows"],
         [[e, g, n] for (e, g), n in sorted(expl_by.items())])
    wcsv("category_id_mismatch_rate_by_label.csv", ["label", "rows_with_label", "mismatch_rows", "mismatch_pct"],
         [[l, int(lab_tot[j]), int(lab_mis[j]), f"{100 * lab_mis[j] / max(lab_tot[j], 1):.2f}"] for j, l in enumerate(LABELS)])
    wcsv("category_id_mismatch_rate_by_subset.csv", ["source_subset", "rows", "mismatch_rows", "mismatch_pct"],
         [[s, sub_tot[s], sub_mis[s], f"{100 * sub_mis[s] / max(sub_tot[s], 1):.2f}"] for s in SUBSETS])
    wcsv("category_id_minus_levenshtein.csv", ["category_id_minus_codepoint_levenshtein", "rows"], sorted(gap.items()))
    wcsv("category_id_mismatch_examples.csv",
         ["row_id", "source_subset", "annotation", "incorrect_sentence", "correct_sentence", "error_category_id",
          "codepoint_levenshtein", "codepoint_osa_transposition", "grapheme_levenshtein", "grapheme_osa",
          "raw_text_levenshtein", "levenshtein_ignoring_U+200B"],
         [x for e in sorted(examples) for x in examples[e]])
    wcsv("category_id_mismatch_all_rows.csv",
         ["row_id", "source_subset", "annotation", "error_category_id", "codepoint_levenshtein",
          "codepoint_osa_transposition", "grapheme_levenshtein", "grapheme_osa", "raw_text_levenshtein",
          "levenshtein_ignoring_U+200B", "explanation_code"], sorted(per_row))
    log(f"Task 2: {len(mism):,} mismatches; {dict(expl)}")

    # ------------------------------------------------------------------ Task 3: rare labels
    excl_lab = Counter(); excl_status = defaultdict(Counter)
    with open(EXCL, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        h = next(r)
        li = {l: h.index(l) for l in RARE}
        si = h.index("record_status")
        for row in r:
            for l in RARE:
                if row[li[l]] == "1":
                    excl_lab[l] += 1; excl_status[l][row[si]] += 1
    rr = []
    for l in RARE:
        R = rare[l]
        L = np.array(R["inc_len"])
        rr.append([l, R["rows"], f"{100 * R['rows'] / N:.3f}", R["single"], R["rows"] - R["single"], len(R["cor"]),
                   f"{R['rows'] / len(R['cor']):.1f}", int(L.mean()), int(np.median(L)), excl_lab[l],
                   dict(excl_status[l])])
    wcsv("rare_label_summary.csv",
         ["label", "training_ready_rows", "prevalence_pct", "single_label_rows", "multi_label_rows",
          "unique_correct_sentences", "rows_per_unique_correct", "mean_incorrect_len", "median_incorrect_len",
          "rows_in_excluded_file", "excluded_by_status"], rr)
    wcsv("rare_label_breakdown.csv", ["label", "dimension", "value", "rows"],
         [[l, d, k, v] for l in RARE for d, key in (("source_subset", "subset"), ("annotation", "ann"), ("error_category_id", "cat"))
          for k, v in sorted(rare[l][key].items(), key=lambda kv: -kv[1])])
    wcsv("rare_label_examples.csv", ["label", "row_id", "source_subset", "incorrect_sentence", "correct_sentence",
                                     "error_category_id", "annotation"],
         [[l] + list(x) for l in RARE for x in rare[l]["examples"]])
    log("Task 3 complete")

    # ------------------------------------------------------------------ Task 4: grouping & split feasibility
    def components(hi, hc):
        nodes, inv2 = np.unique(np.concatenate([hi, hc]), return_inverse=True)
        a, b = inv2[:N], inv2[N:]
        g = coo_matrix((np.ones(N, dtype=np.int8), (a, b)), shape=(len(nodes), len(nodes))).tocsr()
        nc, lab = connected_components(g, directed=False)
        return lab[a]
    split_rows = []
    comp_store = {}
    for key, (hi, hc) in (("strict", (H["inc"], H["cor"])), ("loose_noU200B_nospace", (H["linc"], H["lcor"]))):
        comp = components(hi, hc)
        _, comp = np.unique(comp, return_inverse=True)
        sizes = np.bincount(comp)
        # number of distinct source subsets per component (vectorised)
        pair = np.unique(comp.astype(np.int64) * 8 + SUB)
        subs_per_comp = np.bincount((pair // 8).astype(np.int64))
        comp_store[key] = comp
        split_rows.append([key, len(sizes), int((sizes == 1).sum()), int(np.median(sizes)), f"{sizes.mean():.1f}",
                           int(np.percentile(sizes, 99)), int(sizes.max()), f"{100 * sizes.max() / N:.3f}",
                           int((subs_per_comp > 1).sum()), int(sizes[subs_per_comp > 1].sum())])
        log(f"Task 4 [{key}]: {len(sizes):,} components, largest {sizes.max():,}")
    wcsv("split_component_statistics.csv",
         ["grouping_key", "components", "singleton_components", "median_size", "mean_size", "p99_size", "largest",
          "largest_pct", "components_spanning_subsets", "rows_in_spanning_components"], split_rows)
    # extra leakage diagnostics
    u_cor = len(np.unique(H["cor"])); u_inc = len(np.unique(H["inc"]))
    cross = len(np.intersect1d(np.unique(H["inc"]), np.unique(H["cor"]), assume_unique=True))
    # in-memory simulation (NOT saved as a split): stratified group split on loose components
    comp = comp_store["loose_noU200B_nospace"]
    C = comp.max() + 1
    csize = np.bincount(comp, minlength=C)
    labmat = np.stack([((MASK & w) > 0).astype(np.int64) for w in [128, 64, 32, 16, 8, 4, 2, 1]], axis=1)
    cl = np.zeros((C, 8), dtype=np.int64)
    np.add.at(cl, comp, labmat)
    csub = np.zeros((C, 5), dtype=np.int64)
    np.add.at(csub, (comp, SUB.astype(np.int64)), 1)
    dom_sub = csub.argmax(1)
    dom_lab = np.array([int(x) for x in (cl / np.maximum(csize[:, None], 1) >= 0.5).astype(int) @ (2 ** np.arange(7, -1, -1))])
    strata = dom_sub * 256 + dom_lab
    rng = np.random.default_rng(42)
    target = np.array([0.8, 0.1, 0.1])
    assign = np.full(C, -1)
    for s in np.unique(strata):
        cs = np.flatnonzero(strata == s)
        cs = cs[rng.permutation(len(cs))]
        cs = cs[np.argsort(-csize[cs], kind="stable")]
        filled = np.zeros(3)
        tot = csize[cs].sum()
        for c in cs:
            k = int(np.argmax(target * tot - filled))
            assign[c] = k; filled[k] += csize[c]
    sim = []
    rows_split = np.array([csize[assign == k].sum() for k in range(3)])
    for j, l in enumerate(LABELS):
        whole = cl[:, j].sum() / N
        vals = [cl[assign == k, j].sum() / rows_split[k] for k in range(3)]
        sim.append([l, f"{100 * whole:.2f}"] + [f"{100 * v:.2f}" for v in vals] +
                   [f"{100 * (v - whole) / whole:+.1f}" for v in vals])
    for si, s in enumerate(SUBSETS):
        whole = csub[:, si].sum() / N
        vals = [csub[assign == k, si].sum() / rows_split[k] for k in range(3)]
        sim.append(["subset:" + s, f"{100 * whole:.2f}"] + [f"{100 * v:.2f}" for v in vals] +
                   [f"{100 * (v - whole) / whole:+.1f}" if whole else "n/a" for v in vals])
    wcsv("split_simulation_stratified_groups.csv",
         ["metric", "whole_pct", "train_pct", "validation_pct", "test_pct", "train_reldiff_pct", "val_reldiff_pct", "test_reldiff_pct"], sim)
    sim_rows = [int(x) for x in rows_split]
    log(f"Task 4 simulation rows per split: {sim_rows}")

    sha_after = sha256(TR)
    summary = {"rows": N, "multi_target_groups": len(groups), "multi_target_rows": len(t1_rows),
               "multi_target_difference_types": dict(t1_types), "multi_target_subsets": dict(t1_sub),
               "category_mismatch_rows": len(mism), "category_mismatch_pct": 100 * len(mism) / N,
               "category_mismatch_explanations": dict(expl), "category_mismatch_direction": dict(expl_dir),
               "unique_correct": u_cor, "unique_incorrect": u_inc, "text_both_incorrect_and_correct": cross,
               "split_component_stats": split_rows, "simulation_rows": sim_rows,
               "training_ready_sha_before": sha_before, "training_ready_sha_after": sha_after,
               "training_ready_unchanged": sha_before == sha_after}
    with open(os.path.join(OUT, "quality_review_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1, default=str)
    log(f"ALL DONE in {(time.time() - t0) / 60:.1f} min; training-ready unchanged={sha_before == sha_after}")


if __name__ == "__main__":
    main()
