"""Retrieval modes and the structured evidence package.

Modes (config.MODES):
  semantic        cosine similarity only (no classifier).
  label_filtered  EXPERIMENTAL comparison: search only chunks of the predicted labels (falls back to semantic when
                  no label is predicted). This mode CAN exclude the right rule; it is not the production approach.
  label_boosted   PRODUCTION: semantic candidates (no filter) + a few extra candidates per confident label, then
                  score = best chunk cosine + label boost (classifier confidence x label role) + optional
                  cross-family boost - taxonomy penalty. Rules of other labels are never excluded.
  oracle_boosted  REFERENCE ONLY: label_boosted with the gold labels in place of the predictions. It measures the
                  effect of classifier errors; it is not a deployable system and not assumed to be an upper bound.

Results are aggregated to unique rule IDs (the best chunk represents its rule), so a rule appears once.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

import numpy as np

from . import config as C
from .classifier_bridge import label_states


# ------------------------------------------------------------------------------------------------ backends
class ExactBackend:
    """Exact cosine search over normalised embeddings (numpy). Used for development tuning; its results are checked
    against ChromaDB's HNSW results (vector_store.ChromaIndex.agreement)."""

    def __init__(self, chunk_ids, rule_ids, emb, chunk_labels, chunk_types=None):
        self.ids = list(chunk_ids)
        self.rule_ids = list(rule_ids)
        self.emb = np.asarray(emb, dtype=np.float32)
        self.types = list(chunk_types or [""] * len(self.ids))
        self.lab = {l: np.array([l in cl for cl in chunk_labels]) for l in C.LABELS}

    def search(self, qvec, n, label=None):
        s = self.emb @ np.asarray(qvec, dtype=np.float32)
        idx = np.flatnonzero(self.lab[label]) if label else np.arange(len(self.ids))
        if not len(idx):
            return []
        top = idx[np.argsort(-s[idx], kind="stable")[:n]]
        return [(self.ids[i], self.rule_ids[i], float(s[i]), self.types[i]) for i in top]


class ChromaBackend:
    def __init__(self, index):
        self.index = index

    def search(self, qvec, n, label=None):
        where = {f"label_{label}": True} if label else None
        hits = self.index.query([qvec], n, where=where)[0]
        return [(cid, m["rule_id"], sim, m.get("chunk_type", "")) for cid, sim, m in hits]


# -------------------------------------------------------------------------------------------------- results
@dataclass
class RuleHit:
    rule_id: str
    score: float
    semantic: float
    boost: float = 0.0
    cross: float = 0.0
    penalty: float = 0.0
    matched_labels: list = field(default_factory=list)
    retrieved_by: list = field(default_factory=list)
    best_chunk_id: str = ""
    best_chunk_type: str = ""
    n_chunks: int = 0


@dataclass
class RetrievalResult:
    mode: str
    status: str
    ranked: list                 # [RuleHit], all candidate rules, best first
    label_states: dict           # {label: [state, weight]}
    taxonomy_hits: list          # taxonomy entries found semantically (not ranked when excluded)
    config: dict
    seconds: float = 0.0

    def top(self, k):
        return [h.rule_id for h in self.ranked[:k]]


