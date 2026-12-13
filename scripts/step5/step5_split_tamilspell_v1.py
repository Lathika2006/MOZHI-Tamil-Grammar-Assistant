"""MOZHI Step 5 - Group-based 80/10/10 split of the training-ready TamilSpell dataset (tamilspell_v1).

Approved by the user on 2026-12-08:
  * Group rows that share ANY normalized sentence (incorrect or correct, across fields); grouping key ignores
    U+200B and spaces ("loose" key). A group (connected component) is never divided across splits.
  * 80/10/10 split, seed 42, random start + local search balancing 8 labels, 5 source subsets and row counts.
  * Keep all 453 multi-target rows (223 groups); mark them as multiple acceptable targets; same split per group.
  * Keep error_category_id unchanged (reference only); add recalculated_edit_distance
    (= Levenshtein distance over Unicode extended grapheme clusters, i.e. Tamil letters/aksharas).
  * Preserve every existing dataset. No training.

Input  (read-only): dataset/standardized/tamilspell/tamilspell_training_ready.csv
Outputs           : dataset/splits/tamilspell_v1/{train,validation,test}.csv, split_manifest.csv
Reports           : dataset/splits/tamilspell_v1/reports/
"""

import csv
import hashlib
import json
import os
import sys
import time
import unicodedata
from array import array
from collections import Counter

import numpy as np
import regex
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.stdout.reconfigure(encoding="utf-8")
csv.field_size_limit(2**31 - 1)

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STD = os.path.join(BASE, "dataset", "standardized", "tamilspell")
SRC = os.path.join(STD, "tamilspell_training_ready.csv")
MULTI = os.path.join(STD, "reports", "quality_review", "multi_target_incorrect_sentences.csv")
OUT = os.path.join(BASE, "dataset", "splits", "tamilspell_v1")
REP = os.path.join(OUT, "reports")
SPLITS = ["train", "validation", "test"]
TARGET = np.array([0.8, 0.1, 0.1])
SEED, ITERS = 42, 300_000
LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
SUBSETS = ["isolated_errors", "rwe_nwe", "rwe_se", "se_nwe", "se_rwe_nwe"]
OUT_COLS = (["row_id", "component_id", "source_subset", "incorrect_sentence", "correct_sentence", "annotation"]
            + LABELS + ["error_category_id", "recalculated_edit_distance", "multi_target_group_id",
                        "num_acceptable_targets"])
PROTECTED = {
    SRC: "ad8f100faabdc090c6ef102ee431594c899d12424319e49b865610a1c863568d",
    os.path.join(STD, "tamilspell_master_cleaned.csv"): "96e3ff5a28eea45b21daf29b6cdf2073717c55dd9e55c9e87d8b29c9c9aa8e58",
    os.path.join(STD, "tamilspell_master_standardized.csv"): "4dc984661c6d5e13fdae1b3cb9c825d7dba994b671f853bdffffa151bdc3dd8c",
    os.path.join(STD, "backup", "tamilspell_master_standardized_backup_20261208.csv"): "4dc984661c6d5e13fdae1b3cb9c825d7dba994b671f853bdffffa151bdc3dd8c",
    os.path.join(STD, "tamilspell_excluded_records.csv"): "6f5b609f36a7b35fe5b08ebc592f7f40fb1a8e5f7313d344809a2420e376ea5e",
    os.path.join(BASE, "dataset", "master", "tamilspell_master.csv"): "7e948053c663ff7b2003856ba1f072819d2a0c4f55abff85c33bc5ae112a0323",
}
GRAPH = regex.compile(r"\X")
EXPECTED_ROWS = 2_022_411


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


def loose(s):
    return s.replace("​", "").replace(" ", "")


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


