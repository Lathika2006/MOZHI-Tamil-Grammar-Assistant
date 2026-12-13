"""ChromaDB collections: build or re-use, verify, query, back up and restore.

One persistent ChromaDB folder per collection (runtime-local disk, never OneDrive), so each collection can be
backed up as one zip. Embeddings are always supplied by our code (ChromaDB's default embedding function is never
used, so it downloads nothing). A collection is re-used only when its manifest fingerprint matches; a mismatch
needs an explicit rebuild approval. A backup is taken only after the client is closed (all writes flushed), and the
zip is verified by opening it in a separate folder before it is uploaded.

HNSW search accuracy (7.0.1): every collection is searched with ef_search = config.HNSW_EF_SEARCH (above the largest
collection, so the graph search is effectively exhaustive). ChromaDB applies a changed ef_search only to a freshly
opened client, so ``collection()`` sets it and reopens the client once when the stored value differs (collections
built by 7.0.0 carry ChromaDB's default of 100). This changes no vector, document, metadata or fingerprint.
"""
from __future__ import annotations

import gc
import json
import os
import shutil
import tempfile
import time
import zipfile

import numpy as np

from . import config as C
from .chunking import METADATA_TYPES

MANIFEST = "mozhi_manifest.json"


class CollectionMismatch(RuntimeError):
    pass


class IntegrityError(RuntimeError):
    pass


def _chromadb():
    import chromadb
    from chromadb.config import Settings
    return chromadb, Settings


