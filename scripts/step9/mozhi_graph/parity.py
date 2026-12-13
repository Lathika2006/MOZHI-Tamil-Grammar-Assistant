"""Checks that the graph gives the 8.2.0 results. Reads prototype/v8.2/ and writes only under prototype/v9.0/ on Drive.

replay   the 63 development sentences with the saved LLM answers: graph = 8.2.0 code run now = output saved in Phase 8.2
live     a few new sentences with real LLM calls through the graph, then the 8.2.0 code on the same LLM answers
faults   LLM switched off, and LLM too slow
These are function checks. They give no accuracy result, and the held-out sentences are not used.
"""
from __future__ import annotations

import hashlib
import json
import os
import statistics
import time
from dataclasses import replace

from mozhi_hybrid import evaluate as EV2
from mozhi_hybrid import flow as FL
from mozhi_llm import backends as B

from . import __version__, graph as G, response as R
from .state import Limits
from .worker import LLMWorker

ROOT = "prototype/v9.0"
SAME_RUN, SAVED = 1e-6, 1e-4          # tolerance for decimals (classifier probabilities); everything else must be identical
LIVE = [  # new sentences, written for this check; (id, what it exercises, text)
    ("L1", "correct sentence", "குழந்தைகள் தோட்டத்தில் விளையாடுகிறார்கள்"),
    ("L2", "one sandhi error", "நான் அவளை கூப்பிட்டேன்"),
    ("L3", "sandhi and spelling error", "அவனுக்கு தமில் பாடம் பிடிக்கும்"),
    ("L4", "spelling error", "மாணவர்கள் பள்ளிக்குச் சென்ரனர்"),
    ("L5", "real-word error", "வானத்தில் மலை மேகங்கள் சூழ்ந்தன"),
    ("L6", "English word and number", "நான் Chennai நகரில் 12 ஆண்டுகள் வேலை செய்தேன்"),
    ("L7", "long sentence", "காலையில் எழுந்ததும் என் அம்மா எனக்கு தேநீர் கொடுத்தார், பிறகு நான் பேருந்தில் ஏறி அலுவலகத்திற்கு சென்றேன்."),
    ("L8", "agreement error (explanation written by the LLM)", "அக்கா நேற்று ஊருக்கு வந்தான்"),
]


def differences(a, b, tol: float = 0.0, at: str = "") -> list:
    """Paths where two JSON values differ; decimals may differ by tol."""
    num = (int, float)
    if isinstance(a, num) and isinstance(b, num) and not isinstance(a, bool) and not isinstance(b, bool):
        return [] if a == b or abs(a - b) <= tol else [f"{at}: {a} != {b}"]
    if type(a) is not type(b):
        return [f"{at}: {a!r} != {b!r}"[:300]]
    if isinstance(a, dict):
        return [d for k in sorted(set(a) | set(b)) for d in
                (differences(a[k], b[k], tol, f"{at}.{k}") if k in a and k in b else [f"{at}.{k}: only in {'first' if k in a else 'second'}"])]
    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return [f"{at}: {len(a)} items != {len(b)}"]
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, tol, f"{at}[{i}]")]
    return [] if a == b else [f"{at}: {a!r} != {b!r}"[:300]]


def _plain(x):
    return json.loads(json.dumps(x, ensure_ascii=False))


class SavedAnswers:
    """The LLM answers saved by the 8.2.0 runs, read-only. A missing answer is an error: nothing is generated."""

    def __init__(self, store, llm_config: str):
        self.store, self.cfg, self.base = store, llm_config, f"{EV2.ROOT}/llm_cache"
        self.have, self.memory, self.missing = {e.name for e in store.listdir(self.base)}, {}, 0

    def generate(self, reqs):
        out = []
        for r in reqs:
            name = EV2._sha([self.cfg, r.messages, r.max_tokens, r.schema])[:32] + ".json"
            if name not in self.memory:
                if name not in self.have:
                    self.missing += 1
                    raise LookupError("this prompt has no saved answer")
                self.memory[name] = self.store.read_json(f"{self.base}/{name}")
            out.append(B.GenResult(**self.memory[name]))
        return out


class Recorder:
    """Passes calls to the real LLM and keeps the answers in memory. With replay_only, a new prompt is an error."""

    def __init__(self, backend):
        self.backend, self.answers, self.calls, self.replay_only = backend, {}, 0, False

    def generate(self, reqs):
        out = []
        for r in reqs:
            k = EV2._sha([r.messages, r.max_tokens, r.schema])
            if k not in self.answers:
                if self.replay_only:
                    raise LookupError("the 8.2.0 code asked something the graph did not ask")
                self.calls += 1
                self.answers[k] = self.backend.generate([r])[0]
            out.append(self.answers[k])
        return out


