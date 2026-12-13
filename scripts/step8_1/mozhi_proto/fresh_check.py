"""Fresh-example check of the single-sentence path (fix 4) with the real model. Writes only under prototype/v8.1/ on Drive.

Nothing here is tuned on the results, and they are never mixed with the frozen Phase 8 evaluation.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import time

from mozhi_llm import tamil_text as T

from . import __version__, flow
from .guards import foreign_letters

ROOT = "prototype/v8.1"


def code_hash() -> str:
    d, h = os.path.dirname(os.path.abspath(__file__)), hashlib.sha256()
    for n in sorted(x for x in os.listdir(d) if x.endswith(".py") and x != "fresh_check.py"):
        with open(os.path.join(d, n), "rb") as f:
            h.update(n.encode() + f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def run_id(items: list, llm_config: str, engine: str) -> str:
    key = json.dumps([items, llm_config, engine, code_hash()], ensure_ascii=False, sort_keys=True)
    return f"{engine}_{hashlib.sha256(key.encode()).hexdigest()[:12]}"


def run(store, sv: flow.Services, items: list, llm_config: str, meta: dict | None = None, log=print) -> dict:
    """One record per example, saved at once, so a disconnect loses at most one sentence. Errors are recorded, not hidden."""
    rid = run_id(items, llm_config, sv.corrector.name)
    base, recs = f"{ROOT}/runs/{rid}", []
    have = {e.name for e in store.listdir(f"{base}/records")}
    for n, x in enumerate(items):
        rel = f"{base}/records/{x['input_id']}.json"
        rec = store.read_json(rel) if f"{x['input_id']}.json" in have else None
        if rec is None or rec.get("error"):
            t0, rec = time.time(), {"input_id": x["input_id"]}
            try:
                s = flow.run_state(x["text"], sv)
                rec |= {"output": s["output"], "correction": s["correction"], "explanations": s.get("explanations", []),
                        "rules": [r["rule_id"] for r in s["rules"]], "classifier": s["classifier"]}
            except Exception as e:                                  # kept in the report as a failure
                rec["error"] = f"{type(e).__name__}: {e}"
            rec["seconds"] = round(time.time() - t0, 2)
            store.write_json(rel, rec)
        recs.append(rec)
        if (n + 1) % 10 == 0:
            log(f"{n + 1}/{len(items)} examples")
    s = summarize(items, recs)
    rep = {"run_id": rid, "mozhi_proto": __version__, "code": code_hash(), "llm_config": llm_config, "summary": s,
           "meta": meta or {}, "note": "fresh AI-drafted examples; references await a human check; separate from the Phase 8 results"}
    store.write_json(f"{base}/summary.json", rep)
    return rep


def summarize(items: list, recs: list) -> dict:
    """Automatic checks only: agreement with the reference, not an expert judgement."""
    r = {x["input_id"]: x for x in recs}
    ok = [(x, r[x["input_id"]]["output"]) for x in items if "output" in r[x["input_id"]]]
    err = [(x, o) for x, o in ok if x["expected_categories"]]
    cor = [(x, o) for x, o in ok if not x["expected_categories"]]
    tp = fp = fn = 0
    for x, o in ok:
        want, got = T.word_edit_set(x["text"], x["reference"] or x["text"]), T.word_edit_set(x["text"], o["suggested_text"] or x["text"])
        tp, fp, fn = tp + len(want & got), fp + len(got - want), fn + len(want - got)
    per = collections.defaultdict(collections.Counter)
    for x, o in err:
        per["|".join(x["expected_categories"])]["fully_corrected" if o["suggested_text"] == x["reference"] else o["status"]] += 1
    edits = [e for _, o in ok for e in o["errors"]]
    sec = sorted(x["seconds"] for x in recs)
    return {"examples": len(items), "run_failures": [x["input_id"] for x in recs if "error" in x],
            "with_errors": len(err), "fully_corrected": sum(o["suggested_text"] == x["reference"] for x, o in err),
            "status_with_errors": dict(collections.Counter(o["status"] for _, o in err)), "by_category": {k: dict(v) for k, v in per.items()},
            "correct_sentences": len(cor), "correct_sentences_changed": [x["input_id"] for x, o in cor if o["suggested_text"]],
            "status_correct": dict(collections.Counter(o["status"] for _, o in cor)),
            "edit_precision": tp / (tp + fp) if tp + fp else None, "edit_recall": tp / (tp + fn) if tp + fn else None,
            "edits": {"right": tp, "wrong": fp, "missed": fn},
            "explanations": dict(collections.Counter(e["explanation_status"] for e in edits)),
            "foreign_letters_shown": [x["input_id"] for x, o in ok if o["suggested_text"] and foreign_letters(o["suggested_text"], x["text"])],
            "foreign_letters_rejected": sum(bool(x.get("correction", {}).get("foreign_letters")) for x in recs),
            "seconds_median": sec[len(sec) // 2] if sec else None, "seconds_max": sec[-1] if sec else None}
