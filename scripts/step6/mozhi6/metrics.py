"""Multi-label evaluation metrics and per-label threshold tuning (shared by IndicBERT and the baseline)."""

import numpy as np
from sklearn.metrics import (accuracy_score, average_precision_score, hamming_loss, multilabel_confusion_matrix,
                             precision_recall_curve, precision_recall_fscore_support)

from .data import FAMILIES, LABELS, write_json

PROB_GRID = np.round(np.arange(0.05, 0.951, 0.01), 2)


def binarize(scores, thresholds):
    return (np.asarray(scores) >= np.asarray(thresholds, dtype=np.float64)[None, :]).astype(np.uint8)


def _f1_for_candidates(y, s, cands):
    """F1 of the rule `s >= c` for every candidate c, computed in O(n log n)."""
    order = np.argsort(-s, kind="stable")
    s_sorted, ctp = s[order], np.cumsum(y[order])
    P = int(y.sum())
    k = np.searchsorted(-s_sorted, -cands, side="right")       # number of scores >= c
    tp = np.where(k > 0, ctp[np.maximum(k - 1, 0)], 0)
    fp, fn = k - tp, P - tp
    denom = 2 * tp + fp + fn
    return np.where(denom > 0, 2 * tp / np.maximum(denom, 1), 0.0)


def tune_thresholds(y, scores, kind="prob", default=None):
    """Per-label threshold that maximises F1. kind='prob' uses the grid 0.05..0.95; kind='score' (LinearSVC
    decision values) uses 199 score quantiles plus 0. Ties are broken towards the default threshold."""
    y, scores = np.asarray(y), np.asarray(scores, dtype=np.float64)
    default = 0.5 if (default is None and kind == "prob") else (0.0 if default is None else default)
    thr, best_f1 = np.zeros(y.shape[1]), np.zeros(y.shape[1])
    for j in range(y.shape[1]):
        s = scores[:, j]
        if kind == "prob":
            cands = PROB_GRID
        else:
            cands = np.unique(np.concatenate([np.quantile(s, np.linspace(0.005, 0.995, 199)), [0.0]]))
        f1 = _f1_for_candidates(y[:, j], s, cands)
        best = np.flatnonzero(f1 >= f1.max() - 1e-12)
        pick = best[np.argmin(np.abs(cands[best] - default))]
        thr[j], best_f1[j] = cands[pick], f1[pick]
    return thr, best_f1


