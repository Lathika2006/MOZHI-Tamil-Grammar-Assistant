"""GPU-time estimates per experiment, from the MEASURED smoke test (§11).

Seconds per input are amortised wall times of the smoke batches (8 inputs; the real runs batch 25, so the estimate
is on the safe side). Model load time is added once per experiment. Before the smoke test only the prior planning
estimate (Phase 8 plan §10) is available, and it is labelled as such.
"""
from __future__ import annotations

from . import config as C

PRIOR = "not measured yet (run the §11 smoke test); planning estimate 1-3 GPU h per experiment group"


def _n_err(xs):
    return sum(x["text"] != x["reference"] for x in xs)


def estimate_all(ctx, smoke: dict) -> dict:
    from .pipeline import dev_plan, explain_subset, final_plan
    dev, fin = ctx.state["dev"], ctx.state["final"]
    sub = explain_subset(dev)
    out = {"basis": "smoke test measurements (amortised seconds per input at batch size 8) + model load time",
           "experiments": {}}
    for key, rep in smoke.items():
        a = rep["A"].get("seconds_total", 0) / max(rep["batch_sizes"]["A"], 1)
        b = rep["B"].get("seconds_total", 0) / max(rep["batch_sizes"]["B"], 1)
        s = rep["S"].get("seconds_total", 0) / max(rep["batch_sizes"]["S"], 1)
        load = float(rep["load"].get("load_seconds") or 0) + float((rep["load"].get("weights") or {}).get("seconds") or 0)
        p = dev_plan(key)
        exps = {
            "pilot": len(dev) * a + len(sub) * b + load,
            "dev_ablations": len(p["A"]) * len(dev) * a + len(p["B"]) * len(sub) * b + len(dev) * s + load,
            "final": len(final_plan()["A"]) * len(fin) * a + len(final_plan()["B"]) * _n_err(fin) * b + load,
            "ai_judge": 60 * a + load}
        out["experiments"][key] = {k: round(v / 60, 1) for k, v in exps.items()} | {
            "seconds_per_input": {"A": round(a, 2), "B": round(b, 2), "S": round(s, 2)}, "load_seconds": round(load, 1)}
    pil = sum(v["pilot"] for v in out["experiments"].values())
    out["total_pilot_all_models_min"] = round(pil, 1)
    out["note"] = ("minutes of GPU time; the selected model's dev ablations and final evaluation run once. "
                   "Kaggle free quota: 30 GPU h/week, 12 h per session.")
    return out


def lookup(ctx, group: str, key: str) -> str:
    est = ctx.state.get("gpu_estimates", {}).get("experiments", {}).get(key)
    if not est:
        return PRIOR
    return f"about {est[group]:.0f} min on this GPU (from the smoke test)"


def format_estimates(est: dict) -> str:
    lines = ["GPU-time estimates (minutes, from the smoke test):"]
    for key, v in est.get("experiments", {}).items():
        lines.append(f"   {key:10s} pilot {v['pilot']:6.1f} | dev ablations {v['dev_ablations']:6.1f} | final "
                     f"{v['final']:6.1f} | AI judge {v['ai_judge']:5.1f} | s/input A {v['seconds_per_input']['A']}, "
                     f"B {v['seconds_per_input']['B']}, single {v['seconds_per_input']['S']}")
    lines.append(f"   pilot of all candidates: {est.get('total_pilot_all_models_min')} min")
    return "\n".join(lines)
