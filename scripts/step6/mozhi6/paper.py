"""Publication assets for the IEEE conference paper, built ONLY from saved results (no model is loaded or run,
no threshold is changed, the test split is not re-evaluated).

* test_statistics   paired group-bootstrap CIs and permutation tests from the saved test predictions
                    (stats.py), after checking that the saved predictions reproduce the stored test metrics.
* make_figures      IEEE-sized figures: 300 dpi PNG + vector PDF (TrueType fonts embedded, no Type 3), each with
                    a CSV of the numbers it plots. Grayscale-safe (line styles, markers, hatching).
* make_tables       CSV + LaTeX (booktabs) tables.
* update_logs       experiment logs with the test results; the previous log is kept as experiment_log_pre_test.md.
"""

import csv
import os

import numpy as np

from . import report as rep
from . import stats as st
from .data import LABELS, read_json, write_json
from .metrics import compute_metrics

FINAL_BERT, FINAL_BASE = "M1_100k", "BL_M1_100k"
NAMES = {"indicbert": "IndicBERT v2", "baseline": "TF-IDF + LinearSVC"}
COL1, COL2 = 3.5, 7.16                        # IEEE single / double column width (inches)
BLUE, ORANGE = rep.BLUE, rep.ORANGE           # validated categorical slots 1-2
INK, INK2, GRID, AXIS = rep.INK, rep.INK2, rep.GRID, rep.AXIS
HEADLINE_KEYS = ("exact_match_accuracy", "micro_f1", "macro_f1", "hamming_loss", "macro_average_precision",
                 "error_free_false_alarm_rate", "family_conflict_rate")
PRETTY = {"macro_f1": "Macro-F1", "micro_f1": "Micro-F1", "exact_match": "Exact match", "hamming_loss": "Hamming loss",
          "macro_ap": "Macro-AP", "error_free_false_alarm": "Error-free false alarms",
          "family_conflict_rate": "Family conflicts"}
for _l in LABELS:
    PRETTY[f"f1_{_l}"] = f"F1 {_l}"
    PRETTY[f"ap_{_l}"] = f"AP {_l}"


# ----------------------------------------------------------------------------------------------- saved predictions
def load_test_predictions(exp_root, exp):
    d = os.path.join(exp_root, exp)
    kind = rep.experiment_kind(d)
    m = read_json(os.path.join(d, "results", "test_full_metrics_v2.json"))
    if kind == "indicbert":
        z = np.load(os.path.join(d, "results", "test_full_probs_v2.npz"))
        s, default = z["probs"], 0.5
    else:
        z = np.load(os.path.join(d, "results", "test_full_scores_v2.npz"))
        s, default = z["scores"], 0.0
    thr = np.array([m["thresholds_used"][l] for l in LABELS], dtype=np.float64)
    return {"exp": exp, "kind": kind, "name": NAMES[kind], "scores": np.asarray(s), "y": z["y"],
            "example_id": z["example_id"].astype(str), "thr": thr, "default": np.full(len(LABELS), default),
            "metrics": m, "score_dtype": str(z[("probs" if kind == "indicbert" else "scores")].dtype)}


AP_TOL = 1e-6


def consistency_check(P, example_type, tol=1e-9, ap_tol=AP_TOL):
    """Recompute the test metrics from the saved scores and compare them with the metrics stored at evaluation
    time. Decision metrics must match to `tol`. Also counts decisions that float32 storage could have flipped
    (score within float32 rounding of a threshold); such rows are the only possible source of a difference.
    Average precision uses the scores themselves; when the scores were stored as float32 after being evaluated in
    float64 (the baseline), rounding can merge a few nearly equal scores into ties, which changes AP in the 8th or
    9th decimal. AP is therefore checked to `ap_tol`, and the exact difference is reported."""
    out = []
    s = P["scores"].astype(np.float64)
    for key, thr in (("at_tuned", P["thr"]), ("at_0.5", P["default"])):
        pred = (s >= thr[None, :]).astype(np.uint8)
        r = compute_metrics(P["y"], pred, s, example_type)
        stored = P["metrics"][key]
        eps = np.spacing(np.abs(thr).astype(np.float32)).astype(np.float64) * 2
        near = int((np.abs(s - thr[None, :]) <= eps[None, :]).sum())
        pairs = [(k, stored.get(k), r.get(k)) for k in HEADLINE_KEYS]
        pairs += [(f"f1_{l}", stored["per_label"][l]["f1"], r["per_label"][l]["f1"]) for l in LABELS]
        for k, a, b in pairs:
            t = ap_tol if k == "macro_average_precision" else tol
            ok = (a is None and b is None) or (a is not None and b is not None and abs(a - b) <= t)
            out.append({"model": P["exp"], "thresholds": "v2" if key == "at_tuned" else "default", "metric": k,
                        "stored": a, "recomputed": b, "abs_diff": None if a is None or b is None else abs(a - b),
                        "tolerance": t, "match": bool(ok), "decisions_within_float32_rounding_of_threshold": near})
    return out


