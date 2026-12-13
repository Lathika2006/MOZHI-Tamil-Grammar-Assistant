"""Load and validate the MOZHI knowledge base (Markdown = text source, CSV = metadata).

Entries are split with LangChain's MarkdownHeaderTextSplitter on '#' (chapter) and '##' (rule) when it is installed;
a regular-expression parser gives the same split and is used to cross-check it (and as the fallback). Each entry
is then parsed into its 21 fields and joined with its CSV row. Only the Markdown and the CSV are read: the PDF,
the validation report, the checklist and the changelog are never embedded.
"""
from __future__ import annotations

import collections
import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from . import config as C

HEAD_RE = re.compile(r"^## (MZ-[A-Z]{2}-\d{3}) — (.+)$", re.M)
CHAP_RE = re.compile(r"^# (.+)$", re.M)
FIELD_RE = re.compile(r"^\*\*([^*]+?):\*\*[ ]?(.*?)(?=^\*\*[^*]+?:\*\*|^---\s*$|\Z)", re.M | re.S)
LABEL_RE = re.compile(r"\b(" + "|".join(C.LABELS) + r")\b")
FIELDS = ["Rule ID", "Rule title in Tamil", "Rule title in English", "Grammar category", "Error classification label",
          "Label verification status", "Keywords", "Grammar rule in Tamil", "Detailed explanation in Tamil",
          "Short English explanation", "Incorrect sentence", "Correct sentence", "Incorrect word or phrase",
          "Corrected word or phrase", "Reason for correction", "Additional examples",
          "Exceptions and contextual conditions", "Reference source", "Example type", "Review status",
          "Retrieval eligibility"]


class KBValidationError(RuntimeError):
    pass


@dataclass
class Entry:
    rule_id: str
    title_ta: str
    title_en: str
    chapter: str
    category: str
    fields: dict
    labels: list                 # authoritative: CSV tamilspell_labels
    is_supplementary: bool
    eligible: bool
    source_ids: list
    label_status: str
    review_status: str
    csv_row: dict = field(default_factory=dict)

    @property
    def kind(self) -> str:
        return "taxonomy" if self.rule_id.startswith("MZ-TX-") else "rule"

    @property
    def label_role(self) -> str:
        if not self.labels:
            return "none"
        return "related" if self.is_supplementary else "primary"

    @property
    def label_mapping_status(self) -> str:
        """Dataset-mapping verification (TamilSpell training labels) - NOT an expert review of the grammar."""
        if "Dataset-verified label direction (v1.2)" in self.label_status:
            return "dataset_verified_v1.2"
        if not self.labels:
            return "no_tamilspell_label"
        return "kb_mapping_source_verified"

    @property
    def expert_review_status(self) -> str:
        return "manual_review_pending" if not self.eligible else "not_reviewed_by_tamil_expert"

    def reference_text(self) -> str:
        return self.fields.get("Reference source", "")

    def to_dict(self):
        return {"rule_id": self.rule_id, "title_ta": self.title_ta, "title_en": self.title_en, "chapter": self.chapter,
                "category": self.category, "labels": self.labels, "label_role": self.label_role, "kind": self.kind,
                "is_supplementary": self.is_supplementary, "eligible": self.eligible, "source_ids": self.source_ids,
                "label_status": self.label_status, "review_status": self.review_status,
                "label_mapping_status": self.label_mapping_status, "expert_review_status": self.expert_review_status,
                "fields": self.fields}


@dataclass
class KnowledgeBase:
    version: str
    entries: "collections.OrderedDict[str, Entry]"
    sha256: dict
    splitter: str
    md_text: str = ""

    def eligible(self):
        return [e for e in self.entries.values() if e.eligible]

    def get(self, rule_id) -> Entry:
        return self.entries[rule_id]

    def fingerprint(self) -> str:
        return C.fingerprint({"version": self.version, "sha256": self.sha256})[:16]

    def label_card(self, label):
        rid = C.LABEL_CARDS[label]
        return self.entries[rid]


# ------------------------------------------------------------------------------------------------ parsing
def _split_regex(md: str):
    """[(chapter, rule_id, title, body)] in document order."""
    heads = list(HEAD_RE.finditer(md))
    chaps = list(CHAP_RE.finditer(md))
    out = []
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(md)
        nxt = [c for c in chaps if h.end() < c.start() < end]
        if nxt:
            end = nxt[0].start()
        chapter = [c.group(1).strip() for c in chaps if c.start() < h.start()][-1]
        out.append((chapter, h.group(1), h.group(2).strip(), md[h.end():end]))
    return out


