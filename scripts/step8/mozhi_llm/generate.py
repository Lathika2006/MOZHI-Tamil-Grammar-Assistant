"""Batched generation for one stage over a list of inputs, with validation and one repair retry.

These functions are what the Runner calls for each chunk of inputs. The single-sentence LangGraph-ready nodes
(nodes.py) use the same prompt builders and validators, so batch evaluation and the interactive path agree.
"""
from __future__ import annotations

from . import backends as B
from . import config as C
from . import evidence as EV
from . import prompts as PR
from . import schema as S
from . import validators as V


def _att(g: B.GenResult, chk: dict) -> dict:
    return {"raw": g.text, "prompt_tokens": g.prompt_tokens, "output_tokens": g.output_tokens,
            "finish_reason": g.finish_reason, "seconds": g.seconds, "batch_size": g.batch_size,
            "parsed": chk.get("parsed"), "strict_json": chk.get("strict_json"), "ok": chk.get("ok"),
            "problems": chk.get("problems", []), "warnings": chk.get("warnings", [])}


def condition_inputs(ctx, inp: dict, condition: str, r: int) -> tuple:
    """(label_view, rules, evidence record) for an input under a condition."""
    cond = C.CONDITIONS[condition]
    pred = ctx.state["preds"].get(inp["input_id"])
    lv = EV.label_view(cond["labels"], pred, inp.get("expected_labels"))
    rec = ctx.state["evidence"][cond["evidence"]][inp["input_id"]] if cond["evidence"] else None
    return lv, EV.rules_for_prompt(rec, ctx.state["kb"], r), rec


def _generate_with_repair(backend, items, build, validate, max_tokens, schema_fn, kind):
    """items: [(key, context)]. build(ctx) -> messages; validate(text, finish, ctx) -> check dict."""
    reqs = [B.GenRequest(f"{k}|1", build(c), max_tokens, schema_fn(c), kind) for k, c in items]
    first = {g.rid.split("|")[0]: g for g in backend.generate(reqs)}
    out, retry = {}, []
    for (k, c), r in zip(items, reqs):
        g = first[k]
        chk = validate(g.text, g.finish_reason, c)
        out[k] = {"attempts": [_att(g, chk)], "check": chk, "messages": r.messages}
        if not chk["ok"] and C.REPAIR_ATTEMPTS > 0:
            retry.append((k, c, PR.repair_messages(r.messages, g.text, chk["problems"])))
    if retry:
        rr = [B.GenRequest(f"{k}|2", m, max_tokens, schema_fn(c), kind) for k, c, m in retry]
        second = {g.rid.split("|")[0]: g for g in backend.generate(rr)}
        for k, c, _ in retry:
            g = second[k]
            chk = validate(g.text, g.finish_reason, c)
            out[k]["attempts"].append(_att(g, chk))
            out[k]["check"] = chk
    for v in out.values():
        v.pop("messages", None)
    return out


def _totals(attempts):
    return {"prompt_tokens": sum(a["prompt_tokens"] for a in attempts),
            "output_tokens": sum(a["output_tokens"] for a in attempts),
            "seconds": round(sum(a["seconds"] for a in attempts), 4), "calls": len(attempts)}


def _schema(ctx, s):
    return s if ctx.backend_name in ("vllm", "mock") else None   # grammar guidance only where supported


def stage_a(ctx, backend, inputs, condition: str, r: int, model_key: str) -> list:
    lex = ctx.state.get("lexicon")
    items = []
    for inp in inputs:
        lv, rules, rec = condition_inputs(ctx, inp, condition, r)
        items.append((inp["input_id"], {"inp": inp, "lv": lv, "rules": rules}))
    res = _generate_with_repair(
        backend, items, lambda c: PR.stage_a_messages(c["inp"]["text"], c["lv"], c["rules"]),
        lambda t, f, c: V.validate_stage_a(c["inp"]["text"], t, f, lex), C.DECODING["max_tokens"]["A"],
        lambda c: _schema(ctx, S.stage_a_schema()), "A")
    out = []
    for k, c in items:
        x = res[k]
        chk = x["check"]
        out.append({"input_id": k, "stage": "A", "condition": condition, "r": r, "model": model_key,
                    "rules_shown": [y["rule_id"] for y in c["rules"]], "labels_shown": c["lv"],
                    "attempts": x["attempts"], "abstained": not chk["ok"],
                    "result": {"ok": chk["ok"], "corrected_text": chk["corrected_text"] if chk["ok"] else c["inp"]["text"],
                               "edits": chk["edits"] if chk["ok"] else [], "confidence": chk.get("confidence"),
                               "warnings": chk.get("warnings", []), "problems": chk.get("problems", [])},
                    "totals": _totals(x["attempts"])})
    return out


