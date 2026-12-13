"""MOZHI Step 6a: reproducible training and validation subsets plus error-free example pools (tamilspell_v1).

Approved by the user on 2026-12-09 (Phase 6 plan):
  * Nested training subsets: train_1k (pilot), train_10k (embedding-layer and learning-rate comparison) and
    train_100k (main). Each smaller subset is contained in each larger one.
  * Fixed validation-dev subset: val_dev_20k. It covers every validation sentence group and is used for early
    stopping, model selection and threshold tuning.
  * Error-free (all-zero) examples are distinct correct_sentence values taken from the SAME split. A sentence is
    excluded when its exact text or its loose key (U+200B and spaces removed) equals any incorrect sentence in that
    split. In a subset, error-free examples come only from the groups already sampled, capped at 10% of the
    subset size.
  * Sampling (seed 42) is spread across sentence groups:
      - within each group, rows are interleaved across annotation combinations in hash order;
      - globally, the 1st row of every group is taken, then the 2nd row of every group, and so on.
    Duplicate incorrect sentences, which occur only in multi-target groups with identical labels, are kept once.
  * Read-only on dataset/splits/tamilspell_v1. Outputs go to dataset/subsets/tamilspell_v1/. No overwrites.

Output schema of every file (one row per model example):
  example_id, row_id, component_id, source_subset, example_type, text, annotation, 8 labels,
  multi_target_group_id, selection_rank
  * text is the model input: the incorrect sentence for error rows, the correct sentence for error-free rows.
  * correct_sentence is deliberately NOT included, so it cannot be used as a model input.
"""

import csv
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
csv.field_size_limit(2**31 - 1)

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPL = os.path.join(BASE, "dataset", "splits", "tamilspell_v1")
OUT = os.path.join(BASE, "dataset", "subsets", "tamilspell_v1")
REP = os.path.join(OUT, "reports")
SEED = 42
LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
TRAIN_SIZES = [1_000, 10_000, 100_000]
VAL_DEV_SIZE = 20_000
NEG_CAP = 0.10
OUT_COLS = (["example_id", "row_id", "component_id", "source_subset", "example_type", "text", "annotation"]
            + LABELS + ["multi_target_group_id", "selection_rank"])
PROTECTED = {
    os.path.join(SPL, "train.csv"): "f83b28d8014fb6a8",
    os.path.join(SPL, "validation.csv"): "606c89476a875dab",
    os.path.join(SPL, "test.csv"): "0e9a800d5d52c721",
}


def h64(s):
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "little")


