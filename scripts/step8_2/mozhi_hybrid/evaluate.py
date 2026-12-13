"""Paired comparison of 8.1.0 and 8.2.0 on the same sentences. Writes only under prototype/v8.2/ on Drive.

Fixed before any real-model result was seen:
  primary     letter-level F0.5 (the Phase 8 primary metric), 8.2.0 minus 8.1.0, final set, paired randomisation test
  secondary   exact match, word-level F0.5, localisation F0.5, false corrections (Holm-corrected)
Metrics use only the corrected sentence and the error positions, so wording and warnings cannot change a score.
Every LLM answer is cached by its exact prompt: both versions share the identical calls, and a restart repeats nothing.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import io
import json
import os
import random
import time
from dataclasses import replace

from mozhi_llm import backends as B
from mozhi_llm import config as C
from mozhi_llm import metrics as M
from mozhi_llm import tamil_text as T
from mozhi_proto import flow as F1

from . import __version__, flow as F2

ROOT = "prototype/v8.2"
SYSTEMS = ("v8.1.0", "v8.2.0")
ABLATIONS = ("v8.2.0_no_rag", "v8.2.0_no_classifier")
SECONDARY = ("exact", "f05_word", "f05_loc", "false_correction")


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def code_hash() -> str:
    """Code that can change an output: mozhi_hybrid (without this file) and mozhi_proto."""
    h = hashlib.sha256()
    for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(F1.__file__))):
        for n in sorted(x for x in os.listdir(d) if x.endswith(".py") and x not in ("evaluate.py", "fresh_check.py")):
            with open(os.path.join(d, n), "rb") as f:
                h.update(n.encode() + f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


class CachedBackend:
    """Greedy answers stored on Drive by prompt. `llm_seconds` counts the original generation time, also for cached answers."""

    def __init__(self, backend, store, llm_config: str, root: str = ROOT):
        self.backend, self.store, self.cfg, self.base = backend, store, llm_config, f"{root}/llm_cache"
        self.have = {e.name for e in store.listdir(self.base)}
        self.llm_seconds = self.wall = 0.0
        self.calls = self.new_calls = 0

    def generate(self, reqs):
        out = []
        for r in reqs:
            t0, name = time.time(), _sha([self.cfg, r.messages, r.max_tokens, r.schema])[:32] + ".json"
            d = self.store.read_json(f"{self.base}/{name}") if name in self.have else None
            if d is None:
                d = self.backend.generate([r])[0].to_dict()
                self.store.write_json(f"{self.base}/{name}", d)
                self.have.add(name)
                self.new_calls += 1
            g = B.GenResult(**d)
            self.calls += 1
            self.llm_seconds += g.seconds
            self.wall += time.time() - t0
            out.append(g)
        return out


def systems(old, cached) -> dict:
    """name -> function(text) -> state. `old` is the result of mozhi_llm.pipeline.demo_services."""
    s1 = F1.from_phase8(replace(old, backend=cached))
    s2 = F2.from_phase8(old, cached)
    return {"v8.1.0": lambda t: F1.run_state(t, s1), "v8.2.0": lambda t: F2.run_state(t, s2),
            "v8.2.0_no_rag": lambda t: F2.run_state(t, replace(s2, use_rag=False, explainer=None)),
            "v8.2.0_no_classifier": lambda t: F2.run_state(t, replace(s2, use_classifier=False, explainer=None))}


def flat(o: dict) -> dict:
    """Both output formats in the shape the frozen metrics expect."""
    errs = [{"error_location": e["error_location"], "error_category": e["error_category"], "incorrect_text": e["incorrect_text"],
             "corrected_text": e.get("corrected_text") or e.get("suggested_text"), "source": e.get("source", "llm"),
             "rule_id": e["rule_id"], "source_reference": e["source_reference"], "steps": e["rule_application_steps"],
             "explanation": None if e["explanation_status"] == "not_available" else e["explanation_tamil"],
             "explanation_status": e["explanation_status"]} for e in o["errors"]]
    text = o["corrected_text"] if "corrected_text" in o else o["suggested_text"] or o["original_text"]
    return {"corrected_text": text, "errors": errs, "has_error": None if o["status"] == "possible_error" else bool(errs),
            "uncertainty": o["uncertainty"], "status": o["status"], "possible_errors": len(o["possible_errors"])}


def run(store, name: str, fn, items: list, cached, llm_config: str, log=print) -> list:
    """One record per sentence, saved at once. A failed sentence is recorded, scored as unchanged, and retried on the next run."""
    base = f"{ROOT}/runs/{name}_{_sha([items, llm_config, code_hash()])[:12]}"
    have, recs = {e.name for e in store.listdir(base)}, []
    for n, x in enumerate(items):
        rel = f"{base}/{x['input_id']}.json"
        rec = store.read_json(rel) if f"{x['input_id']}.json" in have else None
        if rec is None or rec.get("error"):
            t0, s0, w0 = time.time(), cached.llm_seconds, cached.wall
            rec = {"input_id": x["input_id"], "system": name}
            try:
                s = fn(x["text"])
                p = s.get("remaining", s.get("classifier"))
                rec |= {"output": s["output"], "flat": flat(s["output"]), "labels": (s["classifier"] or {}).get("predicted_labels"),
                        "labels_after_rules": (p or {}).get("predicted_labels"), "rules": [r["rule_id"] for r in s["rules"]]}
            except Exception as e:
                rec |= {"error": f"{type(e).__name__}: {e}"}
            other = time.time() - t0 - (cached.wall - w0)
            rec |= {"llm_seconds": round(cached.llm_seconds - s0, 3), "other_seconds": round(other, 3)}
            store.write_json(rel, rec)
        recs.append(rec)
        if (n + 1) % 10 == 0 or n + 1 == len(items):
            log(f"{name}: {n + 1}/{len(items)} | new LLM calls {cached.new_calls}")
    return recs


# ---------------------------------------------------------------------------------------------------- scores
def rows(items: list, recs: list) -> list:
    out = []
    for x, r in zip(items, recs):
        f = r.get("flat") or {"corrected_text": x["text"], "errors": [], "has_error": None, "uncertainty": {"level": "high"}}
        row = M.correction_row(x, f)
        gold = T.word_edit_set(x["text"], x["reference"])
        out.append(row | {"n_gold": len(gold), "failed": "error" in r, "seconds": r["llm_seconds"] + r["other_seconds"],
                          "other_seconds": r["other_seconds"], "flat": f})
    return out


KEEP = ("n", "p_grapheme", "r_grapheme", "f05_grapheme", "p_word", "r_word", "f05_word", "exact", "exact_on_errors", "p_loc", "r_loc",
        "f05_loc", "f05_cat", "cer", "false_correction", "detect_p", "detect_r", "abstain_rate")


def summary(rs: list) -> dict:
    if not rs:
        return {"n": 0}
    s = {k: v for k, v in M.summarize_correction(rs).items() if k in KEEP}
    sec = sorted(r["seconds"] for r in rs)
    return s | {"fully_corrected": sum(int(r["exact"]) for r in rs if r["gold_error"]), "with_errors": sum(r["gold_error"] for r in rs),
                "false_corrections": sum(r["pred_error"] for r in rs if not r["gold_error"]), "run_failures": sum(r["failed"] for r in rs),
                "seconds_median": sec[len(sec) // 2], "seconds_p90": sec[int(.9 * (len(sec) - 1))],
                "seconds_without_llm_median": sorted(r["other_seconds"] for r in rs)[len(rs) // 2]}


def explanation_summary(items: list, rs: list) -> dict:
    """Automatic checks only. `rule_correct` compares with rule IDs annotated for part of the set (AI-drafted, not expert-checked)."""
    c = collections.Counter()
    for x, r in zip(items, rs):
        gold = T.word_edit_set(x["text"], x["reference"])
        for e in r["flat"]["errors"]:
            right = (e["error_location"]["word_start"], e["error_location"]["word_end"], e["corrected_text"]) in gold
            has = bool(e["explanation"] and e["steps"] and e["rule_id"] and e["source_reference"])
            c["errors_shown"] += 1
            c["complete_explanation"] += has
            c["status_" + e["explanation_status"]] += 1
            c["correction_right"] += right
            c["right_and_complete"] += right and has
            c["wrong_but_explained"] += has and not right            # an explanation of a wrong correction misleads the learner
            if right and x.get("rule_ids") and e["error_category"] in ("SE_VA", "SE_VD", "NWE_INS"):
                c["rule_checked"] += 1
                c["rule_correct"] += e["rule_id"] in x["rule_ids"]
    return dict(c)


def contribution(items: list, recs: dict) -> dict:
    """Is the classifier / the retrieval actually used, and does removing it change results? (recs: system -> records)"""
    main = recs["v8.2.0"]
    lab = [(set(x["expected_categories"]) & set(C.LABELS), set(r.get("labels") or [])) for x, r in zip(items, main)]
    has = [(g, p) for g, p in lab if g]
    out = {"classifier_found_an_expected_label": f"{sum(bool(g & p) for g, p in has)}/{len(has)}",
           "classifier_flagged_correct_sentences": f"{sum(bool(p) for x, (_, p) in zip(items, lab) if not x['expected_categories'])}"
                                                   f"/{sum(not x['expected_categories'] for x in items)}",
           "sentences_with_retrieved_rules": sum(bool(r.get("rules")) for r in main),
           "rule_corrections_missed_by_classifier": sum(e["source"] == "rule" and e["error_category"] not in (r.get("labels") or [])
                                                        for r in main for e in (r.get("flat") or {"errors": []})["errors"])}
    for name in ABLATIONS:
        if name in recs:
            diff = [(a.get("flat") or {}).get("corrected_text") != (b.get("flat") or {}).get("corrected_text") for a, b in zip(main, recs[name])]
            out[f"sentences_changed_by_{name.split('_', 1)[1]}"] = f"{sum(diff)}/{len(items)}"
            if name.endswith("no_classifier"):
                out["retrieved_rules_changed_without_classifier"] = sum(a.get("rules") != b.get("rules") for a, b in zip(main, recs[name]))
    return out


def compare(items: list, recs: dict) -> dict:
    R = {k: rows(items, v) for k, v in recs.items()}
    subsets = {"all": lambda r: True, "two_or_more_errors": lambda r: r["n_gold"] >= 2,
               "sandhi_errors": lambda r: any(i["input_id"] == r["input_id"] and set(i["expected_categories"]) & {"SE_VA", "SE_VD"} for i in items),
               "no_sandhi_error": lambda r: any(i["input_id"] == r["input_id"] and i["expected_categories"]
                                                and not set(i["expected_categories"]) & {"SE_VA", "SE_VD"} for i in items)}
    subsets |= {f"source:{s}": (lambda r, s=s: r["source"] == s) for s in sorted({r["source"] for r in R["v8.2.0"]})}
    res = {"systems": {k: {n: summary([r for r in v if f(r)]) for n, f in subsets.items()} for k, v in R.items()},
           "explanations": {k: explanation_summary(items, R[k]) for k in SYSTEMS if k in R}, "contribution": contribution(items, recs)}
    if all(k in R for k in SYSTEMS):
        a, b = R["v8.1.0"], R["v8.2.0"]
        res["primary"] = {"metric": C.PRIMARY_METRIC, **M.paired_randomization(a, b, M.stat_fn(C.PRIMARY_METRIC))}
        sec = {m: M.paired_randomization(a, b, M.stat_fn(m)) for m in SECONDARY}
        adj = M.holm({m: v["p_value"] for m, v in sec.items()})
        res["secondary"] = {m: v | {"p_holm": adj[m]} for m, v in sec.items()}
        better = [x["input_id"] for x, p, q in zip(items, a, b) if q["exact"] > p["exact"]]
        worse = [x["input_id"] for x, p, q in zip(items, a, b) if q["exact"] < p["exact"]]
        res["sentences"] = {"only_v8.2.0_exact": better, "only_v8.1.0_exact": worse}
    return res


def rating_sheet(items: list, recs: dict, seed=20261212) -> tuple:
    """(blind sheet, key) as CSV text. The rater does not see which version wrote an explanation."""
    seen, out = {}, []
    for k in SYSTEMS:
        for x, r in zip(items, recs[k]):
            for e in (r.get("flat") or {"errors": []})["errors"]:
                sig = (x["input_id"], e["incorrect_text"], e["corrected_text"], e["explanation"])
                if e["explanation"]:
                    if sig not in seen:
                        seen[sig] = []
                        out.append((sig, x, r["flat"], e))
                    seen[sig].append(k)
    random.Random(seed).shuffle(out)
    a, b = io.StringIO(), io.StringIO()
    wa, wb = csv.writer(a), csv.writer(b)
    wa.writerow(["item", "sentence", "corrected_sentence", "incorrect_text", "corrected_text", "explanation", "steps", "rule_id", "source_reference",
                 "correction_right(0/1)", "grammar_statement_true(0/1)", "rule_fits(0/1)", "specific_to_sentence(0-2)", "clear_for_learner(0-2)",
                 "rater", "rater_is_tamil_expert(yes/no)"])
    wb.writerow(["item", "input_id", "systems", "source", "explanation_status"])
    for n, (sig, x, f, e) in enumerate(out, 1):
        wa.writerow([n, x["text"], f["corrected_text"], e["incorrect_text"], e["corrected_text"], e["explanation"], " → ".join(e["steps"]),
                     e["rule_id"], e["source_reference"]] + [""] * 7)
        wb.writerow([n, x["input_id"], "|".join(seen[sig]), e["source"], e["explanation_status"]])
    return a.getvalue(), b.getvalue()


# ---------------------------------------------------------------------------------------- inputs and whole runs
def load_items(text: str, review_csv: str | None = None) -> tuple:
    """Examples plus the optional human review: review_status approved | corrected (with corrected_reference) | rejected."""
    items, n = [json.loads(l) for l in text.splitlines() if l.strip()], collections.Counter()
    rev = {r["input_id"]: r for r in csv.DictReader(io.StringIO(review_csv.lstrip("﻿")))} if review_csv else {}
    out = []
    for x in items:
        r = rev.get(x["input_id"], {})
        st = (r.get("review_status") or "").strip().lower() or "unchecked"
        if st not in ("approved", "corrected", "rejected", "unchecked"):
            raise ValueError(f"{x['input_id']}: unknown review_status {st!r}")
        if st == "corrected" and not (r.get("corrected_reference") or "").strip():
            raise ValueError(f"{x['input_id']}: corrected_reference is empty")
        n[st] += 1
        if st == "corrected":
            x = x | {"reference": T.normalize(r["corrected_reference"])}
        if st != "rejected":
            if (x["reference"] == x["text"]) != (not x["expected_categories"]):
                raise ValueError(f"{x['input_id']}: reference and expected categories do not fit")
            k = len(x["expected_categories"])
            out.append({"group_id": x["input_id"], "split": "prototype", "query_type": "multi" if k > 1 else "single" if k else "error_free"} | x)
    return out, dict(n)


def freeze_final(store, items: list, review: dict) -> dict:
    """The final set is fixed at its first use; a later change of sentences or references is refused."""
    rel, h = f"{ROOT}/final_set_frozen.json", _sha(items)[:16]
    cur = store.read_json(rel)
    if cur and cur["hash"] != h:
        raise RuntimeError(f"the final examples changed after they were first used ({cur['hash']} -> {h}); restore the original files")
    if not cur:
        store.write_json(rel, cur := {"hash": h, "n": len(items), "review": review, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    return cur


def evaluate(store, old, split: str, items: list, llm_config: str, ablations=False, meta=None, log=print) -> dict:
    cached = CachedBackend(old.backend, store, llm_config)
    fns = systems(old, cached)
    names = SYSTEMS + (ABLATIONS if ablations else ())
    recs = {n: run(store, n, fns[n], items, cached, llm_config, log) for n in names}
    rep = {"split": split, "version": __version__, "code": code_hash(), "llm_config": llm_config, "items": _sha(items)[:16], "meta": meta or {},
           "results": compare(items, recs), "note": "prototype evaluation, separate from the Phase 8 results; not validated by a Tamil expert"}
    tag = f"{ROOT}/reports/{split}_{rep['items']}_{rep['code']}" + ("_ablations" if ablations else "")
    store.write_json(f"{tag}.json", rep)
    sheet, key = rating_sheet(items, recs)
    if store.read_bytes(f"{tag}_rating_sheet.csv") is None:          # never overwrite a sheet somebody may have filled in
        store.write_bytes(f"{tag}_rating_sheet.csv", ("﻿" + sheet).encode("utf-8"))
        store.write_bytes(f"{tag}_rating_key.csv", ("﻿" + key).encode("utf-8"))
    rep["path"] = tag
    return rep


def table(rep: dict, subset="all") -> str:
    S = rep["results"]["systems"]
    keys = [("exact", "exact match"), ("p_grapheme", "precision (letters)"), ("r_grapheme", "recall (letters)"), ("f05_grapheme", "F0.5 (letters)"),
            ("f05_word", "F0.5 (words)"), ("f05_loc", "localisation F0.5"), ("fully_corrected", "fully corrected"), ("with_errors", "  of"),
            ("false_corrections", "false corrections"), ("abstain_rate", "abstention rate"), ("seconds_median", "seconds, median")]
    out = [f"{rep['split']} / {subset}".ljust(24) + "".join(n.rjust(24) for n in S)]
    for k, lab in keys:
        out.append(lab.ljust(24) + "".join((f"{v:.3f}" if isinstance(v := s.get(subset, {}).get(k), float) else str(v)).rjust(24) for s in S.values()))
    return "\n".join(out)
