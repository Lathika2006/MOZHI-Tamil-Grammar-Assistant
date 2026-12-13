"""Experiment logs, comparison tables and figures for the research paper.

Every figure is written together with a CSV of the exact numbers it plots (table view).
Only measured results are reported; tables never contain projected or expected values.
"""

import csv
import glob
import os

import numpy as np

from .data import LABELS, read_json, write_json

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"       # validated categorical slots 1-3 (light surface)
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"


def _style(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.title.set_color(INK)


def _load(path):
    return read_json(path) if os.path.isfile(path) else None


def _read_jsonl(path):
    from .bert import read_jsonl
    return read_jsonl(path)


def experiment_kind(exp_dir):
    return "baseline" if os.path.isdir(os.path.join(exp_dir, "model")) and not os.path.isfile(
        os.path.join(exp_dir, "config.json")) else "indicbert"


# (result file, key, label) per split. v2 results are preferred; v1 tuned results are kept, labelled as such.
V2_VAL = (("at_default", "default"), ("crossfit_constrained", "v2: tuned, FA-limited (cross-fitted)"),
          ("crossfit_f1_optimal_unconstrained", "F1-optimal, no FA limit (cross-fitted)"))
V1_VAL = (("at_0.5", "default"), ("at_tuned", "v1: F1-optimal (in-sample)"))
V2_TEST = (("at_0.5", "default"), ("at_tuned", "v2 thresholds (from validation)"))
V1_TEST = (("at_0.5", "default"), ("at_tuned", "v1 thresholds (from validation)"))
HEADLINE_LABEL = V2_VAL[1][1]


def _result_sets(d):
    """[(split, metrics dict, [(key, label)])] for one experiment folder, v2 first."""
    r = lambda f: _load(os.path.join(d, "results", f))
    out = []
    v2, v1 = r("validation_full_metrics_v2.json"), r("validation_full_metrics.json")
    if v2:
        out.append(("validation", v2, V2_VAL))
        if v1 and v1.get("at_tuned"):
            out.append(("validation", v1, V1_VAL[1:]))
    elif v1:
        out.append(("validation", v1, V1_VAL))
    t2, t1 = r("test_full_metrics_v2.json"), r("test_full_metrics.json")
    if t2:
        out.append(("test", t2, V2_TEST))
    elif t1:
        out.append(("test", t1, V1_TEST))
    return out


def collect(exp_root):
    rows = []
    for d in sorted(glob.glob(os.path.join(exp_root, "*"))):
        if not os.path.isdir(d) or os.path.basename(d).startswith("_"):
            continue
        ts = _load(os.path.join(d, "results", "training_summary.json"))
        sets = _result_sets(d)
        if not ts or not sets:
            continue
        kind = experiment_kind(d)
        train = ts["data"]["train"]
        for split, res, modes in sets:
            for mode, label in modes:
                m = res.get(mode)
                if not m:
                    continue
                r = {"exp_id": os.path.basename(d), "model": "IndicBERT v2" if kind == "indicbert" else "TF-IDF+LinearSVC",
                     "split": split, "thresholds": label,
                     "train_examples": train["examples"], "train_error_free": train["error_free_rows"],
                     "train_groups": train["distinct_groups"],
                     "freeze_word_embeddings": ts.get("config", {}).get("freeze_word_embeddings", ""),
                     "learning_rate": ts.get("config", {}).get("learning_rate", ""),
                     "exact_match": m["exact_match_accuracy"], "micro_f1": m["micro_f1"], "macro_f1": m["macro_f1"],
                     "weighted_f1": m["weighted_f1"], "micro_precision": m["micro_precision"],
                     "micro_recall": m["micro_recall"], "macro_precision": m["macro_precision"],
                     "macro_recall": m["macro_recall"], "hamming_loss": m["hamming_loss"],
                     "macro_ap": m.get("macro_average_precision"),
                     "error_free_false_alarm": m.get("error_free_false_alarm_rate"),
                     "family_conflict_rate": m["family_conflict_rate"],
                     "error_rows_macro_f1": (m.get("error_rows_only") or {}).get("macro_f1")}
                for l in LABELS:
                    r[f"f1_{l}"] = m["per_label"][l]["f1"]
                rows.append(r)
    return rows


def write_comparison(exp_root, out_dir):
    rows = collect(exp_root)
    os.makedirs(out_dir, exist_ok=True)
    if not rows:
        print("no finished experiments with validation results yet")
        return rows
    with open(os.path.join(out_dir, "comparison_table.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    keys = ["exp_id", "model", "split", "thresholds", "train_examples", "exact_match", "micro_f1", "macro_f1",
            "weighted_f1", "hamming_loss", "macro_ap", "error_free_false_alarm", "family_conflict_rate"]
    lines = ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    for r in rows:
        lines.append("| " + " | ".join(f"{r[k]:.4f}" if isinstance(r[k], float) else str(r[k]) for k in keys) + " |")
    pl = ["| exp_id | split | thresholds | " + " | ".join(LABELS) + " |", "|" + "---|" * (3 + len(LABELS))]
    for r in rows:
        pl.append(f"| {r['exp_id']} | {r['split']} | {r['thresholds']} | "
                  + " | ".join(f"{r['f1_' + l]:.3f}" for l in LABELS) + " |")
    with open(os.path.join(out_dir, "comparison_table.md"), "w", encoding="utf-8") as f:
        f.write("# MOZHI Phase 6: measured results (generated from result files)\n\n"
                "Threshold rows: `default` = 0.5 (IndicBERT) or score 0 (LinearSVC); `" + HEADLINE_LABEL + "` = "
                "threshold protocol v2 (headline); other rows are kept for comparison. macro_ap needs no "
                "threshold.\n\n" + "\n".join(lines)
                + "\n\n## Per-label F1\n\n" + "\n".join(pl) + "\n")
    print("\n".join(lines))
    return rows


def plot_training_curves(exp_dir, out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ev = _read_jsonl(os.path.join(exp_dir, "logs", "eval_log.jsonl"))
    tr = _read_jsonl(os.path.join(exp_dir, "logs", "train_log.jsonl"))
    if not ev or not tr:
        return None
    exp = os.path.basename(exp_dir.rstrip("/\\"))
    os.makedirs(out_dir, exist_ok=True)
    fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
    ax = axs[0]
    ax.plot([r["step"] for r in tr], [r["loss"] for r in tr], color=BLUE, lw=2, label="training loss")
    ax.plot([r["step"] for r in ev], [r["val_loss"] for r in ev], color=ORANGE, lw=2, marker="o", ms=4,
            label="validation loss (val_dev)")
    ax.set_title("Loss (weighted BCE)", fontsize=10, loc="left"); ax.set_xlabel("optimizer step", color=INK2)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK2)
    ax = axs[1]
    ax.plot([r["step"] for r in ev], [r["micro_f1"] for r in ev], color=BLUE, lw=2, marker="o", ms=4, label="micro-F1")
    ax.plot([r["step"] for r in ev], [r["macro_f1"] for r in ev], color=ORANGE, lw=2, marker="o", ms=4, label="macro-F1")
    ax.plot([r["step"] for r in ev], [r["exact_match_accuracy"] for r in ev], color=AQUA, lw=2, marker="o", ms=4,
            label="exact match")
    ax.set_title("val_dev metrics (threshold 0.5)", fontsize=10, loc="left"); ax.set_xlabel("optimizer step", color=INK2)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK2)
    ax = axs[2]
    ax.plot([r["step"] for r in tr], [r["lr"] for r in tr], color=BLUE, lw=2)
    ax.set_title("Learning rate", fontsize=10, loc="left"); ax.set_xlabel("optimizer step", color=INK2)
    for a in axs:
        _style(a)
    fig.suptitle(exp, x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    p = os.path.join(out_dir, f"{exp}_training_curves.png")
    fig.savefig(p, dpi=200)
    plt.close(fig)
    with open(os.path.join(out_dir, f"{exp}_training_curves.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["source", "step", "loss_or_val_loss", "lr", "micro_f1", "macro_f1", "exact_match"])
        for r in tr:
            w.writerow(["train", r["step"], r["loss"], r["lr"], "", "", ""])
        for r in ev:
            w.writerow(["val_dev", r["step"], r["val_loss"], r["lr"], r["micro_f1"], r["macro_f1"],
                        r["exact_match_accuracy"]])
    return p


def plot_model_comparison(exp_root, bert_exp, baseline_exp, out_dir, split="validation"):
    """Per-label F1 (tuned thresholds) and per-label precision-recall curves, IndicBERT vs baseline."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    def pick(exp):
        v2 = _load(os.path.join(exp_root, exp, "results", f"{split}_full_metrics_v2.json"))
        if v2:
            return v2, ("crossfit_constrained" if "crossfit_constrained" in v2 else "at_tuned"), \
                ("at_default" if "at_default" in v2 else "at_0.5"), True
        v1 = _load(os.path.join(exp_root, exp, "results", f"{split}_full_metrics.json"))
        return v1, "at_tuned", "at_0.5", False
    (rb, kb, db, vb), (rs, ks, ds_, vs) = pick(bert_exp), pick(baseline_exp)
    if vb != vs:
        print(f"refusing to compare {bert_exp} and {baseline_exp}: different threshold protocols")
        return None
    if not rb or not rs:
        print("missing results for comparison")
        return None
    os.makedirs(out_dir, exist_ok=True)
    fb = [rb[kb]["per_label"][l]["f1"] for l in LABELS]
    fs = [rs[ks]["per_label"][l]["f1"] for l in LABELS]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    yy = np.arange(len(LABELS))
    h = 0.38
    ax.barh(yy - h / 2 - 0.01, fb, height=h, color=BLUE, label=f"IndicBERT v2 ({bert_exp})")
    ax.barh(yy + h / 2 + 0.01, fs, height=h, color=ORANGE, label=f"TF-IDF + LinearSVC ({baseline_exp})")
    for y0, v in zip(yy, fb):
        ax.text(v + 0.005, y0 - h / 2, f"{v:.3f}", va="center", fontsize=8, color=INK2)
    for y0, v in zip(yy, fs):
        ax.text(v + 0.005, y0 + h / 2, f"{v:.3f}", va="center", fontsize=8, color=INK2)
    ax.set_yticks(yy, LABELS); ax.invert_yaxis(); ax.set_xlim(0, 1.08)
    ax.set_xlabel(f"F1 on full {split} split ({'threshold protocol v2' if vb else 'v1 tuned thresholds'})", color=INK2)
    ax.legend(frameon=False, fontsize=8, loc="lower right", labelcolor=INK2)
    _style(ax); ax.grid(axis="x", color=GRID); ax.grid(axis="y", visible=False)
    fig.tight_layout()
    p1 = os.path.join(out_dir, f"per_label_f1_{split}.png")
    fig.savefig(p1, dpi=200); plt.close(fig)
    with open(os.path.join(out_dir, f"per_label_f1_{split}.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["label", f"f1_{bert_exp}", f"f1_{baseline_exp}"])
        w.writerows([[l, a, b] for l, a, b in zip(LABELS, fb, fs)])
    fig, axs = plt.subplots(2, 4, figsize=(13, 6), sharex=True, sharey=True)
    rows = []
    for ax, l in zip(axs.ravel(), LABELS):
        for res, dk, col, name in ((rb, db, BLUE, "IndicBERT v2"), (rs, ds_, ORANGE, "TF-IDF+LinearSVC")):
            c = res["pr_curves"].get(l)
            if c:
                ap = res[dk]["per_label"][l].get("average_precision")
                ax.plot(c["recall"], c["precision"], color=col, lw=2, label=f"{name} AP={ap:.3f}")
                rows += [[l, name, r_, p_] for r_, p_ in zip(c["recall"], c["precision"])]
        ax.set_title(l, fontsize=10, loc="left"); ax.legend(frameon=False, fontsize=7, labelcolor=INK2)
        _style(ax)
    for ax in axs[1]:
        ax.set_xlabel("recall", color=INK2)
    for ax in axs[:, 0]:
        ax.set_ylabel("precision", color=INK2)
    fig.tight_layout()
    p2 = os.path.join(out_dir, f"pr_curves_{split}.png")
    fig.savefig(p2, dpi=200); plt.close(fig)
    with open(os.path.join(out_dir, f"pr_curves_{split}.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["label", "model", "recall", "precision"])
        w.writerows(rows)
    return p1, p2


def plot_learning_curve(rows, out_dir, split="validation", label=HEADLINE_LABEL, exps=None):
    """Macro-F1 versus training-subset size, per model (default: threshold protocol v2, cross-fitted).
    exps: optional list of experiment ids to plot (one point per subset size and model)."""
    rows = [r for r in rows if exps is None or r["exp_id"] in exps]
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if label == HEADLINE_LABEL and not any(r["split"] == split and r["thresholds"] == label for r in rows):
        label = V1_VAL[1][1] if split == "validation" else V1_TEST[1][1]      # only v1 results exist: say so
    pts = {}
    for r in rows:
        if r["split"] == split and r["thresholds"] == label:
            pts.setdefault(r["model"], []).append((r["train_examples"], r["macro_f1"], r["exp_id"]))
    if not pts:
        return None
    os.makedirs(out_dir, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for (model, p), col in zip(sorted(pts.items()), (BLUE, ORANGE)):
        p.sort()
        ax.plot([a for a, _, _ in p], [b for _, b, _ in p], color=col, lw=2, marker="o", ms=6, label=model)
        ax.annotate(model, (p[-1][0], p[-1][1]), xytext=(6, 0), textcoords="offset points", fontsize=8,
                    color=INK2, va="center")
    ax.set_xscale("log"); ax.set_xlabel("training examples (log scale)", color=INK2)
    ax.set_ylabel(f"macro-F1 ({split}, {label})", color=INK2)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK2)
    _style(ax)
    fig.tight_layout()
    p = os.path.join(out_dir, f"learning_curve_{split}.png")
    fig.savefig(p, dpi=200); plt.close(fig)
    with open(os.path.join(out_dir, f"learning_curve_{split}.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["model", "train_examples", "macro_f1", "exp_id"])
        for model, p_ in pts.items():
            w.writerows([[model, a, b, e] for a, b, e in p_])
    return p


NO_LIMIT = "none (unconstrained F1 optimum)"


def tradeoff_points(v):
    """Points of one experiment's cross-fitted trade-off curve, ready for plotting and the CSV.

    `false_alarm_limit_rate` is None for the reference point without any false-alarm limit: None there means
    "no limit", not a missing value. It is never compared with numbers; points are ordered by their measured
    false-alarm rate and macro-F1, then with the unconstrained point last among identical points (it is the
    loosest setting).
    A point whose false-alarm rate or macro-F1 is undefined (None; it would need error-free sentences or labels that
    are absent) is not plotted and not replaced by 0; it is listed in the CSV as undefined, with the reason.
    Returns (defined points, undefined points); each point is a dict."""
    ref = next((p for p in v["tradeoff_crossfit"] if p.get("false_alarm_limit_rate") is None), None)
    good, bad = [], []
    for p in v["tradeoff_crossfit"]:
        lim, fa, f1 = p.get("false_alarm_limit_rate"), p.get("error_free_false_alarm_rate"), p.get("macro_f1")
        q = {"limit": NO_LIMIT if lim is None else lim, "limit_sort": float("inf") if lim is None else float(lim),
             "fa": fa, "f1": f1}
        if fa is None or f1 is None:
            q["note"] = "undefined: " + ("no error-free sentences in the evaluated data" if fa is None
                                         else "macro-F1 could not be computed")
            bad.append(q)
            continue
        if lim is None:
            q["note"] = "reference: no limit"
        elif ref is not None and fa == ref.get("error_free_false_alarm_rate") and f1 == ref.get("macro_f1"):
            q["note"] = "limit not binding: identical to the unconstrained optimum"
        else:
            q["note"] = "limit binding"
        good.append(q)
    good.sort(key=lambda q: (q["fa"], q["f1"], q["limit_sort"]))
    return good, bad


def plot_tradeoff(exp_root, exps, out_dir):
    """Cross-fitted macro-F1 versus error-free false-alarm rate as the false-alarm limit varies (validation)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    data = {e: _load(os.path.join(exp_root, e, "results", "validation_full_metrics_v2.json")) for e in exps}
    data = {e: v for e, v in data.items() if v and v.get("tradeoff_crossfit")}
    if not data:
        return None
    os.makedirs(out_dir, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.8, 4.2))
    rows = []
    for (e, v), col in zip(data.items(), (BLUE, ORANGE, AQUA, INK2)):
        pts, undefined = tradeoff_points(v)
        if undefined:
            print(f"  {e}: {len(undefined)} trade-off point(s) undefined and not plotted: "
                  + "; ".join(f"limit {q['limit']} ({q['note']})" for q in undefined))
        ax.plot([q["fa"] for q in pts], [q["f1"] for q in pts], color=col, lw=2, marker="o", ms=5, label=e)
        sel = v["crossfit_constrained"]
        ax.plot([sel["error_free_false_alarm_rate"]], [sel["macro_f1"]], marker="D", ms=9, color=col,
                markeredgecolor="white", markeredgewidth=2, linestyle="none")
        rows += [[e, q["limit"], q["fa"], q["f1"], q["note"]] for q in pts]
        rows += [[e, q["limit"], "undefined" if q["fa"] is None else q["fa"], "undefined" if q["f1"] is None else q["f1"],
                  q["note"]] for q in undefined]
        rows.append([e, "v2: own default-threshold count", sel["error_free_false_alarm_rate"], sel["macro_f1"],
                     "protocol v2 (diamond)"])
    ax.set_xlabel("error-free sentences flagged (validation, cross-fitted)", color=INK2)
    ax.set_ylabel("macro-F1 (validation, cross-fitted)", color=INK2)
    ax.set_title("False-alarm limit trade-off (diamond = protocol v2)", fontsize=10, loc="left")
    ax.legend(frameon=False, fontsize=8, labelcolor=INK2)
    _style(ax)
    fig.tight_layout()
    p = os.path.join(out_dir, "threshold_tradeoff_validation.png")
    fig.savefig(p, dpi=200); plt.close(fig)
    with open(os.path.join(out_dir, "threshold_tradeoff_validation.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["exp_id", "false_alarm_limit_rate", "error_free_false_alarm_rate", "macro_f1", "note"])
        w.writerows(rows)
    return p


def experiment_log(exp_dir, dataset_version="tamilspell_v1", extra=None):
    """Markdown experiment log with every item requested for the research paper (measured values only).
    extra: optional list of markdown lines (e.g. the test confidence intervals) placed before the limitations."""
    ts = _load(os.path.join(exp_dir, "results", "training_summary.json"))
    if not ts:
        return None
    sets = _result_sets(exp_dir)
    kind = experiment_kind(exp_dir)
    exp = os.path.basename(exp_dir.rstrip("/\\"))
    tr = ts["data"]["train"]
    L = [f"# Experiment log: {exp}", "", "All values below are measured results read from result files.", "",
         "| Item | Value |", "|---|---|",
         f"| Experiment ID | {exp} |", f"| Dataset version | {dataset_version} |"]
    if kind == "indicbert":
        c, mo, sp = ts["config"], ts["model"], ts["speed"]
        L += [f"| Model | {mo['name']} (revision {mo['revision'][:12]}) + linear multi-label head |",
              f"| Model license | {mo['license']} |",
              f"| Architecture | {mo['architecture']}; 8 sigmoid outputs; weighted BCEWithLogitsLoss |",
              f"| Parameters (total / trainable) | {mo['params']['total']:,} / {mo['params']['trainable']:,} |",
              f"| Word embeddings frozen | {c['freeze_word_embeddings']} |",
              f"| Hyperparameters | max_len {c['max_length']}, batch {c['train_batch_size']}x{c['grad_accum_steps']}, "
              f"lr {c['learning_rate']}, wd {c['weight_decay']}, epochs {c['epochs']}, warmup {c['warmup_ratio']}, "
              f"clip {c['max_grad_norm']}, precision {mo['amp_dtype']}, early-stop patience "
              f"{c['early_stopping_patience']} on val_dev {c['selection_metric']} |",
              f"| Random seed | {c['seed']} |",
              f"| GPU | {ts['environment'].get('gpu', 'none')} |",
              f"| Training time (pure training seconds, all sessions) | {sp['train_seconds_total']} s |",
              f"| Throughput | {sp['train_samples_per_second']} training samples/s |",
              f"| Peak GPU memory (last session) | {sp['peak_gpu_memory_gb_this_session']} GB |",
              f"| Resumes after interruption | {ts['result']['resumes']} |",
              f"| Positive-class weights | {ts['data']['pos_weight']} |"]
    else:
        L += [f"| Model | {ts['model']} |", "| Model license | scikit-learn (BSD-3-Clause); no pretrained weights |",
              f"| Selected hyperparameters | {ts['selected']['C']=} {ts['selected']['class_weight']=} |",
              f"| Features | {ts['features']} |", f"| Random seed | {ts['seed']} |",
              f"| Training time | {ts['speed']['total_seconds']} s (CPU, including the grid search) |"]
    L += [f"| Training subset size | {tr['examples']:,} ({tr['error_rows']:,} error + {tr['error_free_rows']:,} error-free) |",
          f"| Distinct sentence groups | {tr['distinct_groups']:,} |",
          f"| Training label distribution | {tr['label_positives']} |",
          f"| Checkpoint / model path | {exp_dir} |"]
    names = {"validation": "Validation (full split + error-free)", "test": "Test (full split + error-free)"}
    for split, res, modes in sets:
        for mode, label in modes:
            m = res.get(mode)
            if m:
                L.append(f"| {names[split]}, {label} | exact {m['exact_match_accuracy']:.4f}, micro-F1 "
                         f"{m['micro_f1']:.4f}, macro-F1 {m['macro_f1']:.4f}, weighted-F1 {m['weighted_f1']:.4f}, "
                         f"Hamming {m['hamming_loss']:.4f}, macro-AP {m.get('macro_average_precision')}, error-free "
                         f"false alarms {m.get('error_free_false_alarm_rate')} |")
        if split == "validation" and res.get("final_thresholds"):
            ft = res["final_tuning"]
            L.append(f"| Thresholds (protocol v2, tuned on all validation) | {res['final_thresholds']}; error-free "
                     f"false alarms {ft['false_alarms']}/{ft['error_free_rows']} (limit {ft['false_alarm_limit']}, "
                     f"= count at the default threshold) |")
    for split in ("validation", "test"):
        if not any(s_ == split for s_, _, _ in sets):
            L.append(f"| {names[split]} | not evaluated yet |")
    if extra:
        L += [""] + list(extra)
    L += ["", "## Limitations", "",
          "- The training data is synthetic: generated errors on about 6,000 base sentences. Groups are disjoint "
          "across splits, but transfer to real learner text has not been measured.",
          "- Error-free examples come only from the TamilSpell correct sentences; error-free detection holds only "
          "for similar text.",
          "- Sigmoid outputs are independent, so the model can predict label combinations that never occur in the "
          "data (see family_conflict_rate).",
          "- The baseline outputs uncalibrated decision scores, not probabilities."]
    p = os.path.join(exp_dir, "results", "experiment_log.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return p
