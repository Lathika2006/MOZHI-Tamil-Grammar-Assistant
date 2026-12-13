"""Retrieval evaluation at the unique rule-ID level.

Relevance grades: 2 = the rule directly explains the error, 1 = related/background. 'strict' counts grade 2 only,
'lenient' grade >= 1. Metrics per query: Hit@K, Precision@K, Recall@K, nDCG@K (gain 2^g - 1), MRR@10, and
error-category relevance@K (share of the top-K rules whose KB labels intersect the query's gold labels).
Error-free queries have no relevant rule: they are scored separately (status 'no_error_predicted' rate, top score,
whether any label boost was applied) and never enter the rule metrics.
Confidence intervals: bootstrap over query GROUPS (component / construction family), like Phase 6.
"""
from __future__ import annotations

import itertools
import math
import statistics

import numpy as np

from . import config as C

MRR_CUTOFF = 10


def rule_metrics(ranked: list, rel: dict, k_values=C.K_VALUES) -> dict:
    out = {}
    strict = {r for r, g in rel.items() if g >= 2}
    lenient = {r for r, g in rel.items() if g >= 1}
    for k in k_values:
        top = ranked[:k]
        s = sum(r in strict for r in top)
        l_ = sum(r in lenient for r in top)
        out[f"hit_strict@{k}"] = float(s > 0)
        out[f"hit_lenient@{k}"] = float(l_ > 0)
        out[f"p_strict@{k}"] = s / k
        out[f"p_lenient@{k}"] = l_ / k
        out[f"r_strict@{k}"] = s / len(strict) if strict else math.nan
        out[f"r_lenient@{k}"] = l_ / len(lenient) if lenient else math.nan
        dcg = sum((2 ** rel.get(r, 0) - 1) / math.log2(i + 2) for i, r in enumerate(top))
        ideal = sorted(rel.values(), reverse=True)[:k]
        idcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(ideal))
        out[f"ndcg@{k}"] = dcg / idcg if idcg else math.nan
    for name, S in (("strict", strict), ("lenient", lenient)):
        rr = 0.0
        for i, r in enumerate(ranked[:MRR_CUTOFF]):
            if r in S:
                rr = 1.0 / (i + 1)
                break
        out[f"mrr_{name}"] = rr if S else math.nan
    return out


def category_relevance(ranked, kb, gold_labels, k_values=C.K_VALUES) -> dict:
    if not gold_labels:
        return {f"catrel@{k}": math.nan for k in k_values}
    g = set(gold_labels)
    return {f"catrel@{k}": (sum(bool(g & set(kb.entries[r].labels)) for r in ranked[:k]) / k) for k in k_values}


def query_row(q: dict, result, kb, k_values=C.K_VALUES) -> dict:
    ranked = [h.rule_id for h in result.ranked]
    row = {"query_id": q["query_id"], "query_type": q["query_type"], "source": q["source"], "group": q["group_id"],
           "split": q.get("split"), "mode": result.mode, "status": result.status,
           "top10": "|".join(ranked[:10]), "seconds": result.seconds,
           "top1_score": result.ranked[0].score if result.ranked else math.nan,
           "top1_semantic": result.ranked[0].semantic if result.ranked else math.nan,
           "any_boost": float(any(h.boost > 0 or h.cross > 0 for h in result.ranked[:10]))}
    rel = q.get("relevance") or {}
    row["flag_no_error"] = float(result.status in ("no_error_predicted", "oracle_no_error"))
    if q["query_type"] == "error_free" or not rel:
        row["scored"] = False
        return row
    row["scored"] = True
    row.update(rule_metrics(ranked, rel, k_values))
    row.update(category_relevance(ranked, kb, q.get("expected_labels", []), k_values))
    return row


