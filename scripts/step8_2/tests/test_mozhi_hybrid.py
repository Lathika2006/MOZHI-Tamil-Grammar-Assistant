"""Tests of 8.2.0 (mock LLM, no GPU, no weights):  python scripts/step8_2/tests/test_mozhi_hybrid.py"""
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / d) for d in ("step8_2", "step8_1", "step8", "step7", "step6")]
from mozhi6 import store as ST  # noqa: E402
from mozhi_hybrid import __version__, evaluate as EVL, explain as X, flow as FL, sandhi as SR  # noqa: E402
from mozhi_llm import __version__ as V8, backends as B, config as C, nodes as N, prompts as PR  # noqa: E402
from mozhi_proto import __version__ as V81  # noqa: E402
from mozhi_rag import config as RC, knowledge_loader as KL  # noqa: E402

KB = KL.load_kb(str(ROOT / "knowledge_base" / "v1.2"), RC.KB_SHA256, log=lambda *a: None)
RULES = ["MZ-VA-001", "MZ-VA-002", "MZ-VD-002", "MZ-MY-002", "MZ-SL-003"]


def ans(corrected, *errors):
    return json.dumps({"errors": [dict(incorrect_text=a, corrected_text=b, error_category=c, other_category="none") for a, b, c in errors],
                       "corrected_text": corrected, "confidence": "high"}, ensure_ascii=False)


def expl(inc, cor, rid):
    return json.dumps({"rule_id": rid, "explanation_tamil": f"\"{inc}\" என்பது எழுவாயோடு பொருந்தவில்லை; \"{cor}\" என வர வேண்டும்",
                       "rule_application_steps": [inc, cor], "evidence_fit": "direct"}, ensure_ascii=False)


class Pre:
    """Classifier, embedder and retriever stand-ins. labels: text -> predicted labels."""
    def __init__(self, labels):
        self.labels, self.seen, self.preds = labels, [], []
    def predict(self, text):
        self.seen.append(text)
        l = self.labels(text)
        return {"predicted_error_labels": l, "probabilities": {k: 0.9 if k in l else 0.1 for k in C.LABELS},
                "thresholds": {k: 0.5 for k in C.LABELS}, "error_detection_status": "x"}
    def encode(self, xs, kind):
        return [[0.0]]
    def retrieve(self, q, cfg, pred=None):
        self.preds.append(pred)
        hits = [SimpleNamespace(rule_id=r, score=1.0, semantic=1.0, boost=0.0, matched_labels=[]) for r in RULES]
        return SimpleNamespace(status="ok", label_states={}, ranked=hits, taxonomy_hits=[], config="mock", seconds=0.0)


def phase8(answer, labels=lambda t: []):
    """What mozhi_llm.pipeline.demo_services returns, with a mock LLM. answer(sentence, kind, request) -> text."""
    prompts = []

    def respond(r):
        u = r.messages[1]["content"]
        prompts.append(u)
        return answer(u.split("Sentence: ", 1)[1].split("\n", 1)[0], r.kind, r)
    p = Pre(labels)
    old = N.Services(p, p, p, None, KB, B.MockBackend(C.LLMS["qwen3_8b"], respond))
    return old, p, prompts


def run(text, answer=lambda s, k, r: ans(s), labels=lambda t: []):
    old, p, prompts = phase8(answer, labels)
    return FL.run(text, FL.from_phase8(old)), p, prompts


