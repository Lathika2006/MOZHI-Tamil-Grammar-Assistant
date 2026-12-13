"""Tables (CSV, full precision) and IEEE-style figures (PDF + PNG, Phase 6/7 style) from SAVED results only.

Colour: the three candidate LLMs keep fixed entity colours (Phase 6 slots BLUE, ORANGE, AQUA). In condition
plots the conditions are named on the axis (identity never by colour alone); the proposed condition B4 is
emphasised in ORANGE, the other LLM conditions share BLUE, and the two references (B0 no change, B5 oracle labels)
are neutral grey, B5 hatched. Text is always ink.
"""
from __future__ import annotations

import csv
import math
import os

from mozhi_rag import report as RR

from . import config as C

BLUE, ORANGE, AQUA, INK, INK2, REF = RR.BLUE, RR.ORANGE, RR.AQUA, RR.INK, RR.INK2, RR.REF
MODEL_COLORS = {"qwen25_3b": BLUE, "qwen25_7b": ORANGE, "qwen3_8b": AQUA}
MODEL_LABEL = {"qwen25_3b": "Qwen2.5-3B", "qwen25_7b": "Qwen2.5-7B", "qwen3_8b": "Qwen3-8B"}
COND_LABEL = {"B0": "No change", "B1": "LLM only", "B2": "+Classifier", "B3": "+Semantic RAG",
              "B4": "+Classifier-guided RAG", "B5": "Oracle labels (ref.)"}


def write_csv(rows: list, path: str):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})
    return path


def _cond_style(c):
    if c == "B4":
        return ORANGE, None
    if c in ("B0", "B5"):
        return REF, "////" if c == "B5" else None
    return BLUE, None


def _bar(ax, xs, ys, colors, hatches=None, err=None):
    for i, (y, col) in enumerate(zip(ys, colors)):
        ax.bar(i, 0 if y is None or math.isnan(y) else y, width=0.62, color=col, edgecolor="white", linewidth=1,
               hatch=(hatches or [None] * len(ys))[i])
        if err and err[i]:
            lo, hi = err[i]
            ax.errorbar(i, y, yerr=[[max(y - lo, 0)], [max(hi - y, 0)]], color=INK, linewidth=0.8, capsize=2)
    ax.set_xticks(range(len(xs)))
    ax.set_xticklabels(xs, rotation=30, ha="right")


def fig_model_comparison(table: dict, out_dir: str, name="fig8_model_comparison_dev") -> list:
    plt = RR._plt()
    keys = [k for k in C.LLM_ORDER if k in table]
    panels = [("F0.5 (letters)", lambda v: v["correction"][C.PRIMARY_METRIC], lambda v: v["ci_f05"]["ci"]),
              ("Exact match", lambda v: v["correction"]["exact"], None),
              ("JSON valid (1st try)", lambda v: v["generation_A"]["json_strict_first"], None),
              ("Grounded explanations", lambda v: v["explanations"].get("grounded", math.nan), None)]
    fig, axs = plt.subplots(1, 4, figsize=(RR.COL2, 1.9))
    for ax, (title, f, ci) in zip(axs, panels):
        _bar(ax, [MODEL_LABEL[k] for k in keys], [f(table[k]) for k in keys], [MODEL_COLORS[k] for k in keys],
             err=[ci(table[k]) for k in keys] if ci else None)
        ax.set_title(title)
        ax.set_ylim(0, 1)
    fig.suptitle("Candidate LLMs on development inputs (B4, R = 5)", fontsize=8)
    fig.tight_layout()
    return RR.save_fig(fig, out_dir, name)


def fig_conditions(conds: dict, out_dir: str, name: str, split_label: str) -> list:
    plt = RR._plt()
    keys = [c for c in C.CONDITIONS if c in conds]
    fig, axs = plt.subplots(1, 2, figsize=(RR.COL2, 2.1))
    for ax, (m, title) in zip(axs, ((C.PRIMARY_METRIC, "Correction F0.5 (letters)"),
                                    ("false_correction", "False corrections on correct inputs"))):
        st = [_cond_style(c) for c in keys]
        err = None
        if m == C.PRIMARY_METRIC and all("ci" in conds[c] for c in keys):
            err = [conds[c]["ci"][m]["ci"] for c in keys]
        _bar(ax, [COND_LABEL[c] for c in keys], [conds[c][m] for c in keys], [s[0] for s in st],
             [s[1] for s in st], err)
        ax.set_title(title)
        ax.set_ylim(0, 1)
    fig.suptitle(f"Conditions on {split_label} inputs (orange: proposed; grey: references)", fontsize=8)
    fig.tight_layout()
    return RR.save_fig(fig, out_dir, name)


def fig_rules_r(rr: dict, out_dir: str, name="fig8_rules_per_prompt_dev") -> list:
    plt = RR._plt()
    rs = sorted(rr)
    fig, axs = plt.subplots(1, 3, figsize=(RR.COL2, 1.8))
    series = [("Correction F0.5", [rr[r]["correction"][C.PRIMARY_METRIC] for r in rs]),
              ("Grounded explanations", [rr[r]["explanations"].get("grounded", math.nan) for r in rs]),
              ("Prompt tokens / input", [rr[r]["gen_A"]["prompt_tokens_mean"] for r in rs])]
    for ax, (t, ys) in zip(axs, series):
        ax.plot(rs, ys, color=ORANGE, linewidth=2, marker="o", markersize=4)
        ax.set_xticks(rs)
        ax.set_xlabel("rules in the prompt (R)")
        ax.set_title(t)
    fig.suptitle("Number of retrieved rules given to the LLM (retrieval K = 10 fixed), development", fontsize=8)
    fig.tight_layout()
    return RR.save_fig(fig, out_dir, name)


def table_models(table: dict, path: str):
    rows = []
    for k, v in table.items():
        rows.append({"model": k, "license": v["license"], **{f"corr_{m}": x for m, x in v["correction"].items()},
                     **{f"genA_{m}": x for m, x in v["generation_A"].items()},
                     **{f"expl_{m}": x for m, x in v["explanations"].items() if not isinstance(x, dict)},
                     "tokens_per_word": v.get("tokens_per_word"),
                     "load_seconds": v.get("gpu", {}).get("load_seconds")})
    return write_csv(rows, path)


def table_conditions(conds: dict, path: str):
    return write_csv([{"condition": c, "name": C.CONDITIONS[c]["name"],
                       **{m: x for m, x in v.items() if not isinstance(x, dict)}} for c, v in conds.items()], path)


def table_paired(comps: dict, path: str):
    return write_csv([{"comparison": k, "metric": C.PRIMARY_METRIC, "diff": v["diff"], "ci_low": v["ci"][0],
                       "ci_high": v["ci"][1], "p": v["p_value"], "p_holm": v.get("p_holm"), "n": v["n"],
                       "groups": v["groups"]} for k, v in comps.items()], path)
