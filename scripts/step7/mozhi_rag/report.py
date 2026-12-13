"""Tables and IEEE-style figures for Phase 7 (same palette and style as the Phase 6 figures).

Colour encodes ENTITY, fixed order: e5_small, e5_base, minilm -> BLUE, ORANGE, AQUA (validated Phase 6 slots 1-3).
Retrieval modes in one plot: semantic / label_filtered / label_boosted use the same three slots; the oracle mode is
a reference, drawn in neutral grey with hatching (never a 4th hue). Text is always ink, never the series colour.
Every figure is written as PDF (vector, for the paper) and PNG (300 dpi). Figures only plot numbers that exist in
the result rows passed in; nothing is simulated.
"""
from __future__ import annotations

import csv
import json
import math
import os

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, AXIS, REF = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#9a9a9a"
COL1, COL2 = 3.5, 7.16
MODEL_COLORS = {"e5_small": BLUE, "e5_base": ORANGE, "minilm": AQUA}
MODE_STYLE = {"semantic": (BLUE, None), "label_filtered": (ORANGE, None), "label_boosted": (AQUA, None),
              "oracle_boosted": (REF, "////")}
MODEL_LABEL = {"e5_small": "mE5-small", "e5_base": "mE5-base", "minilm": "MiniLM-L12"}
MODE_LABEL = {"semantic": "Semantic", "label_filtered": "Label-filtered", "label_boosted": "Label-boosted",
              "oracle_boosted": "Oracle labels (ref.)"}


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
        "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
        "axes.edgecolor": AXIS, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "savefig.dpi": 300, "savefig.bbox": "tight", "pdf.fonttype": 42})
    return plt


def save_fig(fig, out_dir, name) -> list:
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for ext in ("pdf", "png"):
        p = os.path.join(out_dir, f"{name}.{ext}")
        fig.savefig(p)
        paths.append(p)
    import matplotlib.pyplot as plt
    plt.close(fig)
    return paths


# --------------------------------------------------------------------------------------------------- tables
def write_csv(rows, path, fields=None):
    if not rows:
        raise ValueError(f"no rows for {path}")
    fields = fields or list(dict.fromkeys(k for r in rows for k in r))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _fmt(r.get(k)) for k in fields})
    return path


def _fmt(v):
    if isinstance(v, float):
        return "" if math.isnan(v) else f"{v:.4f}"
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return v


def markdown_table(rows, fields, headers=None, digits=3) -> str:
    headers = headers or fields
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in fields) + "|"]
    for r in rows:
        cells = []
        for k in fields:
            v = r.get(k, "")
            cells.append(("–" if math.isnan(v) else f"{v:.{digits}f}") if isinstance(v, float) else str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def pivot_summary(summary_rows, key, metrics) -> list:
    """summarize() long format -> one row per key value with 'metric', 'metric_lo', 'metric_hi' columns."""
    out = {}
    for r in summary_rows:
        if r["metric"] not in metrics:
            continue
        d = out.setdefault(r[key], {key: r[key], "n": r["n"], "groups": r["groups"]})
        d[r["metric"]], d[r["metric"] + "_lo"], d[r["metric"] + "_hi"] = r["mean"], r["ci_low"], r["ci_high"]
    return list(out.values())


# -------------------------------------------------------------------------------------------------- figures
def fig_model_comparison(model_rows, metrics, out_dir, name="fig7_model_comparison", order=("e5_small", "e5_base", "minilm")):
    """Grouped bars: metric groups on x, one bar per model (fixed colour), 95% group-bootstrap CI whiskers."""
    plt = _plt()
    import numpy as np
    rows = {r["model"]: r for r in model_rows}
    models = [m for m in order if m in rows]
    fig, ax = plt.subplots(figsize=(COL2, 2.3))
    x = np.arange(len(metrics))
    w = 0.8 / max(1, len(models))
    for i, m in enumerate(models):
        r = rows[m]
        y = [r.get(k, math.nan) for k in metrics]
        lo = [max(0, y[j] - r.get(k + "_lo", y[j])) for j, k in enumerate(metrics)]
        hi = [max(0, r.get(k + "_hi", y[j]) - y[j]) for j, k in enumerate(metrics)]
        ax.bar(x + (i - (len(models) - 1) / 2) * w, y, w * 0.92, color=MODEL_COLORS[m], label=MODEL_LABEL[m],
               edgecolor="white", linewidth=0.8, yerr=[lo, hi], error_kw={"elinewidth": 0.7, "ecolor": INK2,
                                                                           "capsize": 1.5})
    ax.set_xticks(x, [_metric_label(k) for k in metrics])
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Score (development queries)")
    ax.legend(ncol=len(models), loc="upper left", bbox_to_anchor=(0, 1.16))
    return save_fig(fig, out_dir, name)


def fig_efficiency(model_rows, out_dir, name="fig7_efficiency", order=("e5_small", "e5_base", "minilm")):
    """Three small panels (no dual axis): query latency, embedding throughput, disk footprint."""
    plt = _plt()
    rows = {r["model"]: r for r in model_rows}
    models = [m for m in order if m in rows]
    panels = [("query_ms_median", "Query latency, median (ms)"), ("embed_chunks_per_s", "Indexing (chunks/s)"),
              ("model_mb", "Model size (MB)")]
    fig, axes = plt.subplots(1, 3, figsize=(COL2, 1.8))
    for ax, (k, title) in zip(axes, panels):
        ys = [rows[m].get(k) if rows[m].get(k) is not None else math.nan for m in models]
        ax.barh(range(len(models)), ys, color=[MODEL_COLORS[m] for m in models], height=0.6, edgecolor="white")
        ax.set_yticks(range(len(models)), [MODEL_LABEL[m] for m in models])
        ax.invert_yaxis()
        ax.set_title(title, loc="left")
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", length=0)
        for i, v in enumerate(ys):
            if v is not None and not math.isnan(v):
                ax.text(v, i, f" {v:.0f}" if v >= 100 else f" {v:.3g}", va="center", fontsize=6.5, color=INK)
    for ax in axes[1:]:
        ax.set_yticklabels([])
    return save_fig(fig, out_dir, name)


def fig_strategy_by_type(rows, metric, out_dir, name="fig7_strategy_by_type",
                         modes=("semantic", "label_filtered", "label_boosted", "oracle_boosted")):
    """rows: [{query_type, mode, metric, metric_lo, metric_hi}] -> grouped bars per query type."""
    plt = _plt()
    import numpy as np
    types = sorted({r["query_type"] for r in rows})
    modes = [m for m in modes if any(r["mode"] == m for r in rows)]
    idx = {(r["query_type"], r["mode"]): r for r in rows}
    fig, ax = plt.subplots(figsize=(COL2, 2.3))
    x = np.arange(len(types))
    w = 0.8 / max(1, len(modes))
    for i, m in enumerate(modes):
        col, hatch = MODE_STYLE[m]
        y = [idx.get((t, m), {}).get(metric, math.nan) for t in types]
        lo = [max(0, y[j] - idx.get((t, m), {}).get(metric + "_lo", y[j])) for j, t in enumerate(types)]
        hi = [max(0, idx.get((t, m), {}).get(metric + "_hi", y[j]) - y[j]) for j, t in enumerate(types)]
        ax.bar(x + (i - (len(modes) - 1) / 2) * w, y, w * 0.92, color=col if not hatch else "white",
               edgecolor=col if hatch else "white", hatch=hatch, linewidth=0.8, label=MODE_LABEL[m],
               yerr=[lo, hi], error_kw={"elinewidth": 0.7, "ecolor": INK2, "capsize": 1.5})
    ax.set_xticks(x, [t.replace("_", " ") for t in types])
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, 1)
    ax.set_ylabel(_metric_label(metric))
    ax.legend(ncol=len(modes), loc="upper left", bbox_to_anchor=(0, 1.16))
    return save_fig(fig, out_dir, name)