def compute_metrics(y, pred, scores=None, example_type=None):
    y, pred = np.asarray(y).astype(np.uint8), np.asarray(pred).astype(np.uint8)
    out = {"n_examples": int(len(y)), "exact_match_accuracy": float(accuracy_score(y, pred)),
           "hamming_loss": float(hamming_loss(y, pred))}
    for avg in ("micro", "macro", "weighted"):
        p, r, f, _ = precision_recall_fscore_support(y, pred, average=avg, zero_division=0)
        out[f"{avg}_precision"], out[f"{avg}_recall"], out[f"{avg}_f1"] = float(p), float(r), float(f)
    p, r, f, s = precision_recall_fscore_support(y, pred, average=None, zero_division=0)
    cm = multilabel_confusion_matrix(y, pred)
    per = {}
    for j, l in enumerate(LABELS):
        tn, fp, fn, tp = cm[j].ravel().tolist()
        per[l] = {"precision": float(p[j]), "recall": float(r[j]), "f1": float(f[j]), "support": int(s[j]),
                  "tp": tp, "fp": fp, "fn": fn, "tn": tn}
        if scores is not None and 0 < y[:, j].sum() < len(y):
            per[l]["average_precision"] = float(average_precision_score(y[:, j], np.asarray(scores)[:, j]))
    out["per_label"] = per
    if scores is not None:
        aps = [per[l]["average_precision"] for l in LABELS if "average_precision" in per[l]]
        out["macro_average_precision"] = float(np.mean(aps)) if aps else None
    # Diagnostics: predicting two labels from one family never matches a validated row
    viol = np.zeros(len(pred), bool)
    for idx in FAMILIES.values():
        viol |= pred[:, idx].sum(1) > 1
    out["family_conflict_rate"] = float(viol.mean()) if len(pred) else 0.0
    # Error present or absent (binary view)
    ya, pa = y.any(1), pred.any(1)
    tp, fp, fn = int((ya & pa).sum()), int((~ya & pa).sum()), int((ya & ~pa).sum())
    out["error_detection"] = {
        "precision": tp / (tp + fp) if tp + fp else 0.0, "recall": tp / (tp + fn) if tp + fn else 0.0,
        "f1": 2 * tp / (2 * tp + fp + fn) if tp else 0.0}
    if example_type is not None:
        et = np.asarray(example_type)
        ef = et == "error_free"
        out["error_free_examples"] = int(ef.sum())
        if ef.any():
            out["error_free_false_alarm_rate"] = float(pa[ef].mean())
            out["error_free_correctly_clean_rate"] = float(1 - pa[ef].mean())
        er = ~ef
        if er.any():
            out["error_rows_any_label_detected_rate"] = float(pa[er].mean())
            pm, rm, fm, _ = precision_recall_fscore_support(y[er], pred[er], average="macro", zero_division=0)
            pu, ru, fu, _ = precision_recall_fscore_support(y[er], pred[er], average="micro", zero_division=0)
            out["error_rows_only"] = {"exact_match_accuracy": float(accuracy_score(y[er], pred[er])),
                                      "micro_f1": float(fu), "macro_f1": float(fm)}
    return out


def pr_curves(y, scores, max_points=200):
    curves = {}
    for j, l in enumerate(LABELS):
        if not 0 < y[:, j].sum() < len(y):
            continue
        p, r, t = precision_recall_curve(y[:, j], scores[:, j])
        idx = np.unique(np.linspace(0, len(p) - 1, min(max_points, len(p))).astype(int))
        curves[l] = {"precision": p[idx].round(5).tolist(), "recall": r[idx].round(5).tolist()}
    return curves


def headline(m):
    """One-line summary for notebook output."""
    s = (f"exact={m['exact_match_accuracy']:.4f} microF1={m['micro_f1']:.4f} macroF1={m['macro_f1']:.4f} "
         f"weightedF1={m['weighted_f1']:.4f} hamming={m['hamming_loss']:.4f}")
    if "error_free_false_alarm_rate" in m:
        s += f" errorfree_false_alarm={m['error_free_false_alarm_rate']:.4f}"
    return s


def per_label_line(m):
    return " | ".join(f"{l}:{m['per_label'][l]['f1']:.3f}" for l in LABELS)


# ====================================================================================================
# Threshold protocol v2 (mozhi6 6.2.0): the same procedure for IndicBERT probabilities and LinearSVC scores.
#
# 1. Candidate thresholds per label: 199 quantiles (0.5%..99.5%) of that label's scores on the tuning data, the
#    model's default threshold (0.5 for probabilities, 0 for decision scores), and one value above the highest
#    score (the label never fires). The grid depends only on the ranking of the scores, so both model types get
#    the same resolution whatever their score scale.
# 2. Objective: macro-F1 over the 8 labels (the mean of the per-label F1 scores).
# 3. Constraint: the number of error-free tuning sentences with at least one predicted label must not exceed the
#    number flagged by the same model at its default threshold on the same tuning data. The limit is computed
#    from validation data only and never from test data.
# 4. Search: constrained coordinate ascent from two starts, (a) the default thresholds, which always satisfy the
#    constraint, and (b) the unconstrained per-label F1 optimum, repaired greedily until it satisfies the
#    constraint. The better feasible result is kept, so it is never worse than the default thresholds.
# 5. Honest estimate: 2-fold cross-fitting with folds that are disjoint in sentence groups (component_id). The
#    thresholds are tuned on one fold and applied to the other, and the out-of-fold predictions are scored.
#    The final thresholds (used for export and test) are tuned once on the whole validation data.
# ====================================================================================================
PROTOCOL_VERSION = "thresholds-v2"
N_QUANTILES = 199