def test_statistics(exp_root, test_meta, out_dir, bert_exp=FINAL_BERT, base_exp=FINAL_BASE, n_boot=10000,
                    n_perm=10000, n_boot_ap=2000, seed=42, log=print):
    """test_meta: dict with example_id, component_id, example_type (identifiers only; read from the test CSVs).
    Writes test_statistics.json and CSVs to out_dir and returns the result dict."""
    A, B = load_test_predictions(exp_root, bert_exp), load_test_predictions(exp_root, base_exp)
    ids = np.asarray(test_meta["example_id"]).astype(str)
    for P in (A, B):
        if not np.array_equal(P["example_id"], ids):
            raise ValueError(f"{P['exp']}: saved example order differs from the test split")
    if not np.array_equal(A["y"], B["y"]):
        raise ValueError("saved labels of the two models differ")
    et = np.asarray(test_meta["example_type"])
    ef = et == "error_free"
    cid = np.asarray(test_meta["component_id"]).astype(str)
    log("checking saved predictions against the stored test metrics ...")
    checks = consistency_check(A, et) + consistency_check(B, et)
    bad = [c for c in checks if not c["match"]]
    for c in bad:
        log(f"  MISMATCH {c['model']} {c['thresholds']} {c['metric']}: stored {c['stored']} recomputed "
            f"{c['recomputed']} (decisions within float32 rounding of a threshold: "
            f"{c['decisions_within_float32_rounding_of_threshold']})")
    log(f"  {len(checks) - len(bad)}/{len(checks)} values reproduced (decision metrics to 1e-9, average precision "
        f"to {AP_TOL:g})" + ("" if bad else ": all"))
    kw = dict(n_boot=n_boot, n_perm=n_perm, seed=seed, log=log)
    log(f"{A['name']} vs {B['name']} (v2 thresholds) ...")
    head = st.compare_models(A["y"], A["scores"], A["thr"], B["scores"], B["thr"], ef, cid,
                             names=(A["name"], B["name"]), n_boot_ap=n_boot_ap, **kw)
    effects = {}
    for P in (A, B):          # the scores are the same in both arms: average precision does not change
        log(f"{P['name']}: v2 thresholds vs default threshold ...")
        effects[P["exp"]] = st.compare_models(P["y"], P["scores"], P["thr"], P["scores"], P["default"], ef, cid,
                                              names=("v2 thresholds", "default threshold"), n_boot_ap=1,
                                              **kw)
        for k in [k for k in effects[P["exp"]]["metrics"] if k.startswith("ap_") or k == "macro_ap"]:
            del effects[P["exp"]]["metrics"][k]
    res = {"description": "Paired group (sentence) bootstrap 95% CIs and paired permutation tests on the held-out "
                          "test split, computed from the saved test predictions (no re-evaluation).",
           "inputs": {m["exp"]: {"metrics": f"{m['exp']}/results/test_full_metrics_v2.json",
                                 "predictions": f"{m['exp']}/results/test_full_"
                                                + ("probs" if m["kind"] == "indicbert" else "scores") + "_v2.npz",
                                 "stored_dtype": m["score_dtype"], "thresholds": dict(zip(LABELS, m["thr"].tolist()))}
                      for m in (A, B)},
           "consistency_check": {"all_match": not bad, "n_values": len(checks), "mismatches": bad,
                                 "tolerance_decision_metrics": 1e-9, "tolerance_average_precision": AP_TOL,
                                 "max_abs_diff_average_precision": max([c["abs_diff"] or 0.0 for c in checks
                                                                        if c["metric"] == "macro_average_precision"]),
                                 "note": "AP is recomputed from the stored scores (float32 for the baseline); see "
                                         "consistency_check() for why it is compared with a tolerance."},
           "indicbert_vs_baseline": head, "threshold_effect": effects}
    os.makedirs(out_dir, exist_ok=True)
    write_json(os.path.join(out_dir, "test_statistics.json"), _nan_to_none(res))   # undefined -> null, never 0
    _write_csv(os.path.join(out_dir, "test_consistency_check.csv"), checks)
    _write_csv(os.path.join(out_dir, "table_significance_test.csv"), st.table_rows(head))
    for e, r in effects.items():
        _write_csv(os.path.join(out_dir, f"table_threshold_effect_test_{e}.csv"), st.table_rows(r))
    return res