def _split_langchain(md: str):
    """Same split with MarkdownHeaderTextSplitter; returns None if LangChain is not installed."""
    try:
        from langchain_text_splitters import MarkdownHeaderTextSplitter
    except ImportError:
        return None
    sp = MarkdownHeaderTextSplitter([("#", "chapter"), ("##", "rule")], strip_headers=True)
    out = []
    for d in sp.split_text(md):
        rule = d.metadata.get("rule")
        if not rule:
            continue
        m = re.match(r"(MZ-[A-Z]{2}-\d{3}) — (.+)$", rule.strip())
        if not m:
            continue
        out.append((d.metadata.get("chapter", "").strip(), m.group(1), m.group(2).strip(), d.page_content))
    return out


def _fields(body: str) -> "collections.OrderedDict[str, str]":
    f = collections.OrderedDict()
    for m in FIELD_RE.finditer(body):
        f[m.group(1).strip()] = m.group(2).strip()
    return f


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def load_kb(kb_dir, expected_sha256: dict | None = None, version: str = C.KB_VERSION, require_langchain=False,
            log=print) -> KnowledgeBase:
    kb_dir = Path(kb_dir)
    md_bytes = (kb_dir / C.KB_MD).read_bytes()
    csv_bytes = (kb_dir / C.KB_CSV).read_bytes()
    sha = {C.KB_MD: C.sha256_bytes(md_bytes), C.KB_CSV: C.sha256_bytes(csv_bytes)}
    if expected_sha256:
        bad = [k for k, v in expected_sha256.items() if sha.get(k) != v]
        if bad:
            raise KBValidationError(f"knowledge base checksum mismatch for {bad}: expected KB v{version} as validated "
                                    f"(config.KB_SHA256). Upload the v1.2 files unchanged.")
    md = md_bytes.decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
    regex_split = _split_regex(md)
    lc_split = _split_langchain(md)
    if lc_split is None:
        if require_langchain:
            raise KBValidationError("langchain-text-splitters is not installed")
        splitter = "regex"
    else:
        splitter = "langchain MarkdownHeaderTextSplitter (cross-checked with regex)"
        a = [(c, r, t, _norm_ws(_fields_text(b))) for c, r, t, b in regex_split]
        b_ = [(c, r, t, _norm_ws(_fields_text(b))) for c, r, t, b in lc_split]
        if [x[1] for x in a] != [x[1] for x in b_]:
            raise KBValidationError("MarkdownHeaderTextSplitter and the regex parser found different rule IDs")
        diff = [x[1] for x, y in zip(a, b_) if x[3] != y[3] or x[2] != y[2]]
        if diff:
            raise KBValidationError(f"MarkdownHeaderTextSplitter and regex disagree on entry text: {diff[:5]}")
    R = {r["rule_id"]: r for r in rows}
    entries = collections.OrderedDict()
    for chapter, rid, title, body in regex_split:
        f = _fields(body)
        r = R.get(rid, {})
        labels = [x for x in r.get("tamilspell_labels", "").split("|") if x]
        entries[rid] = Entry(
            rule_id=rid, title_ta=title, title_en=f.get("Rule title in English", ""), chapter=chapter,
            category=f.get("Grammar category", ""), fields=dict(f), labels=labels,
            is_supplementary=r.get("is_supplementary") == "yes",
            eligible=f.get("Retrieval eligibility") == "ELIGIBLE",
            source_ids=[x for x in r.get("source_ids", "").split("|") if x],
            label_status=f.get("Label verification status", ""), review_status=f.get("Review status", ""), csv_row=r)
    kb = KnowledgeBase(version=version, entries=entries, sha256=sha, splitter=splitter, md_text=md)
    kb._csv_rows = rows  # noqa: SLF001 (validation only)
    log(f"KB v{version}: {len(entries)} entries ({sum(e.eligible for e in entries.values())} eligible) | "
        f"split: {splitter} | md {sha[C.KB_MD][:12]} csv {sha[C.KB_CSV][:12]}")
    return kb


def _fields_text(body: str) -> str:
    """The field block of an entry (used to compare the two splitters; ignores the rule heading line)."""
    i = body.find("**Rule ID:**")
    return body[i:] if i >= 0 else body