def default_threshold(kind):
    return 0.5 if kind == "prob" else 0.0


def group_folds(component_id, n_folds=2):
    """Deterministic group-disjoint folds, balanced by row count: largest groups first, each to the smaller fold."""
    cid = np.asarray(component_id).astype(str)
    groups, counts = np.unique(cid, return_counts=True)
    order = sorted(range(len(groups)), key=lambda i: (-counts[i], groups[i]))
    load, gfold = np.zeros(n_folds, np.int64), {}
    for i in order:
        f = int(np.argmin(load))
        gfold[groups[i]] = f
        load[f] += counts[i]
    return np.array([gfold[c] for c in cid], np.int8)


def _candidates(s, default):
    """199 quantiles + the default + one value above every score (the label never fires on the tuning data)."""
    q = np.quantile(s, np.linspace(0.005, 0.995, N_QUANTILES))
    top = np.nextafter(float(np.max(s)), np.inf)
    return np.unique(np.concatenate([q, [default, top]]))


class _Tuner:
    """Macro-F1 under an error-free false-alarm limit, for one tuning set."""

    def __init__(self, y, scores, error_free, default):
        self.y, self.s = np.asarray(y), np.asarray(scores, dtype=np.float64)
        self.L = self.y.shape[1]
        self.default = default
        self.cands = [_candidates(self.s[:, j], default) for j in range(self.L)]
        self.f1 = [_f1_for_candidates(self.y[:, j], self.s[:, j], self.cands[j]) for j in range(self.L)]
        self.k_default = np.array([int(np.flatnonzero(np.isclose(c, default))[0]) for c in self.cands])
        self.E = self.s[np.asarray(error_free, bool)]               # error-free rows only
        self.m = len(self.E)

    def thr(self, k):
        return np.array([self.cands[j][k[j]] for j in range(self.L)])

    def fa_count(self, k):
        if not self.m:
            return 0
        return int((self.E >= self.thr(k)[None, :]).any(1).sum())

    def objective(self, k):
        return float(np.mean([self.f1[j][k[j]] for j in range(self.L)]))

    def _label_fa(self, k, j):
        """False alarms for every candidate of label j, the other labels fixed."""
        if not self.m:
            return np.zeros(len(self.cands[j]), np.int64)
        t = self.thr(k)
        others = np.zeros(self.m, bool)
        for i in range(self.L):
            if i != j:
                others |= self.E[:, i] >= t[i]
        rest = np.sort(self.E[~others, j])
        return others.sum() + (len(rest) - np.searchsorted(rest, self.cands[j], side="left"))

    def ascend(self, k, cap):
        k = k.copy()
        for _ in range(100):
            changed = False
            for j in range(self.L):
                ok = self._label_fa(k, j) <= cap
                if not ok.any():
                    continue
                f = np.where(ok, self.f1[j], -1.0)
                best = np.flatnonzero(f >= f.max() - 1e-12)
                pick = best[np.argmin(np.abs(self.cands[j][best] - self.default))]
                if self.f1[j][pick] > self.f1[j][k[j]] + 1e-12 or (not ok[k[j]]):
                    if pick != k[j]:
                        k[j], changed = pick, True
            if not changed:
                break
        return k

    def unconstrained(self):
        k = np.zeros(self.L, np.int64)
        for j in range(self.L):
            best = np.flatnonzero(self.f1[j] >= self.f1[j].max() - 1e-12)
            k[j] = best[np.argmin(np.abs(self.cands[j][best] - self.default))]
        return k

    def repair(self, k, cap):
        k = k.copy()
        while self.fa_count(k) > cap:
            fa_now, best = self.fa_count(k), None
            for j in range(self.L):
                if k[j] + 1 >= len(self.cands[j]):
                    continue
                k2 = k.copy(); k2[j] += 1
                gain = fa_now - self.fa_count(k2)
                loss = self.f1[j][k[j]] - self.f1[j][k2[j]]
                key = (gain <= 0, loss / max(gain, 1e-9) if gain > 0 else loss, j)
                if best is None or key < best[0]:
                    best = (key, k2)
            if best is None:
                break
            k = best[1]
        return k

    def solve(self, cap):
        """Best feasible thresholds for `cap` false alarms (None = no limit)."""
        if cap is None:
            return self.unconstrained()
        starts = [self.ascend(self.k_default, cap), self.ascend(self.repair(self.unconstrained(), cap), cap)]
        ok = [k for k in starts if self.fa_count(k) <= cap]
        if not ok:                       # the limit cannot be met on this grid: fewest false alarms, then F1
            return min(starts, key=lambda k: (self.fa_count(k), -self.objective(k)))
        return max(ok, key=lambda k: (round(self.objective(k), 12), -self.fa_count(k)))