# ----------------------------------------------------------------------------------------------- helpers
def _nan_to_none(o):
    if isinstance(o, dict):
        return {k: _nan_to_none(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_nan_to_none(v) for v in o]
    if isinstance(o, (float, np.floating)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    return o


def _write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows([{k: ("undefined" if v is None or (isinstance(v, float) and np.isnan(v)) else v)
                      for k, v in r.items()} for r in rows])


def _f(v, d=3):
    return "--" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.{d}f}"


def _d(v, d=3):
    """Signed difference, or 'undefined' (never a number) when it cannot be computed."""
    return "undefined" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:+.{d}f}"


def _ci(m, key, d=3):
    lo, hi = m[key]
    return "--" if lo is None else f"[{lo:.{d}f}, {hi:.{d}f}]"


def _p(p):
    if p is None:
        return "--"
    return "$<$0.001" if p < 0.001 else f"{p:.3f}"


def _tex_escape(s):
    return str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")


def _write_tex(path, cols, align, rows, comment):
    L = [f"% {c}" for c in comment.split("\n")]
    L += [r"\begin{tabular}{" + align + "}", r"\toprule", " & ".join(cols) + r" \\", r"\midrule"]
    L += [" & ".join(r) + r" \\" for r in rows]
    L += [r"\bottomrule", r"\end{tabular}"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return path


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "Nimbus Roman No9 L", "TeX Gyre Termes",
                       "Liberation Serif", "STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "axes.linewidth": 0.6,
        "lines.linewidth": 1.2, "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.dpi": 300,
        "axes.edgecolor": AXIS, "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK,
        "text.color": INK, "legend.frameon": False})
    return plt


def _style(ax, grid="y"):
    ax.grid(axis=grid, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def _save(fig, out_dir, name):
    paths = []
    for ext in ("png", "pdf"):
        p = os.path.join(out_dir, f"{name}.{ext}")
        fig.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.02)
        paths.append(p)
    return paths


