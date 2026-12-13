"""Reload exported MOZHI classifiers and run structured inference (no retraining).

The output dictionary is meant for the later RAG stage. The error-free status is filled in only when the exported
model was trained AND evaluated with error-free examples (see mozhi_classifier.json).
"""

import json
import os

import numpy as np

from .data import LABELS, normalize_text


class MozhiBertClassifier:
    def __init__(self, export_dir, device=None):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        with open(os.path.join(export_dir, "mozhi_classifier.json"), encoding="utf-8") as f:
            self.meta = json.load(f)
        assert self.meta["labels"] == LABELS, "label order mismatch"
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.tok = AutoTokenizer.from_pretrained(os.path.join(export_dir, "model"))
        self.model = AutoModelForSequenceClassification.from_pretrained(os.path.join(export_dir, "model"))
        self.model.to(self.device).eval()
        self.thr = np.array([self.meta["thresholds"][l] for l in LABELS])
        self.max_length = self.meta["max_length"]
        self._torch = torch

    def predict_proba(self, sentences, batch_size=256):
        torch = self._torch
        out = []
        for s in range(0, len(sentences), batch_size):
            b = [normalize_text(x) for x in sentences[s: s + batch_size]]
            enc = self.tok(b, padding=True, truncation=True, max_length=self.max_length, return_tensors="pt")
            with torch.no_grad():
                logits = self.model(input_ids=enc["input_ids"].to(self.device),
                                    attention_mask=enc["attention_mask"].to(self.device)).logits
            out.append(torch.sigmoid(logits.float()).cpu().numpy())
        return np.concatenate(out) if out else np.zeros((0, len(LABELS)), np.float32)

    def predict(self, sentences):
        single = isinstance(sentences, str)
        sents = [sentences] if single else list(sentences)
        probs = self.predict_proba(sents)
        ef = self.meta.get("error_free_detection", {})
        res = []
        for s, p in zip(sents, probs):
            pred = [l for l, v, t in zip(LABELS, p, self.thr) if v >= t]
            r = {"sentence": s, "normalized_sentence": normalize_text(s), "model": "IndicBERT v2 (MOZHI fine-tuned)",
                 "model_version": self.meta.get("exp_id"), "predicted_error_labels": pred,
                 "probabilities": {l: round(float(v), 6) for l, v in zip(LABELS, p)},
                 "thresholds": {l: float(t) for l, t in zip(LABELS, self.thr)}}
            if ef.get("supported"):
                r["error_detection_status"] = "errors_detected" if pred else "no_error_detected"
            else:
                r["error_detection_status"] = "not_supported"
            res.append(r)
        return res[0] if single else res


class MozhiBaselineClassifier:
    def __init__(self, export_dir):
        import joblib
        with open(os.path.join(export_dir, "mozhi_baseline.json"), encoding="utf-8") as f:
            self.meta = json.load(f)
        b = joblib.load(os.path.join(export_dir, "baseline.joblib"))
        assert b["labels"] == LABELS
        self.vec, self.clf = b["vectorizer"], b["classifier"]
        self.thr = np.array([self.meta["score_thresholds"][l] for l in LABELS])

    def predict(self, sentences):
        single = isinstance(sentences, str)
        sents = [sentences] if single else list(sentences)
        sc = self.clf.decision_function(self.vec.transform([normalize_text(x) for x in sents]))
        res = []
        for s, v in zip(sents, sc):
            pred = [l for l, a, t in zip(LABELS, v, self.thr) if a >= t]
            r = {"sentence": s, "normalized_sentence": normalize_text(s), "model": "TF-IDF + LinearSVC baseline",
                 "predicted_error_labels": pred,
                 "decision_scores_uncalibrated": {l: round(float(a), 6) for l, a in zip(LABELS, v)},
                 "error_detection_status": ("errors_detected" if pred else "no_error_detected")
                 if self.meta.get("error_free_detection", {}).get("supported") else "not_supported"}
            res.append(r)
        return res[0] if single else res
