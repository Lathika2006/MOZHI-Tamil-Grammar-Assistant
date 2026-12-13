"""Evaluation metrics (automatic) and statistics.

Correction: sentence exact match; letter-level (grapheme) and word-level edit precision / recall / F0.5 against the
reference correction (corpus level: true/false positives summed over sentences, as in GEC evaluation); letter error
rate (CER) of the output against the reference; false-correction rate on correct inputs; error detection.
Localisation: exact match of predicted error spans with the reference diff spans. Category: micro P/R/F1 of the
predicted category set against the expected categories (8 labels + OTHER). Citation: cited rule IDs against the
Phase 7 relevance grades (strict = grade 2, lenient = grade >= 1). Grounding / hallucination: shares of evidence
statuses, ungrounded rule IDs, generic explanations, inconsistent steps. Reliability: JSON validity, repairs,
abstentions, truncation. Cost: tokens and seconds per input.
Confidence intervals: bootstrap over input GROUPS; paired comparisons: group-level approximate randomisation
(the two systems' outputs are swapped per group), Holm correction over the pre-registered comparisons.
"""
from __future__ import annotations

import math
import statistics

import numpy as np

from . import config as C
from . import tamil_text as T

BETA = 0.5


def fbeta(tp, fp, fn, beta=BETA):
    p = tp / (tp + fp) if tp + fp else (1.0 if not fn else 0.0)
    r = tp / (tp + fn) if tp + fn else 1.0
    b2 = beta * beta
    f = (1 + b2) * p * r / (b2 * p + r) if (b2 * p + r) else 0.0
    return p, r, f


def correction_row(inp: dict, out: dict, extra: dict | None = None) -> dict:
    orig, ref, hyp = inp["text"], inp["reference"], T.normalize(out["corrected_text"])
    g_l, h_l = T.letter_edits(orig, ref), T.letter_edits(orig, hyp)
    g_w, h_w = T.word_edit_set(orig, ref), T.word_edit_set(orig, hyp)
    gold_err, pred_err = ref != orig, hyp != orig
    g_span = {(e.char_start, e.char_end) for e in T.word_edits(orig, ref)}
    p_span = {(e["error_location"]["char_start"], e["error_location"]["char_end"]) for e in out["errors"]}
    g_cat = set(inp.get("expected_categories") or [])
    p_cat = {e["error_category"] for e in out["errors"]}
    row = {"input_id": inp["input_id"], "query_id": inp["input_id"], "group": inp["group_id"], "split": inp["split"],
           "source": inp["source"].split("/")[0], "query_type": inp["query_type"], "scored": True,
           "tp_l": len(g_l & h_l), "fp_l": len(h_l - g_l), "fn_l": len(g_l - h_l),
           "tp_w": len(g_w & h_w), "fp_w": len(h_w - g_w), "fn_w": len(g_w - h_w),
           "exact": float(hyp == ref), "cer": T.letter_distance(hyp, ref) / max(len(T.letters(ref)), 1),
           "gold_error": gold_err, "pred_error": pred_err,
           "false_correction": float(pred_err) if not gold_err else math.nan,
           "tp_loc": len(g_span & p_span), "fp_loc": len(p_span - g_span), "fn_loc": len(g_span - p_span),
           "tp_cat": len(g_cat & p_cat), "fp_cat": len(p_cat - g_cat), "fn_cat": len(g_cat - p_cat),
           "cat_exact": float(g_cat == p_cat) if gold_err else math.nan,
           "other_hit": float(C.OTHER in p_cat) if C.OTHER in g_cat else math.nan,
           "abstained": float(out.get("has_error") is None),
           "uncertainty": out["uncertainty"]["level"]}
    return row | (extra or {})