def explain_items(ctx, a_records: dict, inputs, condition: str, r: int) -> list:
    items = []
    for inp in inputs:
        a = a_records[inp["input_id"]]
        if a["abstained"]:
            continue
        _, rules, _ = condition_inputs(ctx, inp, condition, r)
        for i, e in enumerate(a["result"]["edits"]):
            items.append((f"{inp['input_id']}#{i}", {"inp": inp, "edit": e, "rules": rules,
                                                    "corrected": a["result"]["corrected_text"]}))
    return items


def stage_b(ctx, backend, inputs, a_records: dict, condition: str, r: int, model_key: str) -> list:
    items = explain_items(ctx, a_records, inputs, condition, r)
    kb = ctx.state["kb"]
    res = _generate_with_repair(
        backend, items, lambda c: PR.stage_b_messages(c["inp"]["text"], c["corrected"], c["edit"], c["rules"]),
        lambda t, f, c: V.validate_stage_b(t, c["edit"], [x["rule_id"] for x in c["rules"]], kb, f),
        C.DECODING["max_tokens"]["B"], lambda c: _schema(ctx, S.stage_b_schema([x["rule_id"] for x in c["rules"]])),
        "B") if items else {}
    by = {}
    for k, c in items:
        iid, i = k.split("#")
        x = res[k]
        by.setdefault(iid, []).append({"edit_index": int(i), "attempts": x["attempts"],
                                       "result": {kk: x["check"].get(kk) for kk in
                                                  ("ok", "rule_id", "evidence_status", "explanation_tamil",
                                                   "rule_application_steps", "evidence_fit", "steps_ok",
                                                   "warnings", "problems")},
                                       "rules_shown": [y["rule_id"] for y in c["rules"]]})
    out = []
    for inp in inputs:
        ex = sorted(by.get(inp["input_id"], []), key=lambda e: e["edit_index"])
        att = [a for e in ex for a in e["attempts"]]
        out.append({"input_id": inp["input_id"], "stage": "B", "condition": condition, "r": r, "model": model_key,
                    "a_run": a_records[inp["input_id"]].get("run_id"), "explanations": ex, "totals": _totals(att)})
    return out


def single_call(ctx, backend, inputs, condition: str, r: int, model_key: str) -> list:
    kb, lex = ctx.state["kb"], ctx.state.get("lexicon")
    items = []
    for inp in inputs:
        lv, rules, _ = condition_inputs(ctx, inp, condition, r)
        items.append((inp["input_id"], {"inp": inp, "lv": lv, "rules": rules}))
    res = _generate_with_repair(
        backend, items, lambda c: PR.single_messages(c["inp"]["text"], c["lv"], c["rules"]),
        lambda t, f, c: V.validate_single(c["inp"]["text"], t, [x["rule_id"] for x in c["rules"]], kb, f, lex),
        C.DECODING["max_tokens"]["S"], lambda c: _schema(ctx, S.single_call_schema([x["rule_id"] for x in c["rules"]])),
        "S")
    out = []
    for k, c in items:
        chk = res[k]["check"]
        out.append({"input_id": k, "stage": "S", "condition": condition, "r": r, "model": model_key,
                    "rules_shown": [y["rule_id"] for y in c["rules"]], "attempts": res[k]["attempts"],
                    "abstained": not chk["ok"],
                    "result": {"ok": chk["ok"], "corrected_text": chk["corrected_text"] if chk["ok"] else c["inp"]["text"],
                               "edits": chk["edits"] if chk["ok"] else [], "confidence": chk.get("confidence"),
                               "warnings": chk.get("warnings", []), "explanations": chk.get("explanations", [])
                               if chk["ok"] else []},
                    "totals": _totals(res[k]["attempts"])})
    return out


def assemble(ctx, inp: dict, a_rec: dict | None, b_rec: dict | None, condition: str, trace: dict) -> dict:
    """Final output for one input from a Stage A record (+ Stage B record), or a single-call record."""
    if condition == "B0" or a_rec is None:
        a = {"corrected_text": inp["text"], "edits": [], "confidence": None, "warnings": []}
        return V.assemble_output(inp["text"], a, [], ctx.state["kb"], trace=trace | {"condition": condition})
    res = a_rec["result"]
    a = {"corrected_text": res["corrected_text"], "edits": res["edits"], "confidence": res.get("confidence"),
         "warnings": res.get("warnings", [])}
    if a_rec["stage"] == "S":
        expl = res.get("explanations", [])
    else:
        expl = [None] * len(res["edits"])
        for e in (b_rec or {}).get("explanations", []):
            expl[e["edit_index"]] = e["result"]
    cond = C.CONDITIONS[condition]
    pred = ctx.state["preds"].get(inp["input_id"]) if cond["labels"] == "predicted" else None
    rec = ctx.state["evidence"][cond["evidence"]].get(inp["input_id"]) if cond["evidence"] else None
    return V.assemble_output(inp["text"], a, expl, ctx.state["kb"], pred=pred, record=rec,
                             trace=trace | {"condition": condition}, abstained=a_rec["abstained"])