def tune_constrained(y, scores, error_free, kind, cap="default"):
    """Thresholds maximising macro-F1 with error-free false alarms limited to `cap`:
    'default' = the count at the default threshold on these data, None = unconstrained, or a rate in [0, 1]."""
    t = _Tuner(y, scores, error_free, default_threshold(kind))
    base = t.fa_count(t.k_default)
    limit = base if cap == "default" else (None if cap is None else int(np.floor(cap * t.m + 1e-9)))
    k = t.solve(limit)
    return t.thr(k), {"objective_macro_f1": t.objective(k), "false_alarms": t.fa_count(k),
                      "false_alarms_at_default": base, "false_alarm_limit": limit, "error_free_rows": t.m}


def crossfit_predict(y, scores, error_free, folds, kind, cap="default"):
    """Out-of-fold predictions: thresholds tuned on the other fold(s), applied to each fold."""
    pred = np.zeros_like(np.asarray(y), dtype=np.uint8)
    info = []
    for f in np.unique(folds):
        tr, te = folds != f, folds == f
        thr, inf = tune_constrained(y[tr], scores[tr], error_free[tr], kind, cap)
        pred[te] = binarize(scores[te], thr)
        info.append({"held_out_fold": int(f), "tuned_on_rows": int(tr.sum()), "applied_to_rows": int(te.sum()),
                     "thresholds": dict(zip(LABELS, thr.tolist())), **inf})
    return pred, info


TRADEOFF_CAPS = (None, 0.5, 0.4, 0.3, 0.25, 0.2, 0.15, 0.1, 0.05, 0.02, 0.0)


def threshold_protocol(y, scores, example_type, component_id, kind):
    """Run the full v2 protocol on validation data. Returns (result dict, final thresholds, folds)."""
    y = np.asarray(y).astype(np.uint8)
    s = np.asarray(scores, dtype=np.float64)
    et = np.asarray(example_type)
    ef = et == "error_free"
    folds = group_folds(component_id, 2)
    d = default_threshold(kind)
    res = {"protocol": PROTOCOL_VERSION, "score_kind": kind, "default_threshold": d,
           "folds": {"method": "2 folds, disjoint in sentence groups (component_id), balanced by rows",
                     "rows": [int((folds == f).sum()) for f in (0, 1)],
                     "error_free_rows": [int((ef & (folds == f)).sum()) for f in (0, 1)],
                     "groups": [int(len(set(np.asarray(component_id)[folds == f].tolist()))) for f in (0, 1)]}}
    res["at_default"] = compute_metrics(y, binarize(s, np.full(y.shape[1], d)), s, et)
    pred, info = crossfit_predict(y, s, ef, folds, kind, "default")
    res["crossfit_constrained"] = compute_metrics(y, pred, s, et)
    res["crossfit_constrained"]["folds"] = info
    pred_u, info_u = crossfit_predict(y, s, ef, folds, kind, None)
    res["crossfit_f1_optimal_unconstrained"] = compute_metrics(y, pred_u, s, et)
    res["crossfit_f1_optimal_unconstrained"]["folds"] = info_u
    thr, inf = tune_constrained(y, s, ef, kind, "default")
    res["final_thresholds"] = dict(zip(LABELS, thr.tolist()))
    res["final_tuning"] = inf
    res["in_sample_final"] = compute_metrics(y, binarize(s, thr), s, et)
    res["in_sample_final"]["note"] = "thresholds tuned and scored on the same data (optimistic; for reference only)"
    curve = []
    for cap in TRADEOFF_CAPS:
        p, _ = crossfit_predict(y, s, ef, folds, kind, cap)
        m = compute_metrics(y, p, None, et)
        curve.append({"false_alarm_limit_rate": cap, "macro_f1": m["macro_f1"], "micro_f1": m["micro_f1"],
                      "exact_match": m["exact_match_accuracy"],
                      "error_free_false_alarm_rate": m.get("error_free_false_alarm_rate")})
    res["tradeoff_crossfit"] = curve
    return res, thr, folds


