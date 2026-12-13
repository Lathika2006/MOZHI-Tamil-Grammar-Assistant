"""Tests of the 8.1.0 fixes (mock LLM, no GPU, no weights):  python scripts/step8_1/tests/test_mozhi_proto.py"""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / d) for d in ("step8_1", "step8", "step7", "step6")]
from mozhi_llm import __version__ as V8  # noqa: E402
from mozhi_llm import backends as B, config as C, prompts as PR  # noqa: E402
from mozhi_proto import engines as EN, flow as FL, guards as GD, output as O  # noqa: E402
from mozhi_rag import config as RC, knowledge_loader as KL  # noqa: E402

KB = KL.load_kb(str(ROOT / "knowledge_base" / "v1.2"), RC.KB_SHA256, log=lambda *a: None)
RULES = ["MZ-VA-001", "MZ-VA-002", "MZ-VD-002", "MZ-MY-002", "MZ-NW-001"]


def ans(errors, corrected):
    return json.dumps({"errors": [dict(incorrect_text=a, corrected_text=b, error_category=c, other_category="none")
                                  for a, b, c in errors], "corrected_text": corrected, "confidence": "high"}, ensure_ascii=False)


def expl(inc, cor, rid="MZ-VA-002", extra=""):
    return json.dumps({"rule_id": rid, "explanation_tamil": f"\"{inc}\" என்பதன் பின் வல்லினம் வருவதால் \"{cor}\" என ஒற்று மிகும்{extra}",
                       "rule_application_steps": [inc, cor], "evidence_fit": "direct"}, ensure_ascii=False)


class Pre:                                   # classifier / embedder / retriever stand-ins
    def __init__(self, labels=()):
        self.labels = list(labels)
    def predict(self, text):
        return {"predicted_error_labels": self.labels, "probabilities": {l: 0.9 if l in self.labels else 0.1 for l in C.LABELS},
                "thresholds": {l: 0.5 for l in C.LABELS}, "error_detection_status": "error" if self.labels else "no_error_detected"}
    def encode(self, xs, kind):
        return [[0.0]]
    def retrieve(self, q, cfg, pred=None):
        hits = [SimpleNamespace(rule_id=r, score=1.0, semantic=1.0, boost=0.0, matched_labels=[]) for r in RULES]
        return SimpleNamespace(status="ok", label_states={}, ranked=hits, taxonomy_hits=[], config="mock", seconds=0.0)


def services(answers, labels=()):
    it = iter(answers)
    be = B.MockBackend(C.LLMS["qwen3_8b"], lambda r: next(it))
    p = Pre(labels)
    return FL.Services(p, p, p, None, KB, EN.QwenCorrector(be), EN.QwenExplainer(be, KB))