class Retriever:
    def __init__(self, kb, backend):
        self.kb, self.backend = kb, backend
        self.info = {rid: (e.labels, e.label_role, e.kind) for rid, e in kb.entries.items()}

    def _role(self, rid, label, cfg):
        labels, role, _ = self.info[rid]
        if label not in labels:
            return 0.0
        return 1.0 if role == "primary" else cfg.related_weight

    def retrieve(self, qvec, cfg: C.RetrievalConfig, pred: dict | None = None, gold_labels=None) -> RetrievalResult:
        t0 = time.perf_counter()
        mode = cfg.mode
        if mode not in C.MODES:
            raise ValueError(f"unknown mode {mode}")
        states = {}
        if mode in ("label_filtered", "label_boosted") and pred is not None:
            states = label_states(pred["probabilities"], pred["thresholds"], cfg.uncertain_factor)
        if mode == "oracle_boosted":
            states = {l: ("confident", 1.0) for l in (gold_labels or [])}
        confident = [l for l, (s, _) in states.items() if s == "confident"]
        if mode == "semantic":
            status = "semantic_only"
        elif mode == "oracle_boosted":
            status = "oracle_labels" if confident else "oracle_no_error"
        elif confident:
            status = "errors_predicted"
        elif states:
            status = "uncertain"
        else:
            status = "no_error_predicted"

        cand = {}                                         # chunk_id -> (rule_id, sim, type, via)

        def add(hits, via):
            for cid, rid, sim, ctype in hits:
                if cid in cand:
                    cand[cid][3].add(via)
                else:
                    cand[cid] = [rid, sim, ctype, {via}]

        if mode == "label_filtered" and confident:
            for l in confident:
                add(self.backend.search(qvec, cfg.n_candidates, label=l), f"filter:{l}")
        else:
            add(self.backend.search(qvec, cfg.n_candidates), "semantic" if mode != "label_filtered"
                else "semantic_fallback")
            if mode in ("label_boosted", "oracle_boosted") and cfg.m_per_label > 0:
                for l in confident:
                    add(self.backend.search(qvec, cfg.m_per_label, label=l), f"label:{l}")

        rules = {}
        for cid, (rid, sim, ctype, via) in cand.items():
            r = rules.get(rid)
            if r is None:
                rules[rid] = r = RuleHit(rule_id=rid, score=sim, semantic=sim, best_chunk_id=cid, best_chunk_type=ctype)
            elif sim > r.semantic:
                r.semantic, r.best_chunk_id, r.best_chunk_type = sim, cid, ctype
            r.retrieved_by = sorted(set(r.retrieved_by) | via)
            r.n_chunks += 1

        taxonomy_hits = []
        ranked = []
        tau = None if cfg.taxonomy == "exclude" else float(cfg.taxonomy)
        for rid, r in rules.items():
            labels, role, kind = self.info[rid]
            if kind == "taxonomy":
                taxonomy_hits.append((rid, r.semantic))
                if tau is None:
                    continue
                r.penalty = tau
            if mode in ("label_boosted", "oracle_boosted"):
                for l, (s, w) in states.items():
                    rr = self._role(rid, l, cfg)
                    if rr:
                        r.boost += cfg.lam * w * rr
                        r.matched_labels.append(l)
                    elif cfg.lam_cross:
                        for x in C.CROSS_LINKS.get(l, ()):
                            rx = self._role(rid, x, cfg)
                            if rx:
                                r.cross += cfg.lam * cfg.lam_cross * w * rx
                                r.matched_labels.append(f"{x} (cross from {l})")
                                break
            elif mode == "label_filtered":
                r.matched_labels = [l for l in confident if l in labels]
            r.score = r.semantic + r.boost + r.cross - r.penalty
            ranked.append(r)
        ranked.sort(key=lambda h: (-h.score, h.rule_id))
        taxonomy_hits.sort(key=lambda x: -x[1])
        return RetrievalResult(mode=mode, status=status, ranked=ranked,
                               label_states={l: [s, round(w, 4)] for l, (s, w) in states.items()},
                               taxonomy_hits=taxonomy_hits[:3], config=cfg.to_dict(),
                               seconds=time.perf_counter() - t0)


# ------------------------------------------------------------------------------------------- evidence package
OUTPUT_FIELDS = [  # the mandatory final MOZHI output (Phase 8 fills the generated parts)
    ("original_sentence", "அசல் வாக்கியம்"), ("corrected_sentence", "திருத்தப்பட்ட வாக்கியம்"),
    ("detected_errors", "கண்டறியப்பட்ட பிழைகள்"), ("grammar_explanation", "இலக்கண விளக்கம்"),
    ("applicable_rules", "இலக்கண விதிகள்"), ("rule_application", "விதியின் பயன்பாடு"),
    ("rule_reference", "ஆதாரம்")]


