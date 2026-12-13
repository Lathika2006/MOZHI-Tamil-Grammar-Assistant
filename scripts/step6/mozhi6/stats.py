"""Confidence intervals and significance tests from SAVED predictions (no model is run, nothing is re-evaluated).

Method (paired; sentence groups are the resampling unit, because rows of one group share a base sentence):
* Predictions: saved scores binarised with the saved final thresholds (thresholds_v2.json). The point estimates
  are checked against the metrics stored at evaluation time.
* 95% confidence intervals: cluster (group) bootstrap. Each replicate draws the test groups with replacement
  (multinomial weights). Both models are evaluated on the SAME replicate, so the CI of the difference is paired.
  Percentile intervals.
* Significance: paired approximate randomisation (permutation) test. In each permutation, each group's
  predictions from the two models are swapped with probability 1/2. Two-sided p = (1 + #|D*| >= |D|) / (R + 1).
  Holm correction across the 8 per-label tests.
* Macro average precision is threshold-free: it needs the scores. Its CI uses the same group bootstrap
  (row weights = group multiplicity). Its significance uses the bootstrap distribution of the difference
  (two-sided p = 2 * min share of the replicates on either side of 0, with the +1 correction), because the
  scores of the two models are on different scales and cannot be swapped.
* Undefined values (for example a false-alarm rate in a replicate with no error-free sentence) are kept as
  NaN, are never replaced by 0, and are counted in the output. Exception, for consistency with the stored
  metrics: the F1 of a label with no positives and no predictions follows scikit-learn (zero_division=0); how
  often this happened is counted in `f1_undefined_labels`.
"""

import numpy as np

from .data import FAMILIES, LABELS

L = len(LABELS)
# group statistic columns: tp(8) fp(8) fn(8) n exact ham ef_n ef_flag conflicts
_TP, _FP, _FN = slice(0, L), slice(L, 2 * L), slice(2 * L, 3 * L)
_N, _EX, _HAM, _EFN, _EFF, _CONF = 3 * L, 3 * L + 1, 3 * L + 2, 3 * L + 3, 3 * L + 4, 3 * L + 5
NCOL = 3 * L + 6


def group_index(component_id):
    groups, gidx = np.unique(np.asarray(component_id).astype(str), return_inverse=True)
    return groups, gidx


def group_stats(y, pred, error_free, gidx, n_groups):
    """Per-group sufficient statistics (n_groups x NCOL) for every decomposable metric."""
    y, pred = np.asarray(y, np.int64), np.asarray(pred, np.int64)
    S = np.zeros((n_groups, NCOL))
    np.add.at(S[:, _TP], gidx, y * pred)
    np.add.at(S[:, _FP], gidx, (1 - y) * pred)
    np.add.at(S[:, _FN], gidx, y * (1 - pred))
    np.add.at(S[:, _N], gidx, 1)
    np.add.at(S[:, _EX], gidx, (y == pred).all(1))
    np.add.at(S[:, _HAM], gidx, (y != pred).sum(1))
    ef = np.asarray(error_free, bool)
    np.add.at(S[:, _EFN], gidx, ef)
    np.add.at(S[:, _EFF], gidx, ef & pred.any(1))
    conf = np.zeros(len(pred), bool)
    for idx in FAMILIES.values():
        conf |= pred[:, idx].sum(1) > 1
    np.add.at(S[:, _CONF], gidx, conf)
    return S


def metrics_from_sums(T):
    """T: (..., NCOL) summed statistics -> dict of metric arrays (NaN where undefined)."""
    tp, fp, fn = T[..., _TP], T[..., _FP], T[..., _FN]
    den = 2 * tp + fp + fn
    f1 = np.where(den > 0, 2 * tp / np.where(den > 0, den, 1), 0.0)        # sklearn zero_division=0
    stp, sfp, sfn = tp.sum(-1), fp.sum(-1), fn.sum(-1)
    mden = 2 * stp + sfp + sfn
    with np.errstate(invalid="ignore", divide="ignore"):
        out = {"macro_f1": f1.mean(-1),
               "micro_f1": np.where(mden > 0, 2 * stp / np.where(mden > 0, mden, 1), 0.0),
               "exact_match": T[..., _EX] / T[..., _N],
               "hamming_loss": T[..., _HAM] / (T[..., _N] * L),
               "error_free_false_alarm": np.where(T[..., _EFN] > 0, T[..., _EFF] / T[..., _EFN], np.nan),
               "family_conflict_rate": T[..., _CONF] / T[..., _N]}
    for j, l in enumerate(LABELS):
        out[f"f1_{l}"] = f1[..., j]
    out["_f1_undefined_labels"] = (den == 0).sum(-1)      # labels with no positives and no predictions (counted)
    return out