# ----------------------------------------------------------------------------------------------- figures
def fig_per_label_f1_test(S, out_dir, plt):
    h = S["indicbert_vs_baseline"]
    a, b = h["models"]
    fig, ax = plt.subplots(figsize=(COL1, 3.0))
    yy = np.arange(len(LABELS))
    bh = 0.36
    rows = []
    for off, name, col, hatch in ((-bh / 2 - 0.02, a, BLUE, None), (bh / 2 + 0.02, b, ORANGE, "////")):
        v = np.array([h["metrics"][f"f1_{l}"][name] for l in LABELS])
        lo = np.array([h["metrics"][f"f1_{l}"][f"ci95_{name}"][0] for l in LABELS])
        hi = np.array([h["metrics"][f"f1_{l}"][f"ci95_{name}"][1] for l in LABELS])
        ax.barh(yy + off, v, height=bh, color=col, hatch=hatch, edgecolor="white", linewidth=0.4, label=name)
        ax.errorbar(v, yy + off, xerr=[v - lo, hi - v], fmt="none", ecolor=INK, elinewidth=0.6, capsize=1.5)
        rows += [{"label": l, "model": name, "f1": x, "ci_low": p, "ci_high": q} for l, x, p, q in zip(LABELS, v, lo, hi)]
    ax.set_yticks(yy, LABELS)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("Test F1 (v2 thresholds; 95% group-bootstrap CI)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handlelength=1.4)
    _style(ax, "x")
    _write_csv(os.path.join(out_dir, "fig_per_label_f1_test.csv"), rows)
    return _save(fig, out_dir, "fig_per_label_f1_test"), fig


def fig_difference_forest_test(S, out_dir, plt):
    h = S["indicbert_vs_baseline"]
    keys = ["macro_f1", "micro_f1", "exact_match", "macro_ap"] + [f"f1_{l}" for l in LABELS]
    fig, ax = plt.subplots(figsize=(COL1, 3.1))
    rows = []
    for i, k in enumerate(keys):
        m = h["metrics"][k]
        lo, hi = m["ci95_difference"]
        p = m.get("p_permutation_holm", m.get("p_permutation", m.get("p_bootstrap")))
        sig = p is not None and p < 0.05
        ax.plot([lo, hi], [i, i], color=INK2, lw=1.0)
        ax.plot([m["difference"]], [i], marker="o" if k.startswith("f1_") else "D", ms=4,
                color=BLUE if sig else "white", markeredgecolor=BLUE, markeredgewidth=1.0, linestyle="none")
        rows.append({"metric": k, "difference": m["difference"], "ci_low": lo, "ci_high": hi, "p_value": p,
                     "test": "permutation, Holm" if "p_permutation_holm" in m else
                     "permutation" if "p_permutation" in m else "bootstrap", "significant_0.05": sig})
    ax.axvline(0, color=AXIS, lw=0.8, zorder=0)
    ax.axhline(3.5, color=GRID, lw=0.6)
    ax.set_yticks(range(len(keys)), [PRETTY[k] for k in keys])
    ax.invert_yaxis()
    ax.set_xlabel(f"Difference, {h['models'][0]} $-$ {h['models'][1]}\n(test split, 95% CI)")
    _style(ax, "x")
    _write_csv(os.path.join(out_dir, "fig_difference_forest_test.csv"), rows)
    return _save(fig, out_dir, "fig_difference_forest_test"), fig


def fig_pr_curves_test(exp_root, out_dir, plt, bert_exp=FINAL_BERT, base_exp=FINAL_BASE):
    res = [(read_json(os.path.join(exp_root, e, "results", "test_full_metrics_v2.json")), e) for e in (bert_exp, base_exp)]
    fig, axs = plt.subplots(2, 4, figsize=(COL2, 3.4), sharex=True, sharey=True)
    rows = []
    for ax, l in zip(axs.ravel(), LABELS):
        for (r, e), col, ls in zip(res, (BLUE, ORANGE), ("-", "--")):
            c = r["pr_curves"].get(l)
            if not c:
                continue
            name = NAMES[rep.experiment_kind(os.path.join(exp_root, e))]
            ap = r["at_0.5"]["per_label"][l].get("average_precision")
            ax.plot(c["recall"], c["precision"], color=col, ls=ls, lw=1.1, label=f"AP {ap:.3f}")
            rows += [{"label": l, "model": name, "recall": x, "precision": y} for x, y in zip(c["recall"], c["precision"])]
        ax.set_title(l, loc="left", pad=2)
        ax.legend(loc="lower left", handlelength=1.6, borderaxespad=0.2)
        ax.set_xlim(0, 1.0); ax.set_ylim(0, 1.02)
        _style(ax, "both")
    for ax in axs[1]:
        ax.set_xlabel("Recall")
    for ax in axs[:, 0]:
        ax.set_ylabel("Precision")
    from matplotlib.lines import Line2D
    fig.legend([Line2D([], [], color=BLUE, ls="-"), Line2D([], [], color=ORANGE, ls="--")],
               [NAMES["indicbert"], NAMES["baseline"]], loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    fig.tight_layout(pad=0.3)
    _write_csv(os.path.join(out_dir, "fig_pr_curves_test.csv"), rows)
    return _save(fig, out_dir, "fig_pr_curves_test"), fig


def fig_learning_curve_validation(exp_root, out_dir, plt, exps):
    rows = [r for r in rep.collect(exp_root) if r["exp_id"] in exps and r["split"] == "validation"
            and r["thresholds"] == rep.HEADLINE_LABEL]
    if not rows:
        return None, None
    fig, ax = plt.subplots(figsize=(COL1, 2.3))
    out = []
    for model, col, mk, ls in ((NAMES["indicbert"], BLUE, "o", "-"), (NAMES["baseline"], ORANGE, "s", "--")):
        p = sorted((r["train_examples"], r["macro_f1"], r["exp_id"]) for r in rows
                   if r["model"] == ("IndicBERT v2" if model == NAMES["indicbert"] else "TF-IDF+LinearSVC"))
        if not p:
            continue
        ax.plot([a for a, _, _ in p], [b for _, b, _ in p], color=col, marker=mk, ms=4, ls=ls, label=model)
        out += [{"model": model, "train_examples": a, "macro_f1": b, "exp_id": e} for a, b, e in p]
    ax.set_xscale("log")
    from matplotlib.ticker import FuncFormatter
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x / 1000:g}k" if x >= 1000 else f"{x:g}"))
    ax.set_xlabel("Training examples (log scale)")
    ax.set_ylabel("Validation macro-F1\n(v2, cross-fitted)")
    ax.legend(loc="best")
    _style(ax)
    _write_csv(os.path.join(out_dir, "fig_learning_curve_validation.csv"), out)
    return _save(fig, out_dir, "fig_learning_curve_validation"), fig


def fig_tradeoff_validation(exp_root, out_dir, plt, exps=(FINAL_BERT, FINAL_BASE)):
    fig, ax = plt.subplots(figsize=(COL1, 2.4))
    out = []
    for e, col, mk, ls in zip(exps, (BLUE, ORANGE), ("o", "s"), ("-", "--")):
        v = read_json(os.path.join(exp_root, e, "results", "validation_full_metrics_v2.json"))
        pts, undefined = rep.tradeoff_points(v)
        name = NAMES[rep.experiment_kind(os.path.join(exp_root, e))]
        ax.plot([q["fa"] for q in pts], [q["f1"] for q in pts], color=col, marker=mk, ms=3, ls=ls, label=name)
        sel = v["crossfit_constrained"]
        ax.plot([sel["error_free_false_alarm_rate"]], [sel["macro_f1"]], marker="D", ms=6, color=col,
                markeredgecolor=INK, markeredgewidth=0.6, ls="none")
        out += [{"exp_id": e, "model": name, "false_alarm_limit_rate": q["limit"],
                 "error_free_false_alarm_rate": q["fa"], "macro_f1": q["f1"], "note": q["note"]} for q in pts]
        out += [{"exp_id": e, "model": name, "false_alarm_limit_rate": q["limit"],
                 "error_free_false_alarm_rate": q["fa"], "macro_f1": q["f1"], "note": q["note"]} for q in undefined]
        out.append({"exp_id": e, "model": name, "false_alarm_limit_rate": "v2: own default-threshold count",
                    "error_free_false_alarm_rate": sel["error_free_false_alarm_rate"], "macro_f1": sel["macro_f1"],
                    "note": "protocol v2 (diamond)"})
    ax.set_xlabel("Error-free sentences flagged (validation, cross-fitted)")
    ax.set_ylabel("Macro-F1 (cross-fitted)")
    ax.legend(loc="best")
    _style(ax, "both")
    _write_csv(os.path.join(out_dir, "fig_threshold_tradeoff_validation.csv"), out)
    return _save(fig, out_dir, "fig_threshold_tradeoff_validation"), fig


def fig_training_curves(exp_root, out_dir, plt, exp=FINAL_BERT):
    d = os.path.join(exp_root, exp)
    tr = rep._read_jsonl(os.path.join(d, "logs", "train_log.jsonl"))
    ev = rep._read_jsonl(os.path.join(d, "logs", "eval_log.jsonl"))
    if not tr or not ev:
        return None, None
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL2, 2.2))
    a1.plot([r["step"] for r in tr], [r["loss"] for r in tr], color=BLUE, lw=0.9, label="Training loss")
    a1.plot([r["step"] for r in ev], [r["val_loss"] for r in ev], color=ORANGE, ls="--", marker="s", ms=3,
            label="Validation loss (val_dev)")
    a1.set_xlabel("Optimizer step"); a1.set_ylabel("Weighted BCE loss"); a1.legend(loc="best")
    for k, lab, col, ls, mk in (("macro_f1", "Macro-F1", BLUE, "-", "o"), ("micro_f1", "Micro-F1", ORANGE, "--", "s"),
                                ("exact_match_accuracy", "Exact match", INK2, ":", "^")):
        a2.plot([r["step"] for r in ev], [r[k] for r in ev], color=col, ls=ls, marker=mk, ms=3, label=lab)
    a2.set_xlabel("Optimizer step"); a2.set_ylabel("val_dev score (threshold 0.5)"); a2.legend(loc="best")
    for a in (a1, a2):
        _style(a)
    fig.tight_layout(pad=0.3)
    rows = [{"source": "train", "step": r["step"], "loss": r["loss"], "macro_f1": "", "micro_f1": "",
             "exact_match": ""} for r in tr]
    rows += [{"source": "val_dev", "step": r["step"], "loss": r["val_loss"], "macro_f1": r["macro_f1"],
              "micro_f1": r["micro_f1"], "exact_match": r["exact_match_accuracy"]} for r in ev]
    _write_csv(os.path.join(out_dir, f"fig_training_curves_{exp}.csv"), rows)
    return _save(fig, out_dir, f"fig_training_curves_{exp}"), fig


