"""LLM inference backends: vLLM + official AWQ checkpoints (preferred), transformers + bitsandbytes NF4 (fallback),
and a deterministic mock for local tests. One model is on the GPU at a time (ModelManager).

Greedy decoding (temperature 0) and a fixed seed everywhere. Grammar-guided JSON decoding is used with vLLM; the
transformers fallback has none, so its answers rely on the validators and the repair retry (the backend is part of
the run fingerprint, so results of the two are never mixed).
"""
from __future__ import annotations

import gc
import glob
import importlib.metadata as md
import json
import os
import shutil
import sys
import time
from dataclasses import asdict, dataclass

from . import config as C


class GateClosed(RuntimeError):
    """A required approval or resource is missing: the section stops here on purpose."""


@dataclass
class GenRequest:
    rid: str
    messages: list
    max_tokens: int
    schema: dict | None = None
    kind: str = "A"


@dataclass
class GenResult:
    rid: str
    text: str
    prompt_tokens: int
    output_tokens: int
    finish_reason: str
    seconds: float            # amortised wall time per request in its batch
    batch_seconds: float
    batch_size: int

    def to_dict(self):
        return asdict(self)


def _ver(p):
    try:
        return md.version(p)
    except md.PackageNotFoundError:
        return None


def hardware_signature(platform: str) -> dict:
    """What can change generated text besides the run configuration. Compared when a run is resumed elsewhere."""
    sig = {"platform": platform, "gpu": None, "gpu_count": 0, "compute_capability": None, "gpu_memory_gb": None}
    try:
        import torch
        sig.update(torch=torch.__version__, cuda=torch.version.cuda)
        if torch.cuda.is_available():
            p = torch.cuda.get_device_properties(0)
            sig.update(gpu=p.name, gpu_count=torch.cuda.device_count(), compute_capability=f"{p.major}.{p.minor}",
                       gpu_memory_gb=round(p.total_memory / 2 ** 30, 1))
    except Exception:  # noqa: BLE001
        pass
    sig.update({k: _ver(k) for k in ("vllm", "transformers", "bitsandbytes", "xgrammar", "triton")})
    sig.update(python=".".join(map(str, sys.version_info[:2])),
               attention_backend=C.INFERENCE.get("attention_backend") or "auto")
    return sig


SIGNATURE_KEYS = ("gpu", "compute_capability", "torch", "cuda", "vllm", "transformers", "bitsandbytes", "xgrammar",
                  "triton", "attention_backend")


def signature_diff(a: dict, b: dict) -> dict:
    return {k: (a.get(k), b.get(k)) for k in SIGNATURE_KEYS if a.get(k) != b.get(k)}


def gpu_memory() -> dict:
    try:
        import torch
        if not torch.cuda.is_available():
            return {}
        free, total = torch.cuda.mem_get_info()
        return {"used_gb": round((total - free) / 2 ** 30, 2), "free_gb": round(free / 2 ** 30, 2),
                "total_gb": round(total / 2 ** 30, 2),
                "torch_peak_allocated_gb": round(torch.cuda.max_memory_allocated() / 2 ** 30, 2)}
    except Exception:  # noqa: BLE001
        return {}


def kv_bytes_per_token(model_dir: str) -> int | None:
    try:
        cfg = json.load(open(os.path.join(model_dir, "config.json"), encoding="utf-8"))
        hd = cfg.get("head_dim") or cfg["hidden_size"] // cfg["num_attention_heads"]
        return 2 * cfg["num_hidden_layers"] * cfg.get("num_key_value_heads", cfg["num_attention_heads"]) * hd * 2
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------------------------------------ weights
def model_repo(spec: C.LLMSpec, backend: str) -> tuple:
    w = C.BACKENDS[backend]["weights"]
    return (spec.awq_id, spec.awq_revision, spec.awq_gb) if w == "awq" else (spec.base_id, spec.base_revision, spec.base_gb)


