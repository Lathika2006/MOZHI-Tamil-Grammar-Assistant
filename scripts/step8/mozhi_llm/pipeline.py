"""Stage functions behind llm.ipynb (one per notebook section), sharing a Ctx.

CPU sections (§6-§10, §13, §15, §17-§19, §21) never need a GPU and can run on a CPU runtime; their results are
cached on Drive. GPU sections (§11 smoke, §12 pilot, §14 dev ablations, §16 final, AI judge) are gated, resumable
at query level (runner.Runner) and load one LLM at a time, only when work is actually missing.

Phase 6 and Phase 7 artifacts are only READ (verified restore); Phase 8 writes under MyDrive/MOZHI/llm and
MyDrive/MOZHI/data/llm_eval/v1 only.
"""
from __future__ import annotations

import collections
import csv
import gc
import json
import os
import shutil
import time
from dataclasses import dataclass, field

import numpy as np

from mozhi_rag import classifier_bridge as CB
from mozhi_rag import config as RC
from mozhi_rag import embeddings as EM
from mozhi_rag import eval_queries as EQ
from mozhi_rag import knowledge_loader as KL
from mozhi_rag import retriever as RT

from . import artifacts as A
from . import backends as B
from . import budget as BU
from . import compat as CP
from . import config as C
from . import eval_data as ED
from . import evidence as EV
from . import generate as G
from . import metrics as M
from . import prompts as PR
from . import runner as RN
from . import schema as S

GateClosed = B.GateClosed
GEN_LOGIC = "8.0.0-a"         # bump only when generation / validation logic changes (part of run fingerprints)
RAG_MODES = ("semantic", "label_boosted", "oracle_boosted")


@dataclass
class Ctx:
    platform: str
    store: object
    local: str
    session: str
    approvals: C.Approvals = field(default_factory=C.Approvals)
    lease: object = None
    log: object = print
    backend_name: str = "vllm"
    candidates: list = field(default_factory=lambda: list(C.LLM_ORDER))
    expected_rag_fp: str = C.RAG_FINAL_CONFIG_FP
    device: str | None = None
    llm_factory: object = None          # (spec) -> backend (tests / dry run); None = real backend
    embedder_factory: object = None     # (spec, model_dir) -> embedder (tests); None = EM.HFEmbedder
    embed_model_dir: object = None      # (ctx, spec) -> (dir, info) (tests); None = EM.download_model
    state: dict = field(default_factory=dict)

    def __post_init__(self):
        C.assert_not_onedrive(self.local)
        for d in C.LOCAL_SUBDIRS:
            os.makedirs(os.path.join(self.local, d), exist_ok=True)
        self.stages = A.LLMStages(self.store, self.local, self.lease, log=self.log)
        self.rag = A.rag_stages(self.store, self.p("rag"), log=self.log)
        self.models = B.ModelManager(self, self.backend_name, self.llm_factory)
        self.runner = RN.Runner(self)

    def p(self, *parts):
        return os.path.join(self.local, *parts)


def _need(ctx, *keys):
    miss = [k for k in keys if k not in ctx.state]
    if miss:
        raise GateClosed(f"run the earlier sections first (missing: {', '.join(miss)})")


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=_jd)
    os.replace(path + ".tmp", path)
    return path


