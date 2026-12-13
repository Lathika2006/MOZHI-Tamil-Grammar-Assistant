"""Deterministic checks of every LLM answer, and assembly of the final `mozhi.llm.output/1` record.

Problems make an answer unusable and trigger one repair retry (then the system abstains: the sentence is returned
unchanged and marked uncertain). Warnings keep the answer but are reported and raise the uncertainty level.
Error positions always come from the deterministic diff between the original and the corrected sentence, never
from the LLM; rule texts and sources always come from the knowledge base.
"""
from __future__ import annotations

import re

from . import config as C
from . import evidence as EV
from . import schema as S
from . import tamil_text as T

CROSS_LINKS = {"NWE_DEL": ("SE_VA",), "NWE_INS": ("SE_VD",), "SE_VA": ("NWE_DEL",), "SE_VD": ("NWE_INS",)}
TYPE_PRIORITY = ["SE_VA", "SE_VD", "RWE_M", "RWE_KN", "NWE_DEL", "NWE_INS", "NWE_SUB", "NWE_TPN", "OTHER"]
RULE_ID_RE = re.compile(r"MZ-[A-Z]{2}-\d{3}")


def parse(raw: str, schema: dict, finish_reason: str | None = None) -> tuple:
    """(obj or None, strict_json_ok, problems)."""
    obj, why = S.parse_json(raw)
    problems = []
    if finish_reason == "length":
        problems.append("the answer was cut off (too long); answer more briefly")
    if obj is None:
        return None, False, problems + [f"output is not valid JSON: {why}"]
    errs = S.validate(obj, schema)
    if errs:
        return None, False, problems + [f"JSON does not follow the format: {'; '.join(errs[:4])}"]
    return obj, why is None and not problems, problems


# ------------------------------------------------------------------------------------------------ Stage A
def check_correction(original: str, obj: dict, lexicon=None) -> dict:
    """Checks a parsed correction answer. Returns problems, warnings, and the verified edits with locations."""
    problems, warnings = [], []
    corr = T.normalize(obj.get("corrected_text", ""))
    if not corr:
        problems.append("corrected_text is empty")
        return {"problems": problems, "warnings": warnings, "edits": [], "corrected_text": original}
    ratio = T.edit_ratio(original, corr)
    wdelta = len(corr.split()) - len(original.split())
    if ratio > C.MAX_EDIT_RATIO or abs(wdelta) > C.MAX_WORD_DELTA:
        problems.append(f"too many changes (letter edit ratio {ratio:.2f}, word count change {wdelta:+d}): correct only "
                        "the wrong words and keep the rest of the sentence unchanged")
    diff = T.word_edits(original, corr)
    listed = []
    for i, e in enumerate(obj.get("errors", [])):
        inc, cor = T.normalize(e["incorrect_text"]), T.normalize(e["corrected_text"])
        if inc == cor:
            warnings.append(f"error item {i + 1} changes nothing; ignored")
            continue
        if inc and inc not in original:
            problems.append(f"incorrect_text \"{inc}\" does not occur in the sentence; copy the wrong words exactly")
            continue
        listed.append({"incorrect_text": inc, "corrected_text": cor, "error_category": e["error_category"],
                       "other_category": None if e.get("other_category") in (None, "none") else e["other_category"],
                       "extra": {k: e[k] for k in ("rule_id", "explanation_tamil", "rule_application_steps") if k in e},
                       "used": False})
    edits = []
    for d in diff:
        match = None
        for x in listed:
            hit = ((d.orig_text and (d.orig_text in x["incorrect_text"] or x["incorrect_text"] in d.orig_text)) or
                   (not d.orig_text and d.corr_text and d.corr_text in x["corrected_text"]))
            if hit and (not x["used"] or len(x["incorrect_text"].split()) > 1):
                match = x
                break
        plaus = T.narrow_with_lexicon(T.edit_types(d.orig_text, d.corr_text), d.orig_text, lexicon)
        rec = {"incorrect_text": d.orig_text, "corrected_text": d.corr_text,
               "error_location": {"char_start": d.char_start, "char_end": d.char_end, "word_start": d.word_start,
                                  "word_end": d.word_end},
               "plausible_categories": sorted(plaus, key=TYPE_PRIORITY.index), "llm_listed": match is not None,
               "other_category": None, "extra": {}}
        if match:
            match["used"] = True
            cat = match["error_category"]
            rec["extra"] = match["extra"]
            rec["other_category"] = match["other_category"]
            if cat == C.OTHER:          # a grammar error outside the labels can have any edit shape
                rec.update(error_category=cat, category_source="llm", category_consistent=None)
            elif cat in plaus:
                rec.update(error_category=cat, category_source="llm", category_consistent=True)
            elif cat != C.OTHER and len(plaus) == 1 and "OTHER" not in plaus:
                new = next(iter(plaus))
                warnings.append(f"category {cat} of \"{d.orig_text}\" does not match the edit; set to {new}")
                rec.update(error_category=new, category_source="validator", category_consistent=False,
                           llm_category=cat)
            else:
                warnings.append(f"category {cat} of \"{d.orig_text}\" is not typical for this kind of edit")
                rec.update(error_category=cat, category_source="llm", category_consistent=False)
        else:
            warnings.append(f"change \"{d.orig_text}\" → \"{d.corr_text}\" was not listed as an error")
            rec.update(error_category=rec["plausible_categories"][0], category_source="validator_inferred",
                       category_consistent=None)
        edits.append(rec)
    for x in listed:
        if not x["used"]:
            problems.append(f"error \"{x['incorrect_text']}\" → \"{x['corrected_text']}\" is listed but "
                            "corrected_text does not contain that change")
    return {"problems": problems, "warnings": warnings, "edits": edits, "corrected_text": corr,
            "edit_ratio": round(ratio, 4), "word_delta": wdelta}