def _mean(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return float(np.mean(v)) if v else math.nan


def group_bootstrap(rows, metric, n_boot=2000, seed=C.SEED):
    """Mean of metric with a 95% CI from resampling query groups."""
    groups = {}
    for r in rows:
        v = r.get(metric)
        if v is None or (isinstance(v, float) and math.isnan(v)):
            continue
        groups.setdefault(r["group"], []).append(v)
    if not groups:
        return {"mean": math.nan, "ci": [math.nan, math.nan], "n": 0, "groups": 0}
    keys = list(groups)
    sums = np.array([sum(groups[k]) for k in keys])
    cnts = np.array([len(groups[k]) for k in keys])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(keys), size=(n_boot, len(keys)))
    boot = sums[idx].sum(1) / np.maximum(cnts[idx].sum(1), 1)
    return {"mean": float(sums.sum() / cnts.sum()), "ci": [float(np.quantile(boot, 0.025)),
                                                          float(np.quantile(boot, 0.975))],
            "n": int(cnts.sum()), "groups": len(keys)}


def summarize(rows, metrics=None, by=None, n_boot=2000) -> list:
    """[{by-key..., metric, mean, ci_low, ci_high, n, groups}] for scored rows."""
    scored = [r for r in rows if r.get("scored")]
    metrics = metrics or [m for m in scored[0] if "@" in m or m.startswith("mrr")] if scored else []
    out = []
    keys = sorted({tuple(r.get(b) for b in by) for r in scored}) if by else [()]
    for key in keys:
        sub = [r for r in scored if tuple(r.get(b) for b in by) == key] if by else scored
        for m in metrics:
            s = group_bootstrap(sub, m, n_boot=n_boot)
            out.append(dict(zip(by or [], key), metric=m, mean=s["mean"], ci_low=s["ci"][0], ci_high=s["ci"][1],
                            n=s["n"], groups=s["groups"]))
    return out


def error_free_summary(rows) -> dict:
    ef = [r for r in rows if r["query_type"] == "error_free"]
    if not ef:
        return {"n": 0}
    return {"n": len(ef), "flagged_no_error": _mean([r["flag_no_error"] for r in ef]),
            "any_label_boost": _mean([r["any_boost"] for r in ef]),
            "top1_semantic_median": float(statistics.median([r["top1_semantic"] for r in ef])),
            "statuses": {s: sum(r["status"] == s for r in ef) for s in sorted({r["status"] for r in ef})}}


def paired_compare(rows_a, rows_b, metric, n_boot=10000, n_perm=10000, seed=C.SEED) -> dict:
    """Paired difference B - A over the same scored queries, grouped: bootstrap CI and sign-flip permutation p."""
    A = {r["query_id"]: r for r in rows_a if r.get("scored")}
    B = {r["query_id"]: r for r in rows_b if r.get("scored")}
    common = sorted(set(A) & set(B))
    by_g = {}
    for q in common:
        a, b = A[q].get(metric), B[q].get(metric)
        if a is None or b is None or math.isnan(a) or math.isnan(b):
            continue
        by_g.setdefault(A[q]["group"], []).append(b - a)
    if not by_g:
        return {"metric": metric, "n": 0}
    keys = list(by_g)
    sums = np.array([sum(by_g[k]) for k in keys])
    cnts = np.array([len(by_g[k]) for k in keys])
    obs = sums.sum() / cnts.sum()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(keys), size=(n_boot, len(keys)))
    boot = sums[idx].sum(1) / cnts[idx].sum(1)
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(keys)))
    perm = (signs * sums).sum(1) / cnts.sum()
    p = (np.sum(np.abs(perm) >= abs(obs) - 1e-12) + 1) / (n_perm + 1)
    return {"metric": metric, "diff_mean": float(obs), "ci": [float(np.quantile(boot, 0.025)),
                                                             float(np.quantile(boot, 0.975))],
            "p_value": float(p), "n": int(cnts.sum()), "groups": len(keys)}


def latency_summary(seconds) -> dict:
    s = sorted(x for x in seconds if x is not None)
    if not s:
        return {}
    return {"n": len(s), "median_ms": round(1000 * statistics.median(s), 3),
            "p95_ms": round(1000 * s[min(len(s) - 1, int(0.95 * (len(s) - 1)))], 3),
            "mean_ms": round(1000 * statistics.mean(s), 3)}


