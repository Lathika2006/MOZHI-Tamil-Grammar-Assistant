"""Rule-aware, token-checked chunking.

Per eligible entry:
  rule chunk     header + RULE_FIELDS     (category, labels, keywords, grammar rule, explanations)
  example chunk  header + EXAMPLE_FIELDS  (sentences, phrases, reason, additional examples, exceptions)
The reference text, label/review status and eligibility go to metadata only. A chunk longer than the model's
token budget is split at field boundaries with LangChain's RecursiveCharacterTextSplitter, measured in the model's
own tokens; the header is repeated on every part. Every chunk is counted with the model tokenizer INCLUDING the
special tokens and the E5 'passage: ' prefix; any chunk over the limit stops the build (no silent truncation).
"""
from __future__ import annotations

import collections
import re
import statistics
from dataclasses import asdict, dataclass

from . import config as C


_WORD = re.compile(r"[\u0B80-\u0BFFA-Za-z0-9_]+")


class ChunkOverflow(RuntimeError):
    pass


class TokenCounter:
    """Counts tokens exactly as the embedder will see a passage: prefix + text + special tokens, no truncation."""

    def __init__(self, tokenizer, prefix: str, max_tokens: int, name: str = ""):
        self.tok, self.prefix, self.max_tokens, self.name = tokenizer, prefix, max_tokens, name
        try:  # counting texts longer than the model limit is intended here (they are then split), so no warning
            from transformers.utils import logging as hf_logging
            hf_logging.set_verbosity_error()
        except ImportError:
            pass
        self._special = len(tokenizer("", add_special_tokens=True)["input_ids"])

    def passage(self, text: str) -> int:
        return len(self.tok(self.prefix + text, add_special_tokens=True, truncation=False)["input_ids"])

    def raw(self, text: str) -> int:
        return len(self.tok(text, add_special_tokens=False, truncation=False)["input_ids"])

    @property
    def special_tokens(self) -> int:
        return self._special


@dataclass
class Chunk:
    chunk_id: str
    rule_id: str
    chunk_type: str
    part: int
    n_parts: int
    text: str
    n_tokens: int
    n_chars: int
    text_sha256: str
    config_id: str

    def to_dict(self):
        return asdict(self)


def _body(entry, field_names) -> str:
    return "\n".join(f"**{f}:** {entry.fields[f]}" for f in field_names if entry.fields.get(f))


def _splitter(counter: TokenCounter, chunk_size: int, overlap: int, separators):
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
    except ImportError as e:  # pragma: no cover - installed in the notebook
        raise ImportError("pip install langchain-text-splitters (needed for token-aware splitting)") from e
    return RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=overlap, length_function=counter.raw,
                                          separators=list(separators), keep_separator=True, strip_whitespace=True)


def chunk_entry(entry, config_id: str, counter: TokenCounter):
    cfg = C.CHUNKING[config_id]
    header = cfg["header"].format(rule_id=entry.rule_id, title_ta=entry.title_ta, title_en=entry.title_en)
    out = []
    for ctype, fields in (("rule", cfg["rule_fields"]), ("example", cfg["example_fields"])):
        body = _body(entry, fields)
        whole = header + "\n" + body
        if counter.passage(whole) <= counter.max_tokens:
            parts = [body]
        else:
            budget = counter.max_tokens - counter.passage(header + "\n") - cfg["safety_tokens"]
            if budget < 24:
                raise ChunkOverflow(f"{entry.rule_id}: header leaves only {budget} tokens for the body")
            parts = _splitter(counter, budget, min(cfg["split_overlap_tokens"], budget // 4),
                              cfg["separators"]).split_text(body)
        for i, p in enumerate(parts, 1):
            text = header + "\n" + p.strip()
            n = counter.passage(text)
            if n > counter.max_tokens:
                raise ChunkOverflow(f"{entry.rule_id} {ctype} part {i}: {n} tokens > {counter.max_tokens} "
                                    f"({counter.name}); the build stops instead of truncating")
            out.append(Chunk(chunk_id=f"{entry.rule_id}::{ctype}::{i:02d}", rule_id=entry.rule_id, chunk_type=ctype,
                             part=i, n_parts=len(parts), text=text, n_tokens=n, n_chars=len(text),
                             text_sha256=C.sha256_bytes(text.encode("utf-8")), config_id=config_id))
    return out


def coverage_missing(entry, chunks, config_id) -> list:
    """Words of the embedded fields that occur in no chunk of the entry (must be empty)."""
    cfg = C.CHUNKING[config_id]
    words = set(_WORD.findall(_body(entry, cfg["rule_fields"] + cfg["example_fields"])))
    seen = set()
    for c in chunks:
        seen.update(_WORD.findall(c.text))
    return sorted(words - seen)


def build_chunks(kb, config_id: str, counter: TokenCounter, eligible_only=True, log=print):
    """All chunks for one chunking configuration, plus the statistics recorded in the report."""
    entries = kb.eligible() if eligible_only else list(kb.entries.values())
    chunks, seen, missing = [], {}, {}
    for e in entries:
        cs = chunk_entry(e, config_id, counter)
        miss = coverage_missing(e, cs, config_id)
        if miss:
            missing[e.rule_id] = miss[:10]
        for c in cs:
            if c.text_sha256 in seen:
                if seen[c.text_sha256] != c.rule_id:
                    raise RuntimeError(f"duplicate chunk text in {c.rule_id} and {seen[c.text_sha256]}")
                continue                      # identical part inside one rule: keep the first
            seen[c.text_sha256] = c.rule_id
            chunks.append(c)
    if missing:
        raise RuntimeError(f"coverage check failed (words missing from all chunks): {dict(list(missing.items())[:3])}")
    ids = [c.chunk_id for c in chunks]
    if len(set(ids)) != len(ids):
        raise RuntimeError("duplicate chunk IDs")
    stats = chunk_stats(chunks, counter, config_id)
    log(f"[{config_id} / {counter.name}] {stats['n_chunks']} chunks for {stats['n_rules']} rules | tokens "
        f"min {stats['tokens']['min']} median {stats['tokens']['median']} p90 {stats['tokens']['p90']} "
        f"max {stats['tokens']['max']} (limit {counter.max_tokens}) | split rules: {stats['rules_split']}")
    return chunks, stats


def _q(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))]