def validate_stage_a(original: str, raw: str, finish_reason=None, lexicon=None) -> dict:
    obj, strict, problems = parse(raw, S.stage_a_schema(), finish_reason)
    out = {"parsed": obj is not None, "strict_json": strict, "problems": problems, "warnings": [], "edits": [],
           "corrected_text": original, "confidence": None}
    if obj is None:
        out["ok"] = False
        return out
    chk = check_correction(original, obj, lexicon)
    out.update(problems=problems + chk["problems"], warnings=chk["warnings"], edits=chk["edits"],
               corrected_text=chk["corrected_text"], confidence=obj.get("confidence"),
               edit_ratio=chk.get("edit_ratio"), word_delta=chk.get("word_delta"))
    out["ok"] = not out["problems"]
    return out


# ------------------------------------------------------------------------------------------------ Stage B
def check_explanation(obj: dict, edit: dict, allowed: list, kb) -> dict:
    problems, warnings = [], []
    rid = obj.get("rule_id")
    rid = None if rid in (None, S.NONE_RULE, "") else rid
    status = None
    if rid is not None and rid not in allowed:
        problems.append(f"rule_id {rid} is not one of the given rules; choose one of {', '.join(allowed) or 'NONE'}")
        status, rid = "rejected_ungrounded", None
    expl = T.normalize(obj.get("explanation_tamil", ""))
    steps = [T.normalize(s) for s in obj.get("rule_application_steps", []) if T.normalize(s)]
    inc, cor = edit["incorrect_text"], edit["corrected_text"]
    if T.tamil_ratio(expl) < C.MIN_TAMIL_RATIO:
        problems.append("explanation_tamil must be written in Tamil")
    words = [w for w in (inc + " " + cor).split() if w]
    if words and not any(w in expl for w in words):
        problems.append(f"the explanation is generic: it must name the words \"{inc}\" and \"{cor}\" of this sentence")
    if len(expl.split()) > C.MAX_EXPLANATION_WORDS:
        warnings.append(f"explanation longer than {C.MAX_EXPLANATION_WORDS} words")
    others = sorted(set(RULE_ID_RE.findall(expl + " " + " ".join(steps))) - {rid})
    if others:
        warnings.append(f"explanation mentions rule IDs it did not cite ({', '.join(others)})")
    steps_ok = len(steps) >= C.MIN_STEPS and (not inc or any(w in steps[0] for w in inc.split())) and \
        (not cor or any(w in steps[-1].replace(" + ", "") or w in steps[-1] for w in cor.split()))
    if not steps_ok:
        warnings.append("rule_application_steps do not start from the wrong form and end at the corrected form")
    fit = obj.get("evidence_fit")
    if status is None:
        if rid is None:
            status = "no_kb_rule"
        else:
            labels = kb.entries[rid].labels
            cat = edit["error_category"]
            label_ok = (not labels or cat in labels or cat == C.OTHER or
                        any(x in labels for x in CROSS_LINKS.get(cat, ())))
            if not label_ok:
                warnings.append(f"cited rule {rid} is for {', '.join(labels)}, the error is {cat}")
            status = "grounded" if (label_ok and steps_ok and fit != "none") else "partially_grounded"
    return {"problems": problems, "warnings": warnings, "rule_id": rid, "evidence_status": status,
            "explanation_tamil": expl, "rule_application_steps": steps, "evidence_fit": fit, "steps_ok": steps_ok}


def validate_stage_b(raw: str, edit: dict, allowed: list, kb, finish_reason=None) -> dict:
    # The schema enum already restricts rule_id when grammar-guided decoding is used; without guidance (HF
    # backend) an unknown ID is parsed with an open schema so it can be reported as ungrounded.
    open_schema = S.stage_b_schema(allowed)
    open_schema["properties"]["rule_id"] = {"type": "string"}
    obj, strict, problems = parse(raw, open_schema, finish_reason)
    out = {"parsed": obj is not None, "strict_json": strict, "problems": problems, "warnings": []}
    if obj is None:
        out.update(ok=False, rule_id=None, evidence_status=None, explanation_tamil=None, rule_application_steps=[])
        return out
    chk = check_explanation(obj, edit, allowed, kb)
    out.update(chk, problems=problems + chk["problems"])
    out["ok"] = not out["problems"]
    return out