def loose(s):
    return s.replace("​", "").replace(" ", "")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def read_split(name):
    """Stream one split. Return the row arrays, the error-free pool and the set of incorrect texts."""
    rid, comp, combo_pri, pri, inc_h = [], [], [], [], []
    combo_cache = {}
    correct_first = {}            # correct text -> (row_id, component_id), first occurrence
    inc_exact, inc_loose = set(), set()
    with open(os.path.join(SPL, f"{name}.csv"), encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        h = next(r)
        ix = {k: i for i, k in enumerate(h)}
        for row in r:
            r_id, c_id = int(row[ix["row_id"]]), int(row[ix["component_id"]])
            ann, inc, cor = row[ix["annotation"]], row[ix["incorrect_sentence"]], row[ix["correct_sentence"]]
            key = (c_id, ann)
            if key not in combo_cache:
                combo_cache[key] = h64(f"mozhi6|{SEED}|combo|{c_id}|{ann}")
            rid.append(r_id); comp.append(c_id); combo_pri.append(combo_cache[key])
            pri.append(h64(f"mozhi6|{SEED}|row|{r_id}")); inc_h.append(h64(inc))
            inc_exact.add(inc); inc_loose.add(loose(inc))
            if cor not in correct_first:
                correct_first[cor] = (r_id, c_id)
    a = dict(rid=np.array(rid, np.int64), comp=np.array(comp, np.int64),
             combo_pri=np.array(combo_pri, np.uint64), pri=np.array(pri, np.uint64),
             inc_h=np.array(inc_h, np.uint64))
    pool, excluded = [], 0
    for text, (r_id, c_id) in correct_first.items():
        if text in inc_exact or loose(text) in inc_loose:
            excluded += 1
            continue
        pool.append((h64(f"mozhi6|{SEED}|neg|{name}|{text}"), text, r_id, c_id))
    pool.sort()
    return a, pool, excluded, len(correct_first)


def selection_order(a):
    """Return row indices in global selection order (group-spread, combination-interleaved, deduplicated)."""
    comp, cp, pri = a["comp"], a["combo_pri"], a["pri"]
    n = len(comp)
    # 1) position p of each row within its (component, combination) bucket, ordered by row hash
    o1 = np.lexsort((pri, cp, comp))
    c1, k1 = comp[o1], cp[o1]
    new = np.ones(n, bool)
    new[1:] = (c1[1:] != c1[:-1]) | (k1[1:] != k1[:-1])
    starts = np.maximum.accumulate(np.where(new, np.arange(n), 0))
    p = np.empty(n, np.int64)
    p[o1] = np.arange(n) - starts
    # 2) rank within component: interleave the combinations (p first, then combination hash)
    o2 = np.lexsort((cp, p, comp))
    c2 = comp[o2]
    new2 = np.ones(n, bool)
    new2[1:] = c2[1:] != c2[:-1]
    starts2 = np.maximum.accumulate(np.where(new2, np.arange(n), 0))
    rank = np.empty(n, np.int64)
    rank[o2] = np.arange(n) - starts2
    # 3) global order: rank 0 of every component (in component-hash order), then rank 1, ...
    comp_pri = np.array([h64(f"mozhi6|{SEED}|comp|{c}") for c in comp.tolist()], np.uint64)
    o3 = np.lexsort((comp_pri, rank))
    # 4) keep the first occurrence of each incorrect sentence
    seen, keep = set(), []
    for i in o3.tolist():
        hv = int(a["inc_h"][i])
        if hv in seen:
            continue
        seen.add(hv)
        keep.append(i)
    return np.array(keep, np.int64)


def write_rows(path, rows):
    if os.path.exists(path):
        raise SystemExit(f"Refusing to overwrite {path}")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(OUT_COLS)
        w.writerows(rows)
    os.replace(tmp, path)


def collect_error_rows(name, wanted):
    """wanted: row_id -> selection_rank. Stream the split and return the output rows in selection order."""
    out = {}
    with open(os.path.join(SPL, f"{name}.csv"), encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        h = next(r)
        ix = {k: i for i, k in enumerate(h)}
        for row in r:
            r_id = int(row[ix["row_id"]])
            if r_id in wanted:
                out[r_id] = ([f"r{r_id}", r_id, row[ix["component_id"]], row[ix["source_subset"]], "error",
                              row[ix["incorrect_sentence"]], row[ix["annotation"]]]
                             + [row[ix[l]] for l in LABELS] + [row[ix["multi_target_group_id"]], wanted[r_id]])
    return sorted(out.values(), key=lambda x: x[-1])


def neg_rows(name, pool):
    return [[f"n{name[:2]}{i:05d}", -1, c_id, "error_free", "error_free", text, "NONE"] + ["0"] * 8
            + ["-1", i] for i, (_, text, _src, c_id) in enumerate(pool)]


def stats(rows):
    lab = np.array([[int(x) for x in r[7:15]] for r in rows], np.int64) if rows else np.zeros((0, 8), np.int64)
    pos = lab.sum(0)
    n = len(rows)
    return {
        "examples": n,
        "error_rows": sum(r[4] == "error" for r in rows),
        "error_free_rows": sum(r[4] == "error_free" for r in rows),
        "components": len({str(r[2]) for r in rows}),
        "annotation_combinations": len({r[6] for r in rows if r[4] == "error"}),
        "source_subsets": dict(Counter(r[3] for r in rows)),
        "labels_per_row": {str(k): v for k, v in sorted(Counter(lab.sum(1).tolist()).items())},
        "label_positives": {l: int(pos[i]) for i, l in enumerate(LABELS)},
        "label_prevalence_pct": {l: round(float(pos[i]) / n * 100, 3) for i, l in enumerate(LABELS)} if n else {},
        "pos_weight_sqrt_neg_over_pos_cap10": {
            l: round(min(10.0, float(np.sqrt((n - pos[i]) / pos[i]))), 3) if pos[i] else None
            for i, l in enumerate(LABELS)},
        "combo_counts": dict(Counter(r[6] for r in rows)),
    }


def main():
    t0 = time.time()
    if os.path.exists(OUT) and os.listdir(OUT):
        raise SystemExit(f"{OUT} already exists and is not empty; refusing to overwrite.")
    os.makedirs(REP, exist_ok=True)
    before = {p: sha256(p) for p in PROTECTED}
    for p, pre in PROTECTED.items():
        assert before[p].startswith(pre), f"Checksum mismatch before run: {p}"
    print("protected split checksums verified", flush=True)

    summary, files = {"seed": SEED, "neg_cap_fraction": NEG_CAP, "subsets": {}}, {}
    # ---- training subsets (nested) ----
    a, pool, excl, ncor = read_split("train")
    order = selection_order(a)
    print(f"train: {len(a['rid'])} rows, {len(order)} after dedup; error-free pool {len(pool)} "
          f"(distinct correct {ncor}, excluded {excl})", flush=True)
    biggest = max(TRAIN_SIZES)
    wanted = {int(a["rid"][i]): k for k, i in enumerate(order[:biggest].tolist())}
    err_all = collect_error_rows("train", wanted)
    neg_all = neg_rows("train", pool)
    write_rows(os.path.join(OUT, "error_free_train.csv"), neg_all)
    files["error_free_train.csv"] = len(neg_all)
    for n in TRAIN_SIZES:
        err = [r for r in err_all if r[-1] < n]
        comps = {str(r[2]) for r in err}
        negs = [r for r in neg_all if str(r[2]) in comps][: int(n * NEG_CAP)]
        rows = err + negs
        name = f"train_{n // 1000}k.csv"
        write_rows(os.path.join(OUT, name), rows)
        files[name] = len(rows)
        summary["subsets"][name] = stats(rows)
        print(f"{name}: {len(err)} error + {len(negs)} error-free, {len(comps)} components", flush=True)
    summary["train_pool"] = {"distinct_correct": ncor, "excluded_as_also_incorrect": excl,
                             "error_free_available": len(pool)}
    del a, err_all

    # ---- validation-dev subset and error-free pools for validation and test ----
    for name in ("validation", "test"):
        a, pool, excl, ncor = read_split(name)
        negs = neg_rows(name, pool)
        fn = f"error_free_{name}.csv"
        write_rows(os.path.join(OUT, fn), negs)
        files[fn] = len(negs)
        summary[f"{name}_pool"] = {"distinct_correct": ncor, "excluded_as_also_incorrect": excl,
                                   "error_free_available": len(pool)}
        print(f"{name}: error-free pool {len(pool)} (distinct correct {ncor}, excluded {excl})", flush=True)
        if name == "validation":
            order = selection_order(a)
            wanted = {int(a["rid"][i]): k for k, i in enumerate(order[:VAL_DEV_SIZE].tolist())}
            err = collect_error_rows("validation", wanted)
            comps = {str(r[2]) for r in err}
            vn = [r for r in negs if str(r[2]) in comps][: int(VAL_DEV_SIZE * NEG_CAP)]
            rows = err + vn
            write_rows(os.path.join(OUT, "val_dev_20k.csv"), rows)
            files["val_dev_20k.csv"] = len(rows)
            summary["subsets"]["val_dev_20k.csv"] = stats(rows)
            summary["subsets"]["val_dev_20k.csv"]["validation_components_total"] = len(set(a["comp"].tolist()))
            print(f"val_dev_20k.csv: {len(err)} error + {len(vn)} error-free, {len(comps)} components", flush=True)
        del a

    # ---- validation of the outputs ----
    checks = []

    def chk(name, ok, detail=""):
        checks.append((name, "PASS" if ok else "FAIL", detail))

    def load(fn):
        with open(os.path.join(OUT, fn), encoding="utf-8", newline="") as f:
            return list(csv.reader(f))[1:]

    sub = {fn: load(fn) for fn in files}
    ids = {fn: {r[0] for r in rows} for fn, rows in sub.items()}
    chk("nested 1k in 10k", ids["train_1k.csv"] <= ids["train_10k.csv"])
    chk("nested 10k in 100k", ids["train_10k.csv"] <= ids["train_100k.csv"])
    for n in TRAIN_SIZES:
        fn = f"train_{n // 1000}k.csv"
        e = [r for r in sub[fn] if r[4] == "error"]
        chk(f"{fn} error rows == {n}", len(e) == n, str(len(e)))
        chk(f"{fn} error-free <= 10%", len(sub[fn]) - len(e) <= n * NEG_CAP)
        chk(f"{fn} unique texts", len({r[5] for r in sub[fn]}) == len(sub[fn]))
        chk(f"{fn} all 8 labels present", all(v > 0 for v in summary["subsets"][fn]["label_positives"].values()),
            json.dumps(summary["subsets"][fn]["label_positives"]))
    chk("val_dev error rows == 20000", sum(r[4] == "error" for r in sub["val_dev_20k.csv"]) == VAL_DEV_SIZE)
    vd_comps = len({r[2] for r in sub["val_dev_20k.csv"] if r[4] == "error"})
    chk("val_dev covers all validation components",
        vd_comps == summary["subsets"]["val_dev_20k.csv"]["validation_components_total"], str(vd_comps))
    # error-free rows: all-zero labels; text never equal to an incorrect sentence of ANY split (exact or loose)
    inc_exact, inc_loose = set(), set()
    for s in ("train", "validation", "test"):
        with open(os.path.join(SPL, f"{s}.csv"), encoding="utf-8", newline="") as f:
            r = csv.reader(f)
            h = next(r)
            ii = h.index("incorrect_sentence")
            for row in r:
                inc_exact.add(row[ii]); inc_loose.add(loose(row[ii]))
    for fn in ("error_free_train.csv", "error_free_validation.csv", "error_free_test.csv"):
        rows = sub[fn]
        chk(f"{fn} labels all zero", all(set(r[7:15]) == {"0"} for r in rows))
        chk(f"{fn} never equals an incorrect sentence (any split, exact or loose)",
            not any(r[5] in inc_exact or loose(r[5]) in inc_loose for r in rows))
    # no text shared across train-side / validation-side / test-side files (loose key)
    side = {"train": set(), "validation": set(), "test": set()}
    for fn, rows in sub.items():
        s = "train" if "train" in fn else ("validation" if ("val" in fn) else "test")
        side[s] |= {loose(r[5]) for r in rows}
    chk("no loose-key text shared train/validation", not (side["train"] & side["validation"]))
    chk("no loose-key text shared train/test", not (side["train"] & side["test"]))
    chk("no loose-key text shared validation/test", not (side["validation"] & side["test"]))
    after = {p: sha256(p) for p in PROTECTED}
    chk("split files unchanged (SHA-256)", before == after)

    for fn in files:
        summary.setdefault("files", {})[fn] = {"rows": files[fn], "sha256": sha256(os.path.join(OUT, fn))}
    summary["checks"] = [{"check": c, "result": r, "detail": d} for c, r, d in checks]
    summary["runtime_s"] = round(time.time() - t0, 1)
    with open(os.path.join(REP, "subsets_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    with open(os.path.join(REP, "validation_checks.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["check", "result", "detail"])
        w.writerows(checks)
    fails = [c for c in checks if c[1] != "PASS"]
    print(f"checks: {len(checks) - len(fails)} PASS, {len(fails)} FAIL", flush=True)
    for c in fails:
        print("FAIL", c, flush=True)
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