def wcsv(path, header, rows):
    with open(path + ".tmp", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    os.replace(path + ".tmp", path)


def main():
    t0 = time.time()
    existing = [f for f in ("train.csv", "validation.csv", "test.csv", "split_manifest.csv") if os.path.exists(os.path.join(OUT, f))]
    if existing:
        raise FileExistsError(f"Refusing to overwrite existing split outputs in {OUT}: {existing}")
    os.makedirs(REP, exist_ok=True)
    before = {p: sha256(p) for p in PROTECTED}
    for p, want in PROTECTED.items():
        if before[p] != want:
            raise RuntimeError(f"Protected file does not match its recorded checksum: {p}")
    log("All protected inputs verified by SHA-256")

    # multi-target groups (from the approved quality review)
    mt_group, mt_n = {}, {}
    with open(MULTI, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            mt_group[int(r["row_id"])] = int(r["group_id"])
            mt_n[int(r["row_id"])] = int(r["rows_in_group"])
    log(f"Multi-target rows: {len(mt_group)} in {len(set(mt_group.values()))} groups")

    # ---------------- pass 1: features, hashes, grapheme edit distance
    rid, ged, cat = array("q"), array("h"), array("h")
    h_si, h_sc, h_li, h_lc = array("Q"), array("Q"), array("Q"), array("Q")
    lab_a, sub_a = array("B"), array("B")
    with open(SRC, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        hdr = next(r)
        if hdr != ["row_id", "source_subset", "incorrect_sentence", "correct_sentence", "error_category_id", "annotation"] + LABELS:
            raise RuntimeError(f"Unexpected header: {hdr}")
        for n, row in enumerate(r, 1):
            inc, cor = row[2], row[3]
            rid.append(int(row[0]))
            h_si.append(h64(inc)); h_sc.append(h64(cor)); h_li.append(h64(loose(inc))); h_lc.append(h64(loose(cor)))
            lab_a.append(sum(w for w, v in zip((128, 64, 32, 16, 8, 4, 2, 1), row[6:14]) if v == "1"))
            sub_a.append(SUBSETS.index(row[1]))
            ged.append(lev(GRAPH.findall(inc), GRAPH.findall(cor)))
            cat.append(int(row[4]))
            if n % 500_000 == 0:
                log(f"  pass 1: {n:,} rows")
    N = len(rid)
    rid = np.array(rid, dtype=np.int64)
    H = {k: np.array(v, dtype=np.uint64) for k, v in (("si", h_si), ("sc", h_sc), ("li", h_li), ("lc", h_lc))}
    del h_si, h_sc, h_li, h_lc
    lm, sm = np.frombuffer(lab_a, dtype=np.uint8), np.frombuffer(sub_a, dtype=np.uint8)
    feat = np.zeros((N, 13), dtype=np.int8)
    for j, w in enumerate((128, 64, 32, 16, 8, 4, 2, 1)):
        feat[:, j] = (lm & w) > 0
    feat[np.arange(N), 8 + sm.astype(np.int64)] = 1
    ged = np.array(ged, dtype=np.int32)
    cat = np.array(cat, dtype=np.int32)
    log(f"Pass 1 complete: {N:,} rows")

    # ---------------- grouping: connected components on loose-key text graph
    nodes, inv = np.unique(np.concatenate([H["li"], H["lc"]]), return_inverse=True)
    g = coo_matrix((np.ones(N, dtype=np.int8), (inv[:N], inv[N:])), shape=(len(nodes), len(nodes))).tocsr()
    _, lab = connected_components(g, directed=False)
    comp_raw = lab[inv[:N]]
    del g, nodes, inv, lab
    # stable component ids: ordered by the smallest row_id in each component
    first = {}
    for i in np.argsort(rid, kind="stable"):
        c = int(comp_raw[i])
        if c not in first:
            first[c] = len(first)
    comp = np.array([first[int(c)] for c in comp_raw], dtype=np.int64)
    C = int(comp.max()) + 1
    size = np.bincount(comp, minlength=C)
    log(f"Components: {C:,} (largest {size.max():,} rows)")

    # ---------------- assignment: random start + local search (seed 42)
    CF = np.zeros((C, feat.shape[1] + 1), dtype=np.float64)
    np.add.at(CF[:, :-1], comp, feat)
    CF[:, -1] = size
    tot = CF.sum(0)
    rng = np.random.default_rng(SEED)
    costf = lambda a: (((a - TARGET[:, None] * tot) / (TARGET[:, None] * tot)) ** 2).sum()
    assign = np.empty(C, dtype=np.int64)
    acc = np.zeros((3, CF.shape[1]))
    filled = np.zeros(3)
    for c in rng.permutation(C):
        k = int(np.argmax(TARGET * N - filled))
        assign[c] = k; acc[k] += CF[c]; filled[k] += size[c]
    cost0 = cur = costf(acc)
    for _ in range(ITERS):
        c = int(rng.integers(C)); a = assign[c]
        if rng.random() < 0.5:
            b = int(rng.integers(3))
            if b == a:
                continue
            acc[a] -= CF[c]; acc[b] += CF[c]; nc = costf(acc)
            if nc < cur:
                cur = nc; assign[c] = b
            else:
                acc[b] -= CF[c]; acc[a] += CF[c]
        else:
            d = int(rng.integers(C)); b = assign[d]
            if b == a:
                continue
            delta = CF[c] - CF[d]; acc[a] -= delta; acc[b] += delta; nc = costf(acc)
            if nc < cur:
                cur = nc; assign[c] = b; assign[d] = a
            else:
                acc[a] += delta; acc[b] -= delta
    log(f"Local search: cost {cost0:.4f} -> {cur:.2e}")
    row_split = assign[comp]

    # ---------------- pass 2: write split files (row_id order preserved) + manifest
    order_check = Counter()
    files = {k: open(os.path.join(OUT, f"{s}.csv.tmp"), "w", encoding="utf-8", newline="") for k, s in enumerate(SPLITS)}
    writers = {k: csv.writer(f, lineterminator="\n") for k, f in files.items()}
    for w in writers.values():
        w.writerow(OUT_COLS)
    man = open(os.path.join(OUT, "split_manifest.csv.tmp"), "w", encoding="utf-8", newline="")
    wm = csv.writer(man, lineterminator="\n")
    wm.writerow(["row_id", "component_id", "split"])
    with open(SRC, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        next(r)
        for i, row in enumerate(r):
            if int(row[0]) != rid[i]:
                order_check["row_order_changed"] += 1
            k = int(row_split[i])
            rr = int(row[0])
            writers[k].writerow([row[0], int(comp[i]), row[1], row[2], row[3], row[5]] + row[6:14] +
                                [row[4], int(ged[i]), mt_group.get(rr, -1), mt_n.get(rr, 1)])
            wm.writerow([row[0], int(comp[i]), SPLITS[k]])
    for f in files.values():
        f.close()
    man.close()
    if order_check:
        raise RuntimeError(f"Input changed between passes: {order_check}")
    for s in SPLITS:
        os.replace(os.path.join(OUT, f"{s}.csv.tmp"), os.path.join(OUT, f"{s}.csv"))
    os.replace(os.path.join(OUT, "split_manifest.csv.tmp"), os.path.join(OUT, "split_manifest.csv"))
    log("Split files written")

    # ---------------- independent validation: re-read the written files
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, "PASS" if ok else "FAIL", str(detail)))
        log(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

    src_h = array("Q")  # hash of every training-ready row, aligned with rid (ascending)
    with open(SRC, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            src_h.append(h64("\x1f".join(row)))
    src_h = np.frombuffer(src_h, dtype=np.uint64)
    if not np.all(np.diff(rid) > 0):
        raise RuntimeError("training-ready row_id not strictly increasing")
    S = {}
    for k, s in enumerate(SPLITS):
        st = {"rows": 0, "rid": [], "comp": set(), "mt": Counter(), "lab": np.zeros(8, dtype=np.int64),
              "sub": Counter(), "ann": Counter(), "card": Counter(), "si": array("Q"), "sc": array("Q"),
              "li": array("Q"), "lc": array("Q"), "ged": Counter(), "bad": Counter(), "rowh": array("Q")}
        with open(os.path.join(OUT, f"{s}.csv"), encoding="utf-8", newline="") as f:
            r = csv.reader(f)
            if next(r) != OUT_COLS:
                st["bad"]["header"] += 1
            for row in r:
                st["rows"] += 1
                rr = int(row[0])
                st["rid"].append(rr)
                inc, cor = row[3], row[4]
                core = [row[0], row[2], inc, cor, row[14], row[5]] + row[6:14]
                st["rowh"].append(h64("\x1f".join(core)))
                st["comp"].add(int(row[1]))
                if row[16] != "-1":  # multi_target_group_id (column 16; column 17 is num_acceptable_targets)
                    st["mt"][int(row[16])] += 1
                labs = [int(x) for x in row[6:14]]
                st["lab"] += labs
                st["card"][sum(labs)] += 1
                st["sub"][row[2]] += 1
                st["ann"][row[5]] += 1
                for t in (inc, cor):
                    if not unicodedata.is_normalized("NFC", t) or t != t.strip() or "  " in t or t == "":
                        st["bad"]["text"] += 1
                if sum(labs) == 0 or any(v not in (0, 1) for v in labs):
                    st["bad"]["labels"] += 1
                toks = row[5].split("+")
                if any((LABELS[j] in toks) != bool(labs[j]) for j in range(8)):
                    st["bad"]["label_annotation"] += 1
                d = int(row[15])
                if d <= 0:
                    st["bad"]["edit_distance_nonpositive"] += 1
                st["ged"][d] += 1
                st["si"].append(h64(inc)); st["sc"].append(h64(cor))
                st["li"].append(h64(loose(inc))); st["lc"].append(h64(loose(cor)))
        rids = np.array(st["rid"], dtype=np.int64)
        pos = np.minimum(np.searchsorted(rid, rids), N - 1)
        found = rid[pos] == rids
        rowh = np.frombuffer(st["rowh"], dtype=np.uint64)
        st["content_mismatch"] = int((~found).sum() + (src_h[pos[found]] != rowh[found]).sum())
        del st["rowh"]
        for key in ("si", "sc", "li", "lc"):
            st[key] = np.unique(np.frombuffer(st[key], dtype=np.uint64))
        st["any"] = np.union1d(st["si"], st["sc"])
        st["lany"] = np.union1d(st["li"], st["lc"])
        S[s] = st
    tot_rows = sum(S[s]["rows"] for s in SPLITS)
    all_rid = np.concatenate([np.array(S[s]["rid"]) for s in SPLITS])
    check("Total rows across splits == training-ready rows (2,022,411)", tot_rows == EXPECTED_ROWS == N, f"{tot_rows:,}")
    for k, s in enumerate(SPLITS):
        check(f"{s}: rows match assignment", S[s]["rows"] == int((row_split == k).sum()),
              f"{S[s]['rows']:,} ({100 * S[s]['rows'] / N:.2f}%)")
    check("Every row_id appears exactly once across splits", len(all_rid) == N and np.array_equal(np.sort(all_rid), rid))
    check("Every row identical to its training-ready source (content hash)", sum(S[s]["content_mismatch"] for s in SPLITS) == 0)
    check("Headers correct", sum(S[s]["bad"]["header"] for s in SPLITS) == 0)
    check("Text NFC / trimmed / no repeated spaces / non-empty", sum(S[s]["bad"]["text"] for s in SPLITS) == 0)
    check("Labels valid (0/1, >=1 label) and consistent with annotation",
          sum(S[s]["bad"]["labels"] + S[s]["bad"]["label_annotation"] for s in SPLITS) == 0)
    check("recalculated_edit_distance >= 1 for every row", sum(S[s]["bad"]["edit_distance_nonpositive"] for s in SPLITS) == 0)
    for a in range(3):
        for b in range(a + 1, 3):
            A, B = S[SPLITS[a]], S[SPLITS[b]]
            pair = f"{SPLITS[a]}/{SPLITS[b]}"
            check(f"No component shared: {pair}", not (A["comp"] & B["comp"]))
            for nm, key in (("incorrect sentence", "si"), ("correct sentence", "sc"),
                            ("sentence in either field (cross-field)", "any"),
                            ("loose-key text (U+200B/space-insensitive)", "lany")):
                o = len(np.intersect1d(A[key], B[key], assume_unique=True))
                check(f"No {nm} shared: {pair}", o == 0, f"shared={o}")
    mt_split = {}
    for s in SPLITS:
        for gid in S[s]["mt"]:
            mt_split.setdefault(gid, set()).add(s)
    mt_rows = sum(sum(S[s]["mt"].values()) for s in SPLITS)
    check("All 223 multi-correction groups present", len(mt_split) == 223, len(mt_split))
    check("All 453 multi-correction rows present", mt_rows == 453, mt_rows)
    check("Each multi-correction group lies within a single split", all(len(v) == 1 for v in mt_split.values()),
          dict(Counter(next(iter(v)) for v in mt_split.values())))
    # distribution checks
    dist_rows = []
    worst = 0.0
    for j, l in enumerate(LABELS):
        whole = sum(S[s]["lab"][j] for s in SPLITS) / N
        vals = [S[s]["lab"][j] / S[s]["rows"] for s in SPLITS]
        rel = [100 * (v - whole) / whole for v in vals]
        worst = max(worst, max(abs(x) for x in rel))
        dist_rows.append([l, int(sum(S[s]["lab"][j] for s in SPLITS)), f"{100 * whole:.3f}"] +
                         [int(S[s]["lab"][j]) for s in SPLITS] + [f"{100 * v:.3f}" for v in vals] + [f"{x:+.2f}" for x in rel])
    check("Per-label prevalence within ±2% (relative) of overall in every split", worst < 2.0, f"worst {worst:.3f}%")
    sub_rows = []
    worst_s = 0.0
    for sname in SUBSETS:
        whole = sum(S[s]["sub"][sname] for s in SPLITS) / N
        vals = [S[s]["sub"][sname] / S[s]["rows"] for s in SPLITS]
        rel = [100 * (v - whole) / whole for v in vals]
        worst_s = max(worst_s, max(abs(x) for x in rel))
        sub_rows.append([sname, int(sum(S[s]["sub"][sname] for s in SPLITS)), f"{100 * whole:.3f}"] +
                        [S[s]["sub"][sname] for s in SPLITS] + [f"{100 * v:.3f}" for v in vals] + [f"{x:+.2f}" for x in rel])
    check("Per-subset share within ±2% (relative) of overall in every split", worst_s < 2.0, f"worst {worst_s:.3f}%")
    check("Split proportions within 0.5 pp of 80/10/10",
          all(abs(100 * S[s]["rows"] / N - 100 * t) < 0.5 for s, t in zip(SPLITS, TARGET)))
    after = {p: sha256(p) for p in PROTECTED}
    check("All protected datasets unchanged (SHA-256 before == after)", before == after, f"{len(PROTECTED)} files")

    # ---------------- reports
    hdr3 = [f"{x}_{s}" for x in ("count", "pct") for s in SPLITS]
    wcsv(os.path.join(REP, "validation_checks.csv"), ["check", "result", "detail"], checks)
    wcsv(os.path.join(REP, "class_distribution_by_split.csv"),
         ["label", "positives_all", "prevalence_all_pct"] + hdr3 + [f"reldiff_{s}_pct" for s in SPLITS], dist_rows)
    wcsv(os.path.join(REP, "source_subset_by_split.csv"),
         ["source_subset", "rows_all", "share_all_pct"] + hdr3 + [f"reldiff_{s}_pct" for s in SPLITS], sub_rows)
    anns = Counter()
    for s in SPLITS:
        anns.update(S[s]["ann"])
    wcsv(os.path.join(REP, "annotation_by_split.csv"), ["annotation", "rows_all"] + SPLITS,
         [[a, n] + [S[s]["ann"][a] for s in SPLITS] for a, n in anns.most_common()])
    wcsv(os.path.join(REP, "split_summary.csv"), ["split", "rows", "pct", "components", "multi_target_groups", "multi_target_rows",
                                                   "distinct_correct_sentences", "distinct_incorrect_sentences"],
         [[s, S[s]["rows"], f"{100 * S[s]['rows'] / N:.3f}", len(S[s]["comp"]), len(S[s]["mt"]), sum(S[s]["mt"].values()),
           len(S[s]["sc"]), len(S[s]["si"])] for s in SPLITS])
    cards = sorted(set().union(*[S[s]["card"] for s in SPLITS]))
    wcsv(os.path.join(REP, "label_cardinality_by_split.csv"), ["labels_per_row"] + SPLITS,
         [[c] + [S[s]["card"][c] for s in SPLITS] for c in cards])
    dists = sorted(set().union(*[S[s]["ged"] for s in SPLITS]))
    wcsv(os.path.join(REP, "recalculated_edit_distance_by_split.csv"), ["recalculated_edit_distance"] + SPLITS,
         [[d] + [S[s]["ged"][d] for s in SPLITS] for d in dists])
    agree = int((ged == cat).sum())
    wcsv(os.path.join(REP, "recalculated_vs_error_category_id.csv"), ["metric", "value"],
         [["rows", N], ["recalculated_edit_distance == error_category_id", agree], ["agreement_pct", f"{100 * agree / N:.3f}"]])
    with open(os.path.join(REP, "checksums.txt"), "w", encoding="utf-8") as f:
        f.write("# MOZHI Step 5 (tamilspell_v1) checksums (SHA-256)\n")
        f.write(f"INPUT  | {PROTECTED[SRC]} | {os.path.getsize(SRC)} | dataset/standardized/tamilspell/tamilspell_training_ready.csv\n")
        for fn in ("train.csv", "validation.csv", "test.csv", "split_manifest.csv"):
            p = os.path.join(OUT, fn)
            f.write(f"OUTPUT | {sha256(p)} | {os.path.getsize(p)} | dataset/splits/tamilspell_v1/{fn}\n")
    summary = {"rows": N, "components": C, "seed": SEED, "iterations": ITERS, "cost_initial": cost0, "cost_final": cur,
               "split_rows": {s: S[s]["rows"] for s in SPLITS}, "split_components": {s: len(S[s]["comp"]) for s in SPLITS},
               "worst_label_reldiff_pct": worst, "worst_subset_reldiff_pct": worst_s,
               "grapheme_distance_vs_category_id_agreement_pct": 100 * agree / N,
               "checks_failed": [c for c in checks if c[1] == "FAIL"]}
    with open(os.path.join(REP, "split_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    nf = sum(c[1] == "FAIL" for c in checks)
    log(f"ALL DONE in {(time.time() - t0) / 60:.1f} min; {len(checks) - nf} PASS, {nf} FAIL")


if __name__ == "__main__":
    main()