class _AP:
    """Average precision (sklearn definition, ties grouped) with per-row weights, for repeated evaluation."""

    def __init__(self, y, s):
        o = np.argsort(-s, kind="mergesort")
        self.y = np.asarray(y, np.float64)[o]
        ss = np.asarray(s)[o]
        self.ends = np.r_[np.flatnonzero(np.diff(ss) != 0), len(ss) - 1]    # last index of each tie group
        self.o = o

    def __call__(self, w_rows):
        w = w_rows[self.o]
        ctp = np.cumsum(w * self.y)[self.ends]
        cw = np.cumsum(w)[self.ends]
        P = ctp[-1]
        if P <= 0:
            return np.nan
        prec = np.where(cw > 0, ctp / np.where(cw > 0, cw, 1), 0.0)
        rec_inc = np.diff(np.r_[0.0, ctp]) / P
        return float((rec_inc * prec).sum())


def macro_ap(aps):
    v = [a for a in aps if not np.isnan(a)]
    return float(np.mean(v)) if v else np.nan


def holm(pvals):
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p) - rank) * p[i]))
        adj[i] = running
    return adj


def _ci(x, alpha=0.05):
    x = np.asarray(x, float)
    ok = x[~np.isnan(x)]
    if not len(ok):
        return [None, None]
    return [float(np.quantile(ok, alpha / 2)), float(np.quantile(ok, 1 - alpha / 2))]