def make_figures(exp_root, S, out_dir, learning_exps, log=print):
    plt = _plt()
    os.makedirs(out_dir, exist_ok=True)
    made = {}
    for name, fn in (("per_label_f1_test", lambda: fig_per_label_f1_test(S, out_dir, plt)),
                     ("difference_forest_test", lambda: fig_difference_forest_test(S, out_dir, plt)),
                     ("pr_curves_test", lambda: fig_pr_curves_test(exp_root, out_dir, plt)),
                     ("learning_curve_validation", lambda: fig_learning_curve_validation(exp_root, out_dir, plt,
                                                                                         learning_exps)),
                     ("threshold_tradeoff_validation", lambda: fig_tradeoff_validation(exp_root, out_dir, plt)),
                     ("training_curves", lambda: fig_training_curves(exp_root, out_dir, plt))):
        paths, fig = fn()
        if fig is not None:
            plt.close(fig)
        made[name] = paths
        log(f"  figure {name}: " + (", ".join(os.path.basename(p) for p in paths) if paths else "no data"))
    return made


# ----------------------------------------------------------------------------------------------- tables
def make_tables(exp_root, S, out_dir, bert_exp=FINAL_BERT, base_exp=FINAL_BASE):
    os.makedirs(out_dir, exist_ok=True)
    h = S["indicbert_vs_baseline"]
    a, b = h["models"]
    eff = S["threshold_effect"]
    made = []
    # main test table: every value measured; CIs from the paired group bootstrap
    rows, tex = [], []
    spec = [("exact_match", "Exact", 3), ("micro_f1", "Micro-F1", 3), ("macro_f1", "Macro-F1", 3),
            ("hamming_loss", "Hamming", 4), ("error_free_false_alarm", "FA", 3),
            ("family_conflict_rate", "Conflicts", 3)]
    for exp, name in ((bert_exp, a), (base_exp, b)):
        e = eff[exp]["metrics"]
        for arm, label in (("default threshold", "default"), ("v2 thresholds", "v2 (validation-tuned)")):
            r = {"model": name, "thresholds": label}
            cells = [_tex_escape(name), label]
            for k, _, d in spec:
                m = e[k]
                r[k], r[f"{k}_ci_low"], r[f"{k}_ci_high"] = m[arm], m[f"ci95_{arm}"][0], m[f"ci95_{arm}"][1]
                cells.append(f"{_f(m[arm], d)} {_ci(m, f'ci95_{arm}', d)}" if k in ("macro_f1", "micro_f1")
                             else _f(m[arm], d))
            ap = h["metrics"]["macro_ap"]
            r["macro_ap"], r["macro_ap_ci_low"], r["macro_ap_ci_high"] = ap[name], *ap[f"ci95_{name}"]
            cells.append(_f(ap[name]))
            rows.append(r)
            tex.append(cells)
    _write_csv(os.path.join(out_dir, "table_main_results_test.csv"), rows)
    made.append(_write_tex(os.path.join(out_dir, "table_main_results_test.tex"),
                           ["Model", "Thresholds", "Exact", "Micro-F1 [95\\% CI]", "Macro-F1 [95\\% CI]", "Hamming",
                            "FA", "Conflicts", "Macro-AP"], "llccccccc", tex,
                           "MOZHI Phase 6, held-out test split (202,826 sentences, 573 sentence groups).\n"
                           "FA = share of error-free sentences flagged; Conflicts = family conflict rate; "
                           "Macro-AP is threshold-free.\nCIs: paired cluster bootstrap over sentence groups."))
    # per-label table
    rows, tex = [], []
    for l in LABELS:
        m, ap = h["metrics"][f"f1_{l}"], h["metrics"][f"ap_{l}"]
        rows.append({"label": l, f"f1_{a}": m[a], f"f1_{a}_ci": m[f"ci95_{a}"], f"f1_{b}": m[b],
                     f"f1_{b}_ci": m[f"ci95_{b}"], "f1_difference": m["difference"],
                     "f1_difference_ci": m["ci95_difference"], "p_permutation": m["p_permutation"],
                     "p_holm": m["p_permutation_holm"], f"ap_{a}": ap[a], f"ap_{b}": ap[b],
                     "ap_difference_ci": ap["ci95_difference"], "ap_p_bootstrap": ap["p_bootstrap"]})
        tex.append([_tex_escape(l), f"{_f(m[a])} {_ci(m, f'ci95_{a}')}", f"{_f(m[b])} {_ci(m, f'ci95_{b}')}",
                    f"{_d(m['difference'])} {_ci(m, 'ci95_difference')}", _p(m["p_permutation_holm"]),
                    _f(ap[a]), _f(ap[b])])
    _write_csv(os.path.join(out_dir, "table_per_label_test.csv"), rows)
    made.append(_write_tex(os.path.join(out_dir, "table_per_label_test.tex"),
                           ["Label", f"F1 {_tex_escape(a)}", f"F1 {_tex_escape(b)}", "$\\Delta$F1 [95\\% CI]",
                            "$p_\\mathrm{Holm}$", f"AP {_tex_escape(a)}", f"AP {_tex_escape(b)}"], "lcccccc", tex,
                           "Per-label test F1 with 95% CIs (paired group bootstrap); p: paired permutation test "
                           "over sentence groups, Holm-corrected across the 8 labels."))
    # significance summary (aggregate metrics)
    tex = []
    for k in ("macro_f1", "micro_f1", "exact_match", "hamming_loss", "macro_ap", "error_free_false_alarm",
              "family_conflict_rate"):
        m = h["metrics"][k]
        p = m.get("p_permutation", m.get("p_bootstrap"))
        d = 4 if k == "hamming_loss" else 3
        tex.append([PRETTY[k], f"{_f(m[a], d)} {_ci(m, f'ci95_{a}', d)}", f"{_f(m[b], d)} {_ci(m, f'ci95_{b}', d)}",
                    f"{_d(m['difference'], d)} {_ci(m, 'ci95_difference', d)}", _p(p),
                    "bootstrap" if "p_bootstrap" in m else "permutation"])
    made.append(_write_tex(os.path.join(out_dir, "table_significance_test.tex"),
                           ["Metric", _tex_escape(a), _tex_escape(b), "Difference [95\\% CI]", "$p$", "Test"],
                           "lccccl", tex,
                           f"{a} vs {b} on the test split; {h['n_groups']} sentence groups, "
                           f"{h['n_bootstrap']} bootstrap replicates ({h['n_bootstrap_ap']} for AP), "
                           f"{h['n_permutations']} permutations."))
    # validation summary of the two final models (threshold protocol v2)
    rows, tex = [], []
    for exp in (bert_exp, base_exp):
        v = read_json(os.path.join(exp_root, exp, "results", "validation_full_metrics_v2.json"))
        name = NAMES[rep.experiment_kind(os.path.join(exp_root, exp))]
        for key, label in (("at_default", "default"), ("crossfit_constrained", "v2 (cross-fitted)"),
                           ("crossfit_f1_optimal_unconstrained", "F1-optimal, no FA limit (cross-fitted)")):
            m = v.get(key)
            if not m:
                continue
            rows.append({"model": name, "thresholds": label, **{k: m.get(k) for k in HEADLINE_KEYS}})
            tex.append([_tex_escape(name), label, _f(m["exact_match_accuracy"]), _f(m["micro_f1"]),
                        _f(m["macro_f1"]), _f(m["hamming_loss"], 4), _f(m.get("macro_average_precision")),
                        _f(m.get("error_free_false_alarm_rate"))])
    _write_csv(os.path.join(out_dir, "table_validation_final_models.csv"), rows)
    made.append(_write_tex(os.path.join(out_dir, "table_validation_final_models.tex"),
                           ["Model", "Thresholds", "Exact", "Micro-F1", "Macro-F1", "Hamming", "Macro-AP", "FA"],
                           "llcccccc", tex,
                           "Validation split, threshold protocol v2 (2-fold group-disjoint cross-fitting)."))
    return made


