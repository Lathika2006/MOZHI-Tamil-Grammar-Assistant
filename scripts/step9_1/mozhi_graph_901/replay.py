"""Replay of the 63 development sentences with 9.0.1. Same comparison as in 9.0.0, plus the reason for every status other than ok.

Reads the saved Phase 8.2 answers and writes one new file under prototype/v10/reports/. No LLM answer is generated.
"""
from __future__ import annotations

import time

from mozhi_graph import parity as P
from mozhi_graph.worker import LLMWorker
from mozhi_hybrid import evaluate as EV2
from mozhi_hybrid import flow as FL

from . import __version__, refine as RF

REPORTS = "prototype/v10/reports"


def why(response: dict) -> list:
    """Reasons with the technical detail, and for a rejected LLM answer the problems of every attempt."""
    tries = [{"attempt": n, "problems": a.get("problems", []), "finish_reason": a.get("finish_reason"), "answer_start": (a.get("raw") or "")[:300]}
             for n, a in enumerate(response["internal"]["ai_correction_attempts"], 1) if not a.get("ok", True)]
    return [{**f, "rejected_answers": tries} if f["kind"] == "invalid_answer" else f for f in response["internal"]["failures"]]


def replay(store, phase8, items: list, llm_config: str, log=print) -> dict:
    saved = f"{EV2.ROOT}/runs/v8.2.0_{EV2._sha([items, llm_config, EV2.code_hash()])[:12]}"
    be = P.SavedAnswers(store, llm_config)
    sv = FL.from_phase8(phase8, be)
    app = RF.MozhiGraph(sv, worker=LLMWorker(max_failures=10**9))
    rows = []
    for n, x in enumerate(items, 1):
        rec = (store.read_json(f"{saved}/{x['input_id']}.json") or {}).get("output")
        r, d1 = P._compare(x["text"], app, sv)
        RF.validate(r)
        d2 = P.differences(P._plain(r["result"]), rec, P.SAVED) if rec and r["result"] else ["no saved output"]
        rows.append({"input_id": x["input_id"], "text": x["text"], "status": r["status"], "outcome": r["display"]["outcome"], "reasons": why(r),
                     "graph_vs_8_2_code": d1, "graph_vs_saved_output": d2})
        if n % 20 == 0 or n == len(items):
            log(f"replay {n}/{len(items)} | different from the 8.2.0 code: {sum(bool(q['graph_vs_8_2_code']) for q in rows)} | "
                f"from the saved output: {sum(bool(q['graph_vs_saved_output']) for q in rows)}")
    app.context.worker.close()
    rep = {"check": "replay", "version": __version__, "saved_runs": saved, "n": len(rows),
           "same_as_8_2_code": sum(not q["graph_vs_8_2_code"] for q in rows),
           "same_as_saved_output": sum(not q["graph_vs_saved_output"] for q in rows), "llm_answers_missing": be.missing,
           "status_counts": {s: sum(q["status"] == s for q in rows) for s in ("ok", "degraded", "failed")},
           "not_ok": [{k: q[k] for k in ("input_id", "text", "status", "outcome", "reasons")} for q in rows if q["status"] != "ok"],
           "note": "not_ok means that a status other than ok was reported. It does not mean that outputs differ.", "rows": rows}
    return rep | {"passed": bool(rows) and rep["same_as_8_2_code"] == rep["same_as_saved_output"] == rep["n"] and not be.missing}


def save(store, report: dict, meta: dict) -> str:
    rel = f"{REPORTS}/replay_901_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    if store.exists(rel):
        raise RuntimeError(f"{rel} exists")
    store.write_json(rel, {"meta": meta, "pipeline_code": EV2.code_hash(), "graph_code": P.code_hash(), **report})
    return rel
