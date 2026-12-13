"""Read-only use of the finished Phase 6 classifier (M1_100k export_v2) for RAG evaluation queries.

The model, its weights and its v2 thresholds are used exactly as exported: nothing is retrained or re-tuned, and the
classification test split is never read. Predictions (all eight probabilities, the thresholds and the predicted
labels) are computed ONCE per query set and cached, so retrieval experiments never re-run the classifier.
"""
from __future__ import annotations

import json
import os
import time

from . import config as C


def export_fingerprint(export_dir: str, hash_weights=True) -> dict:
    meta_p = os.path.join(export_dir, "mozhi_classifier.json")
    meta = json.load(open(meta_p, encoding="utf-8"))
    if meta.get("labels") != C.LABELS:
        raise RuntimeError(f"export label order {meta.get('labels')} != {C.LABELS}")
    rec = {"exp_id": meta.get("exp_id"), "config_hash": meta.get("config_hash"),
           "threshold_source": meta.get("threshold_source"), "thresholds": meta["thresholds"],
           "meta_sha256": C.sha256_file(meta_p), "error_free_detection": meta.get("error_free_detection", {})}
    if hash_weights:
        w = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(export_dir, "model")) for f in fs
             if f.endswith(".safetensors") or f.endswith(".bin")]
        rec["weights"] = {os.path.basename(p): {"size": os.path.getsize(p), "sha256": C.sha256_file(p)} for p in w}
    rec["fingerprint"] = C.fingerprint({k: v for k, v in rec.items() if k != "error_free_detection"})[:16]
    return rec


def predict_queries(export_dir: str, queries: list, mozhi6_infer, device="cpu", batch_size=32, log=print) -> dict:
    """queries: [{'query_id', 'text'}]. Returns {'meta': ..., 'records': [...]} (nothing written)."""
    fp = export_fingerprint(export_dir)
    t0 = time.time()
    clf = mozhi6_infer.MozhiBertClassifier(export_dir, device=device)
    load_s = time.time() - t0
    thr = {l: float(t) for l, t in zip(C.LABELS, clf.thr)}
    if thr != {l: float(fp["thresholds"][l]) for l in C.LABELS}:
        raise RuntimeError("classifier thresholds differ from the export metadata; refusing to continue")
    texts = [q["text"] for q in queries]
    t1 = time.time()
    out = clf.predict(texts)
    batch_s = time.time() - t1
    single = []                                          # per-query latency (one sentence at a time)
    for t in texts[: min(len(texts), 60)]:
        t2 = time.perf_counter()
        clf.predict_proba([t])
        single.append(time.perf_counter() - t2)
    recs = []
    for q, r in zip(queries, out):
        recs.append({"query_id": q["query_id"], "text": q["text"], "normalized_text": r["normalized_sentence"],
                     "probabilities": r["probabilities"], "thresholds": r["thresholds"],
                     "predicted_labels": r["predicted_error_labels"],
                     "error_detection_status": r["error_detection_status"]})
    import statistics
    meta = {"export": fp, "device": device, "n_queries": len(recs), "load_seconds": round(load_s, 2),
            "batch_seconds": round(batch_s, 3), "single_query_seconds": {
                "median": round(statistics.median(single), 4), "p95": round(sorted(single)[int(0.95 * (len(single) - 1))], 4),
                "n": len(single)} if single else None,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "code_version": C.VERSION}
    del clf
    log(f"classifier: {len(recs)} queries in {batch_s:.1f}s on {device} (load {load_s:.1f}s); "
        f"thresholds from {fp['threshold_source']} unchanged")
    return {"meta": meta, "records": recs}


def predictions_fingerprint(export_fp: str, queries_sha: str) -> str:
    return C.fingerprint({"export": export_fp, "queries": queries_sha, "v": "pred-v1"})[:16]


def save_predictions(path: str, pred: dict, fingerprint: str):
    pred = dict(pred, fingerprint=fingerprint)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(pred, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load_predictions(path: str, fingerprint: str | None = None):
    if not os.path.exists(path):
        return None
    p = json.load(open(path, encoding="utf-8"))
    if fingerprint and p.get("fingerprint") != fingerprint:
        return None
    return p


def label_states(probs: dict, thresholds: dict, uncertain_factor: float) -> dict:
    """{label: (state, weight)}: confident if p >= t (weight 1); uncertain if factor*t <= p < t (weight p/t)."""
    out = {}
    for l in C.LABELS:
        p, t = float(probs[l]), float(thresholds[l])
        if p >= t:
            out[l] = ("confident", 1.0)
        elif uncertain_factor < 1.0 and p >= uncertain_factor * t:
            out[l] = ("uncertain", p / t)
    return out