# --------------------------------------------------------------------------------------------- validation
def validate_kb(kb: KnowledgeBase, expected: dict = C.KB_EXPECTED, require_no_pending=True) -> dict:
    """Structural checks used before chunking. Raises KBValidationError on any failure; returns the report."""
    E, rows = kb.entries, kb._csv_rows  # noqa: SLF001
    errors, rep = [], collections.OrderedDict()
    if len(E) != expected["entries"]:
        errors.append(f"{len(E)} entries, expected {expected['entries']}")
    if [r["rule_id"] for r in rows] != list(E):
        errors.append("CSV rule_id order/set differs from the Markdown")
    for rid, e in E.items():
        if list(e.fields) != FIELDS:
            errors.append(f"{rid}: fields are not the 21 standard fields in order")
        empty = [k for k, v in e.fields.items() if not v]
        if empty:
            errors.append(f"{rid}: empty fields {empty}")
        r = e.csv_row
        if not r:
            errors.append(f"{rid}: missing CSV row")
            continue
        md_labels = sorted(set(LABEL_RE.findall(e.fields.get("Error classification label", ""))))
        if md_labels != sorted(e.labels):
            errors.append(f"{rid}: Markdown labels {md_labels} != CSV {e.labels}")
        for col, fld in (("label_status", "Label verification status"), ("review_status", "Review status"),
                         ("retrieval_eligibility", "Retrieval eligibility"), ("rule_title_ta", None)):
            v = e.title_ta if fld is None else e.fields.get(fld)
            if r.get(col) != v:
                errors.append(f"{rid}: CSV {col} differs from the Markdown")
        if (r.get("needs_manual_review") == "yes") != (not e.eligible):
            errors.append(f"{rid}: needs_manual_review inconsistent with eligibility")
        if not unicodedata.is_normalized("NFC", e.title_ta + "".join(e.fields.values())):
            errors.append(f"{rid}: text is not NFC")
        if any(ch in "".join(e.fields.values()) for ch in "​﻿"):
            errors.append(f"{rid}: zero-width space or BOM inside the entry")
        if require_no_pending and "PENDING" in e.label_status:
            errors.append(f"{rid}: label status still PENDING (expected KB v1.2)")
    excluded = tuple(rid for rid, e in E.items() if not e.eligible)
    if excluded != tuple(expected["excluded"]):
        errors.append(f"EXCLUDED entries {excluded} != {expected['excluded']}")
    n_elig = sum(e.eligible for e in E.values())
    if n_elig != expected["eligible"]:
        errors.append(f"{n_elig} eligible entries, expected {expected['eligible']}")
    if len({e.title_ta for e in E.values()}) != len(E):
        errors.append("duplicate Tamil titles")
    rep["entries"] = len(E)
    rep["eligible"] = n_elig
    rep["excluded"] = list(excluded)
    rep["taxonomy_entries"] = [rid for rid, e in E.items() if e.kind == "taxonomy"]
    rep["label_counts"] = {l: sum(l in e.labels for e in E.values() if e.eligible) for l in C.LABELS}
    rep["label_role_counts"] = dict(collections.Counter(e.label_role for e in E.values() if e.eligible))
    rep["label_mapping_status"] = dict(collections.Counter(e.label_mapping_status for e in E.values()))
    rep["expert_review_status"] = dict(collections.Counter(e.expert_review_status for e in E.values()))
    rep["splitter"] = kb.splitter
    rep["sha256"] = kb.sha256
    rep["errors"] = errors
    rep["result"] = "pass" if not errors else "FAIL"
    if errors:
        raise KBValidationError("knowledge base validation failed:\n  " + "\n  ".join(errors[:20]))
    return rep


def kb_example_strings(kb: KnowledgeBase) -> list:
    """Every example string of every entry (eligible or not), for the evaluation-query leakage check."""
    out = []
    for rid, e in kb.entries.items():
        f = e.fields
        for k in ("Incorrect sentence", "Correct sentence", "Incorrect word or phrase", "Corrected word or phrase"):
            for part in re.split(r"\s*;\s*|\s*/\s*", f.get(k, "")):
                part = part.strip(" .\"'")
                if len(part) >= 4:
                    out.append((rid, k, part))
        for line in f.get("Additional examples", "").split("\n"):
            line = line.strip().lstrip("-").strip()
            for side in re.split(r"\s*→\s*", line):
                side = re.sub(r"\([^)]*\)", "", side).strip(" .\"'")
                if len(side) >= 4 and re.search(r"[஀-௿]", side):
                    out.append((rid, "Additional examples", side))
    return out