# ----------------------------------------------------------------------------------------------- logs
def stats_log_lines(S, exp):
    h = S["indicbert_vs_baseline"]
    a, b = h["models"]
    me = a if exp == FINAL_BERT else b
    e = S["threshold_effect"][exp]["metrics"]
    L = ["## Test results: 95% confidence intervals and significance", "",
         f"Paired cluster bootstrap over {h['n_groups']} test sentence groups ({h['n_bootstrap']} replicates; "
         f"{h['n_bootstrap_ap']} for average precision); paired permutation test ({h['n_permutations']} "
         "permutations), Holm-corrected across labels. Computed from the saved test predictions; the test split was "
         "not re-evaluated. Consistency check (saved predictions reproduce the stored metrics): "
         + ("all values match (decision metrics exactly; average precision within "
            f"{AP_TOL:g}, largest difference {S['consistency_check']['max_abs_diff_average_precision']:.1e})."
            if S["consistency_check"]["all_match"] else
            f"{len(S['consistency_check']['mismatches'])} mismatches, see test_statistics.json."), "",
         f"| Metric | {me} (v2 thresholds) [95% CI] | {a} - {b} [95% CI] | p |", "|---|---|---|---|"]
    for k in st.ORDER:
        m = h["metrics"].get(k)
        if m is None:
            continue
        p = m.get("p_permutation_holm", m.get("p_permutation", m.get("p_bootstrap")))
        L.append(f"| {PRETTY[k]} | {_f(m[me], 4)} {_ci(m, f'ci95_{me}', 4)} | {_d(m['difference'], 4)} "
                 f"{_ci(m, 'ci95_difference', 4)} | {_p(p).replace('$<$', '<')} |")
    m = e["macro_f1"]
    L += ["", f"Threshold effect for this model (v2 thresholds - default threshold): macro-F1 "
              f"{_d(m['difference'], 4)} {_ci(m, 'ci95_difference', 4)}, p {_p(m['p_permutation']).replace('$<$', '<')}; "
              f"error-free false alarms {_d(e['error_free_false_alarm']['difference'], 4)} "
              f"{_ci(e['error_free_false_alarm'], 'ci95_difference', 4)}."]
    return L