def dir_size(p) -> int:
    return sum(os.path.getsize(f) for f in glob.glob(os.path.join(p, "**", "*"), recursive=True) if os.path.isfile(f))


def ensure_weights(spec: C.LLMSpec, backend: str, cache_dir: str, allowed: bool, log=print,
                   tokenizer_only=False) -> tuple:
    """Local snapshot of the pinned revision on the RUNTIME disk (never Drive, never the laptop)."""
    from huggingface_hub import snapshot_download
    repo, rev, gb = model_repo(spec, backend)
    pats = C.TOKENIZER_FILES if tokenizer_only else C.LLM_ALLOW
    kw = dict(revision=rev, cache_dir=cache_dir, allow_patterns=pats)
    try:
        path = snapshot_download(repo, local_files_only=True, **kw)
        if not tokenizer_only and not glob.glob(os.path.join(path, "*.safetensors")):
            raise FileNotFoundError
        return path, {"source": "runtime cache", "repo": repo, "revision": rev}
    except Exception:  # noqa: BLE001
        pass
    if not allowed:
        raise GateClosed(f"{repo}@{rev[:8]} is not on this runtime: set APPROVE_MODEL_DOWNLOADS = True "
                         f"({'tokenizer files only' if tokenizer_only else f'about {gb:.1f} GB'})")
    if not tokenizer_only:
        free_disk_for(cache_dir, gb, keep=repo, log=log)
    t0 = time.time()
    path = snapshot_download(repo, **kw)
    log(f"downloaded {repo}@{rev[:8]} ({dir_size(path) / 1e9:.2f} GB) in {time.time() - t0:.0f}s")
    return path, {"source": "downloaded", "repo": repo, "revision": rev, "seconds": round(time.time() - t0, 1)}


def free_disk_for(cache_dir: str, need_gb: float, keep: str, log=print):
    """If the runtime disk is short, delete OTHER cached LLM snapshots (runtime cache only; re-downloadable)."""
    os.makedirs(cache_dir, exist_ok=True)
    free = shutil.disk_usage(cache_dir).free / 1e9
    if free >= need_gb + 2:
        return
    keep_dir = "models--" + keep.replace("/", "--")
    for d in sorted(glob.glob(os.path.join(cache_dir, "models--Qwen--*"))):
        if os.path.basename(d) != keep_dir:
            shutil.rmtree(d, ignore_errors=True)
            log(f"runtime disk: removed cached {os.path.basename(d)}")
    free = shutil.disk_usage(cache_dir).free / 1e9
    if free < need_gb + 1:
        raise GateClosed(f"only {free:.1f} GB free on the runtime disk; {need_gb:.1f} GB needed")