def summarize_correction(rows: list) -> dict:
    s = lambda k: sum(r[k] for r in rows)  # noqa: E731
    out = {"n": len(rows)}
    for name, (tp, fp, fn) in {"grapheme": ("tp_l", "fp_l", "fn_l"), "word": ("tp_w", "fp_w", "fn_w"),
                               "loc": ("tp_loc", "fp_loc", "fn_loc"), "cat": ("tp_cat", "fp_cat", "fn_cat")}.items():
        p, r, f = fbeta(s(tp), s(fp), s(fn))
        out[f"p_{name}"], out[f"r_{name}"] = p, r
        out[f"f05_{name}"] = f
        if name in ("loc", "cat"):
            out[f"f1_{name}"] = fbeta(s(tp), s(fp), s(fn), beta=1.0)[2]
    out["exact"] = _mean([r["exact"] for r in rows])
    out["exact_on_errors"] = _mean([r["exact"] for r in rows if r["gold_error"]])
    out["cer"] = _mean([r["cer"] for r in rows])
    out["false_correction"] = _mean([r["false_correction"] for r in rows])
    tp = sum(r["gold_error"] and r["pred_error"] for r in rows)
    fp = sum((not r["gold_error"]) and r["pred_error"] for r in rows)
    fn = sum(r["gold_error"] and not r["pred_error"] for r in rows)
    out["detect_p"], out["detect_r"], out["detect_f1"] = fbeta(tp, fp, fn, beta=1.0)
    out["cat_exact"] = _mean([r["cat_exact"] for r in rows])
    out["other_recall"] = _mean([r["other_hit"] for r in rows])
    out["abstain_rate"] = _mean([r["abstained"] for r in rows])
    out["uncertainty_high"] = _mean([float(r["uncertainty"] == "high") for r in rows])
    return out


def _mean(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return float(np.mean(v)) if v else math.nan


# ------------------------------------------------------------------------------------- explanations
def explanation_rows(inp: dict, out: dict, b_rec: dict | None) -> list:
    rows = []
    attempts = {e["edit_index"]: e["attempts"] for e in (b_rec or {}).get("explanations", [])}
    rel = inp.get("relevance") or {}
    for i, e in enumerate(out["errors"]):
        if i not in attempts and e["explanation_tamil"] is None and e["evidence_status"] is None:
            continue
        att = attempts.get(i, [])
        rid = e["rule_id"]
        first = att[0] if att else {}
        rows.append({
            "input_id": inp["input_id"], "query_id": inp["input_id"], "group": inp["group_id"], "scored": True,
            "source": inp["source"].split("/")[0], "error_category": e["error_category"],
            "valid": float(e["explanation_tamil"] is not None), "status": e["evidence_status"] or "failed",
            "grounded": float(e["evidence_status"] == "grounded"),
            "no_kb_rule": float(e["evidence_status"] == "no_kb_rule"),
            "ungrounded_attempt": float(any("not one of the given rules" in p for a in att for p in a["problems"])),
            "generic_attempt": float(any("generic" in p for a in att for p in a["problems"])),
            "steps_inconsistent": float(any("rule_application_steps" in w for a in att[-1:] for w in a["warnings"])),
            "json_strict_first": float(bool(first.get("strict_json"))), "repaired": float(len(att) > 1),
            "relevance_status": inp.get("relevance_status"),
            "cite_strict": (float(rel.get(rid, 0) >= 2) if rid else 0.0) if rel else math.nan,
            "cite_lenient": (float(rel.get(rid, 0) >= 1) if rid else 0.0) if rel else math.nan,
            "words": len((e["explanation_tamil"] or "").split())})
    return rows


def summarize_explanations(rows: list, reviewed_only=True) -> dict:
    if not rows:
        return {"n": 0}
    out = {"n": len(rows)}
    for k in ("valid", "grounded", "no_kb_rule", "ungrounded_attempt", "generic_attempt", "steps_inconsistent",
              "json_strict_first", "repaired", "words"):
        out[k] = _mean([r[k] for r in rows])
    out["status_counts"] = {s: sum(r["status"] == s for r in rows) for s in sorted({r["status"] for r in rows})}
    rv = [r for r in rows if r["relevance_status"] == "phase7_reviewed_ai_assisted"]
    out["cite_strict_reviewed"] = _mean([r["cite_strict"] for r in rv])
    out["cite_lenient_reviewed"] = _mean([r["cite_lenient"] for r in rv])
    dr = [r for r in rows if r["relevance_status"] == "draft_heuristic"]
    out["cite_lenient_draft"] = _mean([r["cite_lenient"] for r in dr])
    out["n_cite_reviewed"], out["n_cite_draft"] = len(rv), len(dr)
    return out


def generation_summary(records: list) -> dict:
    """Reliability and cost from Stage A / single-call / Stage B records."""
    att = [r["attempts"] for r in records if r.get("attempts")]
    if not att and records and records[0].get("stage") == "B":
        att = [e["attempts"] for r in records for e in r["explanations"]]
    if not att:
        return {"n": 0}
    first = [a[0] for a in att]
    tot = [r["totals"] for r in records]
    sec = [t["seconds"] for t in tot]
    return {"n_calls_first": len(first), "json_strict_first": _mean([float(bool(a["strict_json"])) for a in first]),
            "json_parsed_first": _mean([float(bool(a["parsed"])) for a in first]),
            "valid_first": _mean([float(bool(a["ok"])) for a in first]),
            "valid_final": _mean([float(bool(a[-1]["ok"])) for a in att]),
            "repair_rate": _mean([float(len(a) > 1) for a in att]),
            "truncated": _mean([float(x["finish_reason"] == "length") for a in att for x in a]),
            "prompt_tokens_mean": _mean([t["prompt_tokens"] for t in tot]),
            "output_tokens_mean": _mean([t["output_tokens"] for t in tot]),
            "seconds_per_input_median": float(statistics.median(sec)) if sec else math.nan,
            "seconds_total": float(sum(sec))}


# --------------------------------------------------------------------------------------------- statistics
def _groups(rows):
    g = {}
    for r in rows:
        g.setdefault(r["group"], []).append(r)
    return g


def bootstrap(rows: list, stat, n_boot=1000, seed=C.SEED) -> dict:
    """stat(rows) -> float; 95% CI from resampling groups."""
    g = _groups(rows)
    keys = list(g)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(keys), len(keys))
        vals.append(stat([r for i in pick for r in g[keys[i]]]))
    vals = [v for v in vals if not math.isnan(v)]
    return {"mean": stat(rows), "ci": [float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))]
            if vals else [math.nan, math.nan], "n": len(rows), "groups": len(keys)}