def build_evidence(result: RetrievalResult, kb, sentence: str, pred: dict | None, k: int,
                   config_fingerprint: str = "", model_key: str = "") -> dict:
    """Structured evidence for later LLM grounding. Nothing here is generated text: every rule field is copied
    verbatim from the knowledge base, with its rule ID and source reference."""
    import unicodedata
    norm = " ".join(unicodedata.normalize("NFC", sentence).split())
    detected = []
    for l, (state, w) in sorted(result.label_states.items(), key=lambda x: C.LABELS.index(x[0])):
        card = kb.entries[C.LABEL_CARDS[l]]
        detected.append({"label": l, "name_en": C.LABEL_NAMES_EN[l], "name_ta": card.title_ta,
                         "semantics": C.LABEL_SEMANTICS[l], "state": state, "weight": w,
                         "probability": (pred or {}).get("probabilities", {}).get(l),
                         "threshold": (pred or {}).get("thresholds", {}).get(l), "label_card_rule_id": card.rule_id})
    rules = []
    for rank, h in enumerate(result.ranked[:k], 1):
        e = kb.entries[h.rule_id]
        f = e.fields
        rules.append({
            "rank": rank, "rule_id": e.rule_id, "title_ta": e.title_ta, "title_en": e.title_en,
            "category": e.category, "labels": e.labels, "label_role": e.label_role,
            "matched_labels": h.matched_labels, "retrieved_by": h.retrieved_by,
            "scores": {"final": round(h.score, 6), "semantic": round(h.semantic, 6), "label_boost": round(h.boost, 6),
                       "cross_boost": round(h.cross, 6), "taxonomy_penalty": round(h.penalty, 6)},
            "best_chunk": {"chunk_id": h.best_chunk_id, "chunk_type": h.best_chunk_type},
            "grammar_rule_ta": f["Grammar rule in Tamil"], "explanation_ta": f["Detailed explanation in Tamil"],
            "explanation_en": f["Short English explanation"],
            "example": {"incorrect_sentence": f["Incorrect sentence"], "correct_sentence": f["Correct sentence"],
                        "incorrect_phrase": f["Incorrect word or phrase"],
                        "corrected_phrase": f["Corrected word or phrase"], "reason": f["Reason for correction"]},
            "additional_examples": f["Additional examples"], "exceptions": f["Exceptions and contextual conditions"],
            "source_ids": e.source_ids, "source_reference": f["Reference source"],
            "label_verification_status": e.label_status, "label_mapping_status": e.label_mapping_status,
            "review_status": e.review_status, "expert_review_status": e.expert_review_status,
            "low_confidence": result.status in ("no_error_predicted", "oracle_no_error"),
        })
    per_label = {}
    for d in detected:
        per_label[d["label"]] = [r["rule_id"] for r in rules
                                 if d["label"] in r["labels"] or any(m.startswith(d["label"]) or
                                                                     f"from {d['label']}" in m
                                                                     for m in r["matched_labels"])]
    cards = [{"label": d["label"], "rule_id": d["label_card_rule_id"], "title_ta": d["name_ta"],
              "definition_ta": kb.entries[d["label_card_rule_id"]].fields["Grammar rule in Tamil"],
              "definition_en": kb.entries[d["label_card_rule_id"]].fields["Short English explanation"]}
             for d in detected]
    notes = ["The classifier predicts sentence-level error categories only; it does not locate the error or "
             "produce a correction.",
             "Knowledge-base content is AI-compiled and source-checked; it has not been reviewed by a Tamil expert."]
    if result.status == "no_error_predicted":
        notes.append("No label reached its threshold: the sentence may be error-free (the classifier's error-free "
                     "false-alarm rate on the test split was 0.1382, and it can also miss errors). Rules below are "
                     "semantic matches marked low_confidence.")
    if result.status == "uncertain":
        notes.append("Only uncertain label evidence (below threshold): treat the category as a hint.")
    if result.mode == "label_filtered":
        notes.append("label_filtered is an experimental comparison mode and can exclude relevant rules.")
    if result.mode == "oracle_boosted":
        notes.append("oracle_boosted uses gold labels: reference experiment only, not a deployable result.")
    return {
        "schema": "mozhi.rag.evidence/1", "original_sentence": sentence, "normalized_sentence": norm,
        "status": result.status, "mode": result.mode, "model": model_key, "k": k,
        "detected_errors": detected, "rules": rules, "per_label_rules": per_label, "label_cards": cards,
        "taxonomy_hits": [{"rule_id": r, "semantic": round(s, 6)} for r, s in result.taxonomy_hits],
        "output_template": {name: {"heading_ta": ta, "value": None} for name, ta in OUTPUT_FIELDS} | {
            "original_sentence": {"heading_ta": "அசல் வாக்கியம்", "value": sentence},
            "detected_errors": {"heading_ta": "கண்டறியப்பட்ட பிழைகள்",
                                "value": [f"{d['label']} — {d['name_en']}" for d in detected if d["state"] == "confident"]},
            "applicable_rules": {"heading_ta": "இலக்கண விதிகள்", "value": [r["rule_id"] for r in rules]},
            "rule_reference": {"heading_ta": "ஆதாரம்",
                               "value": [{"rule_id": r["rule_id"], "source_ids": r["source_ids"]} for r in rules]}},
        "phase8_todo": ["corrected_sentence", "grammar_explanation", "rule_application"],
        "notes": notes, "config_fingerprint": config_fingerprint, "retrieval_config": result.config,
        "classifier": {"probabilities": (pred or {}).get("probabilities"), "thresholds": (pred or {}).get("thresholds"),
                       "predicted_labels": (pred or {}).get("predicted_labels")},
        "seconds": round(result.seconds, 6),
    }


def hit_to_dict(h: RuleHit) -> dict:
    return asdict(h)
