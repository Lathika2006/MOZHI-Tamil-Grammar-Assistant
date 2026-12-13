"""Explanation evaluation: a manual rubric sheet (about 60 stratified explanations from the final B4 outputs) and
an optional AI-assisted judge (a different open model). Automatic, AI-assisted, human and expert scores are kept
in separate files and reported separately; nothing here claims human or expert validation by itself.
"""
from __future__ import annotations

import collections
import csv
import json
import os
import random

from . import backends as B
from . import config as C
from . import schema as S
from . import validators as V

CRITERIA = ["correction_correct", "explanation_correct", "rule_appropriate", "steps_correct", "sentence_specific",
            "clarity"]
COLUMNS = ["item_no", "input_id", "source", "error_category", "original_sentence", "corrected_sentence",
           "dataset_reference", "incorrect_text", "corrected_text", "explanation_tamil", "rule_id", "applicable_rule_ta",
           "rule_application_steps", "source_reference", "evidence_status"] + CRITERIA + [
           "hallucination", "comments", "rater_id", "rater_type"]
RATER_TYPES = ["self", "teacher", "expert", "other"]

GUIDE = """# MOZHI Phase 8: explanation rubric

Score each row (one explanation of one corrected error). Use **0, 1 or 2**. Leave a cell empty if you cannot judge it.

| Column | 0 | 1 | 2 |
|---|---|---|---|
| correction_correct | the correction of this error is wrong | acceptable but not the best form | correct |
| explanation_correct | the grammar explanation is wrong | partly correct or incomplete | correct |
| rule_appropriate | the cited rule does not apply | related but not the exact rule | the rule that applies here |
| steps_correct | the steps are wrong or missing | partly right | each step is right and ends at the correction |
| sentence_specific | generic text, could be about any sentence | mentions the words but not why | explains this sentence's words and context |
| clarity | a learner would not understand it | understandable with effort | clear for a learner |

- **hallucination**: `yes` if the explanation states a false fact, an invented rule or a source that is not in the cited rule; otherwise `no`.
- **rater_type**: `self` (project team), `teacher` (Tamil teacher), `expert` (Tamil grammar expert), or `other`. Results are reported separately per type. Expert validation is claimed **only** for rows with `rater_type = expert`.
- `dataset_reference` is the dataset's corrected sentence, shown for convenience. It can itself be imperfect.

Save the scored file as **rubric_scored.csv** (UTF-8) in `MyDrive/MOZHI/llm/rubric/`, then re-run llm.ipynb §18.
"""

JUDGE_PROMPT = """You are assessing an explanation written for a Tamil grammar learner. Score each criterion 0, 1 or 2 using this rubric:
correction_correct (is the correction right), explanation_correct (is the grammar explanation right), rule_appropriate (does the cited rule apply), steps_correct (do the steps go correctly from the wrong form to the corrected form), sentence_specific (does it explain THIS sentence, not generic text), clarity (clear for a learner). hallucination: "yes" if it states a false fact or invents a rule or source.

Original sentence: {original}
Corrected sentence: {corrected}
Error: "{incorrect}" → "{corrected_part}" ({category})
Cited rule {rule_id}: {rule}
Explanation (Tamil): {explanation}
Steps: {steps}

Return JSON only: {{"correction_correct": 0-2, "explanation_correct": 0-2, "rule_appropriate": 0-2, "steps_correct": 0-2, "sentence_specific": 0-2, "clarity": 0-2, "hallucination": "yes" | "no"}}"""


def select_items(inputs: list, outputs: dict, n=60, seed=C.SEED) -> list:
    """Stratified by error category (round robin), then source; explanations that passed validation only."""
    by = collections.defaultdict(list)
    for x in sorted(inputs, key=lambda x: x["input_id"]):
        o = outputs[x["input_id"]]
        for e in o["errors"]:
            if e["explanation_tamil"]:
                by[e["error_category"]].append((x, o, e))
    rng = random.Random(seed)
    for k in by:
        rng.shuffle(by[k])
    picked, i = [], 0
    while len(picked) < n and any(i < len(v) for v in by.values()):
        for k in sorted(by):
            if i < len(by[k]) and len(picked) < n:
                picked.append(by[k][i])
        i += 1
    items = []
    for no, (x, o, e) in enumerate(picked, 1):
        items.append({"item_no": no, "input_id": x["input_id"], "source": x["source"].split("/")[0],
                      "error_category": e["error_category"], "original_sentence": o["original_text"],
                      "corrected_sentence": o["corrected_text"], "dataset_reference": x["reference"],
                      "incorrect_text": e["incorrect_text"], "corrected_text": e["corrected_text"],
                      "explanation_tamil": e["explanation_tamil"], "rule_id": e["rule_id"] or "",
                      "applicable_rule_ta": (e["applicable_rule"] or {}).get("rule_ta", ""),
                      "rule_application_steps": " ⟶ ".join(e["rule_application_steps"]),
                      "source_reference": e["source_reference"] or "", "evidence_status": e["evidence_status"]})
    return items


