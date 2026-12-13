"""Sentence-family leakage check for the RAG evaluation queries (dev vs final), before freezing.

TamilSpell `component_id` groups rows that share a WHOLE normalised sentence (step 5), and the query sampler takes at
most one row per component, so no two queries share a component. TamilSpell's multi-error rows, however, are built
from the same short phrases as the isolated-error rows (e.g. "X என்பதன் பொருள் Y" + "என்று கூறினார்"), so two queries
from different components can still share their core phrase. This script finds such families by text alone (no
retrieval, no model) and reports the ones that cross the dev/final split.

Two queries are put in the same family when, after NFC, removing zero-width characters and dropping template words,
EITHER (a) one corrected (or erroneous) sentence contains the other (space-insensitive, >= 6 letters), OR (b) they share
the defined head word ("X என்பதன் / என்ற சொல்..."), OR (c) they share >= 2 content words (corrected text).
Families are the connected components of that relation.

Usage: python scripts/step7/rag_eval/check_group_leakage.py   -> dataset/rag_eval/v1/group_leakage_report.{csv,json}
"""
from __future__ import annotations

import collections
import csv
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
D = os.path.join(ROOT, "dataset", "rag_eval", "v1")
ZW = re.compile("[​‌‍﻿]")
TEMPLATE = {"என்பதன்", "என்பது", "பொருள்", "என்ற", "சொல்லுக்குப்", "சொல்லுக்கு", "சொல்லினது", "சொல்லினதுப்",
            "என்று", "என்றுக்", "என்றுச்", "கூறினார்", "எனக்", "என", "சொன்னார்", "ஒரு", "இந்த", "அந்த", "நான்",
            "அவன்", "அவள்", "அவர்", "நேற்று", "நாளை"}
HEAD = re.compile(r"^(\S+)\s+(?:என்பதன்|என்ற\s+சொல்)")


def norm(s):
    return ZW.sub("", unicodedata.normalize("NFC", s or "")).strip()


def words(s):
    return [w.strip("?.,!") for w in norm(s).split()]


def content(s):
    return {w for w in words(s) if w and w not in TEMPLATE and len(w) >= 2}


def nospace(s):
    return "".join(words(s))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    qs = [json.loads(l) for l in open(os.path.join(D, "queries_all_draft.jsonl"), encoding="utf-8") if l.strip()]
    status = {r["query_id"]: r["review_status"]
              for r in csv.DictReader(open(os.path.join(D, "annotation_review.csv"), encoding="utf-8-sig"))}
    comps = collections.Counter(q.get("component_id") for q in qs if q["source"].startswith("tamilspell"))
    dup_comp = {c: n for c, n in comps.items() if n > 1}

    n = len(qs)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    links = []
    for i in range(n):
        for j in range(i + 1, n):
            a, b = qs[i], qs[j]
            why = []
            for fa, fb in (("corrected_text", "corrected_text"), ("text", "text")):
                x, y = nospace(a[fa]), nospace(b[fb])
                if min(len(x), len(y)) >= 6 and (x in y or y in x):
                    why.append(f"{fa} containment")
            ha, hb = HEAD.match(norm(a["corrected_text"])), HEAD.match(norm(b["corrected_text"]))
            if ha and hb and ha.group(1) == hb.group(1):
                why.append(f"same head word {ha.group(1)}")
            shared = content(a["corrected_text"]) & content(b["corrected_text"])
            if len(shared) >= 2:
                why.append("shared words " + " ".join(sorted(shared)))
            if why:
                parent[find(i)] = find(j)
                links.append((a["query_id"], b["query_id"], a["split"], b["split"], "; ".join(why)))
    fam = collections.defaultdict(list)
    for i, q in enumerate(qs):
        fam[find(i)].append(q)
    families = [sorted(v, key=lambda q: q["query_id"]) for v in fam.values() if len(v) > 1]
    rows = []
    for k, f in enumerate(sorted(families, key=lambda f: f[0]["query_id"]), 1):
        splits = sorted({q["split"] for q in f if status.get(q["query_id"]) != "rejected"})
        for q in f:
            rows.append({"family": f"F{k:02d}", "crosses_split": len(splits) > 1, "query_id": q["query_id"],
                         "split": q["split"], "query_type": q["query_type"], "group_id": q["group_id"],
                         "review_status": status.get(q["query_id"], ""), "text": q["text"],
                         "corrected_text": q["corrected_text"]})
    with open(os.path.join(D, "group_leakage_report.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    cross = sorted({r["family"] for r in rows if r["crosses_split"]})
    out = {"queries": n, "duplicate_component_ids": dup_comp, "families": len(families),
           "families_crossing_split": cross,
           "cross_split_members": {fm: [(r["query_id"], r["split"], r["review_status"]) for r in rows
                                        if r["family"] == fm] for fm in cross},
           "links": [dict(zip(("a", "b", "split_a", "split_b", "why"), l)) for l in links]}
    with open(os.path.join(D, "group_leakage_report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"{n} queries | duplicate component ids: {dup_comp or 'none'} | {len(families)} families, "
          f"{len(cross)} cross the dev/final split")
    for fm in cross:
        print(fm, out["cross_split_members"][fm])
    for l in links:
        print("  link", l)


if __name__ == "__main__":
    main()