class ChromaIndex:
    def __init__(self, persist_dir: str, name: str, log=print):
        C.assert_not_onedrive(persist_dir)
        chromadb, Settings = _chromadb()
        os.makedirs(persist_dir, exist_ok=True)
        self.persist_dir, self.name, self.log = persist_dir, name, log
        self.client = self._open_client()
        self.chromadb_version = chromadb.__version__
        self.col = None
        self.hnsw = {}

    def _open_client(self):
        chromadb, Settings = _chromadb()
        return chromadb.PersistentClient(path=self.persist_dir,
                                         settings=Settings(anonymized_telemetry=False, allow_reset=False))

    # ----------------------------------------------------------------------------------------------- state
    def _names(self):
        out = []
        for c in self.client.list_collections():
            out.append(c if isinstance(c, str) else c.name)
        return out

    def exists(self) -> bool:
        return self.name in self._names()

    def manifest(self):
        p = os.path.join(self.persist_dir, MANIFEST)
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None

    def _write_manifest(self, man):
        p = os.path.join(self.persist_dir, MANIFEST)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(man, f, ensure_ascii=False, indent=1)
        os.replace(p + ".tmp", p)

    def collection(self):
        if self.col is None:
            self.col = self.client.get_collection(self.name, embedding_function=None)
            self._ensure_search_config()
        return self.col

    @staticmethod
    def _hnsw_of(col) -> dict:
        cfg = getattr(col, "configuration", None) or {}
        return dict(cfg.get("hnsw") or {})

    def _ensure_search_config(self):
        """Set ef_search = HNSW_EF_SEARCH if the stored value differs, then reopen the client (ChromaDB applies a
        changed ef_search only to a newly opened index). Only the search setting changes: no data is rewritten."""
        cur = self._hnsw_of(self.col)
        if cur.get("ef_search") != C.HNSW_EF_SEARCH:
            self.col.modify(configuration={"hnsw": {"ef_search": C.HNSW_EF_SEARCH}})
            self.log(f"[{self.name}] HNSW ef_search {cur.get('ef_search')} -> {C.HNSW_EF_SEARCH} (search setting only)")
            self._release()
            self.client = self._open_client()
            self.col = self.client.get_collection(self.name, embedding_function=None)
            cur = self._hnsw_of(self.col)
            if cur.get("ef_search") != C.HNSW_EF_SEARCH:
                raise IntegrityError(f"{self.name}: ef_search is {cur.get('ef_search')} after setting "
                                     f"{C.HNSW_EF_SEARCH}")
        self.hnsw = cur

    # ----------------------------------------------------------------------------------------------- build
    def build_or_reuse(self, ids, emb, docs, metas, manifest: dict, rebuild_allowed=False, batch=256):
        if len(set(ids)) != len(ids):
            raise IntegrityError("duplicate chunk IDs")
        if emb.shape != (len(ids), manifest["dim"]):
            raise IntegrityError(f"embedding shape {emb.shape} != ({len(ids)}, {manifest['dim']})")
        if self.exists():
            old = self.manifest() or {}
            if old.get("fingerprint") == manifest["fingerprint"]:
                rep = self.verify(ids, emb, docs, metas)
                self.log(f"[{self.name}] re-used (fingerprint {manifest['fingerprint'][:12]} matches; verified)")
                return "reused", rep
            if not rebuild_allowed:
                raise CollectionMismatch(f"{self.name} exists with fingerprint {old.get('fingerprint', '?')[:12]} != "
                                         f"{manifest['fingerprint'][:12]}; set APPROVE_REBUILD = True to rebuild it")
            self.log(f"[{self.name}] controlled rebuild (fingerprint changed)")
            self.client.delete_collection(self.name)
            self.col = None
        t0 = time.time()
        self.col = self.client.create_collection(
            self.name, embedding_function=None,
            configuration={"hnsw": {"space": C.HNSW_SPACE, "ef_search": C.HNSW_EF_SEARCH, **C.HNSW_BUILD}},
            metadata={"kb_version": manifest["kb_version"],
                      "embedding_model": manifest["model"]["hf_id"], "fingerprint": manifest["fingerprint"][:32]})
        self.hnsw = self._hnsw_of(self.col)
        if self.hnsw.get("space") != C.HNSW_SPACE or self.hnsw.get("ef_search") != C.HNSW_EF_SEARCH:
            raise IntegrityError(f"{self.name}: HNSW configuration not applied: {self.hnsw}")
        for s in range(0, len(ids), batch):
            self.col.add(ids=ids[s:s + batch], embeddings=emb[s:s + batch].tolist(), documents=docs[s:s + batch],
                         metadatas=metas[s:s + batch])
        man = dict(manifest, built_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   build_seconds=round(time.time() - t0, 2), chromadb_version=self.chromadb_version,
                   count=len(ids), hnsw={k: self.hnsw.get(k) for k in ("space", "ef_construction", "max_neighbors")})
        self._write_manifest(man)
        rep = self.verify(ids, emb, docs, metas)
        self.log(f"[{self.name}] built: {len(ids)} chunks in {man['build_seconds']}s; verified")
        return "built", rep

    # ----------------------------------------------------------------------------------------------- verify
    def verify(self, ids, emb, docs, metas, query_vecs=None, k=10) -> dict:
        col = self.collection()
        rep = {"collection": self.name, "count": col.count(), "expected": len(ids),
               "hnsw": {k: self.hnsw.get(k) for k in ("space", "ef_search", "ef_construction", "max_neighbors")}}
        if rep["hnsw"]["space"] != C.HNSW_SPACE:
            raise IntegrityError(f"{self.name}: distance space {rep['hnsw']['space']} != {C.HNSW_SPACE}")
        if rep["count"] != len(ids):
            raise IntegrityError(f"{self.name}: count {rep['count']} != {len(ids)} (duplicates or missing chunks)")
        got = col.get(ids=list(ids), include=["embeddings", "metadatas", "documents"])
        pos = {i: n for n, i in enumerate(got["ids"])}
        if set(pos) != set(ids):
            raise IntegrityError(f"{self.name}: stored IDs differ from the chunk IDs")
        E = np.asarray(got["embeddings"], dtype=np.float32)
        order = [pos[i] for i in ids]
        E = E[order]
        if E.shape[1] != emb.shape[1]:
            raise IntegrityError(f"{self.name}: dimension {E.shape[1]} != {emb.shape[1]}")
        rep["max_abs_embedding_diff"] = float(np.abs(E - emb).max())
        norms = np.linalg.norm(emb, axis=1)
        rep["embedding_norm_range"] = [round(float(norms.min()), 6), round(float(norms.max()), 6)]
        if np.abs(norms - 1).max() > 1e-3:
            raise IntegrityError(f"{self.name}: embeddings are not L2-normalised {rep['embedding_norm_range']}")
        rep["duplicate_vectors"] = len(ids) - len({e.tobytes() for e in np.round(emb, 6)})
        if rep["max_abs_embedding_diff"] > 1e-5:
            raise IntegrityError(f"{self.name}: stored embeddings differ from the computed ones")
        bad_docs = [i for i, d in zip(ids, docs) if got["documents"][pos[i]] != d]
        if bad_docs:
            raise IntegrityError(f"{self.name}: stored text differs for {bad_docs[:3]}")
        bad_meta = []
        for i, m in zip(ids, metas):
            g = got["metadatas"][pos[i]]
            if g != m:
                bad_meta.append(i)
            for key, typ in METADATA_TYPES.items():
                if key in m and type(g.get(key)) is not typ:  # noqa: E721 - bool must not pass as int
                    bad_meta.append(f"{i}:{key}")
        if bad_meta:
            raise IntegrityError(f"{self.name}: metadata mismatch {bad_meta[:5]}")
        # self-retrieval: every chunk embedding must return its own chunk first
        res = col.query(query_embeddings=emb.tolist(), n_results=1, include=["distances"])
        self_ok = sum(r[0] == i for r, i in zip(res["ids"], ids))
        rep["self_retrieval_top1"] = f"{self_ok}/{len(ids)}"
        if self_ok != len(ids):
            if self_ok + rep["duplicate_vectors"] < len(ids):
                raise IntegrityError(f"{self.name}: self-retrieval {self_ok}/{len(ids)}")
        # HNSW vs exact brute force on the given queries (or a sample of chunks)
        Q = query_vecs if query_vecs is not None else emb[:: max(1, len(ids) // 50)]
        ag = rep["bruteforce_agreement"] = self.agreement(Q, ids, emb, k=min(k, len(ids)))
        # Pass: strict ID overlap >= 0.99, or every differing ID is an exact tie (same cosine within TIE_TOLERANCE
        # as the k-th exact result), where either chunk is a correct answer. The 0.99 threshold is not lowered.
        if not (ag["mean_overlap"] >= C.AGREEMENT_MIN_OVERLAP or ag["tie_aware_mean_overlap"] >= 1.0 - 1e-12):
            raise IntegrityError(f"{self.name}: HNSW disagrees with exact search {ag}")
        rep["result"] = "pass"
        return rep

    def agreement(self, Q, ids, emb, k=10, tie_tol=None) -> dict:
        """HNSW top-k vs exact cosine top-k. Strict = shared chunk IDs / k. Tie-aware = share of HNSW results whose
        exact cosine is >= the k-th exact cosine - tie_tol (a tied chunk is as correct as the one argsort chose).
        Also reports how many queries differ and the largest cosine shortfall of a returned chunk."""
        tie_tol = C.TIE_TOLERANCE if tie_tol is None else tie_tol
        Q = np.asarray(Q, dtype=np.float32)
        res = self.collection().query(query_embeddings=Q.tolist(), n_results=k, include=["distances"])
        S = Q @ emb.T
        exact = np.argsort(-S, axis=1, kind="stable")[:, :k]
        pos = {c: j for j, c in enumerate(ids)}
        ov, tie, gaps, worst = [], [], [], []
        for qi, (r, e) in enumerate(zip(res["ids"], exact)):
            ov.append(len(set(r) & {ids[j] for j in e}) / k)
            kth = float(S[qi, e[-1]])
            sims = [float(S[qi, pos[c]]) for c in r]
            tie.append(sum(s >= kth - tie_tol for s in sims) / k)
            gap = max(0.0, kth - min(sims)) if len(sims) == k else float("inf")
            gaps.append(gap)
            if ov[-1] < 1:
                worst.append((round(gap, 6), qi, ov[-1]))
        worst.sort(reverse=True)
        return {"queries": len(ov), "k": k, "mean_overlap": round(float(np.mean(ov)), 4), "min_overlap": min(ov),
                "tie_aware_mean_overlap": round(float(np.mean(tie)), 6), "tie_aware_min_overlap": min(tie),
                "queries_differing": len(worst), "max_cosine_gap": round(float(max(gaps)), 6),
                "worst_queries": [{"query_index": q, "overlap": o, "cosine_gap": g} for g, q, o in worst[:5]],
                "ef_search": self.hnsw.get("ef_search"), "tie_tolerance": tie_tol}

    # ------------------------------------------------------------------------------------------------ query
    def query(self, qvecs, n: int, where: dict | None = None):
        """[[(chunk_id, cosine similarity, metadata)]] per query vector."""
        col = self.collection()
        n = min(n, col.count())
        res = col.query(query_embeddings=np.asarray(qvecs).tolist(), n_results=n, where=where,
                        include=["distances", "metadatas"])
        return [[(i, 1.0 - float(d), m) for i, d, m in zip(ri, rd, rm)]
                for ri, rd, rm in zip(res["ids"], res["distances"], res["metadatas"])]

    def close(self):
        """Release the client so every write is flushed before a backup."""
        self._release()

    def _release(self):
        self.col = None
        self.client = None
        gc.collect()
        try:
            chromadb, _ = _chromadb()
            chromadb.api.client.SharedSystemClient.clear_system_cache()
        except Exception:  # noqa: BLE001
            pass


# --------------------------------------------------------------------------------------- backup / restore
def backup_zip(persist_dir: str, zip_path: str) -> dict:
    """Zip a CLOSED collection folder deterministically; returns size and SHA-256."""
    os.makedirs(os.path.dirname(zip_path), exist_ok=True)
    files = sorted(os.path.relpath(os.path.join(dp, f), persist_dir).replace("\\", "/")
                   for dp, _, fs in os.walk(persist_dir) for f in fs)
    tmp = zip_path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in files:
            zi = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            with open(os.path.join(persist_dir, *rel.split("/")), "rb") as f:
                z.writestr(zi, f.read())
    os.replace(tmp, zip_path)
    return {"zip": os.path.basename(zip_path), "size": os.path.getsize(zip_path), "sha256": C.sha256_file(zip_path),
            "files": len(files)}


def restore_zip(zip_path: str, persist_dir: str, expected_sha256: str):
    if C.sha256_file(zip_path) != expected_sha256:
        raise IntegrityError(f"{zip_path}: checksum mismatch; not restored")
    C.assert_not_onedrive(persist_dir)
    if os.path.exists(persist_dir):
        shutil.rmtree(persist_dir)              # runtime-local copy only; the verified zip is the source
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(persist_dir)


def verify_zip_opens(zip_path: str, name: str, expected_count: int, scratch: str) -> dict:
    """Open the backup in a throw-away folder and check the collection count (proves the backup is consistent)."""
    d = tempfile.mkdtemp(prefix="chroma_check_", dir=scratch)
    try:
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(d)
        idx = ChromaIndex(d, name, log=lambda *a: None)
        n = idx.collection().count()
        man = idx.manifest()
        idx.close()
        if n != expected_count:
            raise IntegrityError(f"backup of {name}: count {n} != {expected_count}")
        return {"count": n, "fingerprint": (man or {}).get("fingerprint")}
    finally:
        shutil.rmtree(d, ignore_errors=True)