class TestRules(unittest.TestCase):
    def test_versions_and_kb(self):
        self.assertEqual((V8, V81, __version__, PR.PROMPT_VERSION), ("8.0.0", "8.1.0", "8.2.0", "234928039e64"))
        for rid in SR.rule_ids() | {r for _, r in X.MAY_RULE} | set(X.KN_RULE.values()) | {"MZ-MY-003", "MZ-NW-001", "MZ-NW-005", "MZ-NW-006", "MZ-TX-006",
                                                                                         "MZ-TX-007", "MZ-TX-008"}:
            self.assertIn(rid, KB.entries)
            self.assertTrue(KB.entries[rid].fields["Reference source"].strip(), rid)
        for rid in SR.rule_ids():
            want = {"VA": ["SE_VA"], "VD": ["SE_VD"]}.get(rid[3:5])
            self.assertEqual(KB.entries[rid].labels, ["NWE_INS"] if rid == "MZ-VD-012" else want or ["NWE_SUB"], rid)

    def test_rules(self):
        for a, b in [("அவனை பார்", "அவனைப் பார்"), ("அதுப் போனது", "அது போனது"), ("அழகானப் பெண்", "அழகான பெண்"), ("அதற்க்கு", "அதற்கு"),
                     ("அவன் வருகிரான்", "அவன் வருகிறான்"), ("ஆசிரியை பாடினார்", "ஆசிரியை பாடினார்"), ("வார்த்தை கேட்டது", "வார்த்தை கேட்டது"),
                     ("ஆண்டு கடந்தது", "ஆண்டு கடந்தது"), ("அவனை, பார்", "அவனை, பார்"), ("அவனை Paris", "அவனை Paris"), ("அவனை 5", "அவனை 5"),
                     ("எனக்கு க்ஷ", "எனக்கு க்ஷ")]:
            self.assertEqual(SR.correct(a)[0], b)
            self.assertEqual(SR.correct(b), (b, []))                              # running the rules twice changes nothing