# ------------------------------------------------------------------------------------------------ backends
class MockBackend:
    """Deterministic stand-in for tests and dry runs. responder(request) -> text."""
    name = "mock"

    def __init__(self, spec: C.LLMSpec, responder, log=print):
        self.spec, self.responder, self.log = spec, responder, log
        self.stats = {}

    def load(self):
        self.stats = {"load_seconds": 0.0, "backend": "mock", "model": self.spec.key}
        return self

    def count_tokens(self, messages) -> int:
        return sum(len(m["content"]) for m in messages) // 2

    def generate(self, reqs):
        out = []
        for r in reqs:
            t = self.responder(r)
            out.append(GenResult(r.rid, t, self.count_tokens(r.messages), max(1, len(t) // 2),
                                 "stop", 0.001, 0.001 * len(reqs), len(reqs)))
        return out

    def info(self):
        return dict(self.stats)

    def close(self):
        pass


class VLLMBackend:
    name = "vllm"

    def __init__(self, spec: C.LLMSpec, model_dir: str, inference: dict, log=print):
        self.spec, self.dir, self.inf, self.log = spec, model_dir, dict(inference), log
        self.llm, self.tok, self.stats = None, None, {}

    def load(self):
        import torch
        import vllm
        from vllm import LLM
        if vllm.__version__ != C.VLLM_VERSION:
            raise GateClosed(f"vLLM {vllm.__version__} is installed but the experiments are pinned to {C.VLLM_VERSION}: "
                             "re-run §2 (and restart the runtime if it asks)")
        if not torch.cuda.is_available():
            raise GateClosed("vLLM needs a GPU runtime (T4 recommended)")
        cc = torch.cuda.get_device_capability(0)
        if cc < (7, 5):
            raise GateClosed(f"GPU compute capability {cc[0]}.{cc[1]} < 7.5: vLLM AWQ needs a T4 (or newer); "
                             "on a P100 use BACKEND = 'hf'")
        # T4 (sm75): FLASH_ATTN is unsupported, so vLLM's automatic choice falls to FLASHINFER, whose runtime kernel
        # build links "-lcuda" and fails on Kaggle (no unversioned libcuda.so). TRITON_ATTN supports sm75 / float16 and
        # Triton links "libcuda.so.1" directly. The backend is part of C.INFERENCE, so it is in every run fingerprint.
        os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")          # opt-in only in 0.18.1; made explicit
        from vllm.config.attention import AttentionConfig
        attn = self.inf.get("attention_backend") or "auto"
        kw = dict(model=self.dir, tokenizer=self.dir, quantization="awq", dtype="float16",
                  max_model_len=self.inf["max_model_len"], gpu_memory_utilization=self.inf["gpu_memory_utilization"],
                  max_num_seqs=self.inf["max_num_seqs"], enforce_eager=self.inf["enforce_eager"],
                  enable_prefix_caching=self.inf["enable_prefix_caching"], seed=C.SEED, trust_remote_code=False,
                  attention_config=AttentionConfig(backend=attn))
        t0 = time.time()
        try:
            self.llm = LLM(**kw)
            fallback = None
        except Exception as e:  # noqa: BLE001 - conservative settings once, recorded
            self.log(f"vLLM load failed ({type(e).__name__}: {str(e)[:160]}); retrying with enforce_eager=True, "
                     "prefix caching off")
            self._cleanup_failed()
            kw.update(enforce_eager=True, enable_prefix_caching=False)
            try:
                self.llm = LLM(**kw)
            except Exception:
                self._cleanup_failed()
                raise
            fallback = {"enforce_eager": True, "enable_prefix_caching": False, "reason": f"{type(e).__name__}"}
        self.tok = self.llm.get_tokenizer()
        used = None
        try:
            b = self.llm.llm_engine.vllm_config.attention_config.backend
            used = getattr(b, "name", None) or str(b)
        except Exception:  # noqa: BLE001 - informational
            pass
        if attn != "auto" and used is not None and used != attn:
            self.close()
            raise RuntimeError(f"vLLM configured attention backend {used}, expected {attn}")
        self.stats = {"backend": "vllm", "model": self.spec.key, "load_seconds": round(time.time() - t0, 1),
                      "load_fallback": fallback, "gpu_after_load": gpu_memory(), "attention_backend": used or attn,
                      "weights_disk_gb": round(dir_size(self.dir) / 1e9, 2),
                      "kv_bytes_per_token": kv_bytes_per_token(self.dir),
                      "settings": kw | {"model": None, "tokenizer": None, "attention_config": {"backend": attn}}}
        self.log(f"[{self.spec.key}] vLLM loaded in {self.stats['load_seconds']}s | attention {used or attn} | GPU "
                 f"{self.stats['gpu_after_load']}")
        return self

    def _cleanup_failed(self):
        """After a failed engine start: drop references, stop vLLM engine processes started by THIS kernel, free GPU."""
        self.llm, self.tok = None, None
        self._free()
        n = stop_engine_processes(self.log)
        if n:
            self._free()

    def prompt(self, messages) -> str:
        return self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **self.spec.chat_kwargs)

    def count_tokens(self, messages) -> int:
        return len(self.tok(self.prompt(messages), add_special_tokens=False)["input_ids"])

    def _params(self, r: GenRequest):
        from vllm import SamplingParams
        kw = dict(temperature=C.DECODING["temperature"], top_p=C.DECODING["top_p"], seed=C.DECODING["seed"],
                  max_tokens=r.max_tokens)
        if r.schema is None:
            return SamplingParams(**kw)
        try:                                  # vLLM >= 0.11 (pinned 0.18.1)
            from vllm.sampling_params import StructuredOutputsParams
            return SamplingParams(**kw, structured_outputs=StructuredOutputsParams(json=r.schema))
        except ImportError:                   # older vLLM
            from vllm.sampling_params import GuidedDecodingParams
            return SamplingParams(**kw, guided_decoding=GuidedDecodingParams(json=r.schema))

    def generate(self, reqs):
        if not reqs:
            return []
        prompts = [self.prompt(r.messages) for r in reqs]
        t0 = time.time()
        outs = self.llm.generate(prompts, [self._params(r) for r in reqs], use_tqdm=False)
        dt = time.time() - t0
        res = []
        for r, o in zip(reqs, outs):
            g = o.outputs[0]
            res.append(GenResult(r.rid, g.text, len(o.prompt_token_ids), len(g.token_ids), str(g.finish_reason),
                                 round(dt / len(reqs), 4), round(dt, 3), len(reqs)))
        return res

    def info(self):
        return self.stats | {"gpu_now": gpu_memory()}

    def _free(self):
        import contextlib
        import torch
        with contextlib.suppress(Exception):
            from vllm.distributed.parallel_state import destroy_distributed_environment, destroy_model_parallel
            destroy_model_parallel()
            destroy_distributed_environment()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def close(self):
        self.llm, self.tok = None, None
        self._free()
        if stop_engine_processes(self.log):                # normally none are left after shutdown
            self._free()
        self.log(f"[{self.spec.key}] released; GPU {gpu_memory()}")


