"""Pretrained embedding models (no fine-tuning): download at a pinned revision, encode, release.

Pooling and normalisation follow the model cards: mean pooling over the attention mask, then L2 normalisation (for
cosine similarity). E5 models get 'query: ' / 'passage: ' prefixes; MiniLM gets none. Inputs are tokenized WITHOUT
truncation and an over-long input raises TokenOverflow, so nothing is cut silently.
Only one model is loaded at a time: call close() before loading the next one.
"""
from __future__ import annotations

import gc
import json
import os
import time

import numpy as np

from . import config as C
from .chunking import TokenCounter


class TokenOverflow(RuntimeError):
    pass


def rss_mb() -> float | None:
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / 2**20, 1)
    except Exception:  # noqa: BLE001
        return None


def dir_size(path) -> int:
    total = 0
    for dp, _, fs in os.walk(path):
        for f in fs:
            try:
                total += os.path.getsize(os.path.realpath(os.path.join(dp, f)))
            except OSError:
                pass
    return total


def download_model(spec: C.ModelSpec, cache_dir: str, allowed: bool, log=print) -> tuple[str, dict]:
    """Fetch only inference files at the pinned revision into ONE cache folder (re-used if already there)."""
    from huggingface_hub import snapshot_download
    C.assert_not_onedrive(cache_dir)
    try:
        path = snapshot_download(spec.hf_id, revision=spec.revision, cache_dir=cache_dir,
                                 allow_patterns=C.ALLOW_PATTERNS, local_files_only=True)
        source = "cache"
    except Exception:  # noqa: BLE001 - not cached yet
        if not allowed:
            raise PermissionError(f"{spec.hf_id} is not in {cache_dir}; set APPROVE_MODEL_DOWNLOADS = True "
                                  f"(remote runtime only) to download about {spec.weights_mb} MB")
        t = time.time()
        path = snapshot_download(spec.hf_id, revision=spec.revision, cache_dir=cache_dir,
                                 allow_patterns=C.ALLOW_PATTERNS)
        source = f"downloaded in {time.time() - t:.0f}s"
    files = sorted(os.path.relpath(os.path.join(dp, f), path).replace("\\", "/")
                   for dp, _, fs in os.walk(path) for f in fs)
    if not any(f.endswith(".safetensors") for f in files):
        raise RuntimeError(f"{spec.hf_id}@{spec.revision[:8]}: no safetensors weights in {files}")
    info = {"path": path, "source": source, "files": files, "disk_bytes": dir_size(path)}
    log(f"[{spec.key}] {spec.hf_id}@{spec.revision[:8]} ({source}) {info['disk_bytes'] / 1e6:.0f} MB on disk")
    return path, info