# ------------------------------------------------------------------------------------------- tuning / selection
def grid_configs(base: C.RetrievalConfig, grid=C.TUNING_GRID):
    keys = list(grid)
    for vals in itertools.product(*(grid[k] for k in keys)):
        d = base.to_dict() | dict(zip(keys, vals))
        if d["lam"] == 0 and (d["lam_cross"] != 0 or d["uncertain_factor"] != 1.0 or d["m_per_label"] != 0):
            continue                     # these settings have no effect without a label boost: skip duplicates
        yield C.RetrievalConfig(**d)


def run_queries(retriever, queries, qvecs: dict, preds: dict, cfg, kb, k_values=C.K_VALUES):
    rows = []
    for q in queries:
        res = retriever.retrieve(qvecs[q["query_id"]], cfg, pred=preds.get(q["query_id"]),
                                 gold_labels=q.get("expected_labels"))
        rows.append(query_row(q, res, kb, k_values))
    return rows


def tune_on_dev(retriever, dev_queries, qvecs, preds, kb, mode="label_boosted", metric=C.PRIMARY_METRIC,
                grid=C.TUNING_GRID, log=print):
    """Grid search on DEVELOPMENT queries only. Ties are broken toward the simpler configuration (smaller lam,
    no cross boost, smaller candidate pool), a rule fixed before any result was seen."""
    if any(q.get("split") != "dev" for q in dev_queries):
        raise ValueError("tune_on_dev received non-development queries")
    table = []
    base = C.RetrievalConfig(mode=mode)
    for cfg in grid_configs(base, grid):
        if mode == "semantic":
            cfg = C.RetrievalConfig(mode="semantic", n_candidates=cfg.n_candidates, taxonomy=cfg.taxonomy, lam=0.0,
                                    m_per_label=0, lam_cross=0.0, uncertain_factor=1.0)
        rows = run_queries(retriever, dev_queries, qvecs, preds, cfg, kb)
        val = _mean([r.get(metric) for r in rows if r.get("scored")])
        table.append({"config": cfg.to_dict(), "fingerprint": cfg.fingerprint(), metric: val,
                      "hit_lenient@5": _mean([r.get("hit_lenient@5") for r in rows if r.get("scored")]),
                      "ndcg@5": _mean([r.get("ndcg@5") for r in rows if r.get("scored")])})
    uniq = {t["fingerprint"]: t for t in table}
    table = list(uniq.values())
    table.sort(key=lambda t: (-round(t[metric], 6), t["config"]["lam"], t["config"]["lam_cross"],
                              t["config"]["n_candidates"], t["config"]["m_per_label"], t["config"]["taxonomy"] != "exclude"))
    best = table[0]
    log(f"[dev tuning {mode}] {len(table)} configurations; best {metric} = {best[metric]:.4f} with "
        f"{ {k: best['config'][k] for k in ('lam', 'lam_cross', 'uncertain_factor', 'taxonomy', 'n_candidates', 'm_per_label')} }")
    return best, table


K_COVERAGE = 0.9


def select_k(hit_by_k: dict, coverage=K_COVERAGE) -> int:
    """Default K for the evidence package (rule fixed before any real result): the smallest K whose development
    Hit@K (lenient) reaches `coverage` x Hit@Kmax. Few rules for the LLM, most of the reachable evidence kept."""
    kmax = max(hit_by_k)
    target = coverage * hit_by_k[kmax]
    return min(k for k, v in hit_by_k.items() if v >= target - 1e-12)


def select_model(dev: dict, resources: dict, tol=C.MODEL_SELECTION_TOLERANCE, metric=C.PRIMARY_METRIC) -> dict:
    """Pre-registered rule: among models within `tol` of the best development score, pick the one with the lowest
    median query-embedding latency; ties -> smaller model on disk. dev = {model: score}."""
    best = max(dev.values())
    cands = [m for m, v in dev.items() if v >= best - tol]
    pick = sorted(cands, key=lambda m: (resources.get(m, {}).get("query_embed_median_ms", math.inf),
                                        resources.get(m, {}).get("model_disk_mb", math.inf)))[0]
    return {"selected": pick, "best_score": best, "tolerance": tol, "candidates": cands, "metric": metric,
            "scores": dev, "rule": "within tolerance of the best dev score -> lowest query latency -> smallest model"}
