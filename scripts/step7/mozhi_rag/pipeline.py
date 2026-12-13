"""Stage functions behind rag.ipynb (one per notebook section), sharing a Ctx.

Every stage:
  * computes a fingerprint of everything that determines its output;
  * re-uses a COMPLETE stage on central storage (manifest + size + MD5 of every file) instead of recomputing it;
  * otherwise computes locally (runtime disk, never OneDrive), publishes with verification, manifest last;
  * stops with a clear message at a gate (approvals) instead of doing something irreversible.
The embedder / model-download / tokenizer factories can be replaced by mocks, so the whole flow is testable offline.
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

from . import artifacts as A
from . import chunking as CH
from . import classifier_bridge as CB
from . import config as C
from . import embeddings as EM
from . import eval_queries as EQ
from . import evaluation as EV
from . import knowledge_loader as KL
from . import retriever as RT

TOKENIZER_PATTERNS = ["tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "sentencepiece.bpe.model",
                      "config.json", "sentence_bert_config.json"]
RAG_EVAL_FILES = ["queries_all_draft.jsonl", "annotation_review.csv", "annotation_guidelines.md",
                  "leakage_report.csv", "build_summary.json"]
FROZEN_FILES = ["queries_dev.jsonl", "queries_final.jsonl", "checksums.json"]


class GateClosed(RuntimeError):
    """A required approval or an earlier stage is missing: the section stops here on purpose."""


@dataclass
class Ctx:
    platform: str
    store: object
    local: str
    session: str
    approvals: C.Approvals = field(default_factory=C.Approvals)
    lease: object = None
    device: str | None = None
    log: object = print
    embedder_factory: object = None      # (spec, model_dir) -> embedder with load/encode/encode_timed/close
    model_dir_factory: object = None     # (ctx, spec) -> (model_dir, info)
    tokenizer_factory: object = None     # (ctx, spec) -> tokenizer
    state: dict = field(default_factory=dict)

    def __post_init__(self):
        C.assert_not_onedrive(self.local)
        for d in C.LOCAL_SUBDIRS:
            os.makedirs(os.path.join(self.local, d), exist_ok=True)
        self.stages = A.Stages(self.store, self.local, self.lease, log=self.log)
        self.embedder_factory = self.embedder_factory or (lambda spec, d: EM.HFEmbedder(spec, d, self.device, self.log))
        self.model_dir_factory = self.model_dir_factory or _default_model_dir
        self.tokenizer_factory = self.tokenizer_factory or _default_tokenizer

    def p(self, *parts):
        return os.path.join(self.local, *parts)


# ------------------------------------------------------------------------------------------------ helpers
def _default_model_dir(ctx, spec):
    return EM.download_model(spec, ctx.p("hf_cache"), ctx.approvals.download_models, log=ctx.log)


def _default_tokenizer(ctx, spec):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer
    kw = dict(revision=spec.revision, cache_dir=ctx.p("hf_cache"), allow_patterns=TOKENIZER_PATTERNS)
    try:
        path = snapshot_download(spec.hf_id, local_files_only=True, **kw)
        AutoTokenizer.from_pretrained(path)
    except Exception:  # noqa: BLE001 - not cached yet
        if not ctx.approvals.download_models:
            raise GateClosed(f"tokenizer of {spec.hf_id} is not cached; set APPROVE_MODEL_DOWNLOADS = True") from None
        path = snapshot_download(spec.hf_id, **kw)       # same cache folder the full model download re-uses
    return AutoTokenizer.from_pretrained(path)


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=_json_default)
    os.replace(path + ".tmp", path)
    return path


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, collections.Counter):
        return {str(k): v for k, v in sorted(o.items())}
    return str(o)


def _need(ctx, *keys):
    miss = [k for k in keys if k not in ctx.state]
    if miss:
        raise GateClosed(f"run the earlier sections first (missing: {', '.join(miss)})")


def _fetch(ctx, rel, local_path, expected_sha=None):
    if expected_sha and os.path.exists(local_path) and C.sha256_file(local_path) == expected_sha:
        return local_path
    if ctx.store.stat(rel) is None:
        raise FileNotFoundError(f"MyDrive/MOZHI/{rel} not found: upload it first")
    ctx.store.download(rel, local_path)
    if expected_sha and C.sha256_file(local_path) != expected_sha:
        os.remove(local_path)
        raise RuntimeError(f"checksum mismatch for {rel}: re-upload the file unchanged")
    return local_path


def heartbeat(ctx):
    if ctx.lease:
        ctx.lease.heartbeat()


# ------------------------------------------------------------------------------------------ §6 knowledge base
def s06_knowledge_base(ctx):
    for name in (C.KB_MD, C.KB_CSV):
        _fetch(ctx, f"{C.DRIVE['kb']}/{name}", ctx.p("kb", name), C.KB_SHA256[name])
    kb = KL.load_kb(ctx.p("kb"), C.KB_SHA256, log=ctx.log)
    rep = KL.validate_kb(kb)
    ctx.state["kb"] = kb
    _write_json(ctx.p("reports", "kb_validation.json"), rep)
    ctx.log(f"KB v{kb.version}: {len(kb.entries)} entries, {len(kb.eligible())} eligible, fingerprint "
            f"{kb.fingerprint()} | splitter {kb.splitter} | validation passed")
    return rep


# ------------------------------------------------------------------------------------------------ §7 chunking
def _chunk_spec(cfg_id):
    return next(C.MODELS[k] for k in C.MODEL_ORDER if C.MODELS[k].chunking == cfg_id)


def chunk_fingerprint(kb, cfg_id):
    spec = _chunk_spec(cfg_id)
    return C.fingerprint({"kb": kb.fingerprint(), "chunking": C.CHUNKING[cfg_id], "tokenizer": spec.hf_id,
                          "revision": spec.revision, "prefix": spec.passage_prefix, "v": "chunks-v1"})[:16]


def s07_chunking(ctx):
    _need(ctx, "kb")
    kb = ctx.state["kb"]
    ctx.state["chunks"], ctx.state["chunk_stats"] = {}, {}
    for cfg_id in sorted({s.chunking for s in C.MODELS.values()}):
        spec = _chunk_spec(cfg_id)
        fp, stage, ldir = chunk_fingerprint(kb, cfg_id), f"chunks_{cfg_id}", ctx.p("chunks", cfg_id)
        ok, why = ctx.stages.check(stage, fp)
        if ok:
            ctx.stages.restore(stage, fp, ldir)
            chunks = [CH.Chunk(**json.loads(l)) for l in open(os.path.join(ldir, "chunks.jsonl"), encoding="utf-8")]
            stats = json.load(open(os.path.join(ldir, "chunk_stats.json"), encoding="utf-8"))
            if stats["chunks_fingerprint"] != CH.chunks_fingerprint(chunks):
                raise RuntimeError(f"{stage}: restored chunks do not match their recorded fingerprint")
            ctx.log(f"[{cfg_id}] re-used {len(chunks)} chunks from Drive (stage complete)")
        else:
            ctx.log(f"[{cfg_id}] building ({why})")
            counter = CH.TokenCounter(ctx.tokenizer_factory(ctx, spec), spec.passage_prefix, spec.max_tokens, spec.key)
            chunks, stats = CH.build_chunks(kb, cfg_id, counter, log=ctx.log)
            os.makedirs(ldir, exist_ok=True)
            with open(os.path.join(ldir, "chunks.jsonl"), "w", encoding="utf-8", newline="\n") as f:
                for c in chunks:
                    f.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
            stats = json.loads(json.dumps(stats, default=_json_default))
            _write_json(os.path.join(ldir, "chunk_stats.json"), stats)
            rel = f"{C.DRIVE['chunks']}/{cfg_id}"
            ctx.stages.publish(stage, fp, {f"{rel}/chunks.jsonl": os.path.join(ldir, "chunks.jsonl"),
                                           f"{rel}/chunk_stats.json": os.path.join(ldir, "chunk_stats.json")},
                               summary={k: stats[k] for k in ("n_chunks", "n_rules", "tokens", "by_type")})
        ctx.state["chunks"][cfg_id], ctx.state["chunk_stats"][cfg_id] = chunks, stats
    return {k: {"n_chunks": v["n_chunks"], "tokens": v["tokens"], "chunks_fingerprint": v["chunks_fingerprint"]}
            for k, v in ctx.state["chunk_stats"].items()}


# ------------------------------------------------------------------------------------- §8 tokenizer validation
def s08_tokenizers(ctx, queries=None):
    _need(ctx, "chunks")
    rep = {}
    for key in C.MODEL_ORDER:
        spec = C.MODELS[key]
        tok = ctx.tokenizer_factory(ctx, spec)
        pc = CH.TokenCounter(tok, spec.passage_prefix, spec.max_tokens, key)
        qc = CH.TokenCounter(tok, spec.query_prefix, spec.max_tokens, key)
        chunks = ctx.state["chunks"][spec.chunking]
        n = [pc.passage(c.text) for c in chunks]
        mism = sum(a != c.n_tokens for a, c in zip(n, chunks))
        r = {"model": spec.hf_id, "revision": spec.revision, "chunking": spec.chunking, "limit": spec.max_tokens,
             "passage_prefix": spec.passage_prefix, "query_prefix": spec.query_prefix,
             "special_tokens": pc.special_tokens, "prefix_tokens": pc.raw(spec.passage_prefix) if spec.passage_prefix else 0,
             "chunks": len(chunks), "max_tokens": max(n), "over_limit": sum(x > spec.max_tokens for x in n),
             "count_mismatch_vs_chunking": mism, "vocab_size": getattr(tok, "vocab_size", None)}
        if queries:
            qn = [qc.passage(q["text"]) for q in queries]
            r.update(queries=len(qn), query_max_tokens=max(qn), query_over_limit=sum(x > spec.max_tokens for x in qn))
        if r["over_limit"] or r.get("query_over_limit") or mism:
            raise CH.ChunkOverflow(f"{key}: token check failed {r}")
        rep[key] = r
        ctx.log(f"[{key}] {r['chunks']} chunks, max {r['max_tokens']}/{r['limit']} tokens incl. "
                f"{r['special_tokens']} special + prefix {spec.passage_prefix!r}; counts match chunking: "
                f"{mism == 0}" + (f"; queries max {r['query_max_tokens']}" if queries else ""))
        del tok
    gc.collect()
    _write_json(ctx.p("reports", "tokenizer_validation.json"), rep)
    ctx.state["tokenizer_report"] = rep
    return rep


# ------------------------------------------------------------------------------------- queries (draft / frozen)
def load_draft_queries(ctx):
    rel = f"{C.DRIVE['rag_eval']}/queries_all_draft.jsonl"
    lp = ctx.p("rag_eval", "queries_all_draft.jsonl")
    _fetch(ctx, rel, lp)
    qs = EQ.read_jsonl(lp)
    ctx.state["draft_queries"] = qs
    ctx.state["queries_sha"] = C.fingerprint([(q["query_id"], q["text"]) for q in qs])[:16]
    return qs


# ---------------------------------------------------------------------------------------- §9-11 embeddings
def embed_fp(ctx, key):
    spec = C.MODELS[key]
    chunks = ctx.state["chunks"][spec.chunking]
    return EM.embed_fingerprint(spec, CH.chunks_fingerprint(chunks), ctx.state["kb"].fingerprint())


def qemb_fp(ctx, key):
    return C.fingerprint({"model": C.MODELS[key].to_dict(), "queries": ctx.state["queries_sha"], "v": "qemb-v1"})[:16]


def s_embed(ctx, key):
    """Chunk embeddings + query embeddings for ONE model; the model is loaded only if something must be computed."""
    _need(ctx, "kb", "chunks")
    if "draft_queries" not in ctx.state:
        load_draft_queries(ctx)
    spec = C.MODELS[key]
    chunks = ctx.state["chunks"][spec.chunking]
    efp, qfp = embed_fp(ctx, key), qemb_fp(ctx, key)
    edir, qdir = ctx.p("embeddings", key), ctx.p("embeddings", key, "queries")
    e_ok, e_why = ctx.stages.check(f"embed_{key}", efp)
    q_ok, q_why = ctx.stages.check(f"qemb_{key}", qfp)
    res = {"model": key, "embed_fingerprint": efp, "qemb_fingerprint": qfp}
    if e_ok and q_ok:
        ctx.stages.restore(f"embed_{key}", efp, edir)
        ctx.stages.restore(f"qemb_{key}", qfp, qdir)
        ctx.log(f"[{key}] embeddings re-used from Drive (both stages complete); model not loaded")
        res["status"] = "reused"
    else:
        ctx.log(f"[{key}] computing (chunks: {e_why}; queries: {q_why})")
        model_dir, info = ctx.model_dir_factory(ctx, spec)
        emb = ctx.embedder_factory(spec, model_dir).load()
        try:
            heartbeat(ctx)
            if not e_ok:
                t0 = time.time()
                E = emb.encode([c.text for c in chunks], "passage")
                secs = time.time() - t0
                man = {"model": spec.to_dict(), "dim": int(E.shape[1]), "n": len(chunks), "kb_version": C.KB_VERSION,
                       "kb_fingerprint": ctx.state["kb"].fingerprint(), "chunking": spec.chunking,
                       "chunks_fingerprint": CH.chunks_fingerprint(chunks), "embed_fingerprint": efp,
                       "seconds": round(secs, 3), "chunks_per_s": round(len(chunks) / max(secs, 1e-9), 2),
                       "model_files": info.get("files"), "model_disk_bytes": info.get("disk_bytes"),
                       "model_source": info.get("source"), "runtime": dict(emb.stats), "seed": C.SEED,
                       "code_version": C.VERSION}
                man = EM.save_embeddings(edir, chunks, E, man)
                rel = f"{C.DRIVE['embeddings']}/{key}"
                ctx.stages.publish(f"embed_{key}", efp, {f"{rel}/{n}": os.path.join(edir, n) for n in
                                                         ("embeddings.npy", "chunks.jsonl", "manifest.json")},
                                   summary={k: man[k] for k in ("dim", "n", "seconds", "chunks_per_s",
                                                                "model_disk_bytes")} | {"runtime": emb.stats})
            if not q_ok:
                qs = ctx.state["draft_queries"]
                Q, qsecs = emb.encode_timed([q["text"] for q in qs], "query")
                os.makedirs(qdir, exist_ok=True)
                np.save(os.path.join(qdir, "query_embeddings.npy"), Q.astype(np.float32))
                lat = EV.latency_summary(qsecs)
                _write_json(os.path.join(qdir, "query_index.json"), {
                    "query_ids": [q["query_id"] for q in qs], "queries_sha": ctx.state["queries_sha"],
                    "qemb_fingerprint": qfp, "latency": lat, "seconds": qsecs, "model": spec.hf_id,
                    "prefix": spec.query_prefix, "device": emb.stats.get("device"),
                    "model_disk_bytes": info.get("disk_bytes"), "runtime": dict(emb.stats)})
                rel = f"{C.DRIVE['embeddings']}/{key}/queries"
                ctx.stages.publish(f"qemb_{key}", qfp, {f"{rel}/query_embeddings.npy": os.path.join(qdir, "query_embeddings.npy"),
                                                        f"{rel}/query_index.json": os.path.join(qdir, "query_index.json")},
                                   summary={"latency": lat, "n": len(qs)})
            res["status"] = "computed"
        finally:
            emb.close()
            del emb
            gc.collect()
    loaded = EM.load_embeddings(edir, efp)
    if loaded is None:
        raise RuntimeError(f"[{key}] embeddings failed verification after {res['status']}")
    E, cdicts, man = loaded
    qi = json.load(open(os.path.join(qdir, "query_index.json"), encoding="utf-8"))
    Q = np.load(os.path.join(qdir, "query_embeddings.npy"))
    if Q.shape != (len(qi["query_ids"]), man["dim"]) or qi["queries_sha"] != ctx.state["queries_sha"]:
        raise RuntimeError(f"[{key}] query embeddings do not match the current query set")
    res.update(n_chunks=int(E.shape[0]), dim=int(E.shape[1]), query_latency=qi["latency"],
               embed_seconds=man.get("seconds"), chunks_per_s=man.get("chunks_per_s"),
               model_disk_mb=round((man.get("model_disk_bytes") or 0) / 1e6, 1),
               embeddings_mb=round(E.nbytes / 1e6, 3), runtime=man.get("runtime", {}))
    ctx.state.setdefault("emb", {})[key] = {"E": E, "chunks": cdicts, "man": man, "Q": Q,
                                           "qids": qi["query_ids"], "qindex": qi}
    _write_json(ctx.p("reports", f"embedding_{key}.json"), res)
    ctx.log(f"[{key}] {res['n_chunks']} x {res['dim']} chunk embeddings | query latency median "
            f"{qi['latency'].get('median_ms')} ms, p95 {qi['latency'].get('p95_ms')} ms")
    return res


# ------------------------------------------------------------------------------------------- §12 ChromaDB
def _chroma_inputs(ctx, key):
    kb, d = ctx.state["kb"], ctx.state["emb"][key]
    ids = [c["chunk_id"] for c in d["chunks"]]
    docs = [c["text"] for c in d["chunks"]]
    metas = [CH.chunk_metadata(CH.Chunk(**c), kb.entries[c["rule_id"]], kb, key) for c in d["chunks"]]
    return ids, docs, metas


def chroma_fp(ctx, key, metas):
    return C.fingerprint({"embed": embed_fp(ctx, key), "metadata": C.fingerprint(metas)[:16], "space": "cosine",
                          "v": "chroma-v1"})[:16]


def open_index(ctx, key):
    from . import vector_store as VS
    spec = C.MODELS[key]
    name = C.collection_name(key, spec.chunking, embed_fp(ctx, key))
    return VS.ChromaIndex(ctx.p("chroma", name), name, log=ctx.log)


def s12_chroma(ctx, key):
    from . import vector_store as VS
    _need(ctx, "emb")
    spec, d = C.MODELS[key], ctx.state["emb"][key]
    ids, docs, metas = _chroma_inputs(ctx, key)
    efp = embed_fp(ctx, key)
    cfp = chroma_fp(ctx, key, metas)
    name = C.collection_name(key, spec.chunking, efp)
    persist, stage = ctx.p("chroma", name), f"chroma_{key}"
    zrel = f"{C.DRIVE['chroma']}/{name}.zip"
    man = {"fingerprint": cfp, "dim": int(d["E"].shape[1]), "kb_version": C.KB_VERSION, "model": spec.to_dict(),
           "collection": name, "chunking": spec.chunking, "embed_fingerprint": efp, "n": len(ids),
           "code_version": C.VERSION}
    ok, why = ctx.stages.check(stage, cfp)
    if ok and not os.path.isdir(persist):
        m = ctx.stages.restore(stage, cfp, ctx.p("tmp", stage))
        rec = m["files"][zrel]
        VS.restore_zip(ctx.p("tmp", stage, rec["local_name"]), persist, rec["sha256"])
        ctx.log(f"[{name}] restored from the verified Drive backup")
    idx = VS.ChromaIndex(persist, name, log=ctx.log)
    status, rep = idx.build_or_reuse(ids, d["E"], docs, metas, man, rebuild_allowed=ctx.approvals.rebuild_collections)
    rep = idx.verify(ids, d["E"], docs, metas, query_vecs=d["Q"])
    idx.close()
    del idx
    gc.collect()
    rep.update(status=status, collection=name, fingerprint=cfp, storage_mb=round(EM.dir_size(persist) / 1e6, 3))
    if not ok:
        heartbeat(ctx)
        zdir = ctx.p("tmp", stage)
        z = VS.backup_zip(persist, os.path.join(zdir, f"{name}.zip"))
        chk = VS.verify_zip_opens(os.path.join(zdir, f"{name}.zip"), name, len(ids), scratch=ctx.p("tmp"))
        ctx.stages.publish(stage, cfp, {zrel: os.path.join(zdir, f"{name}.zip")},
                           summary={"collection": name, "count": len(ids), "zip": z, "backup_check": chk})
        n = ctx.stages.cleanup_local(stage, cfp, [os.path.join(zdir, f"{name}.zip")])
        rep.update(backup=z, backup_check=chk, local_temp_deleted=n)
    else:
        rep["backup"] = "Drive backup already complete and verified"
    _write_json(ctx.p("reports", f"chroma_{key}.json"), rep)
    ctx.log(f"[{name}] {status}; count {rep['count']}; self-retrieval {rep['self_retrieval_top1']}; HNSW vs exact "
            f"overlap {rep['bruteforce_agreement']['mean_overlap']} on {rep['bruteforce_agreement']['queries']} queries")
    return rep


# ----------------------------------------------------------------------------------------- retrieval helpers
def exact_retriever(ctx, key):
    kb, d = ctx.state["kb"], ctx.state["emb"][key]
    labs = [kb.entries[c["rule_id"]].labels for c in d["chunks"]]
    be = RT.ExactBackend([c["chunk_id"] for c in d["chunks"]], [c["rule_id"] for c in d["chunks"]], d["E"], labs,
                         [c["chunk_type"] for c in d["chunks"]])
    return RT.Retriever(kb, be)


def qvecs(ctx, key):
    d = ctx.state["emb"][key]
    return {qid: d["Q"][i] for i, qid in enumerate(d["qids"])}


def s13_semantic(ctx, n_show=3):
    _need(ctx, "emb", "draft_queries")
    qs = ctx.state["draft_queries"]
    show = [q for q in qs if q["split"] == "dev" and q["query_type"] in ("single", "context_dependent")][:n_show]
    rep = {}
    for key in [k for k in C.MODEL_ORDER if k in ctx.state["emb"]]:
        r = exact_retriever(ctx, key)
        qv = qvecs(ctx, key)
        cfg = C.RetrievalConfig(mode="semantic")
        idx = open_index(ctx, key)
        Q = np.stack([qv[q["query_id"]] for q in qs])
        d = ctx.state["emb"][key]
        agree = idx.agreement(Q, [c["chunk_id"] for c in d["chunks"]], d["E"], k=10)
        chroma = RT.Retriever(ctx.state["kb"], RT.ChromaBackend(idx))
        same = sum(r.retrieve(qv[q["query_id"]], cfg).top(10) == chroma.retrieve(qv[q["query_id"]], cfg).top(10)
                   for q in qs)
        idx.close()
        rep[key] = {"chunk_level_overlap@10": agree, "rule_top10_identical_exact_vs_chroma": f"{same}/{len(qs)}"}
        ctx.log(f"[{key}] semantic retrieval: Chroma vs exact chunk overlap@10 {agree['mean_overlap']}; identical "
                f"rule top-10 for {same}/{len(qs)} queries")
        for q in show:
            res = r.retrieve(qv[q["query_id"]], cfg)
            ctx.log(f"   {q['query_id']} {q['text'][:50]} -> " + ", ".join(
                f"{h.rule_id}({h.semantic:.3f})" for h in res.ranked[:5]))
    _write_json(ctx.p("reports", "semantic_retrieval_check.json"), rep)
    return rep


# ------------------------------------------------------------------------------------- §14 query preparation
def s14_queries(ctx):
    _need(ctx, "kb")
    for n in RAG_EVAL_FILES:
        _fetch(ctx, f"{C.DRIVE['rag_eval']}/{n}", ctx.p("rag_eval", n))
    qs = load_draft_queries(ctx)
    summ = json.load(open(ctx.p("rag_eval", "build_summary.json"), encoding="utf-8"))
    ids = [q["query_id"] for q in qs]
    problems = []
    if len(set(ids)) != len(ids):
        problems.append("duplicate query IDs")
    if summ.get("source_files", {}).get("test_split_read") is not False:
        problems.append("build summary does not confirm that the test split was not read")
    groups = collections.defaultdict(set)
    for q in qs:
        groups[q["group_id"]].add(q["split"])
    if any(len(v) > 1 for v in groups.values()):
        problems.append("a group is in both splits")
    eligible = {e.rule_id for e in ctx.state["kb"].eligible()}
    bad = sorted({r for q in qs for r in q.get("relevance", {}) if r not in eligible})
    if bad:
        problems.append(f"relevance uses ineligible rules {bad}")
    with open(ctx.p("rag_eval", "leakage_report.csv"), encoding="utf-8-sig") as f:
        leak = list(csv.DictReader(f))
    hard = [r for r in leak if r["flag"] in ("exact", "contains_kb_phrase") and r["source"].startswith("constructed")]
    if hard:
        problems.append(f"{len(hard)} constructed queries overlap KB examples")
    if problems:
        raise RuntimeError("evaluation query checks failed: " + "; ".join(problems))
    by = collections.Counter((q["query_type"], q["split"]) for q in qs)
    rep = {"n": len(qs), "queries_sha": ctx.state["queries_sha"], "by_type_split": {f"{a}/{b}": n for (a, b), n in
                                                                                   sorted(by.items())},
           "groups": len(groups), "leakage_flags": collections.Counter(r["flag"] for r in leak if r["flag"]),
           "draft_fingerprint": summ.get("draft_fingerprint"), "status": summ.get("status")}
    for key, d in ctx.state.get("emb", {}).items():
        if d["qids"] != ids:
            raise RuntimeError(f"[{key}] query embeddings were made for a different query set: re-run its section")
    _write_json(ctx.p("reports", "eval_queries_check.json"), rep)
    ctx.log(f"{len(qs)} draft queries ({rep['by_type_split']}); {len(groups)} groups; checks passed; "
            f"annotations: {summ.get('status')}")
    return rep


# --------------------------------------------------------------------------------- §15 annotation review gate
def s15_annotations(ctx):
    _need(ctx, "kb", "draft_queries")
    rel = C.DRIVE["rag_eval"]
    if ctx.store.stat(f"{rel}/checksums.json") is not None:
        for n in FROZEN_FILES:
            _fetch(ctx, f"{rel}/{n}", ctx.p("rag_eval", n))
        dev, fin, ck = EQ.load_frozen(ctx.p("rag_eval"))
        ctx.state.update(dev=dev, final=fin, frozen=ck)
        ctx.log(f"evaluation set FROZEN ({ck['fingerprint']}): {len(dev)} dev, {len(fin)} final; review {ck['review']}")
        return {"status": "frozen", **ck}
    _fetch(ctx, f"{rel}/annotation_review.csv", ctx.p("rag_eval", "annotation_review.csv"))
    with open(ctx.p("rag_eval", "annotation_review.csv"), encoding="utf-8-sig") as f:
        st = collections.Counter((r.get("review_status") or "").strip().lower() or "blank" for r in csv.DictReader(f))
    ctx.log(f"annotation review status: {dict(st)}")
    if not ctx.approvals.annotations_approved:
        raise GateClosed("annotations are not approved yet: review annotation_review.csv (see "
                         "annotation_guidelines.md), upload it to MyDrive/MOZHI/data/rag_eval/v1/, then set "
                         "APPROVE_ANNOTATIONS = True and re-run this section. Sections 18-22 need the frozen set.")
    queries, stats = EQ.apply_review(ctx.state["draft_queries"], ctx.p("rag_eval", "annotation_review.csv"),
                                     {e.rule_id for e in ctx.state["kb"].eligible()})
    ck = EQ.freeze(queries, ctx.p("rag_eval"), stats, note=f"frozen by {ctx.session}")
    for n in FROZEN_FILES[:2] + FROZEN_FILES[2:]:     # checksums.json last
        ctx.store.upload(ctx.p("rag_eval", n), f"{rel}/{n}", skip_if_same=False)
    dev, fin, ck = EQ.load_frozen(ctx.p("rag_eval"))
    ctx.state.update(dev=dev, final=fin, frozen=ck)
    ctx.log(f"evaluation set frozen and uploaded: {len(dev)} dev, {len(fin)} final ({ck['fingerprint']})")
    return {"status": "frozen_now", **ck}


# --------------------------------------------------------------------------------------- §16 classifier
def s16_classifier(ctx, mozhi6_infer):
    _need(ctx, "draft_queries")
    exp_local = ctx.p("models", "classifier_export_v2")
    if not os.path.exists(os.path.join(exp_local, "mozhi_classifier.json")):
        ctx.store.download_tree(C.DRIVE["classifier_export"], exp_local)
    efp = CB.export_fingerprint(exp_local)
    fp = CB.predictions_fingerprint(efp["fingerprint"], ctx.state["queries_sha"])
    stage, ldir = "classifier_preds", ctx.p("eval", "classifier")
    ok, why = ctx.stages.check(stage, fp)
    path = os.path.join(ldir, "predictions.json")
    if ok:
        ctx.stages.restore(stage, fp, ldir)
        ctx.log("classifier predictions re-used from Drive (stage complete); classifier not loaded")
    else:
        ctx.log(f"classifier inference on CPU ({why})")
        qs = [{"query_id": q["query_id"], "text": q["text"]} for q in ctx.state["draft_queries"]]
        pred = CB.predict_queries(exp_local, qs, mozhi6_infer, device="cpu", log=ctx.log)
        os.makedirs(ldir, exist_ok=True)
        CB.save_predictions(path, pred, fp)
        ctx.stages.publish(stage, fp, {f"{C.DRIVE['eval']}/classifier/predictions.json": path},
                           summary=pred["meta"])
        gc.collect()
    pred = CB.load_predictions(path, fp)
    if pred is None:
        raise RuntimeError("classifier predictions failed verification")
    ctx.state["preds"] = {r["query_id"]: r for r in pred["records"]}
    ctx.state["preds_meta"] = pred["meta"] | {"fingerprint": fp}
    st = collections.Counter(r["error_detection_status"] for r in pred["records"])
    ctx.log(f"predictions for {len(pred['records'])} queries | statuses {dict(st)} | export "
            f"{efp['exp_id']} thresholds {efp['threshold_source']}")
    return ctx.state["preds_meta"]


# --------------------------------------------------------------------------- §17 classification-aware demo
def s17_demo(ctx, key="e5_small", n=4, k=5):
    _need(ctx, "emb", "preds", "draft_queries")
    r, qv = exact_retriever(ctx, key), qvecs(ctx, key)
    qs = [q for q in ctx.state["draft_queries"] if q["split"] == "dev"]
    pick = []
    for t in ("single", "multi", "out_of_label", "error_free"):
        pick += [q for q in qs if q["query_type"] == t][:1]
    out = []
    for q in pick[:n]:
        pred = ctx.state["preds"][q["query_id"]]
        ctx.log(f"\n{q['query_id']} [{q['query_type']}] {q['text']}\n   classifier: {pred['predicted_labels']} "
                f"({pred['error_detection_status']})")
        for mode in C.MODES:
            res = r.retrieve(qv[q["query_id"]], C.RetrievalConfig(mode=mode), pred=pred,
                             gold_labels=q["expected_labels"])
            ctx.log(f"   {mode:15s} {res.status:20s} " + ", ".join(res.top(k)))
        ev = RT.build_evidence(r.retrieve(qv[q["query_id"]], C.RetrievalConfig(mode="label_boosted"), pred=pred),
                               ctx.state["kb"], q["text"], pred, k, model_key=key)
        out.append(ev)
    p = _write_json(ctx.p("eval", f"evidence_examples_{key}.json"), out)
    ctx.log(f"\nevidence packages (schema {out[0]['schema'] if out else '-'}) written to {p}")
    return out


# --------------------------------------------------------------------------------------- §18 dev evaluation
FILTERED_GRID = {"lam": [0.0], "lam_cross": [0.0], "uncertain_factor": [0.5, 1.0], "taxonomy": ["exclude", "0.05", "0.0"],
                 "n_candidates": [20, 40, 80], "m_per_label": [0]}
SEMANTIC_GRID = {"lam": [0.0], "lam_cross": [0.0], "uncertain_factor": [1.0], "taxonomy": ["exclude", "0.05", "0.0"],
                 "n_candidates": [20, 40, 80], "m_per_label": [0]}


def dev_fp(ctx, key):
    return C.fingerprint({"frozen": ctx.state["frozen"]["fingerprint"], "embed": embed_fp(ctx, key),
                          "qemb": qemb_fp(ctx, key), "preds": ctx.state["preds_meta"]["fingerprint"],
                          "grid": C.TUNING_GRID, "fgrid": FILTERED_GRID, "sgrid": SEMANTIC_GRID, "k_cov": EV.K_COVERAGE,
                          "k": C.K_VALUES, "metric": C.PRIMARY_METRIC, "v": C.VERSION})[:16]


def _strip_cfg(cfg: dict, mode: str) -> C.RetrievalConfig:
    return C.RetrievalConfig(**(cfg | {"mode": mode}))


def s18_dev(ctx, key):
    _need(ctx, "emb", "preds", "frozen")
    fp, stage, ldir = dev_fp(ctx, key), f"dev_eval_{key}", ctx.p("eval", "dev", key)
    ok, why = ctx.stages.check(stage, fp)
    if ok:
        ctx.stages.restore(stage, fp, ldir)
        res = json.load(open(os.path.join(ldir, "dev_summary.json"), encoding="utf-8"))
        ctx.log(f"[{key}] development results re-used (stage complete)")
    else:
        heartbeat(ctx)
        kb, dev = ctx.state["kb"], ctx.state["dev"]
        r, qv, preds = exact_retriever(ctx, key), qvecs(ctx, key), ctx.state["preds"]
        best, tables = {}, {}
        for mode, grid in (("label_boosted", C.TUNING_GRID), ("semantic", SEMANTIC_GRID),
                           ("label_filtered", FILTERED_GRID)):
            b, t = EV.tune_on_dev(r, dev, qv, preds, kb, mode=mode, grid=grid, log=ctx.log)
            best[mode], tables[mode] = b["config"], t
        best["oracle_boosted"] = best["label_boosted"] | {"mode": "oracle_boosted"}   # reference: not tuned on gold
        rows = []
        for mode in C.MODES:
            rows += EV.run_queries(r, dev, qv, preds, _strip_cfg(best[mode], mode), kb)
        for row in rows:
            row["model"] = key
        by_k = {k: EV._mean([x.get(f"hit_lenient@{k}") for x in rows if x["mode"] == "label_boosted" and x.get("scored")])
                for k in C.K_VALUES}
        k_sel = EV.select_k(by_k)
        # production backend check: ChromaDB with the tuned label_boosted configuration
        idx = open_index(ctx, key)
        ch = RT.Retriever(kb, RT.ChromaBackend(idx))
        cfgb = _strip_cfg(best["label_boosted"], "label_boosted")
        same = sum(ch.retrieve(qv[q["query_id"]], cfgb, pred=preds[q["query_id"]]).top(10) ==
                   r.retrieve(qv[q["query_id"]], cfgb, pred=preds[q["query_id"]]).top(10) for q in dev)
        idx.close()
        modes_summary = EV.summarize(rows, by=["mode"], n_boot=1000)
        res = {"model": key, "best_configs": best, "k_selected": k_sel, "hit_lenient_by_k": by_k,
               "k_rule": f"smallest K with dev Hit@K >= {EV.K_COVERAGE} x Hit@{max(C.K_VALUES)} (label_boosted)",
               "summary_by_mode": modes_summary,
               "summary_by_mode_type": EV.summarize(rows, by=["mode", "query_type"], n_boot=1000,
                                                    metrics=[C.PRIMARY_METRIC, "hit_lenient@5", "ndcg@5"]),
               "error_free": {m: EV.error_free_summary([x for x in rows if x["mode"] == m]) for m in C.MODES},
               "false_alarm_valid_alternative": {m: EV._mean([1 - x["flag_no_error"] for x in rows
                                                             if x["mode"] == m and x["query_type"] == "valid_alternative"])
                                                 for m in C.MODES},
               "retrieval_latency": {m: EV.latency_summary([x["seconds"] for x in rows if x["mode"] == m])
                                     for m in C.MODES},
               "chroma_vs_exact_identical_top10": f"{same}/{len(dev)}", "n_dev": len(dev), "fingerprint": fp,
               "note": "development queries only; configurations and K were selected here"}
        os.makedirs(ldir, exist_ok=True)
        from . import report as RP
        RP.write_csv(rows, os.path.join(ldir, "dev_rows.csv"))
        for mode, t in tables.items():
            RP.write_csv([{**x["config"], "fingerprint": x["fingerprint"], C.PRIMARY_METRIC: x[C.PRIMARY_METRIC],
                           "hit_lenient@5": x["hit_lenient@5"], "ndcg@5": x["ndcg@5"]} for x in t],
                         os.path.join(ldir, f"tuning_{mode}.csv"))
        _write_json(os.path.join(ldir, "dev_summary.json"), res)
        files = {f"{C.DRIVE['eval']}/dev/{key}/{n}": os.path.join(ldir, n) for n in os.listdir(ldir)}
        ctx.stages.publish(stage, fp, files, summary={"k_selected": k_sel, "best_label_boosted": best["label_boosted"]})
    ctx.state.setdefault("dev_results", {})[key] = res
    with open(os.path.join(ldir, "dev_rows.csv"), encoding="utf-8-sig") as f:
        ctx.state.setdefault("dev_rows", {})[key] = list(csv.DictReader(f))
    m = {r_["mode"]: r_ for r_ in res["summary_by_mode"] if r_["metric"] == C.PRIMARY_METRIC}
    ctx.log(f"[{key}] dev {C.PRIMARY_METRIC}: " + ", ".join(f"{k_} {m[k_]['mean']:.3f}" for k_ in C.MODES if k_ in m)
            + f" | K = {res['k_selected']} | Chroma = exact for {res['chroma_vs_exact_identical_top10']}")
    return res


def _rows_float(rows):
    out = []
    for r in rows:
        d = {}
        for k, v in r.items():
            if k in ("query_id", "query_type", "source", "group", "split", "mode", "status", "top10", "model"):
                d[k] = v
            elif k == "scored":
                d[k] = v in (True, "True", "true", "1")
            else:
                try:
                    d[k] = float(v) if v != "" else float("nan")
                except (TypeError, ValueError):
                    d[k] = v
        out.append(d)
    return out


# ------------------------------------------------------------------------------------ §19 model comparison
def resources(ctx, key):
    e = json.load(open(ctx.p("reports", f"embedding_{key}.json"), encoding="utf-8"))
    ch = ctx.p("reports", f"chroma_{key}.json")
    c = json.load(open(ch, encoding="utf-8")) if os.path.exists(ch) else {}
    rt = e.get("runtime", {})
    return {"model": key, "hf_id": C.MODELS[key].hf_id, "dim": e["dim"], "n_chunks": e["n_chunks"],
            "query_embed_median_ms": e["query_latency"].get("median_ms"), "query_ms_median": e["query_latency"].get("median_ms"),
            "query_embed_p95_ms": e["query_latency"].get("p95_ms"), "embed_seconds": e.get("embed_seconds"),
            "embed_chunks_per_s": e.get("chunks_per_s"), "model_disk_mb": e.get("model_disk_mb"),
            "model_mb": e.get("model_disk_mb"), "embeddings_mb": e.get("embeddings_mb"),
            "chroma_storage_mb": c.get("storage_mb"), "rss_after_load_mb": rt.get("rss_after_load_mb"),
            "load_seconds": rt.get("load_seconds"), "device": rt.get("device"), "n_parameters": rt.get("n_parameters")}


def s19_models(ctx):
    _need(ctx, "dev_results")
    keys = [k for k in C.MODEL_ORDER if k in ctx.state["dev_results"]]
    if len(keys) < len(C.MODEL_ORDER):
        ctx.log(f"note: development results for {keys} only")
    res_ = {k: resources(ctx, k) for k in keys}
    dev = {}
    table = []
    metrics = [C.PRIMARY_METRIC, "mrr_strict", "hit_lenient@1", "hit_lenient@5", "p_lenient@5", "r_lenient@5",
               "ndcg@5", "catrel@5"]
    for k in keys:
        rows = [r for r in ctx.state["dev_results"][k]["summary_by_mode"] if r["mode"] == "label_boosted"]
        d = {"model": k}
        for r in rows:
            if r["metric"] in metrics:
                d[r["metric"]], d[r["metric"] + "_lo"], d[r["metric"] + "_hi"] = r["mean"], r["ci_low"], r["ci_high"]
        dev[k] = d[C.PRIMARY_METRIC]
        table.append(d | res_[k])
    sel = EV.select_model(dev, res_)
    pairs = {}
    rows_all = {k: _rows_float(ctx.state["dev_rows"][k]) for k in keys}
    for k in keys:
        if k != sel["selected"]:
            a = [r for r in rows_all[k] if r["mode"] == "label_boosted"]
            b = [r for r in rows_all[sel["selected"]] if r["mode"] == "label_boosted"]
            pairs[f"{sel['selected']} - {k}"] = EV.paired_compare(a, b, C.PRIMARY_METRIC, n_boot=2000, n_perm=2000)
    out = {"selection": sel, "table": table, "paired_dev": pairs,
           "note": "selected on development queries with the pre-registered rule; final queries not used"}
    _write_json(ctx.p("reports", "model_selection.json"), out)
    from . import report as RP
    RP.write_csv(table, ctx.p("reports", "table_model_comparison_dev.csv"))
    figs = RP.fig_model_comparison(table, [C.PRIMARY_METRIC, "hit_lenient@1", "hit_lenient@5", "ndcg@5", "catrel@5"],
                                   ctx.p("reports", "figures"), name="fig7_model_comparison_dev")
    figs += RP.fig_efficiency(table, ctx.p("reports", "figures"))
    ctx.state["model_selection"] = out
    ctx.log(f"selected model: {sel['selected']} (rule: {sel['rule']}; candidates {sel['candidates']}; dev "
            f"{C.PRIMARY_METRIC} {', '.join(f'{k} {v:.3f}' for k, v in dev.items())})")
    return out


# -------------------------------------------------------------------------------- §20 strategy comparison
def s20_strategies(ctx):
    _need(ctx, "model_selection")
    key = ctx.state["model_selection"]["selection"]["selected"]
    rows = _rows_float(ctx.state["dev_rows"][key])
    by = {m: [r for r in rows if r["mode"] == m] for m in C.MODES}
    comps = {}
    for a, b in (("semantic", "label_boosted"), ("semantic", "label_filtered"), ("label_filtered", "label_boosted"),
                 ("label_boosted", "oracle_boosted")):
        comps[f"{b} - {a}"] = EV.paired_compare(by[a], by[b], C.PRIMARY_METRIC, n_boot=2000, n_perm=2000)
    summ = ctx.state["dev_results"][key]["summary_by_mode_type"]
    from . import report as RP
    piv = []
    for r in summ:
        if r["metric"] == C.PRIMARY_METRIC:
            piv.append({"mode": r["mode"], "query_type": r["query_type"], C.PRIMARY_METRIC: r["mean"],
                        C.PRIMARY_METRIC + "_lo": r["ci_low"], C.PRIMARY_METRIC + "_hi": r["ci_high"], "n": r["n"]})
    RP.write_csv(piv, ctx.p("reports", "table_strategy_by_type_dev.csv"))
    RP.fig_strategy_by_type(piv, C.PRIMARY_METRIC, ctx.p("reports", "figures"), name="fig7_strategy_by_type_dev")
    hk = []
    for m in C.MODES:
        d = {"mode": m}
        for k in C.K_VALUES:
            d[f"hit_lenient@{k}"] = EV._mean([r.get(f"hit_lenient@{k}") for r in by[m] if r.get("scored")])
        hk.append(d)
    RP.fig_hit_at_k(hk, ctx.p("reports", "figures"), name="fig7_hit_at_k_dev")
    overall = {m: EV._mean([r.get(C.PRIMARY_METRIC) for r in by[m] if r.get("scored")]) for m in C.MODES}
    oracle_top = all(overall["oracle_boosted"] >= v for m, v in overall.items())
    out = {"model": key, "overall_dev": overall, "paired_dev": comps, "hit_at_k_dev": hk,
           "oracle_is_highest_on_dev": oracle_top,
           "oracle_wording": ("oracle labels gave the highest development score in this run" if oracle_top else
                              "oracle labels did NOT give the highest development score: do not call it an upper bound")}
    _write_json(ctx.p("reports", "strategy_comparison_dev.json"), out)
    ctx.state["strategy"] = out
    ctx.log(f"[{key}] dev {C.PRIMARY_METRIC} by mode: " + ", ".join(f"{m} {v:.3f}" for m, v in overall.items()))
    for n, c in comps.items():
        if c.get("n"):
            ctx.log(f"   {n}: {c['diff_mean']:+.3f} (95% CI [{c['ci'][0]:+.3f}, {c['ci'][1]:+.3f}], "
                    f"permutation p = {c['p_value']:.3f}, {c['n']} queries / {c['groups']} groups)")
    ctx.log("   " + out["oracle_wording"])
    return out


# ---------------------------------------------------------------------------------- §21 final configuration
def s21_freeze_config(ctx):
    _need(ctx, "model_selection", "frozen")
    sel = ctx.state["model_selection"]["selection"]["selected"]
    dv = ctx.state["dev_results"]
    cfg = {"selected_model": sel, "hf_id": C.MODELS[sel].hf_id, "revision": C.MODELS[sel].revision,
           "chunking": C.MODELS[sel].chunking, "collection": C.collection_name(sel, C.MODELS[sel].chunking,
                                                                               embed_fp(ctx, sel)),
           "production_mode": "label_boosted",
           "production_config": dv[sel]["best_configs"]["label_boosted"] | {"k": dv[sel]["k_selected"]},
           "per_model_configs": {k: {m: v["best_configs"][m] for m in C.MODES} | {"k": v["k_selected"]}
                                 for k, v in dv.items()},
           "fingerprints": {"kb": ctx.state["kb"].fingerprint(), "eval_set": ctx.state["frozen"]["fingerprint"],
                            "classifier_predictions": ctx.state["preds_meta"]["fingerprint"],
                            **{f"embed_{k}": embed_fp(ctx, k) for k in dv}, **{f"dev_{k}": dev_fp(ctx, k) for k in dv}},
           "selection_rule": ctx.state["model_selection"]["selection"]["rule"], "code_version": C.VERSION,
           "seed": C.SEED}
    fp = C.fingerprint(cfg)[:16]
    rel = f"{C.DRIVE['eval']}/final_config.json"
    cur = ctx.store.read_json(rel)
    if cur and cur.get("fingerprint") != fp:
        raise GateClosed(f"a different final configuration is already frozen ({cur.get('fingerprint')}); the final "
                         f"evaluation must use it. Changing it requires a new evaluation set version.")
    cfg.update(fingerprint=fp, frozen_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) if not cur else
               cur["frozen_utc"])
    p = _write_json(ctx.p("eval", "final_config.json"), cfg)
    if not cur:
        ctx.stages.publish("final_config", fp, {rel: p}, summary={"selected_model": sel})
    ctx.state["final_config"] = cfg
    ctx.log(f"final configuration frozen ({fp}): {sel}, {cfg['production_mode']} {cfg['production_config']}")
    return cfg


# ---------------------------------------------------------------------------------------- §22 final evaluation
def s22_final(ctx):
    _need(ctx, "final_config", "frozen", "preds")
    cfg = ctx.state["final_config"]
    fp = C.fingerprint({"final_config": cfg["fingerprint"], "v": C.VERSION})[:16]
    stage, ldir = "final_eval", ctx.p("eval", "final")
    ok, why = ctx.stages.check(stage, fp)
    if ok:
        ctx.stages.restore(stage, fp, ldir)
        res = json.load(open(os.path.join(ldir, "final_summary.json"), encoding="utf-8"))
        ctx.log("final evaluation already completed: results restored, NOT re-run")
        ctx.state["final_results"] = res
        return res
    if not ctx.approvals.final_evaluation:
        raise GateClosed("final evaluation needs explicit approval: set APPROVE_FINAL_EVALUATION = True in section 1 "
                         "after the evaluation set and the final configuration are frozen. It runs once.")
    missing = [k for k in cfg["per_model_configs"] if k not in ctx.state.get("emb", {})]
    if missing:
        raise GateClosed(f"embeddings for {missing} are not loaded: re-run sections 9-11 (they restore from Drive)")
    heartbeat(ctx)
    kb, fin, preds = ctx.state["kb"], ctx.state["final"], ctx.state["preds"]
    if any(q["split"] != "final" for q in fin):
        raise RuntimeError("final set contains non-final queries")
    rows, evid = [], []
    for key, mcfg in cfg["per_model_configs"].items():
        r, qv = exact_retriever(ctx, key), qvecs(ctx, key)
        for mode in C.MODES:
            for row in EV.run_queries(r, fin, qv, preds, _strip_cfg(mcfg[mode], mode), kb):
                rows.append(row | {"model": key, "backend": "exact"})
    sel = cfg["selected_model"]
    idx = open_index(ctx, sel)
    ch, qv = RT.Retriever(kb, RT.ChromaBackend(idx)), qvecs(ctx, sel)
    pc = C.RetrievalConfig(**(cfg["production_config"] | {"mode": "label_boosted"}))
    for q in fin:
        res = ch.retrieve(qv[q["query_id"]], pc, pred=preds[q["query_id"]])
        rows.append(EV.query_row(q, res, kb) | {"model": sel, "backend": "chroma"})
        evid.append(RT.build_evidence(res, kb, q["text"], preds[q["query_id"]], pc.k, config_fingerprint=cfg["fingerprint"],
                                      model_key=sel) | {"query_id": q["query_id"]})
    idx.close()
    prod = [x for x in rows if x["model"] == sel and x["backend"] == "chroma"]
    res = {"fingerprint": fp, "final_config": cfg["fingerprint"], "n_final": len(fin),
           "summary_by_model_mode": EV.summarize([x for x in rows if x["backend"] == "exact"], by=["model", "mode"]),
           "summary_by_mode_type_selected": EV.summarize([x for x in rows if x["model"] == sel and x["backend"] == "exact"],
                                                         by=["mode", "query_type"],
                                                         metrics=[C.PRIMARY_METRIC, "hit_lenient@5", "ndcg@5"]),
           "production_chroma": EV.summarize(prod),
           "error_free": {f"{k}/{m}": EV.error_free_summary([x for x in rows if x["model"] == k and x["mode"] == m
                                                             and x["backend"] == "exact"])
                          for k in cfg["per_model_configs"] for m in C.MODES},
           "retrieval_latency_production": EV.latency_summary([x["seconds"] for x in prod]),
           "note": "held-out final queries, evaluated once with the frozen configuration"}
    os.makedirs(ldir, exist_ok=True)
    from . import report as RP
    RP.write_csv(rows, os.path.join(ldir, "final_rows.csv"))
    EQ.write_jsonl(os.path.join(ldir, "final_evidence.jsonl"), evid)
    _write_json(os.path.join(ldir, "final_summary.json"), res)
    ctx.stages.publish(stage, fp, {f"{C.DRIVE['eval']}/final/{n}": os.path.join(ldir, n) for n in os.listdir(ldir)},
                       summary={"n_final": len(fin)})
    ctx.state["final_results"] = res
    m = [r_ for r_ in res["production_chroma"] if r_["metric"] == C.PRIMARY_METRIC][0]
    ctx.log(f"FINAL ({sel}, label_boosted, ChromaDB): {C.PRIMARY_METRIC} {m['mean']:.3f} "
            f"[{m['ci_low']:.3f}, {m['ci_high']:.3f}] on {m['n']} scored queries / {m['groups']} groups")
    return res


# ---------------------------------------------------------------------------------- §23 reports, §24 verify
def s23_reports(ctx):
    from . import report as RP
    figdir = ctx.p("reports", "figures")
    if "chunk_stats" in ctx.state and ctx.state["chunks"]:
        RP.fig_token_distribution({k: [c.n_tokens for c in v] for k, v in ctx.state["chunks"].items()},
                                  {k: C.CHUNKING[k]["max_tokens"] for k in ctx.state["chunks"]}, figdir)
    if "final_results" in ctx.state:
        fr = ctx.state["final_results"]
        piv = RP.pivot_summary([r | {"key": f"{r['model']}/{r['mode']}"} for r in fr["summary_by_model_mode"]], "key",
                               [C.PRIMARY_METRIC, "hit_lenient@1", "hit_lenient@5", "ndcg@5", "catrel@5"])
        RP.write_csv(piv, ctx.p("reports", "table_final_by_model_mode.csv"))
        sm = [r for r in fr["summary_by_mode_type_selected"] if r["metric"] == C.PRIMARY_METRIC]
        piv2 = [{"mode": r["mode"], "query_type": r["query_type"], C.PRIMARY_METRIC: r["mean"],
                 C.PRIMARY_METRIC + "_lo": r["ci_low"], C.PRIMARY_METRIC + "_hi": r["ci_high"], "n": r["n"]} for r in sm]
        RP.write_csv(piv2, ctx.p("reports", "table_final_strategy_by_type.csv"))
        RP.fig_strategy_by_type(piv2, C.PRIMARY_METRIC, figdir, name="fig7_strategy_by_type_final")
    files = {}
    for dp, _, fs in os.walk(ctx.p("reports")):
        for f in fs:
            lp = os.path.join(dp, f)
            files[f"{C.DRIVE['reports']}/{os.path.relpath(lp, ctx.p('reports')).replace(os.sep, '/')}"] = lp
    fp = C.fingerprint({rel: C.sha256_file(lp) for rel, lp in files.items()})[:16]
    ctx.stages.publish("reports", fp, files, summary={"n_files": len(files)})
    ctx.log(f"{len(files)} report files published to MyDrive/MOZHI/{C.DRIVE['reports']}")
    return sorted(files)


def s24_verify(ctx):
    out = {}
    for e in ctx.store.listdir(C.DRIVE["manifests"]):
        stage = e.name[:-5] if e.name.endswith(".json") else e.name
        man = ctx.stages.remote_manifest(stage)
        ok, why = ctx.stages.check(stage, man.get("fingerprint", ""))
        out[stage] = {"ok": ok, "why": why, "files": len(man.get("files", {})), "created": man.get("created_utc")}
    bad = {k: v for k, v in out.items() if not v["ok"]}
    _write_json(ctx.p("reports", "backup_verification.json"), out)
    ctx.log(f"{len(out)} stages on Drive; {len(out) - len(bad)} verified (size + MD5)" +
            (f"; FAILED: {bad}" if bad else ""))
    return out


def clear_local_models(ctx):
    """Free runtime disk after all models are embedded (Hugging Face cache on the runtime only)."""
    p = ctx.p("hf_cache")
    n = EM.dir_size(p)
    shutil.rmtree(p, ignore_errors=True)
    os.makedirs(p, exist_ok=True)
    ctx.log(f"removed the runtime model cache ({n / 1e6:.0f} MB)")