class TestFlow(unittest.TestCase):
    def test_rule_works_when_classifier_and_llm_miss_it(self):
        o, p, prompts = run("அவனை பார்த்தேன்.")
        e = o["errors"][0]
        self.assertEqual((o["status"], o["corrected_text"], len(o["errors"])), ("corrected", "அவனைப் பார்த்தேன்.", 1))
        self.assertEqual((e["source"], e["error_category"], e["rule_id"], e["explanation_status"]), ("rule", "SE_VA", "MZ-VA-001", "rule_template"))
        self.assertIn("அவனைப் பார்த்தேன்", prompts[0])                               # the LLM sees the corrected sentence
        self.assertEqual(p.seen, ["அவனை பார்த்தேன்.", "அவனைப் பார்த்தேன்."])              # classified again after the rule
        self.assertNotIn("பார்த்தேன்.", e["explanation_tamil"])

    def test_nine_required_fields(self):
        o, _, _ = run("அவனை பார்த்தேன்")
        e = o["errors"][0]
        self.assertTrue(o["original_text"] and o["corrected_text"] and o["detected_categories"])
        for k in ("incorrect_text", "corrected_text", "explanation_tamil", "applicable_rule", "rule_application_steps", "rule_id", "source_reference"):
            self.assertTrue(e[k], k)
        self.assertTrue(e["applicable_rule"]["rule_ta"])
        self.assertIn("not_validated", o["validation"])

    def test_rule_and_llm_errors_have_separate_explanations(self):
        o, _, _ = run("எனக்கு தமில் தெரியும்", lambda s, k, r: ans("எனக்குத் தமிழ் தெரியும்", ("தமில்", "தமிழ்", "NWE_SUB")))
        self.assertEqual(o["corrected_text"], "எனக்குத் தமிழ் தெரியும்")
        self.assertEqual([(e["source"], e["rule_id"], e["explanation_status"]) for e in o["errors"]],
                         [("rule", "MZ-VA-002", "rule_template"), ("llm", "MZ-MY-003", "letter_template")])
        self.assertNotEqual(o["errors"][0]["explanation_tamil"], o["errors"][1]["explanation_tamil"])

    def test_llm_cannot_undo_or_break_a_rule(self):
        for bad in ("அவனை பார்த்தேன்", "அவனைக் பார்த்தேன்", "அவனைப் சார்த்தேன்"):
            o, _, _ = run("நேற்று மாலையில் அவனை பார்த்தேன்", lambda s, k, r: ans("நேற்று மாலையில் " + bad))
            self.assertEqual(o["corrected_text"], "நேற்று மாலையில் அவனைப் பார்த்தேன்", bad)
            self.assertEqual({x["reason"] for x in o["trace"]["rejected_llm_changes"]}, {"conflicts_with_rule"})

    def test_llm_breaking_a_correct_form_is_undone(self):
        o, _, _ = run("இந்தப் படம் நன்று", lambda s, k, r: ans("இந்த படம் நன்று", ("இந்தப்", "இந்த", "SE_VD")))
        self.assertEqual((o["corrected_text"], o["errors"]), ("இந்தப் படம் நன்று", []))

    def test_spelling_fix_in_a_rule_word_and_new_context(self):
        o, _, _ = run("பாடசாளைக்கு போனேன்", lambda s, k, r: ans("பாடசாலைக்குப் போனேன்", ("பாடசாளைக்குப்", "பாடசாலைக்குப்", "NWE_SUB")))
        self.assertEqual(o["corrected_text"], "பாடசாலைக்குப் போனேன்")
        self.assertEqual([(e["source"], e["incorrect_text"], e["corrected_text"]) for e in o["errors"]],
                         [("rule", "பாடசாளைக்கு", "பாடசாலைக்குப்"), ("llm", "பாடசாளைக்கு", "பாடசாலைக்குப்")])
        o, _, _ = run("அவனக்கு போனது", lambda s, k, r: ans(s))                      # spell + sandhi contexts stay consistent
        self.assertEqual(SR.correct(o["corrected_text"])[1], [])
        o, _, _ = run("அதற்க்கு போனேன்")                                           # two rules on one word
        self.assertEqual((o["corrected_text"], [e["rule_id"] for e in o["errors"]]), ("அதற்குப் போனேன்", ["MZ-VD-012", "MZ-VA-002"]))

    def test_english_numbers_punctuation_and_words_are_kept(self):
        s = "நான் Chennai நகரில் 25 ஆண்டு இருந்தேன்!"
        for bad in ("நான் சென்னை நகரில் 25 ஆண்டு இருந்தேன்!", "நான் Chennai நகரில் 26 ஆண்டு இருந்தேன்!", "நான் Chennai நகரில் 25 ஆண்டு இருந்தேன்",
                    "Chennai நகரில் 25 ஆண்டு இருந்தேன்!"):
            o, _, _ = run(s, lambda t, k, r: ans(bad))
            self.assertEqual(o["corrected_text"], s, bad)

    def test_llm_failure_keeps_rule_corrections(self):
        o, _, _ = run("அவனை பார்த்தேன்", lambda s, k, r: "not json")
        self.assertEqual((o["status"], o["corrected_text"], o["uncertainty"]["level"]), ("partly_corrected", "அவனைப் பார்த்தேன்", "high"))

    def test_uncertainty(self):
        self.assertEqual(run("அவன் வந்தான்")[0]["status"], "no_error_found")
        o = run("அவன் வந்தான்", labels=lambda t: ["RWE_M"])[0]
        self.assertEqual((o["status"], o["corrected_text"], o["errors"]), ("possible_error", "அவன் வந்தான்", []))
        o = run("அவனை பார்த்தேன்", labels=lambda t: ["SE_VA"] if "அவனை " in t else [])[0]      # the label disappears once the rule fixed it
        self.assertEqual((o["status"], o["detected_categories"][0]["detected_by"]), ("corrected", ["classifier", "rule"]))

    def test_llm_explanation_only_if_it_fits(self):
        def a(rid):
            return lambda s, k, r: ans("அக்கா வந்தாள்", ("வந்தான்", "வந்தாள்", "OTHER")) if k == "A" else expl("வந்தான்", "வந்தாள்", rid)
        e = run("அக்கா வந்தான்", a("MZ-SL-003"))[0]["errors"][0]
        self.assertEqual((e["explanation_status"], e["rule_id"]), ("llm_unverified", "MZ-SL-003"))
        e = run("அக்கா வந்தான்", a("NONE"))[0]["errors"][0]
        self.assertEqual((e["explanation_status"], e["rule_id"], e["rule_application_steps"]), ("not_available", None, []))
        self.assertIn("கிடைக்கவில்லை", e["explanation_tamil"])

    def test_letter_templates(self):
        for a, b, rid in [("பலம்", "பழம்", "MZ-MY-003"), ("அரம்", "அறம்", "MZ-MY-004"), ("அன்ணன்", "அண்ணன்", "MZ-MY-005"), ("பல்", "பால்", "MZ-KN-001"),
                          ("உர்", "ஊர்", "MZ-KN-003"), ("பறவைககள்", "பறவைகள்", "MZ-TX-006"), ("ஆசியர்", "ஆசிரியர்", "MZ-TX-007"),
                          ("பட்ம்", "படம்", "MZ-TX-008"), ("சயமைல்", "சமையல்", "MZ-NW-005"), ("சாபிப்", "சாப்பி", "MZ-NW-006"), ("மரம்", "வீடு", None)]:
            x = X.letter_explanation(a, b, "NWE_SUB")
            self.assertEqual(x and x["rule_id"], rid, (a, b))
            if x:
                self.assertIn(a, x["text"])
        self.assertIsNone(X.letter_explanation("வந்தான்", "வந்தாள்", "OTHER"))
        self.assertIsNone(X.letter_explanation("கல்வி", "கல்விக்", "NWE_DEL"))

    def test_same_llm_prompt_as_8_1_when_no_rule_fires(self):
        from mozhi_proto import flow as F1
        got = []
        for make, go in ((F1.from_phase8, F1.run), (FL.from_phase8, FL.run)):
            old, _, prompts = phase8(lambda s, k, r: ans(s), lambda t: ["NWE_SUB"])
            go("அவன் வந்தான்", make(old))
            got.append(prompts)
        self.assertEqual(*got)

    def test_llm_gets_only_the_remaining_labels(self):
        _, p, prompts = run("அவனை பார்த்தேன்", labels=lambda t: ["SE_VA"] if "அவனை " in t else [])
        self.assertIn("predicted NO error", prompts[0])
        self.assertEqual(p.preds[0]["predicted_labels"], [])


