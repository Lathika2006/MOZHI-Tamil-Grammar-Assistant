"""End-to-end DRY RUN of the llm.ipynb stage functions against a SIMULATED Drive (local folder outside OneDrive).

1. The Phase 7 dry run builds a simulated MyDrive/MOZHI with every Phase 7 artifact (mock embeddings, mock
   classifier, real KB v1.2, real ChromaDB). Phase 8 then reads it exactly as it will read the real Drive.
2. Phase 8 runs every section with a MOCK LLM (answers derived from the reference corrections, with injected
   faults: invalid JSON, over-edits, hallucinated rule IDs, generic explanations), checking every gate, a simulated
   disconnect during the final evaluation, and a full resume in a fresh runtime (no model may load).
Every number this prints is a PIPELINE CHECK on simulated answers, not a result.

    python scripts/step8/tests/dryrun_llm.py <work_dir> <e5_tokenizer_dir> <minilm_tokenizer_dir> [qwen_tokenizer_dir]
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "step8"), str(ROOT / "scripts" / "step7"), str(ROOT / "scripts" / "step6"),
                str(ROOT / "scripts" / "step7" / "tests")]

import numpy as np  # noqa: E402

from mozhi6 import store as MS  # noqa: E402
from mozhi_llm import artifacts as A  # noqa: E402
from mozhi_llm import backends as B  # noqa: E402
from mozhi_llm import config as C  # noqa: E402
from mozhi_llm import nodes as N  # noqa: E402
from mozhi_llm import pipeline as P  # noqa: E402
from mozhi_llm import schema as S  # noqa: E402
from mozhi_llm import tamil_text as T  # noqa: E402
from mozhi_rag import config as RC  # noqa: E402
from mozhi_rag import embeddings as EM  # noqa: E402

LOADS, CALLS = [], []
CRASH = {"armed": False, "done": False}


def h(s, m):
    return int(hashlib.md5(s.encode("utf-8")).hexdigest(), 16) % m


JSON_FAULT = {"qwen25_3b": 7, "qwen25_7b": 23, "qwen3_8b": 41}    # 3B is excluded by the JSON-validity rule


def mock_responder(inputs_by_text, key):
    def respond(req: B.GenRequest) -> str:
        user = req.messages[1]["content"] if len(req.messages) > 1 else req.messages[0]["content"]
        repair = len(req.messages) > 2
        if req.kind == "JUDGE":
            return json.dumps({c: h(user + c, 3) for c in ("correction_correct", "explanation_correct",
                                                          "rule_appropriate", "steps_correct", "sentence_specific",
                                                          "clarity")} | {"hallucination": "no"})
        sent = re.search(r"Sentence: (.*)", user).group(1).strip()
        x = inputs_by_text[sent]
        CALLS.append((req.kind, x["input_id"], repair))
        if CRASH["armed"] and not CRASH["done"] and req.kind == "A" and len(CALLS) - CRASH["start"] == 60:
            CRASH["done"] = True
            raise RuntimeError("SIMULATED runtime disconnect during the final evaluation")
        rules = re.findall(r"^\[(MZ-[A-Z]{2}-\d{3})\]", user, flags=re.M)
        weak = not rules and "classifier" not in user and "Reference error categories" not in user  # B1: weaker
        if req.kind in ("A", "S"):
            if not repair and h(x["input_id"] + req.kind, JSON_FAULT[key]) == 0:
                return "Sorry, here is the correction: " + x["reference"]          # invalid JSON
            if not repair and h(x["input_id"] + req.kind, 11) == 0:
                return json.dumps({"errors": [], "corrected_text": x["text"] + " மேலும் பல புதிய சொற்கள் இங்கே",
                                   "confidence": "low"}, ensure_ascii=False)       # over-edit
            ref = x["text"] if weak and h(x["input_id"], 2) else x["reference"]
            errs = []
            for e in T.word_edits(x["text"], ref):
                types_ = T.edit_types(e.orig_text, e.corr_text)
                cat = next((l for l in x["expected_labels"] if l in types_), None) or (
                    "OTHER" if x["expected_categories"] == ["OTHER"] else sorted(types_ - {"OTHER"} or {"OTHER"})[0])
                item = {"incorrect_text": e.orig_text, "corrected_text": e.corr_text, "error_category": cat,
                        "other_category": "other" if cat == "OTHER" else "none"}
                if req.kind == "S":
                    item.update(rule_id=rules[0] if rules else "NONE", rule_application_steps=[e.orig_text, e.corr_text],
                                explanation_tamil=f"\"{e.orig_text}\" என்பதை \"{e.corr_text}\" என எழுத வேண்டும்.")
                errs.append(item)
            return json.dumps({"errors": errs, "corrected_text": ref, "confidence": "high"}, ensure_ascii=False)
        m = re.search(r'Error: "(.*)" → "(.*)" \(category', user)
        inc, cor = m.group(1), m.group(2)
        rid = rules[0] if rules else "NONE"
        if not repair and h(x["input_id"] + inc, 5) == 0:
            rid = "MZ-ZZ-999"                                                        # hallucinated rule ID
        expl = f"\"{inc}\" என்ற சொல் இந்த வாக்கியத்தில் \"{cor}\" என மாற வேண்டும்; விதி பொருந்துகிறது."
        if not repair and h(x["input_id"] + inc, 9) == 0:
            expl = "இலக்கண விதிகள் பல உள்ளன."                                           # generic
        return json.dumps({"rule_id": rid, "explanation_tamil": expl, "rule_application_steps": [inc or "-", cor or "-"],
                           "evidence_fit": "direct" if rid != "NONE" else "none"}, ensure_ascii=False)
    return respond


class MockClassifier:
    def __init__(self, export_dir, device="cpu"):
        meta = json.load(open(os.path.join(export_dir, "mozhi_classifier.json"), encoding="utf-8"))
        self.thr = np.array([meta["thresholds"][l] for l in C.LABELS])

    def predict_proba(self, texts):
        return np.array([[b / 255 for b in hashlib.sha256(t.encode("utf-8")).digest()[:8]] for t in texts])

    def predict(self, texts):
        single = isinstance(texts, str)
        texts = [texts] if single else texts
        out = []
        for t, p in zip(texts, self.predict_proba(texts)):
            labs = [l for l, x, th in zip(C.LABELS, p, self.thr) if x >= th]
            out.append({"normalized_sentence": t, "probabilities": dict(zip(C.LABELS, map(float, p))),
                        "thresholds": dict(zip(C.LABELS, map(float, self.thr))), "predicted_error_labels": labs,
                        "error_detection_status": "errors_detected" if labs else "no_error_detected"})
        return out[0] if single else out


def main(work, e5_tok, minilm_tok, qwen_tok=None):
    work = os.path.abspath(work)
    for n in ("drive", "local", "local_resume"):
        shutil.rmtree(os.path.join(work, n), ignore_errors=True)
    if not os.path.isdir(os.path.join(work, "p7", "drive", "rag", "eval")) or os.environ.get("REBUILD_P7"):
        print("== Phase 7 dry run (builds the simulated Drive)")
        import dryrun_pipeline as D7
        D7.main(os.path.join(work, "p7"), e5_tok, minilm_tok)
    drive = os.path.join(work, "drive")
    shutil.copytree(os.path.join(work, "p7", "drive"), drive)
    p7cfg = json.load(open(os.path.join(drive, RC.DRIVE["eval"], "final_config.json"), encoding="utf-8"))
    rag_fp = p7cfg["fingerprint"]
    if p7cfg["selected_model"] != C.RAG_MODEL_KEY:
        # mock embeddings tie, so the simulated Phase 7 may select another embedder than the real frozen e5_base
        print(f"   NOTE (simulation only): simulated Phase 7 selected {p7cfg['selected_model']}; the dry run uses it")
        C.RAG_MODEL_KEY = p7cfg["selected_model"]
    llm_eval = os.path.join(drive, C.DRIVE["llm_eval"])
    os.makedirs(llm_eval)
    for n in C.LLM_EVAL_FILES:
        shutil.copy2(ROOT / "dataset" / "llm_eval" / "v1" / n, os.path.join(llm_eval, n))
    p7_before = {str(p.relative_to(drive)): hashlib.md5(p.read_bytes()).hexdigest()
                 for p in Path(drive, "rag").rglob("*") if p.is_file() and p.name != "RUNNING.json"}
    infer = types.SimpleNamespace(MozhiBertClassifier=MockClassifier)
    from transformers import AutoTokenizer
    qtok = AutoTokenizer.from_pretrained(qwen_tok) if qwen_tok else None

    def make_ctx(ap, local, forbid=False):
        store = MS.LocalStore(drive, label="SIMULATED Drive")
        lease = A.LLMLease(store, "local", "dryrun", log=lambda *a: None).acquire(takeover=True)
        holder = {}

        def llm_factory(spec):
            if forbid:
                raise AssertionError(f"resume must not load {spec.key}")
            LOADS.append(spec.key)
            return B.MockBackend(spec, mock_responder(holder["by_text"], spec.key), log=lambda *a: None)

        def emb_factory(spec, d):
            if forbid:
                raise AssertionError("resume must not load the embedder")
            return EM.MockEmbedder(spec, dim=48, log=lambda *a: None)
        ctx = P.Ctx(platform="local", store=store, local=os.path.join(work, local), session="dryrun", approvals=ap,
                    lease=lease, backend_name="mock", expected_rag_fp=rag_fp, llm_factory=llm_factory,
                    embedder_factory=emb_factory, embed_model_dir=lambda c, s: (work, {}))
        ctx._holder = holder
        return ctx

    def gate(fn, *a):
        try:
            fn(*a)
        except P.GateClosed as e:
            print("   gate closed as expected:", str(e)[:110])
            return
        raise AssertionError(f"{fn.__name__}: gate did not close")

    tokf = (lambda spec: qtok) if qtok else (lambda spec: _CharTok())
    ap = C.Approvals()
    ctx = make_ctx(ap, "local")
    print("\n== §6 Phase 7 assets (read-only)"); P.s06_phase7_assets(ctx)
    print("\n== §7 evaluation set"); gate(P.s07_eval_set, ctx)
    ap.eval_set = True
    P.s07_eval_set(ctx)
    ctx._holder["by_text"] = {x["text"]: x for x in ctx.state["dev"] + ctx.state["final"]}
    print("\n== §8-10"); P.s08_lexicon_tokens(ctx, tokf); P.s09_classifier(ctx, infer); P.s10_evidence(ctx)
    print("\n== §11 smoke"); gate(P.s11_smoke, ctx)
    ap.gpu_smoke = True
    P.s11_smoke(ctx)
    print("\n== §12 pilot"); gate(P.s12_pilot, ctx)
    ap.pilot = True
    P.s12_pilot(ctx)
    print("\n== §13 selection"); sel = P.s13_select_model(ctx)
    print("\n== §14 dev ablations"); gate(P.s14_dev_ablations, ctx)
    ap.dev_ablations = True
    P.s14_dev_ablations(ctx)
    print("\n== §15 freeze"); cfg = P.s15_freeze_config(ctx)
    print("\n== §16 final"); gate(P.s16_final, ctx)
    ap.final_evaluation = True
    CRASH.update(armed=True, start=len(CALLS))
    try:
        P.s16_final(ctx)
        raise AssertionError("the simulated disconnect did not happen")
    except RuntimeError as e:
        print("   ", e)
    ctx.models.release()
    n_before = len(CALLS)
    P.s16_final(ctx)                                                    # resumes from the query-level checkpoint
    from collections import Counter
    first = Counter(i for k, i, rep in CALLS[CRASH["start"]:] if k == "A" and not rep)
    n_fin = len(ctx.state["final"])
    redo = [i for i, v in first.items() if v > 5]
    assert len(first) == n_fin and max(first.values()) <= 6 and len(redo) <= C.SHARD_SIZE, (len(first), len(redo))
    print(f"   resumed from the query-level checkpoint: {len(CALLS) - n_before} more calls; only {len(redo)} inputs "
          f"(the chunk in flight at the disconnect) were generated twice; every completed shard was re-used")
    print("\n== §17 metrics"); res = P.s17_metrics(ctx)
    print("\n== §18 rubric"); P.s18_rubric(ctx)
    sheet = os.path.join(ctx.p("rubric"), "rubric_sheet.csv")
    rows = list(csv.DictReader(open(sheet, encoding="utf-8-sig")))
    for r in rows:
        r.update({c: str(h(r["item_no"] + c, 3)) for c in ("correction_correct", "explanation_correct",
                                                          "rule_appropriate", "steps_correct", "sentence_specific",
                                                          "clarity")}, hallucination="no", rater_id="DRYRUN",
                 rater_type="self", comments="SIMULATED scores, not a review")
    scored = os.path.join(drive, C.DRIVE["rubric"], "rubric_scored.csv")
    with open(scored, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    hum = P.s18_rubric(ctx)
    assert hum["human"]["validation_claim"] == "human (non-expert)", hum["human"]["validation_claim"]
    gate(P.s18b_ai_judge, ctx)
    ap.ai_judge = True
    P.s18b_ai_judge(ctx)
    print("\n== §19 reports"); P.s19_reports(ctx)
    print("\n== §20 interactive path (LangGraph-ready nodes)")
    sv = P.demo_services(ctx, infer)
    x = ctx.state["dev"][0]
    out = N.run(x["text"], sv)
    assert S.validate(out, S.OUTPUT_SCHEMA) == [], S.validate(out, S.OUTPUT_SCHEMA)
    print("   ", json.dumps({k: out[k] for k in ("original_text", "corrected_text", "has_error")}, ensure_ascii=False),
          "| nodes:", out["trace"]["nodes"])
    ctx.models.release()
    ver = P.s21_verify(ctx)
    assert all(v["ok"] for v in ver.values()), ver
    n_loads, n_calls = len(LOADS), len(CALLS)

    print("\n== RESUME in a fresh runtime: all approvals False, no model or embedder may load")
    ctx2 = make_ctx(C.Approvals(), "local_resume", forbid=True)
    P.s06_phase7_assets(ctx2); P.s07_eval_set(ctx2)
    ctx2._holder["by_text"] = ctx._holder["by_text"]
    P.s08_lexicon_tokens(ctx2, tokf); P.s09_classifier(ctx2, infer); P.s10_evidence(ctx2)
    P.s11_smoke(ctx2); P.s12_pilot(ctx2); P.s13_select_model(ctx2); P.s14_dev_ablations(ctx2)
    cfg2 = P.s15_freeze_config(ctx2)
    assert cfg2["fingerprint"] == cfg["fingerprint"]
    P.s16_final(ctx2)                                                   # approval False: must restore, not run
    res2 = P.s17_metrics(ctx2)
    assert json.dumps(res2["conditions"], sort_keys=True, default=str) == json.dumps(res["conditions"], sort_keys=True,
                                                                                    default=str)
    assert len(CALLS) == n_calls and len(LOADS) == n_loads
    p7_after = {str(p.relative_to(drive)): hashlib.md5(p.read_bytes()).hexdigest()
                for p in Path(drive, "rag").rglob("*") if p.is_file() and p.name != "RUNNING.json"}
    assert p7_after == p7_before, "Phase 7 artifacts changed!"
    # every final input has exactly one Stage A record per condition, despite the disconnect
    fin_ids = sorted(x["input_id"] for x in ctx.state["final"])
    for c in ("B1", "B2", "B3", "B4", "B5"):
        assert sorted(ctx.state["runs"][("final", cfg["model"], c, cfg["r"], "A")]["records"]) == fin_ids
    s = res["conditions"]
    print(f"\nDRY RUN PASSED (simulated answers): {n_loads} mock model loads, {n_calls} mock LLM calls; resume: 0 loads, "
          f"0 calls; Phase 7 artifacts unchanged; selected {sel['selected']}, R={cfg['r']}.")
    print("   simulated final F0.5 by condition:", {c: round(v["correction"][C.PRIMARY_METRIC], 3) for c, v in s.items()})


class _CharTok:
    def __call__(self, text, add_special_tokens=False):
        return {"input_ids": list(text)}

    def __len__(self):
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:5])