def chunk_stats(chunks, counter, config_id) -> dict:
    tok = [c.n_tokens for c in chunks]
    per_rule = collections.Counter(c.rule_id for c in chunks)
    by_type = collections.Counter(c.chunk_type for c in chunks)
    return {
        "config_id": config_id, "chunking": C.CHUNKING[config_id] | {"separators": [repr(s) for s in
                                                                     C.CHUNKING[config_id]["separators"]]},
        "tokenizer": counter.name, "max_tokens": counter.max_tokens, "prefix": counter.prefix,
        "special_tokens": counter.special_tokens, "n_chunks": len(chunks), "n_rules": len(per_rule),
        "by_type": dict(by_type), "chunks_per_rule": {"min": min(per_rule.values()), "max": max(per_rule.values()),
                                                       "mean": round(statistics.mean(per_rule.values()), 2)},
        "rules_split": sum(1 for r in per_rule if per_rule[r] > 2),
        "tokens": {"min": min(tok), "median": int(statistics.median(tok)), "p90": _q(tok, 0.9), "max": max(tok),
                   "mean": round(statistics.mean(tok), 1), "over_limit": sum(t > counter.max_tokens for t in tok)},
        "chars": {"min": min(c.n_chars for c in chunks), "max": max(c.n_chars for c in chunks),
                  "median": int(statistics.median(c.n_chars for c in chunks))},
        "token_histogram": collections.Counter((t // 32) * 32 for t in tok),
        "chunks_fingerprint": chunks_fingerprint(chunks),
    }


def chunks_fingerprint(chunks) -> str:
    return C.fingerprint([(c.chunk_id, c.text_sha256) for c in chunks])[:16]


def chunk_metadata(chunk: Chunk, entry, kb, model_key: str) -> dict:
    """ChromaDB metadata (scalars only; one Boolean per label)."""
    spec = C.MODELS[model_key]
    md = {
        "chunk_id": chunk.chunk_id, "rule_id": chunk.rule_id, "rule_title_ta": entry.title_ta,
        "rule_title_en": entry.title_en, "chunk_type": chunk.chunk_type, "part": chunk.part, "n_parts": chunk.n_parts,
        "chapter": entry.chapter, "category": entry.category, "kind": entry.kind,
        "labels": "|".join(entry.labels), "label_role": entry.label_role, "is_supplementary": entry.is_supplementary,
        "source_ids": "|".join(entry.source_ids), "source_reference": entry.reference_text()[:4000],
        "retrieval_eligibility": "ELIGIBLE" if entry.eligible else "EXCLUDED",
        "label_mapping_status": entry.label_mapping_status, "expert_review_status": entry.expert_review_status,
        "review_status": entry.review_status[:1000], "kb_version": kb.version, "kb_fingerprint": kb.fingerprint(),
        "embedding_model": spec.hf_id, "embedding_revision": spec.revision, "chunking_config": chunk.config_id,
        "n_tokens": chunk.n_tokens, "text_sha256": chunk.text_sha256,
    }
    for lab in C.LABELS:
        md[f"label_{lab}"] = lab in entry.labels
    return md


METADATA_TYPES = {"part": int, "n_parts": int, "n_tokens": int, "is_supplementary": bool,
                  **{f"label_{l}": bool for l in C.LABELS}}