class TestEvaluation(unittest.TestCase):
    ITEMS = [("A", "அவனை பார்த்தேன்", "அவனைப் பார்த்தேன்", ["SE_VA"]), ("B", "எனக்கு தமில் தெரியும்", "எனக்குத் தமிழ் தெரியும்", ["SE_VA", "NWE_SUB"]),
             ("C", "அவன் வந்தான்", "அவன் வந்தான்", []), ("D", "நீ வா", "நீ வா", [])]

    def items(self):
        txt = "\n".join(json.dumps({"input_id": i, "text": a, "reference": b, "expected_categories": c, "source": "t"}) for i, a, b, c in self.ITEMS)
        return EVL.load_items(txt)[0]

    @staticmethod
    def answer(s, k, r):
        if "தமில்" in s and k == "A":
            return ans(s.replace("தமில்", "தமிழ்"), ("தமில்", "தமிழ்", "NWE_SUB"))
        return ans(s) if k == "A" else expl("தமில்", "தமிழ்", "MZ-MY-002")

    def test_paired_run_cache_resume(self):
        with tempfile.TemporaryDirectory() as d:
            st, items, log = ST.LocalStore(d), self.items(), lambda *a: None
            old, _, p1 = phase8(self.answer)
            rep = EVL.evaluate(st, old, "dev", items, "cfg", ablations=True, log=log)
            s = rep["results"]["systems"]
            self.assertEqual((s["v8.1.0"]["all"]["fully_corrected"], s["v8.2.0"]["all"]["fully_corrected"]), (0, 2))
            self.assertEqual(s["v8.2.0"]["all"]["false_corrections"], 0)
            self.assertGreater(rep["results"]["primary"]["diff"], 0)
            self.assertEqual(rep["results"]["sentences"]["only_v8.2.0_exact"], ["A", "B"])
            self.assertEqual(rep["results"]["explanations"]["v8.2.0"]["wrong_but_explained"], 0)
            self.assertIn("sentences_changed_by_no_rag", rep["results"]["contribution"])
            self.assertEqual({p.name for p in Path(d).iterdir()}, {"prototype"})
            self.assertEqual({p.name for p in (Path(d) / "prototype").iterdir()}, {"v8.2"})
            self.assertEqual(len(p1), len(set(p1)))                              # identical prompts were generated once
            old2, _, p2 = phase8(lambda *a: self.fail("no new LLM call expected"))
            again = EVL.evaluate(st, old2, "dev", items, "cfg", ablations=True, log=log)
            self.assertEqual((p2, again["results"]["systems"]), ([], s))
            for f in Path(d).rglob("runs/v8.1.0*/A.json"):                        # lost record: rebuilt from the cache
                f.unlink()
            third = EVL.evaluate(st, old2, "dev", items, "cfg", ablations=True, log=log)
            self.assertEqual(third["results"]["systems"]["v8.1.0"]["all"]["exact"], s["v8.1.0"]["all"]["exact"])
            self.assertIn("v8.2.0", EVL.table(rep))
            sheet = next(Path(d).rglob("*rating_sheet.csv")).read_text(encoding="utf-8-sig")
            self.assertNotIn("v8.", sheet)
            self.assertTrue(all(not r["grammar_statement_true(0/1)"] for r in csv.DictReader(io.StringIO(sheet))))

    def test_failure_is_recorded_and_retried(self):
        with tempfile.TemporaryDirectory() as d:
            st, items = ST.LocalStore(d), self.items()
            def boom(*a):
                raise RuntimeError("gpu")
            r = EVL.evaluate(st, phase8(boom)[0], "dev", items, "cfg", log=lambda *a: None)
            self.assertEqual(r["results"]["systems"]["v8.2.0"]["all"]["run_failures"], 4)
            r = EVL.evaluate(st, phase8(self.answer)[0], "dev", items, "cfg", log=lambda *a: None)
            self.assertEqual(r["results"]["systems"]["v8.2.0"]["all"]["run_failures"], 0)

    def test_review_and_freeze(self):
        txt = (ROOT / "dataset/prototype_eval/v2/final_examples.jsonl").read_text(encoding="utf-8")
        items, n = EVL.load_items(txt)
        self.assertEqual((len(items), n), (171, {"unchecked": 171}))
        h = "input_id,review_status,corrected_reference\n"
        items2, n = EVL.load_items(txt, "﻿" + h + "PG001,rejected,\nPG002,approved,\n")
        self.assertEqual((len(items2), n["rejected"], n["approved"]), (170, 1, 1))
        with self.assertRaises(ValueError):
            EVL.load_items(txt, h + "PG001,corrected,\n")
        with tempfile.TemporaryDirectory() as d:
            st = ST.LocalStore(d)
            EVL.freeze_final(st, items, {})
            EVL.freeze_final(st, items, {})
            with self.assertRaises(RuntimeError):
                EVL.freeze_final(st, items2, {})

    def test_held_out_set_is_disjoint(self):
        rd = lambda p: [json.loads(l) for l in open(ROOT / p, encoding="utf-8")]
        new = {t for x in rd("dataset/prototype_eval/v2/final_examples.jsonl") for t in (x["text"], x["reference"])}
        for p in ("dataset/prototype_eval/v1/fresh_examples.jsonl", "dataset/rag_eval/v1/queries_all_draft.jsonl", "dataset/llm_eval/v1/inputs_new_draft.jsonl"):
            self.assertFalse(new & {x["text"] for x in rd(p)}, p)


if __name__ == "__main__":
    unittest.main()
