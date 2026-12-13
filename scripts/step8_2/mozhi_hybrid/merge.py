"""Combine rule corrections with LLM corrections without conflicts.

The LLM sees the sentence after the rules. Its changes are applied one by one; a change is dropped when it
  - undoes or breaks a rule correction          (conflicts_with_rule)
  - changes Latin letters, digits or punctuation (changes_non_tamil_text)
  - only adds or only removes whole words        (adds_or_removes_words: could change the meaning)
Afterwards the rules run once more, because a spelling fix can create a sandhi context (பாடசாளை -> பாடசாலைக்கு + ச...).
"""
from __future__ import annotations

from mozhi_llm import tamil_text as T

from . import sandhi


def _other(s: str) -> str:
    return "".join(c for c in s if not T.is_tamil(c) and not c.isspace())


def merge(original: str, ruled: str, hits: list, llm_text: str, llm_edits: list) -> dict:
    """original -> (rules) ruled -> (LLM) llm_text. Returns corrected_text, changes, rejected."""
    ows, spans = original.split(), T.word_spans(original)
    base = ruled.split()
    prot = {}                                                       # word index -> rule corrections of that word
    for h in hits:
        prot.setdefault(h["word"], []).append(h)
    by_span = {(e["error_location"]["word_start"], e["error_location"]["word_end"]): e for e in llm_edits}
    segs, rejected, pos = [], [], 0                                  # segs: (start, end, words, LLM edit or None)
    for d in T.word_edits(ruled, llm_text):
        new = d.corr_text.split()
        e = by_span.get((d.word_start, d.word_end), {})
        why = None
        if not new or d.word_start == d.word_end:
            why = "adds_or_removes_words"
        elif _other(d.orig_text) != _other(d.corr_text):
            why = "changes_non_tamil_text"
        else:
            for i in range(d.word_start, d.word_end):                # the rule must still hold for the new word
                if i in prot:
                    nxt = base[i + 1] if i + 1 < len(base) else ""
                    if len(new) != d.word_end - d.word_start or not all(sandhi.still_valid(h, new[i - d.word_start], nxt) for h in prot[i]):
                        why = "conflicts_with_rule"
            for h in prot.get(d.word_start - 1, []):                 # the word after a rule correction keeps its first consonant
                if h["kind"] != "spell" and new[0][0] != h["next"][0]:
                    why = "conflicts_with_rule"
        if why:
            rejected.append({"incorrect_text": d.orig_text, "corrected_text": d.corr_text, "reason": why})
            continue
        segs += [(i, i + 1, [base[i]], None) for i in range(pos, d.word_start)]
        segs.append((d.word_start, d.word_end, new, e | {"incorrect_text": d.orig_text, "corrected_text": d.corr_text}))
        pos = d.word_end
    segs += [(i, i + 1, [base[i]], None) for i in range(pos, len(base))]

    words = [w for s in segs for w in s[2]]
    owner = [k for k, s in enumerate(segs) for _ in s[2]]
    text2, hits2 = sandhi.correct(" ".join(words))
    words2 = text2.split()
    seg_hits = {k: [] for k in range(len(segs))}
    for k, (a, b, _, _) in enumerate(segs):
        seg_hits[k] += [h for i in range(a, b) for h in prot.get(i, [])]
    first = {}
    for n, k in enumerate(owner):
        first.setdefault(k, n)
    for h in hits2:
        seg_hits[owner[h["word"]]].append(h)
    changes = []
    for k, (a, b, _, e) in enumerate(segs):
        idx = [n for n, o in enumerate(owner) if o == k]
        was, now = " ".join(ows[a:b]), " ".join(words2[n] for n in idx)
        if was == now:
            if e:                                                     # the LLM broke a correct sandhi form; the rules restored it
                rejected.append({"incorrect_text": e["incorrect_text"], "corrected_text": e["corrected_text"],
                                 "reason": "conflicts_with_rule"})
            continue
        loc = {"char_start": spans[a][1], "char_end": spans[b - 1][2], "word_start": a, "word_end": b}
        common = {"incorrect_text": was, "corrected_text": now, "error_location": loc}
        for h in seg_hits[k]:
            n = h["word"] if any(h is x for x in hits2) else first[k] + (h["word"] - a if len(idx) == b - a else len(idx) - 1)
            after = words2[n + 1] if n + 1 < len(words2) else ""
            if h["kind"] == "spell" or sandhi.still_valid(h, words2[n], after):
                changes.append(common | {"source": "rule", "hit": h, "final_word": words2[n], "next_word": after})
        if e:
            changes.append(common | {"source": "llm", "edit": e})
    return {"corrected_text": " ".join(words2), "changes": changes, "rejected": rejected}