def stop_engine_processes(log=print, timeout=15) -> int:
    """Terminate vLLM engine-core child processes of the current process (left over after a failed start).
    Only children of this kernel are touched; returns how many were stopped."""
    try:
        import psutil
    except ImportError:
        return 0
    procs = []
    for p in psutil.Process().children(recursive=True):
        try:
            txt = (p.name() + " " + " ".join(p.cmdline())).lower()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if "enginecore" in txt or "vllm" in txt:
            procs.append(p)
    for p in procs:
        try:
            p.terminate()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs(procs, timeout=timeout)
    for p in alive:
        try:
            p.kill()
        except psutil.NoSuchProcess:
            pass
    if procs:
        log(f"stopped {len(procs)} leftover vLLM engine process(es) of this kernel")
    return len(procs)


class HFBackend:
    name = "hf"

    def __init__(self, spec: C.LLMSpec, model_dir: str, inference: dict, log=print):
        self.spec, self.dir, self.inf, self.log = spec, model_dir, dict(inference), log
        self.model, self.tok, self.stats = None, None, {}
        self.batch = int(self.inf["hf_batch_size"])

    def load(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        if not torch.cuda.is_available():
            raise GateClosed("the transformers backend needs a GPU runtime")
        torch.cuda.reset_peak_memory_stats()
        t0 = time.time()
        self.tok = AutoTokenizer.from_pretrained(self.dir)
        self.tok.padding_side = "left"
        if self.tok.pad_token is None:
            self.tok.pad_token = self.tok.eos_token
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16,
                               bnb_4bit_use_double_quant=True)
        self.model = AutoModelForCausalLM.from_pretrained(self.dir, quantization_config=q, device_map={"": 0},
                                                          dtype=torch.float16, low_cpu_mem_usage=True)
        self.model.eval()
        torch.manual_seed(C.SEED)
        self.stats = {"backend": "hf", "model": self.spec.key, "load_seconds": round(time.time() - t0, 1),
                      "gpu_after_load": gpu_memory(), "weights_disk_gb": round(dir_size(self.dir) / 1e9, 2),
                      "kv_bytes_per_token": kv_bytes_per_token(self.dir), "settings": {"quantization": "bnb-nf4",
                                                                                       "batch_size": self.batch}}
        self.log(f"[{self.spec.key}] transformers 4-bit loaded in {self.stats['load_seconds']}s | GPU "
                 f"{self.stats['gpu_after_load']}")
        return self

    def prompt(self, messages) -> str:
        return self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **self.spec.chat_kwargs)

    def count_tokens(self, messages) -> int:
        return len(self.tok(self.prompt(messages), add_special_tokens=False)["input_ids"])

    def _run(self, reqs):
        import torch
        enc = self.tok([self.prompt(r.messages) for r in reqs], return_tensors="pt", padding=True,
                       add_special_tokens=False).to(0)
        mx = max(r.max_tokens for r in reqs)
        t0 = time.time()
        with torch.no_grad():
            out = self.model.generate(**enc, do_sample=False, max_new_tokens=mx, pad_token_id=self.tok.pad_token_id)
        dt = time.time() - t0
        res = []
        n_in = enc["input_ids"].shape[1]
        g = getattr(self.model.generation_config, "eos_token_id", None)
        eos = (set(g) if isinstance(g, list) else {g}) | {self.tok.eos_token_id}
        eos.discard(None)
        for i, r in enumerate(reqs):
            ids = out[i, n_in:].tolist()
            n = next((j for j, t in enumerate(ids) if t in eos or t == self.tok.pad_token_id), len(ids))
            ids = ids[:min(n, r.max_tokens)]
            fin = "length" if n >= r.max_tokens else "stop"
            res.append(GenResult(r.rid, self.tok.decode(ids, skip_special_tokens=True), int(enc["attention_mask"][i].sum()),
                                 len(ids), fin, round(dt / len(reqs), 4), round(dt, 3), len(reqs)))
        return res

    def generate(self, reqs):
        import torch
        res, i = [], 0
        reqs = sorted(reqs, key=lambda r: r.max_tokens)
        while i < len(reqs):
            b = reqs[i:i + self.batch]
            try:
                res += self._run(b)
                i += len(b)
            except torch.cuda.OutOfMemoryError:
                torch.cuda.empty_cache()
                if self.batch == 1:
                    raise
                self.batch = max(1, self.batch // 2)
                self.log(f"GPU out of memory: batch size reduced to {self.batch}")
        return res

    def info(self):
        return self.stats | {"gpu_now": gpu_memory(), "batch_size_final": self.batch}

    def close(self):
        import torch
        self.model, self.tok = None, None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        self.log(f"[{self.spec.key}] released; GPU {gpu_memory()}")


class ModelManager:
    """At most one LLM on the GPU. Asking for another model releases the current one first; the weights of a model
    are downloaded (runtime disk) only when a stage actually has work for it."""

    def __init__(self, ctx, backend: str, factory=None):
        self.ctx, self.backend, self.factory = ctx, backend, factory
        self.key, self.current = None, None

    def get(self, key: str):
        if self.key == key and self.current is not None:
            return self.current
        self.release()
        spec = C.LLMS[key]
        if self.factory is not None:
            self.current = self.factory(spec).load()
        else:
            path, info = ensure_weights(spec, self.backend, self.ctx.p("hf_cache"), self.ctx.approvals.download_models,
                                        log=self.ctx.log)
            mem = gpu_memory()
            need = model_repo(spec, self.backend)[2] * (1.0 if self.backend == "vllm" else 0.4) + 1.5
            if mem and mem.get("free_gb", 99) < need:
                raise GateClosed(f"only {mem['free_gb']} GB GPU memory free (another model was not fully released). "
                                 "Restart the runtime and run again from §1: finished work is re-used from Drive.")
            cls = VLLMBackend if self.backend == "vllm" else HFBackend
            self.current = cls(spec, path, C.INFERENCE, log=self.ctx.log).load()
            self.current.stats["weights"] = info
        self.key = key
        return self.current

    def release(self):
        if self.current is not None:
            self.current.close()
        self.current, self.key = None, None
        gc.collect()