def code_hash() -> str:
    h, d = hashlib.sha256(), os.path.dirname(os.path.abspath(__file__))
    for n in sorted(x for x in os.listdir(d) if x.endswith(".py")):
        with open(os.path.join(d, n), "rb") as f:
            h.update(n.encode() + f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def _compare(text: str, app, services) -> tuple:
    """(response of the graph, differences from the 8.2.0 code)"""
    r = app.check(text)
    R.validate(r)
    try:
        old = _plain(FL.run(text, services))
    except Exception as e:  # noqa: BLE001 - 8.2.0 has no fallbacks
        return r, [f"the 8.2.0 code failed: {type(e).__name__}: {e}"]
    if r["result"] is None:
        return r, [f"the graph failed: {r['internal']['failures']}"]
    return r, differences(_plain(r["result"]), old, SAME_RUN)


def replay(store, phase8, items: list, llm_config: str, log=print) -> dict:
    saved = f"{EV2.ROOT}/runs/v8.2.0_{EV2._sha([items, llm_config, EV2.code_hash()])[:12]}"
    be = SavedAnswers(store, llm_config)
    sv = FL.from_phase8(phase8, be)
    app = G.MozhiGraph(sv, worker=LLMWorker(max_failures=10**9))
    rows = []
    for n, x in enumerate(items, 1):
        rec = (store.read_json(f"{saved}/{x['input_id']}.json") or {}).get("output")
        r, d1 = _compare(x["text"], app, sv)
        d2 = differences(_plain(r["result"]), rec, SAVED) if rec and r["result"] else ["no saved output"]
        rows.append({"input_id": x["input_id"], "status": r["status"], "graph_vs_8_2_code": d1, "graph_vs_saved_output": d2})
        if n % 20 == 0 or n == len(items):
            log(f"replay {n}/{len(items)} | different from the 8.2.0 code: {sum(bool(q['graph_vs_8_2_code']) for q in rows)} | "
                f"from the saved output: {sum(bool(q['graph_vs_saved_output']) for q in rows)}")
    app.context.worker.close()
    rep = {"check": "replay", "saved_runs": saved, "n": len(rows), "same_as_8_2_code": sum(not q["graph_vs_8_2_code"] for q in rows),
           "same_as_saved_output": sum(not q["graph_vs_saved_output"] for q in rows), "llm_answers_missing": be.missing,
           "not_ok": [q["input_id"] for q in rows if q["status"] != "ok"], "rows": rows}
    return rep | {"passed": bool(rows) and rep["same_as_8_2_code"] == rep["same_as_saved_output"] == rep["n"] and not be.missing}


def live(phase8, cases=LIVE, log=print) -> dict:
    rec = Recorder(phase8.backend)
    sv = FL.from_phase8(phase8, rec)
    app = G.MozhiGraph(sv)
    rows = []
    for cid, what, text in cases:
        n0, t0 = rec.calls, time.time()
        r = app.check(text, cid)
        secs = time.time() - t0
        R.validate(r)
        rec.replay_only = True
        try:
            d = differences(_plain(r["result"]), _plain(FL.run(text, sv)), SAME_RUN)
        except Exception as e:  # noqa: BLE001
            d = [f"{type(e).__name__}: {e}"]
        rec.replay_only = False
        rows.append({"id": cid, "case": what, "seconds": round(secs, 2), "llm_calls": rec.calls - n0, "differences": d, "response": r})
        log(f"{cid} {what}: {r['status']} / {r['display']['outcome']} | {rec.calls - n0} LLM calls | {secs:.1f} s | same as 8.2.0: {not d}")
    app.context.worker.close()
    good = [q for q in rows if not q["differences"] and q["llm_calls"] and q["response"]["status"] != "failed"
            and not q["response"]["unavailable_components"]]
    return {"check": "live", "n": len(rows), "same_as_8_2_code": sum(not q["differences"] for q in rows), "llm_calls": rec.calls,
            "median_seconds": statistics.median(q["seconds"] for q in rows), "rows": rows, "passed": len(good) == len(rows) > 0}


def faults(phase8, log=print, slow_s: float = 0.2, wait_s: float = 400.0) -> dict:
    """The sentence needs a sandhi correction, so every fallback must still give it."""
    text, want, rows = LIVE[1][2], "நான் அவளைக் கூப்பிட்டேன்", []

    def row(name, r, expected, ok):
        R.validate(r)
        rows.append({"case": name, "status": r["status"], "unavailable": r["unavailable_components"], "failures": r["internal"]["failures"],
                     "corrected_text": r["display"]["corrected_text"], "passed": bool(r["status"] == expected and ok)})
        log(f"{name}: {r['status']} {r['unavailable_components']} | {'PASS' if rows[-1]['passed'] else 'FAIL'}")

    sv = FL.from_phase8(phase8)
    r = G.MozhiGraph(replace(sv, corrector=None, explainer=None)).check(text)
    row("LLM switched off", r, "degraded", r["display"]["corrected_text"] == want)
    app = G.MozhiGraph(sv, Limits(correct_s=slow_s))
    w = app.context.worker
    r = app.check(text)
    kinds = [f["kind"] for f in r["internal"]["failures"]]
    row(f"LLM slower than the limit ({slow_s} s)", r, "degraded", r["display"]["corrected_text"] == want and kinds == ["timeout"])
    r = app.check(text)
    kinds = [f["kind"] for f in r["internal"]["failures"]]
    row("next request while the LLM is still busy", r, "degraded", r["display"]["corrected_text"] == want and kinds == ["busy"])
    idle = w.wait_idle(wait_s)
    app.context.limits = Limits()
    r = app.check(text)
    row("normal request after the slow call ended", r, "ok", idle and want.split()[1] in r["display"]["corrected_text"])
    w.close()
    for name, bad in (("empty", "  "), ("English only", "This is English"), ("too long", "அவன் வந்தான் " * 40)):
        r = app.check(bad)
        row(f"refused input: {name}", r, "failed", r["result"] is None)
    return {"check": "faults", "rows": rows, "passed": all(q["passed"] for q in rows)}


def save(store, reports: dict, meta: dict) -> str:
    """One file for each run, never overwritten."""
    rep = {"version": __version__, "code": code_hash(), "pipeline_code": EV2.code_hash(), "meta": meta, **reports,
           "passed": {k: v["passed"] for k, v in reports.items()},
           "note": "function check of the graph; not an accuracy result; not validated by a Tamil expert"}
    rel = f"{ROOT}/reports/gpu_check_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    if store.exists(rel):
        raise RuntimeError(f"{rel} exists")
    store.write_json(rel, rep)
    return rel
