"""End-to-end DRY RUN of the rag.ipynb stage functions against a SIMULATED Drive (a local folder outside OneDrive).

Real: KB v1.2, the draft evaluation queries, chunking with the real XLM-R tokenizers, ChromaDB, stage manifests,
verified publish/restore, gates, resume. Mocked: embedding models (hashed n-grams), the classifier (hashed
probabilities) and the annotation review (all rows auto-'approved' by 'DRYRUN', inside the simulated store only).
Every number this prints is a PIPELINE CHECK, not a retrieval result.

    python scripts/step7/tests/dryrun_pipeline.py <work_dir> <e5_tokenizer_dir> <minilm_tokenizer_dir>
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "step7"))
sys.path.insert(0, str(ROOT / "scripts" / "step6"))

import numpy as np  # noqa: E402

from mozhi6 import store as S  # noqa: E402
from mozhi_rag import config as C  # noqa: E402
from mozhi_rag import embeddings as EM  # noqa: E402
from mozhi_rag import eval_queries as EQ  # noqa: E402
from mozhi_rag import pipeline as P  # noqa: E402
from mozhi_rag.artifacts import RagLease  # noqa: E402


def mock_infer_module():
    class MozhiBertClassifier:
        def __init__(self, export_dir, device="cpu"):
            meta = json.load(open(os.path.join(export_dir, "mozhi_classifier.json"), encoding="utf-8"))
            self.thr = np.array([meta["thresholds"][l] for l in C.LABELS])

        def predict_proba(self, texts):
            out = []
            for t in texts:
                h = hashlib.sha256(t.encode("utf-8")).digest()
                out.append([b / 255 for b in h[:8]])
            return np.array(out)

        def predict(self, texts):
            P_ = self.predict_proba(texts)
            res = []
            for t, p in zip(texts, P_):
                labs = [l for l, x, th in zip(C.LABELS, p, self.thr) if x >= th]
                res.append({"normalized_sentence": t, "probabilities": dict(zip(C.LABELS, map(float, p))),
                            "thresholds": dict(zip(C.LABELS, map(float, self.thr))), "predicted_error_labels": labs,
                            "error_detection_status": "errors_detected" if labs else "no_error_detected"})
            return res
    return types.SimpleNamespace(MozhiBertClassifier=MozhiBertClassifier)


def main(work, e5_tok, minilm_tok):
    work = os.path.abspath(work)
    shutil.rmtree(work, ignore_errors=True)
    drive = os.path.join(work, "drive")
    for n in (C.KB_MD, C.KB_CSV):
        os.makedirs(os.path.join(drive, C.DRIVE["kb"]), exist_ok=True)
        shutil.copy2(ROOT / "knowledge_base" / "v1.2" / n, os.path.join(drive, C.DRIVE["kb"], n))
    os.makedirs(os.path.join(drive, C.DRIVE["rag_eval"]))
    for n in P.RAG_EVAL_FILES:
        shutil.copy2(ROOT / "dataset" / "rag_eval" / "v1" / n, os.path.join(drive, C.DRIVE["rag_eval"], n))
    exp = os.path.join(drive, C.DRIVE["classifier_export"])
    os.makedirs(os.path.join(exp, "model"))
    json.dump({"labels": C.LABELS, "thresholds": {l: 0.8 for l in C.LABELS}, "exp_id": "MOCK",
               "config_hash": "mock", "threshold_source": "mock"}, open(os.path.join(exp, "mozhi_classifier.json"), "w"))
    open(os.path.join(exp, "model", "model.safetensors"), "wb").write(b"\0" * 1024)

    from transformers import AutoTokenizer
    toks = {"e5_small": e5_tok, "e5_base": e5_tok, "minilm": minilm_tok}
    loads = []

    def make_ctx(approvals, forbid_models=False, local="local"):
        store = S.LocalStore(drive, label="SIMULATED Drive")
        lease = RagLease(store, "local", "dryrun", log=lambda *a: None).acquire(takeover=True)

        def emb_factory(spec, d):
            if forbid_models:
                raise AssertionError(f"resume should not load {spec.key}")
            loads.append(spec.key)
            return EM.MockEmbedder(spec, dim=48, log=lambda *a: None)
        return P.Ctx(platform="local", store=store, local=os.path.join(work, local), session="dryrun",
                     approvals=approvals, lease=lease, log=print, embedder_factory=emb_factory,
                     model_dir_factory=lambda ctx, spec: (work, {"files": [], "disk_bytes": spec.weights_mb * 10 ** 6,
                                                                 "source": "mock"}),
                     tokenizer_factory=lambda ctx, spec: AutoTokenizer.from_pretrained(toks[spec.key]))

    ap = C.Approvals()
    ctx = make_ctx(ap)
    print("\n== §6-8"); P.s06_knowledge_base(ctx); P.s07_chunking(ctx)
    P.load_draft_queries(ctx); P.s08_tokenizers(ctx, ctx.state["draft_queries"])
    print("\n== §9-12")
    for k in C.MODEL_ORDER:
        P.s_embed(ctx, k)
        P.s12_chroma(ctx, k)
    print("\n== §13-14"); P.s13_semantic(ctx); P.s14_queries(ctx)
    print("\n== §15 gate")
    try:
        P.s15_annotations(ctx)
        raise AssertionError("gate did not close")
    except P.GateClosed as e:
        print("   gate closed as expected:", str(e)[:80])
    rp = os.path.join(drive, C.DRIVE["rag_eval"], "annotation_review.csv")
    rows = list(csv.DictReader(open(rp, encoding="utf-8-sig")))
    for r in rows:
        r.update(review_status="approved", reviewer="DRYRUN (simulated, not a review)")
    with open(rp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=EQ.REVIEW_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    ap.annotations_approved = True
    P.s15_annotations(ctx)
    print("\n== §16-17"); P.s16_classifier(ctx, mock_infer_module()); P.s17_demo(ctx, n=2)
    print("\n== §18-21")
    for k in C.MODEL_ORDER:
        P.s18_dev(ctx, k)
    P.s19_models(ctx); P.s20_strategies(ctx); P.s21_freeze_config(ctx)
    print("\n== §22 gate")
    try:
        P.s22_final(ctx)
        raise AssertionError("final gate did not close")
    except P.GateClosed as e:
        print("   gate closed as expected:", str(e)[:80])
    ap.final_evaluation = True
    P.s22_final(ctx)
    print("\n== §23-24"); P.s23_reports(ctx)
    if os.environ.get("MOZHI_AUDIT_CELL"):                 # optional: exercise the Phase 7 audit cell on the dry run
        ns = {}
        exec(open(os.environ["MOZHI_AUDIT_CELL"], encoding="utf-8").read(), ns)
        fc = ctx.state["final_config"]
        rec = ns["phase7_audit"](ctx, ctx.store, upload=True, verbose="all", expected={
            "n_dev": len(ctx.state["dev"]), "n_final": len(ctx.state["final"]),
            "review": {"approved": len(ctx.state["dev"]) + len(ctx.state["final"]), "corrected": 0, "rejected": 0},
            "review_csv_sha256": C.sha256_file(rp), "final_config_fp": fc["fingerprint"],
            "selected": fc["selected_model"], "k": fc["production_config"]["k"], "model_dims": False})
        assert rec["counts"].get("FAIL", 0) == 0, [c for c in rec["checks"] if c["status"] == "FAIL"]
    ver = P.s24_verify(ctx)
    assert all(v["ok"] for v in ver.values()), ver
    n_loads = len(loads)

    print("\n== RESUME in a fresh runtime (empty local folder; everything must come back from the simulated Drive)")
    ap2 = C.Approvals(annotations_approved=False, final_evaluation=False)
    ctx2 = make_ctx(ap2, forbid_models=True, local="local_resume")
    P.s06_knowledge_base(ctx2); P.s07_chunking(ctx2); P.load_draft_queries(ctx2)
    for k in C.MODEL_ORDER:
        P.s_embed(ctx2, k)
        P.s12_chroma(ctx2, k)
    P.s14_queries(ctx2); P.s15_annotations(ctx2); P.s16_classifier(ctx2, mock_infer_module())
    for k in C.MODEL_ORDER:
        P.s18_dev(ctx2, k)
    P.s19_models(ctx2); P.s21_freeze_config(ctx2)
    r = P.s22_final(ctx2)                                  # must restore, not re-run (approval is False here)
    assert r["fingerprint"] == ctx.state["final_results"]["fingerprint"]
    print(f"\nDRY RUN PASSED: {n_loads} mock model loads in the first run, 0 on resume; all stages verified.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:4])
