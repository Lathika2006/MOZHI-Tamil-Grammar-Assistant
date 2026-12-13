"""MOZHI Phase 8 configuration: candidate LLMs, inference settings, experiment conditions, storage, approvals.

Everything that can change a generated output (model revision, quantisation, backend, prompt version, decoding,
evidence, condition, number of rules R) is part of a run fingerprint. Report and figure code is not, so changing
it never re-runs inference. Values here were fixed before any LLM output was seen.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass, field

from . import __version__

VERSION = __version__
SEED = 20261211

# ------------------------------------------------------------------------------------------ frozen Phase 7
RAG_FINAL_CONFIG_FP = "9e6290a4d74595ba"      # rag/eval/final_config.json (Phase 7 report, Part J)
RAG_MODEL_KEY = "e5_base"
RAG_K = 10                                    # frozen retrieval depth; never changed here
LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
OTHER = "OTHER"
CATEGORIES = LABELS + [OTHER]
OTHER_SUBTYPES = ["agreement", "case_marker", "tense", "word_choice", "spelling_other", "punctuation", "other"]


# ------------------------------------------------------------------------------------------- candidate LLMs
@dataclass(frozen=True)
class LLMSpec:
    key: str
    name: str
    family: str
    awq_id: str                 # official 4-bit AWQ checkpoint (vLLM backend)
    awq_revision: str
    base_id: str                # official bf16 checkpoint (transformers + bitsandbytes NF4 fallback)
    base_revision: str
    params_b: float
    awq_gb: float               # safetensors size at the pinned revision (Hugging Face API, 2026-12-11)
    base_gb: float
    license: str
    license_note: str
    chat_kwargs: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


LLMS = {
    "qwen25_3b": LLMSpec(
        "qwen25_3b", "Qwen2.5-3B-Instruct", "qwen2.5", "Qwen/Qwen2.5-3B-Instruct-AWQ",
        "3559b226e8ce77211e2c1bd7ddfb7686fec4d6dd", "Qwen/Qwen2.5-3B-Instruct",
        "aa8e72537993ba99e69dfaafa59ed015b17504d1", 3.09, 2.69, 6.17, "qwen-research",
        "Qwen Research License: research and evaluation only, NOT for commercial use or deployment"),
    "qwen25_7b": LLMSpec(
        "qwen25_7b", "Qwen2.5-7B-Instruct", "qwen2.5", "Qwen/Qwen2.5-7B-Instruct-AWQ",
        "b25037543e9394b818fdfca67ab2a00ecc7dd641", "Qwen/Qwen2.5-7B-Instruct",
        "a09a35458c702b33eeacc393d103063234e8bc28", 7.62, 5.57, 15.23, "apache-2.0",
        "Apache-2.0: research and commercial use permitted (keep licence and notices)"),
    "qwen3_8b": LLMSpec(
        "qwen3_8b", "Qwen3-8B (non-thinking mode)", "qwen3", "Qwen/Qwen3-8B-AWQ",
        "4da05a8edb55c6046cce958586c33b61da07bb79", "Qwen/Qwen3-8B",
        "b968826d9c46dd6066d109eabc6255188de91218", 8.19, 6.10, 16.38, "apache-2.0",
        "Apache-2.0: research and commercial use permitted (keep licence and notices)",
        chat_kwargs={"enable_thinking": False}),
}
LLM_ORDER = ["qwen25_3b", "qwen25_7b", "qwen3_8b"]          # smallest first: a memory problem shows up early
LICENSE_RANK = {"apache-2.0": 0, "qwen-research": 1}       # selection tie-break: more permissive first
TOKENIZER_FILES = ["tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt", "generation_config.json",
                   "config.json"]
LLM_ALLOW = ["*.json", "*.safetensors", "merges.txt", "vocab.json", "LICENSE*", "README.md"]

BACKENDS = {
    "vllm": {"quantization": "awq", "dtype": "float16", "weights": "awq"},
    "hf": {"quantization": "bnb-nf4", "dtype": "float16", "weights": "base"},
    "mock": {"quantization": "none", "dtype": "none", "weights": "none"},
}
VLLM_VERSION = "0.18.1"           # pinned in llm.ipynb §2. Python 3.10-3.13 (Kaggle 3.13, Colab 3.12); V1 engine with
                                  # Triton attention on T4 (sm75); AWQ kernel min. capability 7.5; float16 (no bf16 on T4);
                                  # JSON via StructuredOutputsParams (xgrammar). 0.9.2 was dropped: it requires Python < 3.13
INFERENCE = {                      # part of every run fingerprint
    "attention_backend": "TRITON_ATTN",  # T4: FLASH_ATTN unsupported, FLASHINFER fails to build on Kaggle (-lcuda)
    "max_model_len": 10240,           # Stage B with R = 10 needs about 7.1k prompt + 0.9k output tokens
    "gpu_memory_utilization": 0.88,
    "max_num_seqs": 32,
    "enforce_eager": False,
    "enable_prefix_caching": True,
    "hf_batch_size": 4,
}

# ----------------------------------------------------------------------------------------------- decoding
DECODING = {"temperature": 0.0, "top_p": 1.0, "seed": SEED,
            "max_tokens": {"A": 384, "B": 900, "S": 2048, "JUDGE": 400}}
REPAIR_ATTEMPTS = 1                # one repair retry with the validator's feedback, then abstain / uncertain

# ------------------------------------------------------------------------------------- experiment design
CONDITIONS = {
    "B0": {"name": "No change (identity)", "llm": False, "labels": None, "evidence": None},
    "B1": {"name": "LLM only", "llm": True, "labels": None, "evidence": None},
    "B2": {"name": "LLM + classifier", "llm": True, "labels": "predicted", "evidence": None},
    "B3": {"name": "LLM + semantic RAG", "llm": True, "labels": None, "evidence": "semantic"},
    "B4": {"name": "LLM + classifier-guided RAG", "llm": True, "labels": "predicted", "evidence": "label_boosted"},
    "B5": {"name": "Oracle labels + RAG (reference)", "llm": True, "labels": "gold", "evidence": "oracle_boosted"},
}
PROPOSED = "B4"
R_VALUES = [3, 5, 10]              # rules given to the LLM (retrieval K stays 10)
DEFAULT_R = 5
ARCHITECTURES = ["two_stage", "single_call"]
EXPLAIN_CONDITIONS = ["B4", "B3"]  # explanations generated in the final evaluation
PILOT_EXPLAIN_N = 40               # dev inputs whose verified errors are explained in the model pilot
SMOKE_N = {"A": 8, "B": 4, "S": 4}
SHARD_SIZE = 25
FLUSH_EVERY = 5                    # query-level checkpoint: partial shard uploaded every N finished inputs

# ------------------------------------------------------------------------- validation limits (pre-registered)
MAX_EDIT_RATIO = 0.40              # grapheme edit distance / original length; above -> over-edit
MAX_WORD_DELTA = 1                 # words added or removed by a correction
MIN_TAMIL_RATIO = 0.60             # share of Tamil letters among letters in explanation_tamil
MAX_EXPLANATION_WORDS = 120
MIN_STEPS, MAX_STEPS = 2, 6

# ------------------------------------------------------------------------------- model selection (pre-registered)
SELECTION = {"json_valid_min": 0.95, "false_correction_max": 0.20, "metric": "f05_grapheme", "tolerance": 0.02,
             "rule": "exclude JSON validity < 0.95 or false-correction rate > 0.20 (dev, condition B4, R=5); "
                     "best dev grapheme F0.5; within 0.02 -> faster (median seconds per input), then more "
                     "permissive licence"}
PRIMARY_METRIC = "f05_grapheme"
HOLM_COMPARISONS = [("B1", "B4"), ("B2", "B4"), ("B3", "B4"), ("B4", "B5")]

# ------------------------------------------------------------------------------------------------- storage
DRIVE = {  # relative to MyDrive/MOZHI
    "code": "code/step8/mozhi_llm",
    "llm": "llm",
    "manifests": "llm/manifests",
    "cache": "llm/cache",
    "runs": "llm/runs",
    "config": "llm/config",
    "reports": "llm/reports",
    "rubric": "llm/rubric",
    "audit": "llm/audit",
    "lease": "llm/RUNNING.json",
    "llm_eval": "data/llm_eval/v1",
}
LLM_EVAL_FILES = ["inputs_new_draft.jsonl", "build_summary.json", "review_new_inputs.csv",
                  "lexicon_train_v1.txt.gz", "lexicon_summary.json"]
FROZEN_FILES = ["inputs_dev.jsonl", "inputs_final.jsonl", "checksums.json"]


def local_root(platform: str) -> str:
    if os.environ.get("MOZHI_LLM_LOCAL"):
        return os.environ["MOZHI_LLM_LOCAL"]
    if platform == "kaggle":
        for c in ("/kaggle/tmp/mozhi_llm", "/tmp/mozhi_llm", "/kaggle/working/mozhi_llm"):
            try:
                os.makedirs(c, exist_ok=True)
                return c
            except OSError:
                continue
    if platform == "colab":
        return "/content/mozhi_llm"
    return os.path.join(os.path.expanduser("~"), "mozhi_local_llm")


LOCAL_SUBDIRS = ("hf_cache", "rag", "llm_eval", "cache", "runs", "reports", "models", "tmp", "rubric")


def assert_not_onedrive(path: str):
    if "onedrive" in os.path.abspath(path).lower():
        raise RuntimeError(f"refusing to use {path!r}: runtime caches must not live inside OneDrive")


# --------------------------------------------------------------------------------------------- fingerprints
def fingerprint(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def sha256_file(path: str, chunk=1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def md5_file(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


@dataclass
class Approvals:
    """Gates (llm.ipynb §1). Nothing defaults to True."""
    download_models: bool = False      # tokenizers, E5-base, classifier export, LLM weights -> remote runtime only
    eval_set: bool = False             # freeze the Phase 8 evaluation set (after reviewing review_new_inputs.csv)
    gpu_smoke: bool = False            # first real GPU inference: small smoke test per candidate
    pilot: bool = False                # model comparison on development inputs
    dev_ablations: bool = False        # conditions B1-B5, R in {3,5,10}, single-call (development inputs)
    final_evaluation: bool = False     # held-out final evaluation, once, with the frozen LLM configuration
    ai_judge: bool = False             # AI-assisted rubric scoring with a different open model
    rebuild: bool = False              # replace an artifact whose fingerprint changed
    mixed_hardware: bool = False       # resume a run on a different GPU / software stack (documented)
    takeover_lease: bool = False
    extra: dict = field(default_factory=dict)