class HFEmbedder:
    def __init__(self, spec: C.ModelSpec, model_dir: str, device: str | None = None, log=print):
        self.spec, self.model_dir, self.log = spec, model_dir, log
        self.device_req = device
        self.model = self.tok = None
        self.stats = {}

    # ------------------------------------------------------------------------------------------- lifecycle
    def load(self):
        import torch
        from transformers import AutoModel, AutoTokenizer
        r0, t0 = rss_mb(), time.time()
        dev = self.device_req or ("cuda" if torch.cuda.is_available() else "cpu")
        if dev == "cpu":
            torch.set_num_threads(max(1, os.cpu_count() or 1))
        self.torch = torch
        self.device = torch.device(dev)
        self.tok = AutoTokenizer.from_pretrained(self.model_dir)
        self.model = AutoModel.from_pretrained(self.model_dir, torch_dtype=torch.float32).to(self.device).eval()
        hidden = self.model.config.hidden_size
        if hidden != self.spec.dim:
            raise RuntimeError(f"{self.spec.hf_id}: hidden size {hidden} != expected dimension {self.spec.dim}")
        self._check_st_config()
        self.stats.update({"device": dev, "load_seconds": round(time.time() - t0, 2), "rss_before_mb": r0,
                           "rss_after_load_mb": rss_mb(), "torch": torch.__version__,
                           "n_parameters": int(sum(p.numel() for p in self.model.parameters())),
                           "max_position_embeddings": getattr(self.model.config, "max_position_embeddings", None)})
        self.log(f"[{self.spec.key}] loaded on {dev} in {self.stats['load_seconds']}s | "
                 f"{self.stats['n_parameters'] / 1e6:.0f}M parameters | RSS {self.stats['rss_after_load_mb']} MB")
        return self

    def _check_st_config(self):
        """For sentence-transformers repos: the pooling must be mean pooling and the limit must match the spec."""
        p = os.path.join(self.model_dir, "1_Pooling", "config.json")
        if os.path.exists(p):
            pool = json.load(open(p, encoding="utf-8"))
            if not pool.get("pooling_mode_mean_tokens"):
                raise RuntimeError(f"{self.spec.hf_id}: pooling is not mean pooling: {pool}")
        s = os.path.join(self.model_dir, "sentence_bert_config.json")
        if os.path.exists(s):
            msl = json.load(open(s, encoding="utf-8")).get("max_seq_length")
            if msl != self.spec.max_tokens:
                raise RuntimeError(f"{self.spec.hf_id}: max_seq_length {msl} != {self.spec.max_tokens}")
            self.stats["sentence_bert_max_seq_length"] = msl

    def close(self):
        self.model = self.tok = None
        gc.collect()
        try:
            if self.torch.cuda.is_available():
                self.torch.cuda.empty_cache()
        except Exception:  # noqa: BLE001
            pass
        self.stats["rss_after_close_mb"] = rss_mb()
        self.log(f"[{self.spec.key}] released | RSS {self.stats['rss_after_close_mb']} MB")

    # --------------------------------------------------------------------------------------------- encoding
    def counter(self) -> TokenCounter:
        return TokenCounter(self.tok, self.spec.passage_prefix, self.spec.max_tokens, self.spec.key)

    def _prefix(self, kind):
        return self.spec.query_prefix if kind == "query" else self.spec.passage_prefix

    def encode(self, texts, kind="passage", batch_size=32) -> np.ndarray:
        torch = self.torch
        pre = self._prefix(kind)
        out = []
        for s in range(0, len(texts), batch_size):
            batch = [pre + t for t in texts[s: s + batch_size]]
            enc = self.tok(batch, padding=True, truncation=False, return_tensors="pt")
            if enc["input_ids"].shape[1] > self.spec.max_tokens:
                longest = int(enc["attention_mask"].sum(1).max())
                raise TokenOverflow(f"{self.spec.key}: an input has {longest} tokens > {self.spec.max_tokens}")
            enc = {k: v.to(self.device) for k, v in enc.items()}
            with torch.inference_mode():
                h = self.model(**enc).last_hidden_state
            m = enc["attention_mask"].unsqueeze(-1).to(h.dtype)
            v = (h * m).sum(1) / m.sum(1).clamp(min=1e-9)
            v = torch.nn.functional.normalize(v, p=2, dim=1)
            out.append(v.float().cpu().numpy())
        return np.concatenate(out).astype(np.float32) if out else np.zeros((0, self.spec.dim), np.float32)

    def encode_timed(self, texts, kind="query"):
        """One text at a time (latency as a user would see it). Returns (embeddings, seconds per text)."""
        vecs, secs = [], []
        self.encode(texts[:1], kind)                     # warm-up, not timed
        for t in texts:
            t0 = time.perf_counter()
            vecs.append(self.encode([t], kind))
            secs.append(time.perf_counter() - t0)
        return np.concatenate(vecs), secs