def paired_randomization(rows_a: list, rows_b: list, stat, n_perm=2000, seed=C.SEED) -> dict:
    """B - A on the same inputs: observed difference, bootstrap CI over groups, and a two-sided approximate
    randomisation p-value (outputs of A and B swapped per group with probability 1/2)."""
    A = {r["input_id"]: r for r in rows_a}
    Bm = {r["input_id"]: r for r in rows_b}
    common = sorted(set(A) & set(Bm))
    ga, gb = _groups([A[i] for i in common]), _groups([Bm[i] for i in common])
    keys = sorted(ga)
    obs = stat([Bm[i] for i in common]) - stat([A[i] for i in common])
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n_perm):
        sw = rng.random(len(keys)) < 0.5
        xa = [r for k, s in zip(keys, sw) for r in (gb[k] if s else ga[k])]
        xb = [r for k, s in zip(keys, sw) for r in (ga[k] if s else gb[k])]
        hits += abs(stat(xb) - stat(xa)) >= abs(obs) - 1e-12
    boots = []
    for _ in range(1000):
        pick = rng.integers(0, len(keys), len(keys))
        xa = [r for i in pick for r in ga[keys[i]]]
        xb = [r for i in pick for r in gb[keys[i]]]
        boots.append(stat(xb) - stat(xa))
    return {"diff": obs, "ci": [float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))],
            "p_value": (hits + 1) / (n_perm + 1), "n": len(common), "groups": len(keys)}


def holm(pvals: dict) -> dict:
    items = sorted(pvals.items(), key=lambda x: x[1])
    m, run, out = len(items), 0.0, {}
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def stat_fn(metric: str):
    return lambda rows: summarize_correction(rows)[metric] if rows else math.nan