def _jd(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def _fetch(ctx, rel, local_path, sha=None):
    if sha and os.path.exists(local_path) and C.sha256_file(local_path) == sha:
        return local_path
    if ctx.store.stat(rel) is None:
        raise FileNotFoundError(f"MyDrive/MOZHI/{rel} not found: upload it first")
    ctx.store.download(rel, local_path)
    if sha and C.sha256_file(local_path) != sha:
        os.remove(local_path)
        raise RuntimeError(f"checksum mismatch for {rel}")
    return local_path


def _restore_rag(ctx, stage, fp=None, sub=None):
    """Verified read-only restore of a Phase 7 stage; fp None -> the fingerprint recorded in its manifest."""
    man = ctx.rag.remote_manifest(stage)
    if not man:
        raise GateClosed(f"Phase 7 stage {stage} is missing on Drive (rag/manifests)")
    fp = fp or man["fingerprint"]
    ldir = ctx.p("rag", sub or stage)
    return ctx.rag.restore(stage, fp, ldir), ldir


# ----------------------------------------------------------------------------- §6 frozen Phase 7 assets
def s06_phase7_assets(ctx):
    cfg = ctx.store.read_json(f"{RC.DRIVE['eval']}/final_config.json")
    if not cfg:
        raise GateClosed("rag/eval/final_config.json not found: Phase 7 must be complete")
    if cfg.get("fingerprint") != ctx.expected_rag_fp:
        raise RuntimeError(f"Phase 7 final configuration {cfg.get('fingerprint')} != expected {ctx.expected_rag_fp}")
    key = cfg["selected_model"]
    if key != C.RAG_MODEL_KEY or cfg["production_mode"] != "label_boosted" or cfg["production_config"]["k"] != C.RAG_K:
        raise RuntimeError(f"unexpected frozen Phase 7 configuration: {key}, {cfg['production_mode']}, "
                           f"K={cfg['production_config']['k']}")
    for n in (RC.KB_MD, RC.KB_CSV):
        _fetch(ctx, f"{RC.DRIVE['kb']}/{n}", ctx.p("rag", "kb", n), RC.KB_SHA256[n])
    kb = KL.load_kb(ctx.p("rag", "kb"), RC.KB_SHA256, log=lambda *a: None)
    if kb.fingerprint() != cfg["fingerprints"]["kb"]:
        raise RuntimeError("KB fingerprint differs from the frozen Phase 7 configuration")
    efp = cfg["fingerprints"][f"embed_{key}"]
    _, edir = _restore_rag(ctx, f"embed_{key}", efp, f"embeddings_{key}")
    loaded = EM.load_embeddings(edir, efp)
    if loaded is None:
        raise RuntimeError("Phase 7 chunk embeddings failed verification")
    E, chunks, eman = loaded
    _, qdir = _restore_rag(ctx, f"qemb_{key}", None, f"qemb_{key}")
    Q = np.load(os.path.join(qdir, "query_embeddings.npy"))
    qi = json.load(open(os.path.join(qdir, "query_index.json"), encoding="utf-8"))
    from mozhi_rag import vector_store as VS
    persist = ctx.p("rag", "chroma", cfg["collection"])
    if not os.path.isdir(persist):
        man, zdir = _restore_rag(ctx, f"chroma_{key}", None, f"chroma_zip_{key}")
        (rel, rec), = [(r, x) for r, x in man["files"].items() if r.endswith(".zip")]
        VS.restore_zip(os.path.join(zdir, rec["local_name"]), persist, rec["sha256"])
    idx = VS.ChromaIndex(persist, cfg["collection"], log=lambda *a: None)
    cnt = idx.collection().count()
    if cnt != len(chunks):
        raise RuntimeError(f"ChromaDB collection has {cnt} items, expected {len(chunks)}")
    pfp = cfg["fingerprints"]["classifier_predictions"]
    _, pdir = _restore_rag(ctx, "classifier_preds", pfp, "classifier_preds")
    pred = CB.load_predictions(os.path.join(pdir, "predictions.json"), pfp)
    rel = RC.DRIVE["rag_eval"]
    for n in ("queries_dev.jsonl", "queries_final.jsonl", "checksums.json"):
        _fetch(ctx, f"{rel}/{n}", ctx.p("rag", "rag_eval", n))
    rdev, rfin, rck = EQ.load_frozen(ctx.p("rag", "rag_eval"))
    if rck["fingerprint"] != cfg["fingerprints"]["eval_set"]:
        raise RuntimeError("Phase 7 frozen evaluation set differs from the final configuration")
    sem = dict(cfg["per_model_configs"][key]["semantic"], mode="semantic", k=C.RAG_K)
    prod = dict(cfg["production_config"], mode="label_boosted")
    ctx.state.update(
        rag_cfg=cfg, kb=kb, chunk_emb=E, chunks=chunks, rag_q={q: Q[i] for i, q in enumerate(qi["query_ids"])},
        chroma=idx, preds={r["query_id"]: r for r in pred["records"]}, preds_meta=pred["meta"],
        rag_dev=rdev, rag_final=rfin,
        rag_configs={"semantic": RC.RetrievalConfig(**sem), "label_boosted": RC.RetrievalConfig(**prod),
                     "oracle_boosted": RC.RetrievalConfig(**dict(prod, mode="oracle_boosted"))})
    rep = {"rag_final_config": cfg["fingerprint"], "model": key, "collection": cfg["collection"], "chroma_count": cnt,
           "kb": kb.fingerprint(), "chunks": len(chunks), "embedding_dim": int(E.shape[1]),
           "stored_query_embeddings": len(qi["query_ids"]), "classifier_predictions": len(pred["records"]),
           "rag_eval": {"dev": len(rdev), "final": len(rfin), "fingerprint": rck["fingerprint"]},
           "retrieval_configs": {k: v.to_dict() for k, v in ctx.state["rag_configs"].items()}}
    _write_json(ctx.p("reports", "phase7_assets.json"), rep)
    ctx.log(f"Phase 7 assets verified (read-only): {key}, collection {cfg['collection']} ({cnt} chunks), KB "
            f"{kb.fingerprint()}, {len(pred['records'])} cached predictions, eval set {len(rdev)}/{len(rfin)}")
    return rep


# --------------------------------------------------------------------------------- §7 evaluation set
def apply_review(items: list, review_csv: str) -> tuple:
    rows = {r["input_id"]: r for r in csv.DictReader(open(review_csv, encoding="utf-8-sig"))}
    out, st = [], collections.Counter()
    for x in items:
        r = rows.get(x["input_id"], {})
        s = (r.get("review_status") or "").strip().lower() or "unreviewed"
        st[s] += 1
        if s == "rejected":
            continue
        x = dict(x, human_check=s)
        if s == "corrected":
            from . import tamil_text as T
            if r.get("corrected_text"):
                x["text"] = T.normalize(r["corrected_text"])
            if r.get("corrected_reference"):
                x["reference"] = T.normalize(r["corrected_reference"])
            if r.get("corrected_labels") is not None and r.get("corrected_labels").strip():
                labs = [l for l in r["corrected_labels"].split("|") if l]
                x["expected_labels"] = [l for l in labs if l in C.LABELS]
                x["expected_categories"] = ED.categories_for(x["expected_labels"], x["text"], x["reference"]) \
                    if C.OTHER not in labs else [C.OTHER]
        out.append(x)
    return out, dict(st)


def s07_eval_set(ctx):
    _need(ctx, "rag_dev", "kb")
    rel = C.DRIVE["llm_eval"]
    d = ctx.p("llm_eval")
    if ctx.store.stat(f"{rel}/checksums.json") is not None:
        for n in C.FROZEN_FILES:
            _fetch(ctx, f"{rel}/{n}", os.path.join(d, n))
        dev, fin, ck = ED.load_frozen(d)
        status = "frozen"
    else:
        for n in C.LLM_EVAL_FILES:
            _fetch(ctx, f"{rel}/{n}", os.path.join(d, n))
        new = ED.read_jsonl(os.path.join(d, "inputs_new_draft.jsonl"))
        new, review = apply_review(new, os.path.join(d, "review_new_inputs.csv"))
        dev, fin = ED.merge(ctx.state["rag_dev"], ctx.state["rag_final"], new)
        probs = ED.check_inputs(dev, fin, {json.loads(PR.EXAMPLE)["sentence"]})
        if probs:
            raise RuntimeError("evaluation input checks failed: " + "; ".join(probs))
        ctx.log(f"draft: {len(dev)} dev / {len(fin)} final inputs; learner-sentence review status {review}")
        if not ctx.approvals.eval_set:
            raise GateClosed("the Phase 8 evaluation set is not frozen yet: check review_new_inputs.csv (learner "
                             "sentences are AI-drafted), upload it to MyDrive/MOZHI/data/llm_eval/v1/, then set "
                             "APPROVE_EVAL_SET = True and re-run this section")
        ck = ED.freeze(dev, fin, d, {"learner_review": review, "rag_eval": ctx.state["rag_cfg"]["fingerprints"]["eval_set"],
                                     "note": f"frozen by {ctx.session}"})
        for n in C.FROZEN_FILES:                          # checksums.json last
            ctx.store.upload(os.path.join(d, n), f"{rel}/{n}", skip_if_same=False)
        status = "frozen_now"
    ctx.state.update(dev=dev, final=fin, eval_ck=ck, inputs={x["input_id"]: x for x in dev + fin})
    ctx.log(f"Phase 8 evaluation set {status} ({ck['fingerprint']}): {len(dev)} dev, {len(fin)} final | "
            f"{ck['by_split_source']}")
    return {"status": status, **ck}


# ------------------------------------------------------------------------- §8 word list + token efficiency
def s08_lexicon_tokens(ctx, tokenizer_factory=None):
    _need(ctx, "dev")
    d = ctx.p("llm_eval")
    for n in ("lexicon_train_v1.txt.gz", "lexicon_summary.json"):
        if not os.path.exists(os.path.join(d, n)):
            _fetch(ctx, f"{C.DRIVE['llm_eval']}/{n}", os.path.join(d, n))
    summ = json.load(open(os.path.join(d, "lexicon_summary.json"), encoding="utf-8"))
    if C.sha256_file(os.path.join(d, "lexicon_train_v1.txt.gz")) != summ["sha256"]:
        raise RuntimeError("word list checksum mismatch")
    ctx.state["lexicon"] = ED.load_lexicon(os.path.join(d, "lexicon_train_v1.txt.gz"))
    ctx.state["lexicon_fp"] = summ["sha256"][:16]
    fp = C.fingerprint({"eval": ctx.state["eval_ck"]["fingerprint"], "models": ctx.candidates, "v": "tok-v1",
                        "limits": EV.FIELD_LIMITS})[:16]
    stage, ldir = "token_efficiency", ctx.p("cache", "token_efficiency")
    ok, _ = ctx.stages.check(stage, fp)
    if ok:
        ctx.stages.restore(stage, fp, ldir)
        rep = json.load(open(os.path.join(ldir, "token_efficiency.json"), encoding="utf-8"))
    else:
        texts = [x["text"] for x in ctx.state["dev"]] + [x["text"] for x in ctx.state["final"]]
        words = sum(len(t.split()) for t in texts)
        chars = sum(len(t) for t in texts)
        rules = [EV.render_rules([EV.compact_rule(e)]) for e in ctx.state["kb"].eligible()]
        rep = {"inputs": len(texts), "words": words, "chars": chars, "models": {}}
        for key in ctx.candidates:
            spec = C.LLMS[key]
            if tokenizer_factory:
                tok = tokenizer_factory(spec)
            else:
                from transformers import AutoTokenizer
                path, _ = B.ensure_weights(spec, "vllm", ctx.p("hf_cache"), ctx.approvals.download_models,
                                           log=ctx.log, tokenizer_only=True)
                tok = AutoTokenizer.from_pretrained(path)
            n = sum(len(tok(t, add_special_tokens=False)["input_ids"]) for t in texts)
            rt = [len(tok(r, add_special_tokens=False)["input_ids"]) for r in rules]
            rep["models"][key] = {"tokens_per_word": n / words, "tokens_per_char": n / chars, "vocab": len(tok),
                                  "compact_rule_tokens_median": float(np.median(rt)),
                                  "compact_rule_tokens_p90": float(np.quantile(rt, 0.9)), "compact_rule_tokens_max": max(rt)}
        os.makedirs(ldir, exist_ok=True)
        _write_json(os.path.join(ldir, "token_efficiency.json"), rep)
        ctx.stages.publish(stage, fp, {f"{C.DRIVE['cache']}/token_efficiency.json": os.path.join(ldir, "token_efficiency.json")})
    ctx.state["token_eff"] = rep
    for k, v in rep["models"].items():
        ctx.log(f"[{k}] {v['tokens_per_word']:.2f} tokens/word | compact rule median {v['compact_rule_tokens_median']:.0f}"
                f" tokens (p90 {v['compact_rule_tokens_p90']:.0f})")
    ctx.log(f"word list: {len(ctx.state['lexicon'])} words from the training split (support signal only)")
    return rep


# ---------------------------------------------------------------- §9 classifier predictions for new inputs
def s09_classifier(ctx, mozhi6_infer):
    _need(ctx, "inputs", "preds")
    new = [x for x in ctx.state["inputs"].values() if x["input_id"] not in ctx.state["preds"]]
    fp = C.fingerprint({"eval": ctx.state["eval_ck"]["fingerprint"],
                        "export": ctx.state["preds_meta"]["export"]["fingerprint"], "v": "pred-new-v1"})[:16]
    stage, ldir = "classifier_new", ctx.p("cache", "classifier")
    path = os.path.join(ldir, "predictions_new.json")
    ok, why = ctx.stages.check(stage, fp)
    if ok:
        ctx.stages.restore(stage, fp, ldir)
        ctx.log("predictions for new inputs re-used from Drive; classifier not loaded")
    else:
        exp = ctx.p("models", "classifier_export_v2")
        if not os.path.exists(os.path.join(exp, "mozhi_classifier.json")):
            ctx.store.download_tree(RC.DRIVE["classifier_export"], exp)
        efp = CB.export_fingerprint(exp)
        if efp["fingerprint"] != ctx.state["preds_meta"]["export"]["fingerprint"]:
            raise RuntimeError("the classifier export differs from the one used in Phase 7")
        # Reproduction check (same classifier load): stored Phase 7 queries must give the cached Phase 7 predictions,
        # so a different transformers / tokenizer loading path cannot change predictions silently.
        texts7 = {q["query_id"]: q["text"] for q in ctx.state["rag_dev"] + ctx.state["rag_final"]}
        chk = [q for q in sorted(texts7) if q in ctx.state["preds"]][:CLASSIFIER_CHECK_N]
        pred = CB.predict_queries(exp, [{"query_id": q, "text": texts7[q]} for q in chk] +
                                  [{"query_id": x["input_id"], "text": x["text"]} for x in new],
                                  CP.adapt_infer(mozhi6_infer), device="cpu", log=ctx.log)
        rep = _classifier_reproduction(ctx, pred["records"][:len(chk)])
        pred["records"] = pred["records"][len(chk):]
        pred["meta"].update(n_queries=len(pred["records"]), phase7_reproduction=rep,
                            transformers=B._ver("transformers"), tokenizers=B._ver("tokenizers"))
        ctx.log(f"classifier reproduces Phase 7 on {rep['n']} stored queries: max |prob diff| {rep['max_abs_prob_diff']:.2e}, "
                f"labels identical {rep['labels_identical']}/{rep['n']}")
        os.makedirs(ldir, exist_ok=True)
        CB.save_predictions(path, pred, fp)
        ctx.stages.publish(stage, fp, {f"{C.DRIVE['cache']}/classifier/predictions_new.json": path},
                           summary=pred["meta"])
        gc.collect()
    pred = CB.load_predictions(path, fp)
    thr = ctx.state["preds_meta"]["export"]["thresholds"]
    for r in pred["records"]:
        if {k: float(v) for k, v in r["thresholds"].items()} != {k: float(v) for k, v in thr.items()}:
            raise RuntimeError("thresholds differ from the frozen Phase 6 thresholds")
        ctx.state["preds"][r["query_id"]] = r
    missing = [i for i in ctx.state["inputs"] if i not in ctx.state["preds"]]
    if missing:
        raise RuntimeError(f"no prediction for {missing[:5]}")
    ctx.state["preds_fp"] = C.fingerprint([ctx.state["preds_meta"]["export"]["fingerprint"], fp])[:16]
    st = collections.Counter(ctx.state["preds"][i]["error_detection_status"] for i in ctx.state["inputs"])
    ctx.log(f"classifier predictions: {len(pred['records'])} new + reused Phase 7 cache | statuses {dict(st)}")
    return {"new": len(pred["records"]), "statuses": dict(st)}


CLASSIFIER_CHECK_N = 12
CLASSIFIER_CHECK_TOL = 1e-3          # cached Phase 7 probabilities are rounded to 6 decimals; CPU kernels may differ slightly


def _classifier_reproduction(ctx, recs) -> dict:
    diffs, same, bad = [], 0, []
    for r in recs:
        c = ctx.state["preds"][r["query_id"]]
        d = max(abs(float(r["probabilities"][l]) - float(c["probabilities"][l])) for l in C.LABELS)
        diffs.append(d)
        ok = sorted(r["predicted_labels"]) == sorted(c["predicted_labels"])
        same += ok
        if not ok or d > CLASSIFIER_CHECK_TOL:
            bad.append({"query_id": r["query_id"], "max_abs_prob_diff": d, "labels_now": r["predicted_labels"],
                        "labels_phase7": c["predicted_labels"]})
    rep = {"n": len(recs), "max_abs_prob_diff": max(diffs) if diffs else None, "labels_identical": same,
           "tolerance": CLASSIFIER_CHECK_TOL, "failures": bad}
    if not recs or bad:
        raise RuntimeError(f"the classifier loaded in this runtime does not reproduce the Phase 7 predictions: {rep}")
    return rep


# ---------------------------------------------------------------------------- §10 retrieval evidence
def s10_evidence(ctx):
    _need(ctx, "inputs", "preds", "chroma")
    cfg = ctx.state["rag_cfg"]
    new = sorted(i for i in ctx.state["inputs"] if i not in ctx.state["rag_q"])
    qfp = C.fingerprint({"eval": ctx.state["eval_ck"]["fingerprint"], "model": RC.MODELS[C.RAG_MODEL_KEY].to_dict(),
                         "v": "qemb-new-v1"})[:16]
    qdir = ctx.p("cache", "qemb_new")
    ok, _ = ctx.stages.check("qemb_new", qfp)
    if ok:
        ctx.stages.restore("qemb_new", qfp, qdir)
    else:
        spec = RC.MODELS[C.RAG_MODEL_KEY]
        mdir, _ = (ctx.embed_model_dir or (lambda c, s: EM.download_model(s, c.p("hf_cache"), c.approvals.download_models,
                                                                            log=c.log)))(ctx, spec)
        emb = (ctx.embedder_factory or (lambda s, d: EM.HFEmbedder(s, d, ctx.device, ctx.log)))(spec, mdir).load()
        try:
            check_ids = sorted(ctx.state["rag_q"])[:8]
            texts = {q["query_id"]: q["text"] for q in ctx.state["rag_dev"] + ctx.state["rag_final"]}
            check_ids = [i for i in check_ids if i in texts][:5]
            V = emb.encode([texts[i] for i in check_ids], "query")
            cos = [float(np.dot(v, ctx.state["rag_q"][i])) for v, i in zip(V, check_ids)]
            if min(cos) < 0.999:
                raise RuntimeError(f"re-embedding stored Phase 7 queries does not reproduce them (cos {cos})")
            Qn = emb.encode([ctx.state["inputs"][i]["text"] for i in new], "query") if new else np.zeros((0, 1))
        finally:
            emb.close()
            gc.collect()
        os.makedirs(qdir, exist_ok=True)
        np.save(os.path.join(qdir, "qemb_new.npy"), np.asarray(Qn, np.float32))
        _write_json(os.path.join(qdir, "qemb_new.json"), {"ids": new, "reproduction_cos": cos})
        ctx.stages.publish("qemb_new", qfp, {f"{C.DRIVE['cache']}/qemb_new/{n}": os.path.join(qdir, n)
                                             for n in ("qemb_new.npy", "qemb_new.json")}, summary={"n": len(new)})
    meta = json.load(open(os.path.join(qdir, "qemb_new.json"), encoding="utf-8"))
    Qn = np.load(os.path.join(qdir, "qemb_new.npy"))
    qv = dict(ctx.state["rag_q"]) | {i: Qn[k] for k, i in enumerate(meta["ids"])}

    efp = C.fingerprint({"rag": cfg["fingerprint"], "qemb": qfp, "preds": ctx.state["preds_fp"],
                         "eval": ctx.state["eval_ck"]["fingerprint"], "v": "evidence-v1"})[:16]
    edir = ctx.p("cache", "evidence")
    ok, _ = ctx.stages.check("evidence", efp)
    if ok:
        ctx.stages.restore("evidence", efp, edir)
    else:
        kb = ctx.state["kb"]
        chroma = RT.Retriever(kb, RT.ChromaBackend(ctx.state["chroma"]))
        labs = [kb.entries[c["rule_id"]].labels for c in ctx.state["chunks"]]
        exact = RT.Retriever(kb, RT.ExactBackend([c["chunk_id"] for c in ctx.state["chunks"]],
                                                 [c["rule_id"] for c in ctx.state["chunks"]], ctx.state["chunk_emb"],
                                                 labs, [c["chunk_type"] for c in ctx.state["chunks"]]))
        recs, agree = [], collections.Counter()
        for iid in sorted(ctx.state["inputs"]):
            inp = ctx.state["inputs"][iid]
            for mode in RAG_MODES:
                rc = ctx.state["rag_configs"][mode]
                kw = dict(pred=ctx.state["preds"][iid], gold_labels=inp["expected_labels"])
                res = chroma.retrieve(qv[iid], rc, **kw)
                agree[mode] += res.top(C.RAG_K) == exact.retrieve(qv[iid], rc, **kw).top(C.RAG_K)
                recs.append(EV.retrieval_record(res, iid, mode))
        p7 = _phase7_final_evidence(ctx)
        same = sum(1 for r in recs if r["mode"] == "label_boosted" and r["input_id"] in p7 and
                   [x["rule_id"] for x in r["ranked"]] == p7[r["input_id"]])
        os.makedirs(edir, exist_ok=True)
        RN.write_jsonl(os.path.join(edir, "evidence.jsonl"), recs)
        n = len(ctx.state["inputs"])
        check = {"chroma_vs_exact_identical_top10": {m: f"{agree[m]}/{n}" for m in RAG_MODES},
                 "phase7_final_evidence_identical_top10": f"{same}/{len(p7)}", "k": C.RAG_K}
        _write_json(os.path.join(edir, "evidence_check.json"), check)
        ctx.stages.publish("evidence", efp, {f"{C.DRIVE['cache']}/evidence/{n_}": os.path.join(edir, n_)
                                             for n_ in ("evidence.jsonl", "evidence_check.json")}, summary=check)
    ev = {m: {} for m in RAG_MODES}
    for r in RN.read_jsonl(os.path.join(edir, "evidence.jsonl")):
        ev[r["mode"]][r["input_id"]] = r
    ctx.state["evidence"], ctx.state["evidence_fp"] = ev, efp
    check = json.load(open(os.path.join(edir, "evidence_check.json"), encoding="utf-8"))
    ctx.log(f"evidence (frozen Phase 7 retrieval, K={C.RAG_K}) for {len(ev['label_boosted'])} inputs x 3 modes | "
            f"{check}")
    return check


def _phase7_final_evidence(ctx) -> dict:
    try:
        man, d = _restore_rag(ctx, "final_eval", None, "final_eval")
    except Exception as e:  # noqa: BLE001 - a consistency check only
        ctx.log(f"note: Phase 7 final evidence not compared ({type(e).__name__})")
        return {}
    p = os.path.join(d, "final_evidence.jsonl")
    return {r["query_id"]: [x["rule_id"] for x in r["rules"]] for r in RN.read_jsonl(p)} if os.path.exists(p) else {}


# ---------------------------------------------------------------------------------------- run helpers
def run_spec(ctx, phase, stage, model, condition, r, **extra) -> dict:
    spec = C.LLMS[model]
    repo, rev, _ = B.model_repo(spec, ctx.backend_name) if ctx.backend_name != "mock" else ("mock", "mock", 0)
    return {"phase": phase, "stage": stage, "model": model, "condition": condition, "r": r,
            "backend": ctx.backend_name, "quantization": C.BACKENDS[ctx.backend_name]["quantization"],
            "repo": repo, "revision": rev, "prompt_version": PR.PROMPT_VERSION, "decoding": C.DECODING,
            "inference": C.INFERENCE if ctx.backend_name == "vllm" else
            ({"hf_batch_size": C.INFERENCE["hf_batch_size"]} if ctx.backend_name == "hf" else {}),
            "repair_attempts": C.REPAIR_ATTEMPTS, "gen_logic": GEN_LOGIC,
            "limits": {k: getattr(C, k) for k in ("MAX_EDIT_RATIO", "MAX_WORD_DELTA", "MIN_TAMIL_RATIO",
                                                  "MAX_EXPLANATION_WORDS", "MIN_STEPS", "MAX_STEPS")},
            "eval_set": ctx.state["eval_ck"]["fingerprint"], "evidence": ctx.state["evidence_fp"],
            "preds": ctx.state["preds_fp"], "lexicon": ctx.state.get("lexicon_fp"), **extra}


def _chunk(ctx):
    return C.FLUSH_EVERY if ctx.backend_name == "hf" else C.SHARD_SIZE


def run_a(ctx, phase, model, condition, r, inputs, label=""):
    spec = run_spec(ctx, phase, "A", model, condition, r)
    out = ctx.runner.run(spec, inputs, lambda xs: G.stage_a(ctx, ctx.models.get(model), xs, condition, r, model),
                         chunk=_chunk(ctx), label=label or f"{phase} A {model} {condition} R{r}")
    return out


def run_b(ctx, phase, model, condition, r, inputs, a_run, label=""):
    spec = run_spec(ctx, phase, "B", model, condition, r, depends_on=a_run["run_id"])
    recs = {k: v | {"run_id": a_run["run_id"]} for k, v in a_run["records"].items()}
    return ctx.runner.run(spec, inputs, lambda xs: G.stage_b(ctx, ctx.models.get(model), xs, recs, condition, r, model),
                          chunk=_chunk(ctx), label=label or f"{phase} B {model} {condition} R{r}")


def run_s(ctx, phase, model, condition, r, inputs, label=""):
    spec = run_spec(ctx, phase, "S", model, condition, r)
    return ctx.runner.run(spec, inputs, lambda xs: G.single_call(ctx, ctx.models.get(model), xs, condition, r, model),
                          chunk=_chunk(ctx), label=label or f"{phase} single {model} {condition} R{r}")


def explain_subset(inputs, n=C.PILOT_EXPLAIN_N):
    """Deterministic dev subset for explanation runs: inputs with a reference error, spread over sources."""
    err = sorted([x for x in inputs if x["text"] != x["reference"]], key=lambda x: x["input_id"])
    by = collections.defaultdict(list)
    for x in err:
        by[x["source"].split("/")[0]].append(x)
    out, i = [], 0
    while len(out) < min(n, len(err)):
        for k in sorted(by):
            if i < len(by[k]) and len(out) < n:
                out.append(by[k][i])
        i += 1
    return out


def smoke_inputs(dev):
    err = [x for x in sorted(dev, key=lambda x: x["input_id"]) if x["text"] != x["reference"]]
    ok = [x for x in sorted(dev, key=lambda x: x["input_id"]) if x["text"] == x["reference"]]
    k = C.SMOKE_N["A"]
    return err[: k - 2] + ok[:2]


def _gpu_gate(ctx, flag, what, estimate=None):
    if not getattr(ctx.approvals, flag):
        msg = f"{what} needs approval: set APPROVE_{flag.upper()} = True in §1"
        if estimate:
            msg += f". Estimated GPU time: {estimate}"
        raise GateClosed(msg)


# ------------------------------------------------------------------------------------------- §11 smoke
def s11_smoke(ctx):
    _need(ctx, "evidence", "lexicon")
    reports = {}
    xs = smoke_inputs(ctx.state["dev"])
    for key in ctx.candidates:
        fp = C.fingerprint({"spec": run_spec(ctx, "smoke", "*", key, C.PROPOSED, C.DEFAULT_R),
                            "inputs": [x["input_id"] for x in xs], "n": C.SMOKE_N})[:16]
        stage, ldir = f"smoke_{key}", ctx.p("reports", "smoke")
        ok, _ = ctx.stages.check(stage, fp)
        if ok:
            ctx.stages.restore(stage, fp, ldir)
            reports[key] = json.load(open(os.path.join(ldir, f"smoke_{key}.json"), encoding="utf-8"))
            ctx.log(f"[{key}] smoke test already done (re-used)")
            continue
        _gpu_gate(ctx, "gpu_smoke", f"the smoke test of {key} (first real GPU inference)",
                  f"about 5-10 min per model incl. download and load")
        t0 = time.time()
        be = ctx.models.get(key)
        a = run_a(ctx, "smoke", key, C.PROPOSED, C.DEFAULT_R, xs)
        b = run_b(ctx, "smoke", key, C.PROPOSED, C.DEFAULT_R, [x for x in xs if x["text"] != x["reference"]][:C.SMOKE_N["B"]], a)
        s = run_s(ctx, "smoke", key, C.PROPOSED, C.DEFAULT_R, xs[:C.SMOKE_N["S"]])
        lv, rules, _ = G.condition_inputs(ctx, xs[0], C.PROPOSED, C.DEFAULT_R)
        one = be.generate([B.GenRequest("single", PR.stage_a_messages(xs[0]["text"], lv, rules),
                                        C.DECODING["max_tokens"]["A"], G._schema(ctx, S.stage_a_schema()), "A")])[0]
        info = be.info()
        ctx.models.release()
        rep = {"model": key, "backend": ctx.backend_name, "load": info, "single_request_seconds": one.seconds,
               "single_request_tokens": [one.prompt_tokens, one.output_tokens],
               "A": M.generation_summary(list(a["records"].values())),
               "B": M.generation_summary(list(b["records"].values())),
               "S": M.generation_summary(list(s["records"].values())),
               "batch_sizes": {"A": len(xs), "B": C.SMOKE_N["B"], "S": C.SMOKE_N["S"]},
               "wall_seconds": round(time.time() - t0, 1), "hardware": B.hardware_signature(ctx.platform),
               "disk_free_gb": round(shutil.disk_usage(ctx.local).free / 1e9, 1)}
        os.makedirs(ldir, exist_ok=True)
        _write_json(os.path.join(ldir, f"smoke_{key}.json"), rep)
        ctx.stages.publish(stage, fp, {f"{C.DRIVE['reports']}/smoke/smoke_{key}.json": os.path.join(ldir, f"smoke_{key}.json")})
        reports[key] = rep
        ctx.log(f"[{key}] smoke: load {info.get('load_seconds')}s, A {rep['A'].get('seconds_per_input_median')}s/input "
                f"(batch), single request {one.seconds:.1f}s, JSON first-try {rep['A'].get('json_strict_first')}")
    ctx.state["smoke"] = reports
    est = BU.estimate_all(ctx, reports)
    _write_json(ctx.p("reports", "gpu_estimates.json"), est)
    ctx.state["gpu_estimates"] = est
    ctx.log(BU.format_estimates(est))
    return {"smoke": reports, "estimates": est}


# ------------------------------------------------------------------------------------------- §12 pilot
def s12_pilot(ctx):
    _need(ctx, "evidence", "lexicon")
    dev = ctx.state["dev"]
    sub = explain_subset(dev)
    out = {}
    for key in ctx.candidates:
        mfp = _marker_fp(run_spec(ctx, "pilot", "*", key, C.PROPOSED, C.DEFAULT_R), [x["input_id"] for x in dev],
                         [x["input_id"] for x in sub])
        done = _marker_done(ctx, f"pilot_{key}", mfp)
        if not done:
            _gpu_gate(ctx, "pilot", f"the model pilot of {key} on development inputs", BU.lookup(ctx, "pilot", key))
        a = run_a(ctx, "pilot", key, C.PROPOSED, C.DEFAULT_R, dev)
        b = run_b(ctx, "pilot", key, C.PROPOSED, C.DEFAULT_R, sub, a)
        ctx.models.release()
        if not done:
            _marker_publish(ctx, f"pilot_{key}", mfp, {"A": a["run_id"], "B": b["run_id"]})
        out[key] = {"A": a["run_id"], "B": b["run_id"]}
        ctx.state.setdefault("runs", {})[("pilot", key, C.PROPOSED, C.DEFAULT_R, "A")] = a
        ctx.state["runs"][("pilot", key, C.PROPOSED, C.DEFAULT_R, "B")] = b
    ctx.state["pilot"] = out
    return out


def _marker_fp(*parts):
    return C.fingerprint(parts)[:16]


def _marker_done(ctx, name, fp) -> bool:
    return ctx.stages.check(name, fp)[0]


def _marker_publish(ctx, name, fp, obj):
    p = _write_json(ctx.p("reports", "markers", f"{name}.json"), obj)
    ctx.stages.publish(name, fp, {f"{C.DRIVE['reports']}/markers/{name}.json": p}, summary=obj)


def _complete_runs(ctx, specs, inputs) -> bool:
    ids = sorted(x["input_id"] for x in inputs)
    for s in specs:
        s = dict(s, input_ids=C.fingerprint(ids)[:16], n_inputs=len(ids))
        rid, fp = RN.run_id(s)
        if not ctx.stages.check(f"run_{rid}", fp)[0]:
            return False
    return True


# ------------------------------------------------------------------------------- outputs and metric rows
def outputs_for(ctx, a: dict | None, b: dict | None, inputs, condition):
    outs = {}
    for x in inputs:
        ar = a["records"].get(x["input_id"]) if a else None
        br = b["records"].get(x["input_id"]) if b else None
        outs[x["input_id"]] = G.assemble(ctx, x, ar, br, condition, {"a_run": a and a["run_id"], "b_run": b and b["run_id"]})
    return outs


def correction_rows(ctx, inputs, outs, extra=None):
    return [M.correction_row(x, outs[x["input_id"]], extra) for x in inputs]


# ---------------------------------------------------------------------------------- §13 model selection
def s13_select_model(ctx):
    _need(ctx, "pilot")
    dev, sel_cfg = ctx.state["dev"], C.SELECTION
    sub = explain_subset(dev)
    table = {}
    for key in ctx.candidates:
        a = ctx.state["runs"][("pilot", key, C.PROPOSED, C.DEFAULT_R, "A")]
        b = ctx.state["runs"][("pilot", key, C.PROPOSED, C.DEFAULT_R, "B")]
        outs = outputs_for(ctx, a, b, dev, C.PROPOSED)
        rows = correction_rows(ctx, dev, outs)
        s = M.summarize_correction(rows)
        g = M.generation_summary(list(a["records"].values()))
        ex = [r for x in sub for r in M.explanation_rows(x, outs[x["input_id"]], b["records"].get(x["input_id"]))]
        table[key] = {"correction": s, "generation_A": g, "explanations": M.summarize_explanations(ex),
                      "generation_B": M.generation_summary(list(b["records"].values())),
                      "ci_f05": M.bootstrap(rows, M.stat_fn(C.PRIMARY_METRIC), 500),
                      "tokens_per_word": ctx.state.get("token_eff", {}).get("models", {}).get(key, {}).get("tokens_per_word"),
                      "gpu": (ctx.state.get("smoke", {}).get(key) or {}).get("load", {}),
                      "license": C.LLMS[key].license, "license_note": C.LLMS[key].license_note}
    elig = [k for k, v in table.items() if v["generation_A"]["json_strict_first"] >= sel_cfg["json_valid_min"]
            and (np.isnan(v["correction"]["false_correction"]) or
                 v["correction"]["false_correction"] <= sel_cfg["false_correction_max"])]
    if not elig:
        pick, why = None, "no candidate met the exclusion criteria: stop and discuss before continuing"
    else:
        best = max(table[k]["correction"][C.PRIMARY_METRIC] for k in elig)
        near = [k for k in elig if table[k]["correction"][C.PRIMARY_METRIC] >= best - sel_cfg["tolerance"]]
        pick = sorted(near, key=lambda k: (table[k]["generation_A"]["seconds_per_input_median"],
                                           C.LICENSE_RANK[C.LLMS[k].license]))[0]
        why = sel_cfg["rule"]
    res = {"selected": pick, "eligible": elig, "rule": why, "table": table,
           "note": "development inputs only (condition B4, R=5); final inputs not used"}
    _write_json(ctx.p("reports", "model_selection_dev.json"), res)
    ctx.state["model_selection"] = res
    for k, v in table.items():
        ctx.log(f"[{k}] dev F0.5 {v['correction'][C.PRIMARY_METRIC]:.3f} | exact {v['correction']['exact']:.3f} | "
                f"false corr. {v['correction']['false_correction']:.3f} | JSON {v['generation_A']['json_strict_first']:.3f}"
                f" | grounded {v['explanations'].get('grounded', float('nan')):.3f} | "
                f"{v['generation_A']['seconds_per_input_median']:.2f}s/input")
    ctx.log(f"selected: {pick} ({why})")
    return res


# -------------------------------------------------------------------------------- §14 dev ablations
def dev_plan(model):
    a = [(c, C.DEFAULT_R) for c in ("B1", "B2", "B3", "B5")] + [("B4", r) for r in C.R_VALUES if r != C.DEFAULT_R]
    b = [("B3", C.DEFAULT_R)] + [("B4", r) for r in C.R_VALUES if r != C.DEFAULT_R]
    return {"A": a, "B": b, "S": [("B4", C.DEFAULT_R)]}


def s14_dev_ablations(ctx):
    _need(ctx, "model_selection")
    key = ctx.state["model_selection"]["selected"]
    if not key:
        raise GateClosed("no model was selected in §13")
    dev = ctx.state["dev"]
    sub = explain_subset(dev)
    plan = dev_plan(key)
    mfp = _marker_fp(run_spec(ctx, "dev", "*", key, "*", None), plan, [x["input_id"] for x in dev],
                     [x["input_id"] for x in sub])
    done = _marker_done(ctx, f"dev_ablations_{key}", mfp)
    if not done:
        _gpu_gate(ctx, "dev_ablations", "the development ablations", BU.lookup(ctx, "dev_ablations", key))
    runs = ctx.state.setdefault("runs", {})
    for c, r in plan["A"]:
        runs[("dev", key, c, r, "A")] = run_a(ctx, "dev", key, c, r, dev)
    for c, r in plan["B"]:
        a = runs.get(("dev", key, c, r, "A")) or runs[("pilot", key, c, r, "A")]
        runs[("dev", key, c, r, "B")] = run_b(ctx, "dev", key, c, r, sub, a)
    for c, r in plan["S"]:
        runs[("dev", key, c, r, "S")] = run_s(ctx, "dev", key, c, r, dev)
    ctx.models.release()
    if not done:
        _marker_publish(ctx, f"dev_ablations_{key}", mfp, {"/".join(map(str, k)): v["run_id"]
                                                            for k, v in runs.items() if k[0] == "dev"})
    return {k: v["run_id"] for k, v in runs.items() if k[0] == "dev"}


def dev_tables(ctx):
    key = ctx.state["model_selection"]["selected"]
    dev, runs = ctx.state["dev"], ctx.state["runs"]
    sub = explain_subset(dev)

    def get(c, r, st):
        return runs.get(("dev", key, c, r, st)) or runs.get(("pilot", key, c, r, st))
    cond, rows_by = {}, {}
    for c in C.CONDITIONS:
        a = None if c == "B0" else get(c, C.DEFAULT_R, "A")
        outs = outputs_for(ctx, a, None, dev, c)
        rows_by[c] = correction_rows(ctx, dev, outs)
        cond[c] = M.summarize_correction(rows_by[c]) | ({"gen": M.generation_summary(list(a["records"].values()))}
                                                        if a else {})
    rr = {}
    for r in C.R_VALUES:
        a, b = get("B4", r, "A"), get("B4", r, "B")
        outs = outputs_for(ctx, a, b, dev, "B4")
        ex = [y for x in sub for y in M.explanation_rows(x, outs[x["input_id"]], b["records"].get(x["input_id"]))]
        rr[r] = {"correction": M.summarize_correction(correction_rows(ctx, dev, outs)),
                 "explanations": M.summarize_explanations(ex), "gen_A": M.generation_summary(list(a["records"].values())),
                 "gen_B": M.generation_summary(list(b["records"].values()))}
    s = get("B4", C.DEFAULT_R, "S")
    so = outputs_for(ctx, s, None, dev, "B4")
    ex_s = [y for x in sub for y in M.explanation_rows(x, so[x["input_id"]], None)]
    b3 = get("B3", C.DEFAULT_R, "B")
    o3 = outputs_for(ctx, get("B3", C.DEFAULT_R, "A"), b3, dev, "B3")
    ex3 = [y for x in sub for y in M.explanation_rows(x, o3[x["input_id"]], b3["records"].get(x["input_id"]))]
    arch = {"two_stage": rr[C.DEFAULT_R], "single_call": {
        "correction": M.summarize_correction(correction_rows(ctx, dev, so)), "explanations": M.summarize_explanations(ex_s),
        "gen": M.generation_summary(list(s["records"].values()))}}
    return {"model": key, "conditions": cond, "r": rr, "architecture": arch,
            "explanations_B3": M.summarize_explanations(ex3), "rows": rows_by}


# ----------------------------------------------------------------------------- §15 freeze configuration
def s15_freeze_config(ctx):
    _need(ctx, "model_selection")
    t = dev_tables(ctx)
    best = max(t["r"][r]["correction"][C.PRIMARY_METRIC] for r in C.R_VALUES)
    r_sel = min(r for r in C.R_VALUES if t["r"][r]["correction"][C.PRIMARY_METRIC] >= best - 0.01)
    key = t["model"]
    cfg = {"model": key, "model_spec": C.LLMS[key].to_dict(), "backend": ctx.backend_name,
           "quantization": C.BACKENDS[ctx.backend_name]["quantization"], "r": r_sel, "architecture": "two_stage",
           "r_rule": "best dev grapheme F0.5 for B4; within 0.01 -> smaller R (fewer prompt tokens)",
           "conditions": list(C.CONDITIONS), "explain_conditions": C.EXPLAIN_CONDITIONS,
           "prompt_version": PR.PROMPT_VERSION, "decoding": C.DECODING, "gen_logic": GEN_LOGIC,
           "inference": C.INFERENCE, "fingerprints": {"eval_set": ctx.state["eval_ck"]["fingerprint"],
                                                    "evidence": ctx.state["evidence_fp"], "preds": ctx.state["preds_fp"],
                                                    "lexicon": ctx.state["lexicon_fp"],
                                                    "rag_final_config": ctx.state["rag_cfg"]["fingerprint"]},
           "selection": {k: ctx.state["model_selection"][k] for k in ("selected", "eligible", "rule")},
           "dev_r": {r: t["r"][r]["correction"][C.PRIMARY_METRIC] for r in C.R_VALUES}}
    fp = C.fingerprint(cfg)[:16]
    rel = f"{C.DRIVE['config']}/final_llm_config.json"
    cur = ctx.store.read_json(rel)
    if cur and cur.get("fingerprint") != fp:
        if not ctx.approvals.rebuild:
            raise GateClosed(f"a different LLM configuration is already frozen ({cur.get('fingerprint')}). The final "
                             "evaluation must use it; replacing it needs APPROVE_REBUILD (and is reported).")
    cfg.update(fingerprint=fp, frozen_utc=(cur or {}).get("frozen_utc") if cur and cur.get("fingerprint") == fp
               else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    p = _write_json(ctx.p("reports", "final_llm_config.json"), cfg)
    if not cur or cur.get("fingerprint") != fp:
        ctx.stages.publish("final_llm_config", fp, {rel: p}, summary={"model": key, "r": r_sel})
    ctx.state["final_cfg"], ctx.state["dev_tables"] = cfg, t
    _write_json(ctx.p("reports", "dev_results.json"), {k: v for k, v in t.items() if k != "rows"})
    ctx.log(f"LLM configuration frozen ({fp}): {key}, {ctx.backend_name}, R={r_sel}, two-stage, prompts "
            f"{PR.PROMPT_VERSION}")
    return cfg


# ---------------------------------------------------------------------------------- §16 final evaluation
def final_plan():
    return {"A": [(c, None) for c in C.CONDITIONS if c != "B0"], "B": [(c, None) for c in C.EXPLAIN_CONDITIONS]}


def s16_final(ctx):
    _need(ctx, "final_cfg")
    cfg = ctx.state["final_cfg"]
    for k, v in cfg["fingerprints"].items():
        cur = {"eval_set": ctx.state["eval_ck"]["fingerprint"], "evidence": ctx.state["evidence_fp"],
               "preds": ctx.state["preds_fp"], "lexicon": ctx.state["lexicon_fp"],
               "rag_final_config": ctx.state["rag_cfg"]["fingerprint"]}[k]
        if cur != v:
            raise RuntimeError(f"{k} changed since the configuration was frozen ({v} -> {cur})")
    if cfg["backend"] != ctx.backend_name or cfg["prompt_version"] != PR.PROMPT_VERSION or cfg["gen_logic"] != GEN_LOGIC:
        raise RuntimeError("backend / prompts / generation logic differ from the frozen configuration")
    key, r, fin = cfg["model"], cfg["r"], ctx.state["final"]
    mfp = _marker_fp(cfg["fingerprint"], final_plan(), [x["input_id"] for x in fin])
    done = _marker_done(ctx, "final_eval", mfp)
    if not done and not ctx.approvals.final_evaluation:
        raise GateClosed("final evaluation needs explicit approval: set APPROVE_FINAL_EVALUATION = True. It runs once "
                         f"with the frozen configuration {cfg['fingerprint']}. Estimated GPU time: "
                         f"{BU.lookup(ctx, 'final', key)}")
    runs = ctx.state.setdefault("runs", {})
    for c, _ in final_plan()["A"]:
        runs[("final", key, c, r, "A")] = run_a(ctx, "final", key, c, r, fin)
    for c, _ in final_plan()["B"]:
        runs[("final", key, c, r, "B")] = run_b(ctx, "final", key, c, r, fin, runs[("final", key, c, r, "A")])
    ctx.models.release()
    ids = {f"{c}/{st}": runs[("final", key, c, r, st)]["run_id"] for c, _ in final_plan()["A"] for st in ("A",)} | \
          {f"{c}/B": runs[("final", key, c, r, "B")]["run_id"] for c, _ in final_plan()["B"]}
    ctx.state["final_runs"] = ids
    if not done:
        _marker_publish(ctx, "final_eval", mfp, {"config": cfg["fingerprint"], "runs": ids})
    ctx.log(f"final evaluation runs {'re-used (already complete; nothing generated)' if done else 'complete'}: {ids}")
    return ids


# ------------------------------------------------------------------------------- §17 metrics + statistics
def s17_metrics(ctx):
    _need(ctx, "final_runs", "final_cfg")
    cfg = ctx.state["final_cfg"]
    key, r, fin = cfg["model"], cfg["r"], ctx.state["final"]
    runs = ctx.state["runs"]
    res, rows, outs_all = {"model": key, "r": r, "config": cfg["fingerprint"]}, {}, {}
    for c in C.CONDITIONS:
        a = None if c == "B0" else runs[("final", key, c, r, "A")]
        b = runs.get(("final", key, c, r, "B"))
        outs = outputs_for(ctx, a, b, fin, c)
        outs_all[c] = outs
        rows[c] = correction_rows(ctx, fin, outs)
        res.setdefault("conditions", {})[c] = {
            "correction": M.summarize_correction(rows[c]),
            "by_source": {s: M.summarize_correction([x for x in rows[c] if x["source"] == s])
                          for s in sorted({x["source"] for x in rows[c]})},
            "ci": {m: M.bootstrap(rows[c], M.stat_fn(m), 1000) for m in (C.PRIMARY_METRIC, "exact", "false_correction")}}
        if a:
            res["conditions"][c]["generation"] = M.generation_summary(list(a["records"].values()))
        if b:
            ex = [y for x in fin for y in M.explanation_rows(x, outs[x["input_id"]], b["records"].get(x["input_id"]))]
            res["conditions"][c]["explanations"] = M.summarize_explanations(ex)
            res["conditions"][c]["generation_B"] = M.generation_summary(list(b["records"].values()))
    comps, ps = {}, {}
    for x, y in C.HOLM_COMPARISONS:
        comps[f"{y} - {x}"] = M.paired_randomization(rows[x], rows[y], M.stat_fn(C.PRIMARY_METRIC))
        ps[f"{y} - {x}"] = comps[f"{y} - {x}"]["p_value"]
    for k, p in M.holm(ps).items():
        comps[k]["p_holm"] = p
    res["paired_final"] = comps
    res["secondary_paired"] = {f"B4 - {x} ({m})": M.paired_randomization(rows[x], rows["B4"], M.stat_fn(m))
                               for x in ("B1", "B3") for m in ("exact", "false_correction")}
    res["note"] = ("held-out final inputs, frozen configuration, automatic metrics only; explanation quality "
                   "needs the rubric (§18)")
    d = ctx.p("reports")
    _write_json(os.path.join(d, "final_results.json"), res)
    RN.write_jsonl(os.path.join(d, "final_rows.jsonl"), [x | {"condition": c} for c in rows for x in rows[c]])
    RN.write_jsonl(os.path.join(d, "final_outputs_B4.jsonl"),
                   [{"input_id": i} | o for i, o in sorted(outs_all["B4"].items())])
    ctx.state.update(final_results=res, final_outputs=outs_all)
    for c in C.CONDITIONS:
        s = res["conditions"][c]["correction"]
        ctx.log(f"FINAL {c:2s} {C.CONDITIONS[c]['name']:32s} F0.5 {s[C.PRIMARY_METRIC]:.3f} | exact {s['exact']:.3f} | "
                f"false corr. {s['false_correction']:.3f}")
    for k, v in comps.items():
        ctx.log(f"   {k}: {v['diff']:+.3f} [{v['ci'][0]:+.3f}, {v['ci'][1]:+.3f}] p={v['p_value']:.4f} Holm {v['p_holm']:.4f}")
    return res


# ----------------------------------------------------------------------------- §18 rubric + AI judge
def s18_rubric(ctx, n=60):
    from . import rubric as RB
    _need(ctx, "final_outputs")
    d = ctx.p("rubric")
    items = RB.select_items(ctx.state["final"], ctx.state["final_outputs"]["B4"], n)
    files = RB.export(items, d, ctx.state["final_cfg"])
    for name, lp in files.items():
        if ctx.store.stat(f"{C.DRIVE['rubric']}/{name}") is None:
            ctx.store.upload(lp, f"{C.DRIVE['rubric']}/{name}")
    out = {"exported": len(items), "files": sorted(files)}
    scored = f"{C.DRIVE['rubric']}/rubric_scored.csv"
    if ctx.store.stat(scored) is not None:
        ctx.store.download(scored, os.path.join(d, "rubric_scored.csv"))
        out["human"] = RB.summarize_scores(os.path.join(d, "rubric_scored.csv"))
        _write_json(ctx.p("reports", "rubric_human_summary.json"), out["human"])
        ctx.log(f"manual rubric scores found: {out['human'].get('by_rater_type')}")
    else:
        ctx.log(f"rubric sheet exported ({len(items)} explanations) to MyDrive/MOZHI/{C.DRIVE['rubric']}/. Score it, "
                "save as rubric_scored.csv in the same folder, and re-run this section.")
    ctx.state["rubric_items"] = items
    return out


def s18b_ai_judge(ctx, judge=None):
    from . import rubric as RB
    _need(ctx, "rubric_items", "final_cfg")
    gen = ctx.state["final_cfg"]["model"]
    judge = judge or next(k for k in ("qwen3_8b", "qwen25_7b", "qwen25_3b") if k != gen and k in ctx.candidates)
    items = [x | {"source_input_id": x["input_id"], "input_id": f"item{int(x['item_no']):03d}"}
             for x in ctx.state["rubric_items"]]      # one sentence can give several rubric items
    spec = run_spec(ctx, "judge", "JUDGE", judge, "B4", None, generator=gen, items=C.fingerprint(items)[:12])
    if not _complete_runs(ctx, [spec], items):
        _gpu_gate(ctx, "ai_judge", f"AI-assisted rubric scoring with {judge}", "about 5-10 min")
    res = ctx.runner.run(spec, items, lambda xs: RB.judge_work(ctx, ctx.models.get(judge), xs),
                         chunk=_chunk(ctx), label=f"AI judge {judge}")
    ctx.models.release()
    summ = RB.summarize_judge(list(res["records"].values()), judge, gen)
    _write_json(ctx.p("reports", "rubric_ai_judge_summary.json"), summ)
    RB.write_judge_csv(list(res["records"].values()), ctx.p("rubric", "rubric_ai_judge_scores.csv"))
    ctx.store.upload(ctx.p("rubric", "rubric_ai_judge_scores.csv"), f"{C.DRIVE['rubric']}/rubric_ai_judge_scores.csv",
                     skip_if_same=False)
    ctx.log(f"AI-assisted judge ({judge}, not human): {summ['means']}")
    return summ


# ------------------------------------------------------------------------------------ §19 reports, §21 verify
def s19_reports(ctx):
    from . import report as RP
    figs = []
    d, fd = ctx.p("reports"), ctx.p("reports", "figures")
    if "model_selection" in ctx.state:
        figs += RP.fig_model_comparison(ctx.state["model_selection"]["table"], fd)
        RP.table_models(ctx.state["model_selection"]["table"], os.path.join(d, "table_models_dev.csv"))
    if "dev_tables" in ctx.state:
        figs += RP.fig_conditions(ctx.state["dev_tables"]["conditions"], fd, "fig8_conditions_dev", "development")
        figs += RP.fig_rules_r(ctx.state["dev_tables"]["r"], fd)
        RP.table_conditions(ctx.state["dev_tables"]["conditions"], os.path.join(d, "table_conditions_dev.csv"))
    if "final_results" in ctx.state:
        figs += RP.fig_conditions({c: v["correction"] | {"ci": v["ci"]} for c, v in
                                   ctx.state["final_results"]["conditions"].items()}, fd, "fig8_conditions_final",
                                  "held-out final")
        RP.table_conditions({c: v["correction"] for c, v in ctx.state["final_results"]["conditions"].items()},
                            os.path.join(d, "table_conditions_final.csv"))
        RP.table_paired(ctx.state["final_results"]["paired_final"], os.path.join(d, "table_paired_final.csv"))
    files = {}
    for dp, _, fs in os.walk(d):
        for f in fs:
            lp = os.path.join(dp, f)
            files[f"{C.DRIVE['reports']}/{os.path.relpath(lp, d).replace(os.sep, '/')}"] = lp
    if not files:
        raise GateClosed("nothing to report yet")
    fp = C.fingerprint({rel: C.sha256_file(lp) for rel, lp in files.items()})[:16]
    ctx.stages.publish("reports", fp, files, summary={"n_files": len(files)})
    ctx.log(f"{len(files)} report files ({len(figs)} figure files) published to MyDrive/MOZHI/{C.DRIVE['reports']}")
    return sorted(files)


def s21_verify(ctx):
    out = {}
    for e in ctx.store.listdir(C.DRIVE["manifests"]):
        stage = e.name[:-5] if e.name.endswith(".json") else e.name
        man = ctx.stages.remote_manifest(stage)
        ok, why = ctx.stages.check(stage, man.get("fingerprint", ""))
        out[stage] = {"ok": ok, "why": why, "files": len(man.get("files", {})), "created": man.get("created_utc")}
    bad = {k: v for k, v in out.items() if not v["ok"]}
    _write_json(ctx.p("reports", "backup_verification.json"), out)
    ctx.log(f"{len(out)} Phase 8 stages on Drive; {len(out) - len(bad)} verified (size + MD5)" +
            (f"; FAILED: {bad}" if bad else ""))
    return out


# ------------------------------------------------------------------------------------------- §20 demo
def demo_services(ctx, mozhi6_infer):
    """Load everything the interactive path needs (classifier, E5-base, frozen retriever, the frozen LLM)."""
    from . import nodes as N
    _need(ctx, "final_cfg", "chroma", "lexicon")
    cfg = ctx.state["final_cfg"]
    exp = ctx.p("models", "classifier_export_v2")
    if not os.path.exists(os.path.join(exp, "mozhi_classifier.json")):
        ctx.store.download_tree(RC.DRIVE["classifier_export"], exp)
    clf = CP.adapt_infer(mozhi6_infer).MozhiBertClassifier(exp, device="cpu")
    spec = RC.MODELS[C.RAG_MODEL_KEY]
    mdir, _ = (ctx.embed_model_dir or (lambda c, s: EM.download_model(s, c.p("hf_cache"), c.approvals.download_models,
                                                                        log=c.log)))(ctx, spec)
    emb = (ctx.embedder_factory or (lambda s, d: EM.HFEmbedder(s, d, "cpu", ctx.log)))(spec, mdir).load()
    ret = RT.Retriever(ctx.state["kb"], RT.ChromaBackend(ctx.state["chroma"]))
    be = ctx.models.get(cfg["model"])
    return N.Services(classifier=clf, embedder=emb, retriever=ret, retrieval_config=ctx.state["rag_configs"]["label_boosted"],
                      kb=ctx.state["kb"], backend=be, r=cfg["r"], lexicon=ctx.state["lexicon"],
                      guided=ctx.backend_name in ("vllm", "mock"),
                      info={"llm_config": cfg["fingerprint"], "model": cfg["model"]})
