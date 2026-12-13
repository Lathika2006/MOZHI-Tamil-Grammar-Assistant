"""Runtime compatibility adapters for Phase 8. Nothing here changes an exported artifact on disk or on Drive.

The Phase 6 classifier export (M1_100k/export_v2) was saved with transformers 5. Its tokenizer_config.json therefore names
the class "TokenizersBackend", which transformers 4.x (required by vLLM 0.18.1: transformers < 5) does not have.
The tokenizer itself is the fast tokenizer in tokenizer.json (vocabulary, normaliser, pre-tokeniser and the
[CLS] ... [SEP] post-processor). Loading that same file with PreTrainedTokenizerFast gives identical token IDs. The
model weights (BertForSequenceClassification, safetensors) load unchanged.

Every adapted load is verified: §9 re-predicts stored Phase 7 queries and must reproduce the cached Phase 7
probabilities and labels.
"""
from __future__ import annotations

import json
import os
import types

SPECIAL = ("unk_token", "sep_token", "pad_token", "cls_token", "mask_token", "bos_token", "eos_token")
PLAIN = ("model_max_length", "padding_side", "truncation_side", "clean_up_tokenization_spaces")


def _token(v):
    return v.get("content") if isinstance(v, dict) else v


def load_tokenizer(model_dir: str):
    """(tokenizer, how). Normal AutoTokenizer first; the fast-tokenizer fallback only for an unknown tokenizer class."""
    from transformers import AutoTokenizer
    try:
        return AutoTokenizer.from_pretrained(model_dir), "AutoTokenizer"
    except ValueError as e:
        if "does not exist or is not currently imported" not in str(e):
            raise
        reason = str(e)
    tj = os.path.join(model_dir, "tokenizer.json")
    if not os.path.exists(tj):
        raise RuntimeError(f"{reason}; and no tokenizer.json to fall back on in {model_dir}")
    from transformers import PreTrainedTokenizerFast
    cfg = {}
    for n in ("special_tokens_map.json", "tokenizer_config.json"):          # tokenizer_config.json takes precedence
        p = os.path.join(model_dir, n)
        if os.path.exists(p):
            cfg.update(json.load(open(p, encoding="utf-8")))
    kw = {k: _token(cfg[k]) for k in SPECIAL if cfg.get(k) is not None}
    kw.update({k: cfg[k] for k in PLAIN if k in cfg})
    tok = PreTrainedTokenizerFast(tokenizer_file=tj, **kw)
    return tok, f"PreTrainedTokenizerFast(tokenizer.json) fallback for: {reason[:120]}"


def adapt_infer(mozhi6_infer):
    """A module-like object whose MozhiBertClassifier loads the tokenizer through load_tokenizer().
    Prediction code (normalisation, batching, thresholds, output) is the original mozhi6.infer code."""
    base = mozhi6_infer.MozhiBertClassifier
    if (getattr(base, "_mozhi8_adapted", False) or not isinstance(base, type)
            or getattr(base, "__module__", "") != "mozhi6.infer"):           # test stand-ins are used as they are
        return mozhi6_infer

    class MozhiBertClassifier(base):
        _mozhi8_adapted = True

        def __init__(self, export_dir, device=None):
            import numpy as np
            import torch
            from transformers import AutoModelForSequenceClassification
            with open(os.path.join(export_dir, "mozhi_classifier.json"), encoding="utf-8") as f:
                self.meta = json.load(f)
            labels = getattr(mozhi6_infer, "LABELS", None)
            if labels is not None:
                assert self.meta["labels"] == labels, "label order mismatch"
            self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
            mdir = os.path.join(export_dir, "model")
            self.tok, self.tokenizer_load = load_tokenizer(mdir)
            self.model = AutoModelForSequenceClassification.from_pretrained(mdir)
            self.model.to(self.device).eval()
            self.thr = np.array([self.meta["thresholds"][l] for l in self.meta["labels"]])
            self.max_length = self.meta["max_length"]
            self._torch = torch

    return types.SimpleNamespace(MozhiBertClassifier=MozhiBertClassifier,
                                 MozhiBaselineClassifier=getattr(mozhi6_infer, "MozhiBaselineClassifier", None),
                                 __name__=getattr(mozhi6_infer, "__name__", "mozhi6.infer") + "+mozhi8_compat")