def fig_hit_at_k(rows, out_dir, name="fig7_hit_at_k", kind="lenient",
                 modes=("semantic", "label_filtered", "label_boosted", "oracle_boosted"), ks=(1, 3, 5, 10)):
    """rows: [{mode, 'hit_<kind>@k': value}] -> one 2 px line per mode, direct-labelled at the right end."""
    plt = _plt()
    fig, ax = plt.subplots(figsize=(COL1, 2.2))
    by = {r["mode"]: r for r in rows}
    for m in modes:
        if m not in by:
            continue
        col, hatch = MODE_STYLE[m]
        y = [by[m].get(f"hit_{kind}@{k}", math.nan) for k in ks]
        ax.plot(ks, y, color=col, lw=2, ls="--" if hatch else "-", marker="o", ms=3.5, label=MODE_LABEL[m])
    ax.set_xticks(ks)
    ax.set_xlabel("K (unique rules)")
    ax.set_ylabel(f"Hit@K ({kind})")
    ax.set_ylim(0, 1)
    ax.legend(loc="lower right")
    return save_fig(fig, out_dir, name)


def fig_token_distribution(token_counts: dict, limits: dict, out_dir, name="fig7_chunk_tokens"):
    """token_counts: {chunk_config: [n_tokens, ...]} -> one histogram panel per config with its model limit."""
    plt = _plt()
    cfgs = list(token_counts)
    fig, axes = plt.subplots(1, len(cfgs), figsize=(COL2, 1.8), squeeze=False)
    for ax, c, col in zip(axes[0], cfgs, (BLUE, AQUA, ORANGE)):
        v = token_counts[c]
        ax.hist(v, bins=30, color=col, edgecolor="white", linewidth=0.5)
        ax.axvline(limits[c], color=INK, lw=0.9, ls="--")
        ax.text(limits[c], ax.get_ylim()[1] * 0.95, f" limit {limits[c]}", fontsize=6.5, va="top", ha="right")
        ax.set_title(f"{c}  (n = {len(v)}, max = {max(v)})", loc="left")
        ax.set_xlabel("Tokens per chunk (incl. prefix + special)")
    axes[0][0].set_ylabel("Chunks")
    return save_fig(fig, out_dir, name)


def _metric_label(k: str) -> str:
    k2 = k.replace("_lenient", " (len.)").replace("_strict", " (strict)")
    return k2.replace("mrr", "MRR@10").replace("hit", "Hit").replace("ndcg", "nDCG").replace("catrel", "Cat.rel.") \
        .replace("p (", "P (").replace("r (", "R (")