def export(items: list, d: str, cfg: dict) -> dict:
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "rubric_sheet.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for x in items:
            w.writerow({k: x.get(k, "") for k in COLUMNS})
    g = os.path.join(d, "rubric_guide.md")
    with open(g, "w", encoding="utf-8") as f:
        f.write(GUIDE + f"\nGenerated from the final B4 outputs of configuration {cfg.get('fingerprint')} "
                        f"({cfg.get('model')}).\n")
    return {"rubric_sheet.csv": p, "rubric_guide.md": g}


def _score(v):
    v = (v or "").strip()
    return int(v) if v in ("0", "1", "2") else None


def summarize_scores(path: str) -> dict:
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    out = {"by_rater_type": {}, "rows": len(rows)}
    for t in sorted({(r.get("rater_type") or "unspecified").strip().lower() for r in rows}):
        sub = [r for r in rows if (r.get("rater_type") or "unspecified").strip().lower() == t]
        d = {"n_rows": len(sub), "raters": sorted({r.get("rater_id", "") for r in sub})}
        for c in CRITERIA:
            v = [s for s in (_score(r.get(c)) for r in sub) if s is not None]
            d[c] = {"mean": sum(v) / len(v) if v else None, "n": len(v),
                    "share_2": sum(x == 2 for x in v) / len(v) if v else None}
        h = [r.get("hallucination", "").strip().lower() for r in sub if r.get("hallucination", "").strip()]
        d["hallucination_rate"] = sum(x == "yes" for x in h) / len(h) if h else None
        out["by_rater_type"][t] = d
    out["validation_claim"] = ("expert" if out["by_rater_type"].get("expert", {}).get("n_rows") else
                               "human (non-expert)" if any(k in out["by_rater_type"] for k in ("self", "teacher"))
                               else "none")
    return out


def judge_work(ctx, backend, xs: list) -> list:
    reqs = []
    for x in xs:
        msg = JUDGE_PROMPT.format(original=x["original_sentence"], corrected=x["corrected_sentence"],
                                  incorrect=x["incorrect_text"], corrected_part=x["corrected_text"],
                                  category=x["error_category"], rule_id=x["rule_id"] or "none",
                                  rule=x["applicable_rule_ta"][:600], explanation=x["explanation_tamil"],
                                  steps=x["rule_application_steps"])
        reqs.append(B.GenRequest(x["input_id"], [{"role": "user", "content": msg}], C.DECODING["max_tokens"]["JUDGE"],
                                 S.judge_schema() if ctx.backend_name in ("vllm", "mock") else None, "JUDGE"))
    out = []
    for x, g in zip(xs, backend.generate(reqs)):
        obj, strict, problems = V.parse(g.text, S.judge_schema(), g.finish_reason)
        out.append({"input_id": x["input_id"], "source_input_id": x.get("source_input_id", x["input_id"]),
                    "item_no": x["item_no"], "scores": obj, "problems": problems,
                    "raw": g.text, "totals": {"prompt_tokens": g.prompt_tokens, "output_tokens": g.output_tokens,
                                              "seconds": g.seconds, "calls": 1}})
    return out


def summarize_judge(records: list, judge: str, generator: str) -> dict:
    ok = [r["scores"] for r in records if r["scores"]]
    means = {c: (sum(s[c] for s in ok) / len(ok) if ok else None) for c in CRITERIA}
    return {"judge": judge, "generator": generator, "kind": "AI-assisted (an open LLM; not human, not expert)",
            "n": len(records), "parsed": len(ok), "means": means,
            "hallucination_rate": (sum(s["hallucination"] == "yes" for s in ok) / len(ok)) if ok else None}


def write_judge_csv(records: list, path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["item_no", "input_id"] + CRITERIA + ["hallucination", "rater_type", "problems"])
        w.writeheader()
        for r in sorted(records, key=lambda r: r["item_no"]):
            s = r["scores"] or {}
            w.writerow({"item_no": r["item_no"], "input_id": r.get("source_input_id", r["input_id"]), **{c: s.get(c, "") for c in CRITERIA},
                        "hallucination": s.get("hallucination", ""), "rater_type": "ai_judge",
                        "problems": json.dumps(r["problems"], ensure_ascii=False)})