def update_logs(store, exp_rel_root, local_root, S, exps=(FINAL_BERT, FINAL_BASE), log=print):
    """Keep the current log on Drive as experiment_log_pre_test.md (written once, verified), then write and upload
    the log with the test results and the statistics section."""
    out = {}
    for exp in exps:
        rel = f"{exp_rel_root}/{exp}/results/experiment_log.md"
        pre = f"{exp_rel_root}/{exp}/results/experiment_log_pre_test.md"
        if store.exists(rel) and not store.exists(pre):
            data = store.read_bytes(rel)
            store.write_bytes(pre, data)                                     # verified read-back
            if store.read_bytes(pre) != data:
                raise RuntimeError(f"{exp}: copy of the previous experiment log could not be verified")
            log(f"[{exp}] previous log kept: {pre} ({len(data)} bytes, verified)")
        elif store.exists(pre):
            log(f"[{exp}] previous log already kept: {pre}")
        ldir = os.path.join(local_root, exp)
        p = rep.experiment_log(ldir, extra=stats_log_lines(S, exp))
        if p is None:
            raise RuntimeError(f"{exp}: training_summary.json missing locally; pull the results first")
        txt = open(p, encoding="utf-8").read()
        if "Test (full split + error-free)" not in txt or "not evaluated yet" in txt:
            raise RuntimeError(f"{exp}: the regenerated log has no test results; nothing uploaded")
        r = store.upload(p, rel)
        log(f"[{exp}] experiment log with test results: {rel} ({r})")
        out[exp] = {"log": rel, "previous": pre if store.exists(pre) else None}
    return out


