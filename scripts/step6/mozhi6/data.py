"""Data loading for MOZHI Phase 6.

Model input  : the `text` column of the subset files (the incorrect sentence, or an error-free correct sentence),
               or `incorrect_sentence` of the full split files.
Model targets: the 8 binary label columns.
No other column (correct sentence, annotation, error_category_id, edit distance, ids, subset or group ids)
is ever returned as a model input. They are kept only as metadata for auditing and evaluation breakdowns.
"""

import csv
import json
import os
import platform
import re
import sys
import unicodedata

import numpy as np

csv.field_size_limit(2**31 - 1)

LABELS = ["RWE_M", "RWE_KN", "SE_VA", "SE_VD", "NWE_INS", "NWE_SUB", "NWE_DEL", "NWE_TPN"]
# Each validated row has at most one label per family; this is used for diagnostics only.
FAMILIES = {"RWE": [0, 1], "SE": [2, 3], "NWE": [4, 5, 6, 7]}
_WS = re.compile(r"\s+")


def normalize_text(s):
    """Same normalization as Steps 3 and 4: NFC, collapse whitespace, then strip.

    Python's \\s does not match U+200B/U+200C/U+200D, so zero-width characters are preserved.
    """
    return _WS.sub(" ", unicodedata.normalize("NFC", s)).strip()


class Examples:
    """A light container for texts, labels and audit-only metadata (parallel arrays)."""

    def __init__(self, text, y, example_id, example_type, source_subset, component_id, name=""):
        self.text = list(text)
        self.y = np.asarray(y, dtype=np.uint8).reshape(-1, len(LABELS))
        self.example_id = list(example_id)
        self.example_type = np.asarray(example_type)
        self.source_subset = np.asarray(source_subset)
        self.component_id = np.asarray(component_id)
        self.name = name

    def __len__(self):
        return len(self.text)

    def head(self, n, name=None):
        return Examples(self.text[:n], self.y[:n], self.example_id[:n], self.example_type[:n],
                        self.source_subset[:n], self.component_id[:n], name or f"{self.name}[:{n}]")

    def stats(self):
        n = len(self)
        pos = self.y.sum(0)
        return {
            "name": self.name, "examples": n,
            "error_rows": int((self.example_type == "error").sum()),
            "error_free_rows": int((self.example_type == "error_free").sum()),
            "distinct_groups": int(len(set(self.component_id.tolist()))),
            "label_positives": {l: int(pos[i]) for i, l in enumerate(LABELS)},
            "label_prevalence_pct": {l: round(float(pos[i]) / max(n, 1) * 100, 3) for i, l in enumerate(LABELS)},
        }


def load_examples(path, name=None):
    """Load a subset or error-free file (column `text`) or a full split file (column `incorrect_sentence`)."""
    text, y, eid, et, ss, cid = [], [], [], [], [], []
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        h = next(r)
        ix = {k: i for i, k in enumerate(h)}
        li = [ix[l] for l in LABELS]
        subset_schema = "text" in ix
        tcol = ix["text"] if subset_schema else ix["incorrect_sentence"]
        for row in r:
            text.append(row[tcol])
            y.append([int(row[i]) for i in li])
            if subset_schema:
                eid.append(row[ix["example_id"]]); et.append(row[ix["example_type"]])
            else:
                eid.append("r" + row[ix["row_id"]]); et.append("error")
            ss.append(row[ix["source_subset"]]); cid.append(row[ix["component_id"]])
    return Examples(text, np.array(y, np.uint8), eid, et, ss, cid, name or os.path.basename(path))


def concat(parts, name):
    return Examples(sum((p.text for p in parts), []), np.concatenate([p.y for p in parts]),
                    sum((p.example_id for p in parts), []),
                    np.concatenate([p.example_type for p in parts]), np.concatenate([p.source_subset for p in parts]),
                    np.concatenate([p.component_id for p in parts]), name)


def load_eval_set(split_csv, error_free_csv, name):
    """Full validation or test split plus that split's error-free examples."""
    return concat([load_examples(split_csv), load_examples(error_free_csv)], name)


def pos_weight(y, cap=10.0):
    """Per-label positive-class weight sqrt(neg/pos), capped. Computed on the TRAINING subset only."""
    y = np.asarray(y)
    pos = y.sum(0).astype(np.float64)
    neg = len(y) - pos
    if (pos == 0).any():
        raise ValueError(f"Some labels have no positives in the training subset: {dict(zip(LABELS, pos))}")
    return np.minimum(cap, np.sqrt(neg / pos)).astype(np.float32)


def environment_info():
    info = {"python": sys.version.split()[0], "platform": platform.platform()}
    for mod in ("torch", "transformers", "tokenizers", "sklearn", "numpy", "scipy", "safetensors", "joblib"):
        try:
            info[mod] = __import__(mod).__version__
        except Exception as e:  # noqa: BLE001
            info[mod] = f"missing ({type(e).__name__})"
    try:
        import torch
        info["cuda_available"] = bool(torch.cuda.is_available())
        if torch.cuda.is_available():
            p = torch.cuda.get_device_properties(0)
            info["gpu"] = p.name
            info["gpu_memory_gb"] = round(p.total_memory / 1024**3, 2)
            info["gpu_capability"] = f"{p.major}.{p.minor}"
            info["bf16_supported"] = bool(torch.cuda.is_bf16_supported())
    except Exception:  # noqa: BLE001
        pass
    return info


def write_json(path, obj):
    """Atomic JSON write (temporary file, then rename)."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=_json_default)
    os.replace(tmp, path)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))