class TestFixes(unittest.TestCase):
    def test_frozen_versions(self):
        self.assertEqual((V8, PR.PROMPT_VERSION), ("8.0.0", "234928039e64"))

    def test_fix1_other_script_is_rejected_then_repaired(self):
        s = "ஊரை நினைத்து மகிழ்ந்தேன்"
        bad = ans([("ஊரை", "\u090aரை", "NWE_DEL")], "\u090aரை நினைத்து மகிழ்ந்தேன்")
        o = FL.run(s, services([bad, ans([], s)]))
        self.assertEqual((o["status"], o["suggested_text"]), ("no_error_found", None))
        o = FL.run(s, services([bad, bad]))                     # repair fails as well -> nothing wrong is shown
        self.assertEqual((o["status"], o["suggested_text"]), ("possible_error", None))
        self.assertIn("non_tamil_letters_rejected", o["uncertainty"]["reasons"])
        self.assertNotIn("\u090a", json.dumps(o["errors"] + [o["suggested_text"]], ensure_ascii=False))

    def test_fix1_letters_already_in_the_input_are_fine(self):
        self.assertEqual(GD.foreign_letters("Facebook பக்கம்", "Facebook பக்கம்"), [])
        self.assertEqual(GD.foreign_letters("പக்கம்", "பக்கம்"), ["പ"])
        self.assertEqual(GD.foreign_letters("NWE_SUB பிழை", latin_ok=True), [])
        self.assertEqual(GD.foreign_letters("2024-இல் 5% (தமிழ்)!"), [])

    def test_fix1_explanation(self):
        s, c = "எனக்கு பசி", "எனக்குப் பசி"
        a = ans([("எனக்கு", "எனக்குப்", "SE_VA")], c)
        bad = expl("எனக்கு", "எனக்குப்", extra=" \u0909")
        e = FL.run(s, services([a, bad, bad], ["SE_VA"]))["errors"][0]
        self.assertEqual((e["explanation_tamil"], e["explanation_status"], e["rule_id"]), (None, "not_available", None))

    def test_fix2_listed_but_unchanged(self):
        s = "மூலப்படைந்தான் அவன்"
        o = FL.run(s, services([ans([("மூலப்படைந்தான்", "மூலப்படைந்தான்", "NWE_INS")], s)], ["NWE_INS"]))
        self.assertEqual(o["status"], "possible_error")
        self.assertEqual([(p["text"], p["category"], p["source"]) for p in o["possible_errors"]],
                         [("மூலப்படைந்தான்", "NWE_INS", "llm")])
        self.assertEqual(o["uncertainty"]["level"], "high")

    def test_fix2_classifier_only(self):
        s = "அவன் வந்தான்"
        o = FL.run(s, services([ans([], s)], ["RWE_M"]))
        self.assertEqual((o["status"], o["possible_errors"][0]["source"]), ("possible_error", "classifier"))
        self.assertEqual(FL.run(s, services([ans([], s)]))["status"], "no_error_found")

    def test_fix2_with_another_accepted_edit(self):
        s, c = "எனக்கு தமில் தெரியும்", "எனக்குத் தமில் தெரியும்"
        a = ans([("எனக்கு", "எனக்குத்", "SE_VA"), ("தமில்", "தமில்", "NWE_SUB")], c)
        o = FL.run(s, services([a, expl("எனக்கு", "எனக்குத்")], ["SE_VA", "NWE_SUB"]))
        self.assertEqual((o["status"], len(o["errors"]), [p["text"] for p in o["possible_errors"]]), ("suggestion", 1, ["தமில்"]))

    def test_fix3_wording_and_required_fields(self):
        s, c = "எனக்கு பசி", "எனக்குப் பசி"
        o = FL.run(s, services([ans([("எனக்கு", "எனக்குப்", "SE_VA")], c), expl("எனக்கு", "எனக்குப்")], ["SE_VA"]))
        e = o["errors"][0]
        self.assertEqual((o["schema"], o["status"], o["suggested_text"]), ("mozhi.output/2", "suggestion", c))
        self.assertEqual((e["correction_status"], e["explanation_status"], e["rule_link"]),
                         ("suggestion_unverified", "generated_unverified", "rule_cited"))
        self.assertTrue(e["source_reference"] and e["applicable_rule"]["rule_ta"] and len(e["rule_application_steps"]) >= 2)
        self.assertNotIn("grounded", json.dumps(o))
        self.assertNotEqual(o["uncertainty"]["level"], "low")

    def test_fix4_engines_are_replaceable(self):
        class Rule:
            name = "dummy"
            def correct(self, text, classifier, rules):
                return {"ok": True, "corrected_text": text, "edits": [], "unchanged_errors": [], "warnings": []}
        sv = services([])
        sv.corrector = Rule()
        o = FL.run("அவன் வந்தான்", sv)
        self.assertEqual((o["trace"]["corrector"], o["status"]), ("dummy", "no_error_found"))

    def test_invalid_twice(self):
        o = FL.run("அவன் வந்தான்", services(["not json", "{}"]))
        self.assertEqual((o["status"], o["possible_errors"][0]["source"]), ("possible_error", "validator"))
        with self.assertRaises(ValueError):
            FL.run("  ", services([]))

    def test_same_prompts_as_phase8(self):
        """On a valid answer 8.1.0 makes the same calls and finds the same edits as the frozen node path."""
        from mozhi_llm import nodes as N
        s, c = "எனக்கு பசி", "எனக்குப் பசி"
        answers = [ans([("எனக்கு", "எனக்குப்", "SE_VA")], c), expl("எனக்கு", "எனக்குப்")]
        log = {"old": [], "new": []}
        def be(key):
            it = iter(answers)
            return B.MockBackend(C.LLMS["qwen3_8b"], lambda r: (log[key].append(r.messages), next(it))[1])
        p = Pre(["SE_VA"])
        old = N.Services(p, p, p, None, KB, be("old"))
        o = N.run(s, old)
        old.backend = be("new")
        n = FL.run(s, FL.from_phase8(old))
        self.assertEqual(log["old"], log["new"])
        self.assertEqual((o["corrected_text"], o["errors"][0]["rule_id"]), (n["suggested_text"], n["errors"][0]["rule_id"]))


class TestFreshCheck(unittest.TestCase):
    def test_run_resume_and_summary(self):
        import tempfile
        from mozhi6 import store as ST
        from mozhi_proto import fresh_check as FC
        s, c = "எனக்கு பசி", "எனக்குப் பசி"
        items = [{"input_id": "A", "text": s, "reference": c, "expected_categories": ["SE_VA"]},
                 {"input_id": "B", "text": "அவன் வந்தான்", "reference": "அவன் வந்தான்", "expected_categories": []},
                 {"input_id": "X", "text": " ", "reference": " ", "expected_categories": []}]
        with tempfile.TemporaryDirectory() as d:
            st = ST.LocalStore(d)
            a = [ans([("எனக்கு", "எனக்குப்", "SE_VA")], c), expl("எனக்கு", "எனக்குப்"), ans([], "அவன் வந்தான்")]
            r = FC.run(st, services(a), items, "cfg", log=lambda *x: None)["summary"]
            self.assertEqual((r["fully_corrected"], r["edit_precision"], r["edit_recall"], r["run_failures"]), (1, 1.0, 1.0, ["X"]))
            self.assertEqual(r["correct_sentences_changed"], [])
            again = FC.run(st, services([]), items, "cfg", log=lambda *x: None)["summary"]     # saved records, no LLM call
            self.assertEqual(again["fully_corrected"], 1)
            self.assertEqual({p.name for p in Path(d).iterdir()}, {"prototype"})


if __name__ == "__main__":
    unittest.main(verbosity=1)