def protocol_headlines(res):
    return {"default": headline(res["at_default"]), "cross-fitted (v2)": headline(res["crossfit_constrained"]),
            "cross-fitted F1-optimal, no limit": headline(res["crossfit_f1_optimal_unconstrained"]),
            "final thresholds, in-sample": headline(res["in_sample_final"])}


V2_FILES = ("validation_full_metrics_v2.json", "thresholds_v2.json", "validation_full_scores_v2.npz")


def save_protocol_results(exp_dir, examples, scores, kind, info, log=print):
    """Run the v2 protocol on the full VALIDATION split and write its files under <exp_dir>/results/.
    Refuses any other split, so the test data can never be used for tuning or for the false-alarm limit."""
    import os
    name = getattr(examples, "name", "")
    if name != "validation_full" or (np.asarray(examples.example_type) == "error_free").sum() == 0:
        raise ValueError(f"threshold protocol v2 runs only on the full validation split with its error-free "
                         f"sentences (got {name!r})")
    out = os.path.join(exp_dir, "results")
    for f in V2_FILES:
        if os.path.exists(os.path.join(out, f)):
            raise FileExistsError(f"{out}/{f} already exists: v2 results are written once and never overwritten")
    res, thr, folds = threshold_protocol(examples.y, scores, examples.example_type, examples.component_id, kind)
    res = {**info, "split": "validation_full", "data": examples.stats(), **res,
           "pr_curves": pr_curves(np.asarray(examples.y), np.asarray(scores))}
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(os.path.join(out, V2_FILES[2]), scores=np.asarray(scores, np.float32), y=examples.y,
                        example_id=np.array(examples.example_id), fold=folds)
    write_json(os.path.join(out, V2_FILES[0]), res)
    write_json(os.path.join(out, V2_FILES[1]), {
        "protocol": res["protocol"], "score_kind": kind, "thresholds": res["final_thresholds"],
        "default_threshold": res["default_threshold"], "tuned_on": "validation_full (all rows)",
        "false_alarm_limit": res["final_tuning"],
        "validation_crossfit_summary": {k: res["crossfit_constrained"][k] for k in (
            "exact_match_accuracy", "micro_f1", "macro_f1", "weighted_f1", "hamming_loss",
            "error_free_false_alarm_rate")}})
    exp = info.get("exp_id", os.path.basename(os.path.normpath(exp_dir)))
    for k, v in protocol_headlines(res).items():
        log(f"[{exp}] validation_full {k:<36}: {v}")
    ft = res["final_tuning"]
    log(f"   false alarms on validation error-free sentences: limit {ft['false_alarm_limit']}/{ft['error_free_rows']}"
        f" (default threshold), final thresholds {ft['false_alarms']}/{ft['error_free_rows']}")
    log(f"   per-label F1 (cross-fitted v2): {per_label_line(res['crossfit_constrained'])}")
    return res, thr