class MockTokenizer:
    """Character-trigram 'tokenizer' for tests (no downloads)."""

    def __call__(self, text, add_special_tokens=True, truncation=False, **_):
        n = max(0, (len(text) + 2) // 3)
        return {"input_ids": list(range(n + (2 if add_special_tokens else 0)))}


class MockEmbedder:
    """Deterministic hashed character-n-gram embeddings with the real interface (tests only)."""

    def __init__(self, spec: C.ModelSpec, dim: int = 64, log=print):
        self.spec, self.dim, self.log = spec, dim, log
        self.tok = MockTokenizer()
        self.stats = {"device": "mock"}

    def load(self):
        return self

    def close(self):
        pass

    def counter(self):
        return TokenCounter(self.tok, self.spec.passage_prefix, self.spec.max_tokens, f"mock-{self.spec.key}")

    def encode(self, texts, kind="passage", batch_size=32):
        import hashlib
        out = np.zeros((len(texts), self.dim), np.float32)
        for i, t in enumerate(texts):
            for j in range(len(t) - 2):
                h = int(hashlib.md5(t[j:j + 3].encode("utf-8")).hexdigest()[:8], 16)
                out[i, h % self.dim] += 1.0 if (h >> 16) & 1 else -1.0
            n = np.linalg.norm(out[i])
            out[i] = out[i] / n if n else out[i]
        return out

    def encode_timed(self, texts, kind="query"):
        vecs, secs = [], []
        for t in texts:
            t0 = time.perf_counter()
            vecs.append(self.encode([t], kind))
            secs.append(time.perf_counter() - t0)
        return np.concatenate(vecs), secs


# ------------------------------------------------------------------------------------------ persistence
def save_embeddings(out_dir, chunks, emb: np.ndarray, manifest: dict) -> dict:
    """embeddings.npy + chunks.jsonl + manifest.json (written last). Returns the manifest with file checksums."""
    os.makedirs(out_dir, exist_ok=True)
    if emb.shape != (len(chunks), manifest["dim"]):
        raise ValueError(f"embedding shape {emb.shape} != ({len(chunks)}, {manifest['dim']})")
    if not np.all(np.isfinite(emb)):
        raise ValueError("non-finite embedding values")
    norms = np.linalg.norm(emb, axis=1)
    if np.abs(norms - 1).max() > 1e-3:
        raise ValueError("embeddings are not L2-normalised")
    np.save(os.path.join(out_dir, "embeddings.npy"), emb.astype(np.float32))
    with open(os.path.join(out_dir, "chunks.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for c in chunks:
            f.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
    manifest = dict(manifest)
    manifest["files"] = {n: {"sha256": C.sha256_file(os.path.join(out_dir, n)),
                             "size": os.path.getsize(os.path.join(out_dir, n))}
                         for n in ("embeddings.npy", "chunks.jsonl")}
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return manifest


def load_embeddings(out_dir, expected_fp: str | None = None):
    """Returns (emb, chunk dicts, manifest) after verifying checksums and (optionally) the fingerprint."""
    mpath = os.path.join(out_dir, "manifest.json")
    if not os.path.exists(mpath):
        return None
    man = json.load(open(mpath, encoding="utf-8"))
    if expected_fp and man.get("embed_fingerprint") != expected_fp:
        return None
    for n, rec in man.get("files", {}).items():
        p = os.path.join(out_dir, n)
        if not os.path.exists(p) or os.path.getsize(p) != rec["size"] or C.sha256_file(p) != rec["sha256"]:
            return None
    emb = np.load(os.path.join(out_dir, "embeddings.npy"))
    chunks = [json.loads(l) for l in open(os.path.join(out_dir, "chunks.jsonl"), encoding="utf-8")]
    return emb, chunks, man


def embed_fingerprint(spec: C.ModelSpec, chunks_fp: str, kb_fp: str) -> str:
    return C.fingerprint({"model": spec.to_dict(), "chunks": chunks_fp, "kb": kb_fp, "pooling": "mean+l2",
                          "dtype": "float32", "version": "embed-v1"})[:16]