def write_index(out_dir, figures, tables, S):
    """paper_assets.md: what each file is, with a draft caption."""
    caps = {
        "per_label_f1_test": "Per-label F1 on the held-out test split with 95% CIs (paired cluster bootstrap over "
                             "sentence groups). Thresholds tuned on validation only (protocol v2).",
        "difference_forest_test": "Test-set differences (IndicBERT v2 minus TF-IDF + LinearSVC) with 95% CIs. "
                                  "Filled markers: p < 0.05 (per-label: paired permutation test, Holm-corrected; "
                                  "aggregates: permutation test; macro-AP: bootstrap).",
        "pr_curves_test": "Precision-recall curves per label on the held-out test split; AP in each legend.",
        "learning_curve_validation": "Validation macro-F1 (protocol v2, cross-fitted) versus training-set size.",
        "threshold_tradeoff_validation": "Cross-fitted validation macro-F1 versus share of error-free sentences "
                                         "flagged as the false-alarm limit varies; diamonds: protocol v2 setting.",
        "training_curves": "IndicBERT v2 (M1_100k) training: loss and val_dev scores per optimizer step."}
    L = ["# MOZHI Phase 6: publication assets (IEEE)", "",
         "Every figure is a 300 dpi PNG plus a vector PDF (TrueType fonts embedded), sized for an IEEE column "
         f"({COL1} in) or page ({COL2} in), with a CSV of the plotted numbers. Generated from saved results only.", "",
         f"Consistency check of the saved test predictions: "
         + ("all stored test metrics reproduced exactly." if S["consistency_check"]["all_match"] else
            "MISMATCHES, see test_consistency_check.csv."), "", "## Figures", ""]
    for k, paths in figures.items():
        if paths:
            L.append(f"- `{os.path.basename(paths[0])}` / `{os.path.basename(paths[1])}`: {caps.get(k, '')}")
    L += ["", "## Tables (LaTeX booktabs; CSV with the same numbers)", ""]
    L += [f"- `{os.path.basename(t)}`" for t in tables]
    L += ["", "Undefined values (e.g. the AP of a label without positives) are shown as `undefined` or `--`, never "
          "as 0.", "", "## Statistics", "", "- `test_statistics.json`: all CIs, p-values, method, inputs.",
          "- `table_significance_test.csv`, `table_threshold_effect_test_*.csv`, `test_consistency_check.csv`."]
    p = os.path.join(out_dir, "paper_assets.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return p