def compare_models(y, scores_a, thr_a, scores_b, thr_b, error_free, component_id, names=("A", "B"),
                   n_boot=10000, n_perm=10000, n_boot_ap=2000, seed=42, log=print):
    """Paired group-bootstrap CIs and permutation tests for model A versus model B on the same rows."""
    y = np.asarray(y, np.uint8)
    pa = (np.asarray(scores_a) >= np.asarray(thr_a)[None, :]).astype(np.uint8)
    pb = (np.asarray(scores_b) >= np.asarray(thr_b)[None, :]).astype(np.uint8)
    groups, gidx = group_index(component_id)
    G = len(groups)
    SA, SB = group_stats(y, pa, error_free, gidx, G), group_stats(y, pb, error_free, gidx, G)
    point_a, point_b = metrics_from_sums(SA.sum(0)), metrics_from_sums(SB.sum(0))
    rng = np.random.default_rng(seed)

    # cluster bootstrap (paired: one weight vector per replicate for both models)
    W = rng.multinomial(G, np.full(G, 1.0 / G), size=n_boot).astype(np.float64)
    bA, bB = metrics_from_sums(W @ SA), metrics_from_sums(W @ SB)
    # approximate randomisation: swap the two models' group statistics with probability 1/2
    swap = rng.integers(0, 2, size=(n_perm, G)).astype(np.float64)
    D = SB - SA
    rA = metrics_from_sums(SA.sum(0)[None, :] + swap @ D)
    rB = metrics_from_sums(SB.sum(0)[None, :] - swap @ D)

    res = {"models": list(names), "n_rows": int(len(y)), "n_groups": int(G),
           "n_error_free": int(np.asarray(error_free, bool).sum()),
           "n_bootstrap": n_boot, "n_permutations": n_perm, "n_bootstrap_ap": n_boot_ap, "seed": seed,
           "metrics": {}}
    res["f1_undefined_labels"] = {
        "note": "F1 of a label with no positives and no predictions is undefined; it is set to 0 as in the stored "
                "metrics (scikit-learn zero_division=0). These counts show how often that happened (expected 0).",
        "point_" + names[0]: int(point_a["_f1_undefined_labels"]), "point_" + names[1]: int(point_b["_f1_undefined_labels"]),
        "bootstrap_label_replicates": int(bA["_f1_undefined_labels"].sum() + bB["_f1_undefined_labels"].sum()),
        "permutation_label_replicates": int(rA["_f1_undefined_labels"].sum() + rB["_f1_undefined_labels"].sum())}
    for k in [k for k in point_a if not k.startswith("_")]:
        da, db = bA[k], bB[k]
        diff = da - db
        obs = point_a[k] - point_b[k]
        rd = rA[k] - rB[k]
        okr = rd[~np.isnan(rd)]
        p_perm = float((1 + np.sum(np.abs(okr) >= abs(obs) - 1e-12)) / (len(okr) + 1)) if len(okr) else None
        res["metrics"][k] = {
            names[0]: float(point_a[k]), names[1]: float(point_b[k]), "difference": float(obs),
            f"ci95_{names[0]}": _ci(da), f"ci95_{names[1]}": _ci(db), "ci95_difference": _ci(diff),
            "p_permutation": p_perm,
            "undefined_replicates": int(np.isnan(diff).sum() + np.isnan(rd).sum())}
    pl = [f"f1_{l}" for l in LABELS]
    for k, adj in zip(pl, holm([res["metrics"][k]["p_permutation"] for k in pl])):
        res["metrics"][k]["p_permutation_holm"] = float(adj)

    # macro average precision (scores needed): group bootstrap with row weights
    apa = [_AP(y[:, j], np.asarray(scores_a)[:, j]) for j in range(L)]
    apb = [_AP(y[:, j], np.asarray(scores_b)[:, j]) for j in range(L)]
    ones = np.ones(len(y))
    pt_a = [f(ones) for f in apa]
    pt_b = [f(ones) for f in apb]
    Wap = W[:n_boot_ap]
    ma, mb = np.empty(n_boot_ap), np.empty(n_boot_ap)
    lab_a, lab_b = np.empty((n_boot_ap, L)), np.empty((n_boot_ap, L))
    for b in range(n_boot_ap):
        wr = Wap[b][gidx]
        lab_a[b] = [f(wr) for f in apa]
        lab_b[b] = [f(wr) for f in apb]
        ma[b], mb[b] = macro_ap(lab_a[b]), macro_ap(lab_b[b])
        if log and (b + 1) % 500 == 0:
            log(f"  average-precision bootstrap {b + 1}/{n_boot_ap}")

    def boot_p(d):
        d = d[~np.isnan(d)]
        if not len(d):
            return None
        lo, hi = (1 + np.sum(d <= 0)) / (len(d) + 1), (1 + np.sum(d >= 0)) / (len(d) + 1)
        return float(min(1.0, 2 * min(lo, hi)))
    res["metrics"]["macro_ap"] = {
        names[0]: macro_ap(pt_a), names[1]: macro_ap(pt_b), "difference": macro_ap(pt_a) - macro_ap(pt_b),
        f"ci95_{names[0]}": _ci(ma), f"ci95_{names[1]}": _ci(mb), "ci95_difference": _ci(ma - mb),
        "p_bootstrap": boot_p(ma - mb), "undefined_replicates": int(np.isnan(ma - mb).sum())}
    for j, l in enumerate(LABELS):
        d = lab_a[:, j] - lab_b[:, j]
        res["metrics"][f"ap_{l}"] = {
            names[0]: pt_a[j], names[1]: pt_b[j], "difference": pt_a[j] - pt_b[j],
            f"ci95_{names[0]}": _ci(lab_a[:, j]), f"ci95_{names[1]}": _ci(lab_b[:, j]), "ci95_difference": _ci(d),
            "p_bootstrap": boot_p(d), "undefined_replicates": int(np.isnan(d).sum())}
    res["method"] = __doc__.strip()
    return res


ORDER = (["macro_f1", "micro_f1", "exact_match", "hamming_loss", "macro_ap", "error_free_false_alarm",
          "family_conflict_rate"] + [f"f1_{l}" for l in LABELS] + [f"ap_{l}" for l in LABELS])


def table_rows(res):
    a, b = res["models"]
    rows = []
    for k in ORDER:
        m = res["metrics"].get(k)
        if m is None:
            continue
        p = m.get("p_permutation_holm", m.get("p_permutation", m.get("p_bootstrap")))
        test = ("permutation, Holm" if "p_permutation_holm" in m else
                "permutation" if "p_permutation" in m else "bootstrap")
        rows.append({"metric": k, a: m[a], f"{a}_ci_low": m[f"ci95_{a}"][0], f"{a}_ci_high": m[f"ci95_{a}"][1],
                     b: m[b], f"{b}_ci_low": m[f"ci95_{b}"][0], f"{b}_ci_high": m[f"ci95_{b}"][1],
                     "difference": m["difference"], "diff_ci_low": m["ci95_difference"][0],
                     "diff_ci_high": m["ci95_difference"][1], "p_value": p, "test": test,
                     "undefined_replicates": m["undefined_replicates"]})
    return rows
