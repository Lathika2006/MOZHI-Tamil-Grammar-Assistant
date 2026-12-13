"""MOZHI Phase 7 (RAG) configuration: models, chunking, retrieval defaults, storage paths and fingerprints.

Everything that changes an artifact is part of a fingerprint, so a stage is re-used only when its inputs and its
configuration are unchanged. Values here were fixed before any retrieval result was seen. Retrieval weights are
starting points; they are tuned on development queries only (evaluation.tune_on_dev).
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass, field

VERSION = "7.0.1"
SEED = 20261210

# ------------------------------------------------------------------------------------------- knowledge base
KB_VERSION = "1.2"
KB_MD = "MOZHI_Tamil_Grammar_Knowledge_Base.md"
KB_CSV = "MOZHI_Knowledge_Base_Index.csv"
# Public edition. The evaluations used the complete version 1.2: a046884187af397e… (md), ecb67ae1a9ac601b… (csv).
KB_SHA256 = {  # knowledge_base/v1.2 as built and validated on 2026-12-10 (CHANGELOG_v1.2 §1)
    KB_MD: "541d1a0ff70fe34f13631cf1765ac25566a53c9a09a5268349bda555d5b38a93",
    KB_CSV: "d3bd7951696fff33518a61567e109a317f3a68e1b4fdf50ce3825f2e45054893",
}
KB_EXPECTED = {"entries": 103, "eligible": 100, "excluded": ("MZ-NW-002", "MZ-NW-004", "MZ-WG-005")}

# ------------------------------------------------------------------------------------------------- labels
LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
LABEL_NAMES_EN = {  # as given in the Phase 7 approval
    "RWE_M": "Mayangoli", "RWE_KN": "Kuril Nedil", "SE_VA": "Vallina Mei Addition",
    "SE_VD": "Vallina Mei Deletion", "NWE_INS": "Insertion", "NWE_SUB": "Substitution",
    "NWE_DEL": "Deletion", "NWE_TPN": "Transposition"}
# Verified on the training split (KB v1.2 changelog §2): SE labels name the correction, NWE labels the corruption.
LABEL_SEMANTICS = {
    "RWE_M": "a confusable letter (ல/ள/ழ, ர/ற, ந/ன/ண) produced another valid word; the correction restores the intended letter",
    "RWE_KN": "a short/long vowel swap produced another valid word; the correction restores the intended vowel length",
    "SE_VA": "correction operation: a required vallina mei (க்/ச்/த்/ப்) is missing and must be ADDED",
    "SE_VD": "correction operation: an unnecessary vallina mei (க்/ச்/த்/ப்) is present and must be DELETED",
    "NWE_INS": "corruption operation: an extra letter was INSERTED, giving a non-word; the correction deletes it",
    "NWE_SUB": "corruption operation: a letter was SUBSTITUTED, giving a non-word; the correction restores it",
    "NWE_DEL": "corruption operation: a letter was DELETED, giving a non-word; the correction re-inserts it",
    "NWE_TPN": "corruption operation: two adjacent letters were TRANSPOSED, giving a non-word; the correction swaps them back",
}
LABEL_CARDS = {"RWE_M": "MZ-TX-002", "RWE_KN": "MZ-TX-003", "SE_VA": "MZ-TX-004", "SE_VD": "MZ-TX-005",
               "NWE_INS": "MZ-TX-006", "NWE_DEL": "MZ-TX-007", "NWE_SUB": "MZ-TX-008", "NWE_TPN": "MZ-TX-009"}
# Labels follow TamilSpell's generators (KB v1.2 §2): a missing sandhi ottru can be NWE_DEL, an extra one NWE_INS.
CROSS_LINKS = {"NWE_DEL": ("SE_VA",), "NWE_INS": ("SE_VD",), "SE_VA": ("SE_VD",), "SE_VD": ("SE_VA",)}

# ------------------------------------------------------------------------------------------ embedding models
@dataclass(frozen=True)
class ModelSpec:
    key: str
    hf_id: str
    revision: str
    dim: int
    max_tokens: int
    query_prefix: str
    passage_prefix: str
    chunking: str
    license: str
    pooling: str = "mean"
    normalize: bool = True
    weights_mb: int = 0          # size of model.safetensors at the pinned revision (Hugging Face API, 2026-12-10)

    def to_dict(self):
        return asdict(self)


MODELS = {
    "e5_base": ModelSpec("e5_base", "intfloat/multilingual-e5-base", "d128750597153bb5987e10b1c3493a34e5a4502a",
                         768, 512, "query: ", "passage: ", "e5_fields_v1", "MIT", weights_mb=1112),
    "e5_small": ModelSpec("e5_small", "intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3",
                          384, 512, "query: ", "passage: ", "e5_fields_v1", "MIT", weights_mb=471),
    "minilm": ModelSpec("minilm", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                        "e8f8c211226b894fcb81acc59f3b34ba3efd5f42", 384, 128, "", "", "minilm128_v1",
                        "Apache-2.0", weights_mb=471),
}
MODEL_ORDER = ["e5_small", "e5_base", "minilm"]       # smallest first: a memory problem shows up early
MODEL_NAMES = {"e5_base": "multilingual-e5-base", "e5_small": "multilingual-e5-small",
               "minilm": "paraphrase-multilingual-MiniLM-L12-v2"}
# Only what inference needs: safetensors weights, configs and tokenizer files (no pytorch_model.bin / tf / onnx).
ALLOW_PATTERNS = ["*.json", "model.safetensors", "sentencepiece.bpe.model", "tokenizer.json", "tokenizer_config.json",
                  "special_tokens_map.json", "1_Pooling/*", "modules.json", "sentence_bert_config.json"]

# ----------------------------------------------------------------------------------------------- chunking
RULE_FIELDS = ["Grammar category", "Error classification label", "Keywords", "Grammar rule in Tamil",
               "Detailed explanation in Tamil", "Short English explanation"]
EXAMPLE_FIELDS = ["Incorrect sentence", "Correct sentence", "Incorrect word or phrase", "Corrected word or phrase",
                  "Reason for correction", "Additional examples", "Exceptions and contextual conditions"]
METADATA_ONLY_FIELDS = ["Rule ID", "Rule title in Tamil", "Rule title in English", "Label verification status",
                        "Reference source", "Example type", "Review status", "Retrieval eligibility"]
SEPARATORS = ["\n**", "\n- ", "\n", "। ", ". ", "; ", ", ", " ", ""]

CHUNKING = {
    # E5: one rule chunk and one example chunk per entry; a chunk is split further only if it exceeds the budget.
    "e5_fields_v1": {"max_tokens": 512, "header": "{rule_id} | {title_ta} | {title_en}", "split_overlap_tokens": 40,
                     "safety_tokens": 2, "separators": SEPARATORS, "rule_fields": RULE_FIELDS,
                     "example_fields": EXAMPLE_FIELDS},
    # MiniLM: 128-token limit (sentence_bert_config.json max_seq_length); the same fields, split into small parts.
    "minilm128_v1": {"max_tokens": 128, "header": "{rule_id} | {title_ta}", "split_overlap_tokens": 16,
                     "safety_tokens": 2, "separators": SEPARATORS, "rule_fields": RULE_FIELDS,
                     "example_fields": EXAMPLE_FIELDS},
}

# ---------------------------------------------------------------------------------------------- retrieval
MODES = ("semantic", "label_filtered", "label_boosted", "oracle_boosted")


@dataclass
class RetrievalConfig:
    mode: str = "label_boosted"
    n_candidates: int = 40        # semantic candidate chunks
    m_per_label: int = 5          # extra chunks per confident label (filtered search), label_boosted/oracle only
    lam: float = 0.05             # boost per matched label (primary role); scaled by the label weight
    related_weight: float = 0.5   # role weight of a related (supplementary) label
    lam_cross: float = 0.0        # boost for cross-linked labels (CROSS_LINKS)
    taxonomy: str = "exclude"     # "exclude" (label cards returned separately) or a penalty such as "0.05"
    uncertain_factor: float = 0.5  # p >= factor * threshold counts as uncertain evidence (weight p / threshold)
    k: int = 5

    def to_dict(self):
        return asdict(self)

    def fingerprint(self):
        return fingerprint(self.to_dict())[:12]


# Development grid (fixed before tuning; selection rule in evaluation.select_config).
TUNING_GRID = {"lam": [0.0, 0.02, 0.05, 0.1, 0.2], "lam_cross": [0.0, 0.5], "uncertain_factor": [0.5, 1.0],
               "taxonomy": ["exclude", "0.05", "0.0"], "n_candidates": [20, 40, 80], "m_per_label": [0, 5]}
K_VALUES = [1, 3, 5, 10]
PRIMARY_METRIC = "mrr_lenient"         # model and configuration selection metric (development queries only)
MODEL_SELECTION_TOLERANCE = 0.02       # prefer the smaller/faster model if within this of the best dev MRR

# ---------------------------------------------------------------------------------------------- ChromaDB HNSW
# 7.0.1: ChromaDB's default ef_search (100) let HNSW miss true top-10 neighbours on the MiniLM collection (875
# near-duplicate-heavy chunks; mean overlap 0.9814 with exact search, observed on Kaggle). The KB is small, so the
# search beam is set above the largest collection: the graph search is then effectively exhaustive. ef_search is a
# search-time setting (no rebuild, no re-embedding); it is applied whenever a collection is opened. The build
# settings are ChromaDB 1.5.9's defaults written out, so all three collections share one graph configuration.
HNSW_SPACE = "cosine"
HNSW_BUILD = {"ef_construction": 100, "max_neighbors": 16}
HNSW_EF_SEARCH = 1024
AGREEMENT_MIN_OVERLAP = 0.99           # HNSW vs exact top-10 overlap required by verify (unchanged)
TIE_TOLERANCE = 1e-6                   # cosine values this close are ties: either chunk is a correct k-th result

# ------------------------------------------------------------------------------------------------- storage
DRIVE = {  # relative to MyDrive/MOZHI
    "code": "code/step7/mozhi_rag",
    "code_step6": "code/step6/mozhi6",
    "kb": "knowledge_base/v1.2",
    "rag_eval": "data/rag_eval/v1",
    "classifier_export": "experiments/tamilspell_v1/M1_100k/export_v2",
    "rag": "rag",
    "manifests": "rag/manifests",
    "chunks": "rag/chunks",
    "embeddings": "rag/embeddings",
    "chroma": "rag/chroma",
    "eval": "rag/eval",
    "reports": "rag/reports",
    "lease": "rag/RUNNING.json",
}


def local_root(platform: str) -> str:
    """Runtime-local working folder (never inside OneDrive)."""
    if os.environ.get("MOZHI_RAG_LOCAL"):
        return os.environ["MOZHI_RAG_LOCAL"]
    if platform == "kaggle":
        return "/kaggle/tmp/mozhi_rag" if os.path.isdir("/kaggle/tmp") else "/kaggle/working/mozhi_rag"
    if platform == "colab":
        return "/content/mozhi_rag"
    return os.path.join(os.path.expanduser("~"), "mozhi_local")


LOCAL_SUBDIRS = ("hf_cache", "kb", "chunks", "embeddings", "chroma", "eval", "reports", "manifests", "models",
                 "rag_eval", "tmp")


def assert_not_onedrive(path: str):
    p = os.path.abspath(path).lower()
    if "onedrive" in p:
        raise RuntimeError(f"refusing to use {path!r}: an active ChromaDB / cache must not live inside OneDrive")


# ---------------------------------------------------------------------------------------------- fingerprints
def fingerprint(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: str, chunk=1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def collection_name(model_key: str, chunk_config: str, embed_fp: str) -> str:
    """ChromaDB collection name: versioned by KB, model, chunking and the embedding fingerprint."""
    return f"mozhi_kb{KB_VERSION.replace('.', '')}_{model_key}_{chunk_config}_{embed_fp[:8]}"


@dataclass
class Approvals:
    """Gates. The notebook's section 1 sets these; nothing here defaults to True."""
    download_models: bool = False          # remote runtime: allowed to download the three embedding models
    rebuild_collections: bool = False      # replace a collection whose manifest does not match
    annotations_approved: bool = False     # the team approved annotation_review.csv (section 15)
    final_evaluation: bool = False         # run the held-out final evaluation once (section 22)
    takeover_lease: bool = False           # take over a stale lease from a dead session
    extra: dict = field(default_factory=dict)