def validate_single(original: str, raw: str, allowed: list, kb, finish_reason=None, lexicon=None) -> dict:
    sch = S.single_call_schema(allowed)
    sch["properties"]["errors"]["items"]["properties"]["rule_id"] = {"type": "string"}
    obj, strict, problems = parse(raw, sch, finish_reason)
    out = {"parsed": obj is not None, "strict_json": strict, "problems": problems, "warnings": [], "edits": [],
           "corrected_text": original, "confidence": None, "explanations": []}
    if obj is None:
        out["ok"] = False
        return out
    chk = check_correction(original, obj, lexicon)
    out.update(problems=problems + chk["problems"], warnings=chk["warnings"], edits=chk["edits"],
               corrected_text=chk["corrected_text"], confidence=obj.get("confidence"))
    for e in chk["edits"]:
        if e["extra"].get("explanation_tamil") is not None:
            x = check_explanation(e["extra"], e, allowed, kb)
            out["explanations"].append(x | {"ok": not x["problems"]})
        else:
            out["explanations"].append(None)
    out["ok"] = not out["problems"]
    return out


# --------------------------------------------------------------------------------------------- assembly
def uncertainty(a: dict, explanations: list, pred: dict | None, record: dict | None, abstained: bool) -> dict:
    reasons = []
    if abstained:
        reasons.append("abstained_after_failed_validation")
    if a.get("confidence") in ("low", "medium"):
        reasons.append(f"llm_confidence_{a['confidence']}")
    cats = {e["error_category"] for e in a.get("edits", [])}
    if pred is not None:
        p = set(pred.get("predicted_labels", []))
        if bool(p) != bool(cats) or (p and cats and not (p & cats) and C.OTHER not in cats):
            reasons.append("classifier_disagreement")
    if C.OTHER in cats:
        reasons.append("outside_taxonomy")
    if any(e.get("category_consistent") is False for e in a.get("edits", [])):
        reasons.append("category_inconsistent_with_edit")
    if any(not e.get("llm_listed") for e in a.get("edits", [])):
        reasons.append("change_not_listed_by_llm")
    for x in explanations:
        if x is None:
            continue
        if not x.get("ok", True):
            reasons.append("explanation_failed_validation")
        elif x.get("evidence_status") in ("no_kb_rule", "partially_grounded"):
            reasons.append(x["evidence_status"])
    if record and record.get("status") == "no_error_predicted" and cats:
        reasons.append("retrieval_without_label_evidence")
    reasons = list(dict.fromkeys(reasons))
    high = {"abstained_after_failed_validation", "explanation_failed_validation"}
    level = "high" if (high & set(reasons) or ("classifier_disagreement" in reasons and a.get("confidence") == "low")) \
        else "medium" if reasons else "low"
    return {"level": level, "reasons": reasons}


def assemble_output(original: str, a: dict, explanations: list, kb, pred=None, record=None, trace=None,
                    abstained=False) -> dict:
    """The final MOZHI output. `explanations` is aligned with a['edits'] (None where no explanation was made)."""
    edits = a.get("edits", []) if not abstained else []
    errors, warnings = [], list(a.get("warnings", []))
    for i, e in enumerate(edits):
        x = explanations[i] if i < len(explanations) else None
        rid = x.get("rule_id") if x and x.get("ok", True) else None
        rule, src = EV.kb_rule_payload(kb, rid)
        errors.append({
            "error_id": i + 1, "error_category": e["error_category"], "other_category": e.get("other_category"),
            "incorrect_text": e["incorrect_text"], "corrected_text": e["corrected_text"],
            "error_location": e["error_location"],
            "explanation_tamil": x.get("explanation_tamil") if x and x.get("ok", True) else None,
            "applicable_rule": rule,
            "rule_application_steps": x.get("rule_application_steps", []) if x and x.get("ok", True) else [],
            "rule_id": rid, "source_reference": src,
            "evidence_status": (x.get("evidence_status") if x and x.get("ok", True) else
                                ("rejected_ungrounded" if x and x.get("evidence_status") == "rejected_ungrounded"
                                 else None)),
            "category_source": e.get("category_source")})
        if x:
            warnings += [f"error {i + 1}: {w}" for w in x.get("warnings", [])]
    cats = []
    p = set((pred or {}).get("predicted_labels", []))
    for c in dict.fromkeys(e["error_category"] for e in edits):
        cats.append({"category": c, "source": "classifier+llm" if c in p else "llm_only",
                     "probability": (pred or {}).get("probabilities", {}).get(c)})
    for l in C.LABELS:
        if l in p and l not in {c["category"] for c in cats}:
            cats.append({"category": l, "source": "classifier_only", "probability": pred["probabilities"][l]})
    if abstained:
        warnings.append("the answer failed validation twice: the sentence is returned unchanged")
    return {"schema": "mozhi.llm.output/1", "original_text": original,
            "corrected_text": original if abstained else a["corrected_text"],
            "has_error": None if abstained else bool(edits), "detected_categories": cats, "errors": errors,
            "uncertainty": uncertainty(a, explanations, pred, record, abstained), "warnings": warnings,
            "trace": trace or {}}
