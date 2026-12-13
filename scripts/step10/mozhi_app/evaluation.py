"""Saved results of Phases 6-9 for the evaluation page and the terminal. Everything is read from the saved report files;
nothing is computed again and no model is used."""
from __future__ import annotations

import ast
import json
import re

from .core import ROOT

REP = ROOT / "reports"
FIGURES = {"conditions_final": ("fig8_conditions_final.png", "Phase 8, held-out set: conditions compared (version 8.0.0)"),
           "conditions_dev": ("fig8_conditions_dev.png", "Phase 8, development set: conditions compared"),
           "model_comparison_dev": ("fig8_model_comparison_dev.png", "Phase 8, development set: language models compared"),
           "rules_per_prompt_dev": ("fig8_rules_per_prompt_dev.png", "Phase 8, development set: number of rules in the prompt")}


def _one(pattern: str):
    hits = sorted(REP.glob(pattern))
    if len(hits) != 1:
        raise FileNotFoundError(f"reports/{pattern}: expected one file, found {len(hits)}")
    return hits[0]


def _rel(p) -> str:
    return p.relative_to(ROOT).as_posix()


def _md_row(text: str, start: str) -> list:
    """Numbers of the Markdown table row that begins with `start`."""
    row = next(l for l in text.splitlines() if l.replace("*", "").startswith(start))
    return [float(m) for m in re.findall(r"(?<![\w.])\d+\.\d+(?![\w.%])", row.replace("*", "").split("|", 2)[2])]


def figure(name: str):
    return _one(f"phase8/results/reports-*/reports/figures/{FIGURES[name][0]}") if name in FIGURES else None


def load() -> dict:
    main_p, abl_p = _one("phase8/reports-*/reports/final_*77cf.json"), _one("phase8/reports-*/reports/final_*_ablations.json")
    main, abl = (json.loads(p.read_text(encoding="utf-8"))["results"] for p in (main_p, abl_p))
    post_p = REP / "prototype_v8_2/verification/posthoc_check.txt"
    post = ast.literal_eval(next(l for l in post_p.read_text(encoding="utf-8").splitlines() if l.startswith("rules {"))[6:])

    def row(name, s, kind="planned"):
        return {"name": name, "kind": kind, "f05": s["f05_grapheme"], "precision": s["p_grapheme"], "recall": s["r_grapheme"], "exact": s["exact"],
                "fully_corrected": s.get("fully_corrected", s.get("full")), "with_errors": s.get("with_errors", 120),
                "false_corrections": s.get("false_corrections", s.get("FC")), "correct_sentences": 41}
    S, A = main["systems"], abl["systems"]
    systems = [row("8.1.0 (classifier + RAG + LLM)", S["v8.1.0"]["all"]), row("8.2.0 (with grammar rules)", S["v8.2.0"]["all"]),
               row("8.2.0 without RAG", A["v8.2.0_no_rag"]["all"], "ablation"), row("8.2.0 without classifier", A["v8.2.0_no_classifier"]["all"], "ablation"),
               row("Rules only", post, "post-hoc")]
    groups = [{"name": n, "n": S["v8.2.0"][k]["with_errors"], "before": S["v8.1.0"][k]["fully_corrected"], "after": S["v8.2.0"][k]["fully_corrected"]}
              for k, n in (("sandhi_errors", "Sentences with a sandhi error"), ("no_sandhi_error", "Sentences with other errors only"),
                           ("two_or_more_errors", "Sentences with two or more errors"))]
    p6, p7 = REP / "phase6/phase6_progress_report.md", REP / "phase7/phase7_progress_report.md"
    t6, t7 = p6.read_text(encoding="utf-8"), p7.read_text(encoding="utf-8")
    t7 = t7[t7.index("## J3. Final results"):]
    m1, bl = _md_row(t6, "| IndicBERT M1_100k | v2 (validation)"), _md_row(t6, "| TF-IDF + LinearSVC BL_M1_100k | v2 (validation)")
    c_p = _one("phase8/results/reports-*/reports/final_results.json")
    cond = json.loads(c_p.read_text(encoding="utf-8"))["conditions"]
    names = {"B1": "LLM only", "B2": "LLM + classifier", "B3": "LLM + semantic RAG", "B4": "LLM + classifier-guided RAG", "B5": "Reference with gold labels"}
    g_p = _one("phase9/reports-*/reports/gpu_check_*.json")
    g = json.loads(g_p.read_text(encoding="utf-8"))
    return {
        "note": "Saved results of earlier experiments. Nothing was computed again for this page.",
        "correction": {"title": "Correction on the held-out set (161 sentences, Phase 8.2)", "measure": "F0.5 on letters", "systems": systems, "groups": groups,
                       "test": {"difference": main["primary"]["diff"], "ci": main["primary"]["ci"], "p": main["primary"]["p_value"]},
                       "sources": [_rel(main_p), _rel(abl_p), _rel(post_p)],
                       "reading": ["Adding the grammar rules improved 8.1.0 significantly (p < 0.001).",
                                   "The rules alone are not significantly different from the full system in F0.5 (post-hoc check).",
                                   "Errors that are not sandhi errors did not improve.",
                                   "The two ablations are numerical differences only; they were not tested."]},
        "classifier": {"title": "Error classification, full test set (Phase 6)", "measure": "Macro-F1",
                       "rows": [{"name": "IndicBERT (used)", "value": m1[1]}, {"name": "TF-IDF + LinearSVC (baseline)", "value": bl[1]}], "sources": [_rel(p6)]},
        "retrieval": {"title": "Rule retrieval, final queries (Phase 7)", "measure": "MRR@10, lenient",
                      "rows": [{"name": n, "value": _md_row(t7, f"| {k}")[0]} for n, k in (("Semantic only", "Semantic only"), ("Label-filtered", "Label-filtered"),
                                                                                         ("Label-boosted (used)", "Label-boosted (production)"))],
                      "sources": [_rel(p7)]},
        "llm": {"title": "Conditions before the rules were added (305 sentences, Phase 8.0)", "measure": "F0.5 on letters",
                "rows": [{"name": n, "value": cond[k]["correction"]["f05_grapheme"]} for k, n in names.items()], "sources": [_rel(c_p)],
                "reading": ["A different test set: do not compare these values with Phase 8.2.", "No difference was significant after correction for multiple tests."]},
        "integration": {"title": "Integration check with the real models (Phase 9)", "sources": [_rel(g_p)],
                        "rows": [{"name": "Development sentences identical to 8.2.0", "value": f"{g['replay']['same_as_saved_output']} of {g['replay']['n']}"},
                                 {"name": "New sentences identical to 8.2.0", "value": f"{g['live']['same_as_8_2_code']} of {g['live']['n']}"},
                                 {"name": "Failure checks passed", "value": f"{sum(r['passed'] for r in g['faults']['rows'])} of {len(g['faults']['rows'])}"},
                                 {"name": "Median time for a sentence", "value": f"{g['live']['median_seconds']:.0f} s"}],
                        "reading": ["This checks the software. It is not an accuracy result."]},
        "limits": ["Validation of the rules, corrections and explanations by a Tamil expert or other human reviewers has not been carried out yet.",
                   "The test sentences were reviewed with AI assistance, and about half were drafted by the AI assistant that wrote the rules.",
                   "41 of 120 sentences with errors were fully corrected. Detecting more of the other error types is the main area for improvement."],
        "figures": [{"name": k, "caption": v[1]} for k, v in FIGURES.items()]}
