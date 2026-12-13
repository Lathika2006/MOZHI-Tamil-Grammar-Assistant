"""Tests of the LangGraph integration 9.0.0 (mock LLM, no GPU, no weights):  python scripts/step9/tests/test_mozhi_graph.py"""
import importlib.util
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / d) for d in ("step9", "step8_2", "step8_1", "step8", "step7", "step6")]
_spec = importlib.util.spec_from_file_location("t82", ROOT / "scripts/step8_2/tests/test_mozhi_hybrid.py")
H = importlib.util.module_from_spec(_spec)                    # the mock services of the 8.2.0 tests
_spec.loader.exec_module(H)

from mozhi6 import store as ST  # noqa: E402
from mozhi_graph import __version__, graph as G, nodes as N, parity as P, response as R  # noqa: E402
from mozhi_graph.state import Limits  # noqa: E402
from mozhi_graph.worker import LLMBusy, LLMTimeout, LLMUnavailable, LLMWorker  # noqa: E402
from mozhi_hybrid import evaluate as EV2, flow as FL  # noqa: E402
from mozhi_llm import config as C  # noqa: E402

ans, expl, KB = H.ans, H.expl, H.KB
same = lambda s, k, r: ans(s)                                  # noqa: E731 - an LLM that changes nothing
DEV = EV2.load_items((ROOT / "dataset/prototype_eval/v1/fresh_examples.jsonl").read_text(encoding="utf-8"))[0]
RAG = [json.loads(l) for l in (ROOT / "dataset/rag_eval/v1/queries_all_draft.jsonl").read_text(encoding="utf-8").splitlines()]
SANDHI, FIXED = "அவனை பார்த்தேன்", "அவனைப் பார்த்தேன்"


def services(answer=same, labels=lambda t: []):
    return FL.from_phase8(H.phase8(answer, labels)[0])


def check(text, answer=same, labels=lambda t: [], limits=None, **swap):
    r = G.MozhiGraph(replace(services(answer, labels), **swap), limits).check(text, "id")
    R.validate(json.loads(json.dumps(r, ensure_ascii=False)))
    return r


class Broken:
    """Every method raises."""
    name = "broken"

    def __init__(self, exc=RuntimeError("down")):
        self.exc, self.calls = exc, 0

    def __getattr__(self, name):
        def f(*a, **k):
            self.calls += 1
            raise self.exc
        return f


def kinds(r):
    return [(f["component"], f["kind"]) for f in r["internal"]["failures"]]


class TestParity(unittest.TestCase):
    """While nothing fails, response["result"] must be the 8.2.0 output, key by key."""

    @staticmethod
    def behaviours():
        ref = {x["text"]: x["reference"] for x in DEV}

        def target(s):                                         # the LLM sees the sentence after the rules
            return next((b for a, b in ref.items() if FL.sandhi.correct(a)[0] == s or a == s), s)

        def full(s, k, r):
            if k == "A":
                from mozhi_llm import tamil_text as T
                t = target(s)
                return ans(t, *[(e.orig_text, e.corr_text, "OTHER") for e in T.word_edits(s, t)])
            return expl("x", "y", "MZ-SL-003")

        def drop(s, k, r):
            return ans(" ".join(s.split()[1:])) if k == "A" else "{}"

        def swap(s, k, r):                                     # changes one letter of the last word
            return ans(s.replace("ன", "ண"), (s.split()[-1], s.split()[-1].replace("ன", "ண"), "NWE_SUB")) if k == "A" else "not json"

        def agree(s, k, r):                                    # two-letter change: goes to the LLM explanation
            w = s.split()
            if k == "A":
                return ans(" ".join(w[:-1] + ["வந்தாள்"]), (w[-1], "வந்தாள்", "OTHER"))
            return expl(w[-1], "வந்தாள்", "MZ-SL-003")

        half = {"n": 0}

        def flaky(s, k, r):                                    # invalid first answer, valid after the repair
            half["n"] += 1
            return ans(s) if len(r.messages) > 2 else "{broken"
        return {"unchanged": same, "reference": full, "invalid": lambda s, k, r: "not json", "drops a word": drop, "wrong letter": swap,
                "agreement": agree, "repaired": flaky, "foreign": lambda s, k, r: ans(s + "म"), "undoes rules": lambda s, k, r: ans(s.replace("ப் ", " "))}

    def test_same_output_as_8_2_0(self):
        texts = [x["text"] for x in DEV] + [x["text"] for x in RAG][:120] + [t for _, _, t in P.LIVE] + [
            "எனக்கு தமில் தெரியும்", "பாடசாளைக்கு போனேன்", "அதற்க்கு போனேன்", "நான் Chennai நகரில் 25 ஆண்டு இருந்தேன்!", "  அவனை   பார்த்தேன்.  "]
        labels = {"none": lambda t: [], "some": lambda t: [C.LABELS[len(t) % 8]], "rule-aware": lambda t: ["SE_VA"] if FL.sandhi.correct(t)[1] else []}
        n, seen = 0, set()
        for bname, b in self.behaviours().items():
            for lname, lab in labels.items():
                a, o = G.MozhiGraph(services(b, lab)), services(b, lab)
                for t in texts:
                    r = a.check(t)
                    self.assertEqual(r["result"], FL.run(t, o), (bname, lname, t))
                    self.assertEqual(r["unavailable_components"], [])
                    self.assertEqual(r["status"], "ok" if r["result"]["uncertainty"]["reasons"].count("llm_answer_failed_validation") == 0 else "degraded")
                    seen |= {e["explanation_status"] for e in r["result"]["errors"]} | {r["result"]["status"]}
                    seen |= {x["reason"] for x in r["result"]["trace"]["rejected_llm_changes"]}
                    n += 1
                R.validate(r)
                a.context.worker.close()
        self.assertGreater(n, 5000)
        for want in ("rule_template", "letter_template", "llm_unverified", "not_available", "corrected", "partly_corrected", "possible_error",
                     "no_error_found", "conflicts_with_rule", "adds_or_removes_words"):
            self.assertIn(want, seen)                                       # every kind of result was really compared

    def test_ablation_switches_keep_parity(self):
        for sw in ({"use_rag": False, "explainer": None}, {"use_classifier": False, "explainer": None}):
            for t in (SANDHI, "அவன் வந்தான்"):
                sv = replace(services(), **sw)
                r = G.MozhiGraph(sv).check(t)
                self.assertEqual((r["result"], r["status"]), (FL.run(t, sv), "ok"))

    def test_same_prompts_and_calls(self):
        for t in (SANDHI, "அவன் வந்தான்", "அக்கா வந்தான்"):
            def a(s, k, r):
                return ans(s.replace("அக்கா வந்தான்", "அக்கா வந்தாள்"), ("வந்தான்", "வந்தாள்", "OTHER")) if k == "A" else expl("வந்தான்", "வந்தாள்", "MZ-SL-003")
            got = []
            for go in (lambda sv: G.MozhiGraph(sv).check(t), lambda sv: FL.run(t, sv)):
                old, p, prompts = H.phase8(a)
                go(FL.from_phase8(old))
                got.append((prompts, p.seen, p.preds))
            self.assertEqual(*got)

    def test_frozen_code_is_unchanged(self):
        self.assertEqual((__version__, H.__version__, H.V81, H.V8, EV2.code_hash()), ("9.0.0", "8.2.0", "8.1.0", "8.0.0", "e9d9a62803ea77cf"))

    def test_live_sentences_are_new(self):
        used = {v for p in ("dataset/prototype_eval/v1/fresh_examples.jsonl", "dataset/prototype_eval/v2/final_examples.jsonl",
                            "dataset/rag_eval/v1/queries_all_draft.jsonl", "dataset/llm_eval/v1/inputs_new_draft.jsonl")
                for l in (ROOT / p).read_text(encoding="utf-8").splitlines() for v in json.loads(l).values() if isinstance(v, str)}
        self.assertFalse(used & {t for _, _, t in P.LIVE})


class TestRoutes(unittest.TestCase):
    def path(self, *a, **k):
        return check(*a, **k)["internal"]["path"]

    def test_all_routes(self):
        self.assertEqual(self.path("அவன் வந்தான்"), ["validate_input", "classify", "apply_rules", "retrieve", "correct_llm", "merge_validate", "assemble", "respond"])
        self.assertEqual(self.path(SANDHI), ["validate_input", "classify", "apply_rules", "reclassify", "retrieve", "correct_llm", "merge_validate",
                                             "explain", "assemble", "respond"])
        self.assertEqual(self.path(SANDHI, corrector=None), ["validate_input", "classify", "apply_rules", "reclassify", "retrieve", "rules_only",
                                                             "merge_validate", "explain", "assemble", "respond"])
        self.assertEqual(self.path(SANDHI, corrector=Broken()), ["validate_input", "classify", "apply_rules", "reclassify", "retrieve", "correct_llm",
                                                                 "rules_only", "merge_validate", "explain", "assemble", "respond"])
        self.assertEqual(self.path(SANDHI, classifier=None)[2:4], ["apply_rules", "retrieve"])
        self.assertEqual(self.path(""), ["validate_input", "respond"])

    def test_input_checks(self):
        for t, code in (("", "empty_input"), (" ​ ", "empty_input"), (None, "empty_input"), (5, "empty_input"), ("Hello", "not_tamil"),
                        ("123 !", "not_tamil"), ("அ" * 301, "input_too_long")):
            b = Broken()
            r = check(t, classifier=b, corrector=b)
            self.assertEqual((r["status"], r["display"]["message"]["code"], r["result"], b.calls), ("failed", code, None, 0))


class TestFailures(unittest.TestCase):
    def test_each_component(self):
        for swap, comp in (({"classifier": Broken()}, "classifier"), ({"classifier": None}, "classifier"), ({"embedder": Broken()}, "retrieval"),
                           ({"retriever": Broken()}, "retrieval"), ({"retriever": None}, "retrieval"), ({"corrector": Broken()}, "llm_correction"),
                           ({"corrector": None}, "llm_correction")):
            r = check(SANDHI, **swap)
            self.assertEqual((r["status"], r["unavailable_components"]), ("degraded", [comp]), swap)
            self.assertEqual(r["display"]["corrected_text"], FIXED)                         # the rule correction survives
            self.assertEqual(r["display"]["items"][0]["explanation"]["visibility"], "shown")
            self.assertTrue(r["warnings"])
            self.assertIn("check_incomplete", [n["code"] for n in r["display"]["notices"]])
            r = check("அவன் வந்தான்", **swap)                                              # nothing found, but the check was incomplete
            self.assertEqual((r["display"]["outcome"], r["result"]["status"], r["display"]["message"]["code"]), ("check_incomplete",) * 3, swap)
            self.assertEqual(r["result"]["uncertainty"]["level"], "high")

    def test_trace_does_not_claim_missing_components(self):
        t = check(SANDHI, classifier=None, retriever=None, corrector=None)["result"]["trace"]
        self.assertEqual((t["classifier"], t["rag"], t["corrector"], t["labels_after_rules"], t["retrieved_rules"]), (False, False, "none", None, []))

    def test_everything_down_still_gives_the_rule_correction(self):
        r = G.MozhiGraph(G.rules_only_services(KB)).check(SANDHI)
        R.validate(r)
        self.assertEqual((r["status"], r["display"]["corrected_text"], r["unavailable_components"]),
                         ("degraded", FIXED, ["classifier", "llm_correction", "retrieval"]))

    def test_retrieval_is_retried_once(self):
        sv, n = services(), []
        real = sv.retriever.retrieve

        class Once:
            def retrieve(self, *a, **k):
                n.append(1)
                if len(n) == 1:
                    raise OSError("locked")
                return real(*a, **k)
        r = G.MozhiGraph(replace(sv, retriever=Once())).check(SANDHI)
        self.assertEqual((r["status"], len(n)), ("ok", 2))

    def test_reclassification_failure(self):
        class P2:
            n = 0

            def predict(self, t):
                self.n += 1
                if self.n == 2:
                    raise RuntimeError("x")
                return H.Pre(lambda t: ["SE_VA"]).predict(t)
        r = check(SANDHI, classifier=P2())
        self.assertEqual((r["unavailable_components"], r["display"]["corrected_text"], r["display"]["possible_errors"]), (["classifier"], FIXED, []))

    def test_rules_failure_keeps_the_llm(self):
        with mock.patch.object(FL.sandhi, "correct", side_effect=RuntimeError("x")):
            r = G.MozhiGraph(services()).check("அவன் வந்தான்")                 # the merge step uses the rules as well: nothing can be trusted
        self.assertEqual((r["status"], r["result"], r["display"]["corrected_text"]), ("failed", None, "அவன் வந்தான்"))
        real, n = FL.sandhi.correct, []

        def once(t):
            n.append(1)
            if len(n) == 1:
                raise RuntimeError("x")
            return real(t)
        with mock.patch.object(FL.sandhi, "correct", side_effect=once):
            r = G.MozhiGraph(services(lambda s, k, r: ans(s.replace("தமில்", "தமிழ்"), ("தமில்", "தமிழ்", "NWE_SUB")))).check("தமில் நன்று")
        self.assertEqual((r["status"], r["unavailable_components"], r["display"]["corrected_text"]), ("degraded", ["sandhi_rules"], "தமிழ் நன்று"))

    def test_merge_failure_drops_only_the_llm_changes(self):
        real = FL.MG.merge

        def bad(o, ruled, hits, text, edits):
            if edits:
                raise ValueError("x")
            return real(o, ruled, hits, text, edits)
        with mock.patch.object(FL.MG, "merge", side_effect=bad):
            r = check("எனக்கு தமில் தெரியும்", lambda s, k, r: ans(s.replace("தமில்", "தமிழ்"), ("தமில்", "தமிழ்", "NWE_SUB")))
        self.assertEqual((r["status"], r["display"]["corrected_text"], kinds(r)), ("degraded", "எனக்குத் தமில் தெரியும்", [("validation", "error")]))

    def test_explanation_failures_keep_the_correction(self):
        a = lambda s, k, r: ans("அக்கா வந்தாள்", ("வந்தான்", "வந்தாள்", "OTHER"))                # noqa: E731
        r = check("அக்கா வந்தான்", a, explainer=Broken())
        self.assertEqual((r["status"], r["display"]["corrected_text"], kinds(r)), ("degraded", "அக்கா வந்தாள்", [("llm_explanation", "error")]))
        x = r["display"]["items"][0]["explanation"]
        self.assertEqual((x["kind"], x["visibility"], x["message"]["en"]), ("none", "unavailable", "No reliable explanation is available for this correction."))
        self.assertEqual(r["display"]["outcome"], "corrected")                                  # nothing was left unchecked
        with mock.patch.object(FL.X, "rule_explanation", side_effect=ValueError("x")):
            r = check(SANDHI)
        self.assertEqual((r["status"], r["display"]["corrected_text"], r["display"]["items"][0]["category"]["code"]), ("degraded", FIXED, "SE_VA"))

    def test_invalid_llm_answer(self):
        r = check("அவன் வந்தான்", lambda s, k, r: "not json")
        self.assertEqual((r["status"], r["unavailable_components"], kinds(r)), ("degraded", [], [("llm_correction", "invalid_answer")]))
        self.assertEqual((r["result"]["status"], r["display"]["outcome"]), ("possible_error", "check_incomplete"))
        self.assertEqual(len(r["internal"]["ai_correction_attempts"]), 2)                       # kept, with the repair

    def test_output_failure_returns_the_original(self):
        with mock.patch.object(FL.output, "build", side_effect=KeyError("x")):
            r = G.MozhiGraph(services()).check(SANDHI, "id")
        R.validate(r)
        self.assertEqual((r["status"], r["result"], r["display"]["original_text"], r["request_id"]), ("failed", None, SANDHI, "id"))

    def test_timeout_busy_and_recovery(self):
        gate, n = threading.Event(), []

        def slow(s, k, r):
            n.append(1)
            if len(n) == 1:
                gate.wait(10)
            return ans(s)
        app = G.MozhiGraph(services(slow), Limits(correct_s=0.1))
        t0 = time.time()
        r = app.check(SANDHI)
        self.assertLess(time.time() - t0, 5)
        self.assertEqual((kinds(r), r["display"]["corrected_text"]), ([("llm_correction", "timeout")], FIXED))
        r = app.check(SANDHI)
        self.assertEqual((kinds(r), r["display"]["corrected_text"], len(n)), ([("llm_correction", "busy")], FIXED, 1))
        gate.set()
        self.assertTrue(app.context.worker.wait_idle(5))
        app.context.limits = Limits()
        r = app.check("அவன் வந்தான்")
        self.assertEqual((r["status"], r["result"]["original_text"]), ("ok", "அவன் வந்தான்"))           # the late answer did not leak in

    def test_circuit_opens_after_two_errors(self):
        b = Broken()
        app = G.MozhiGraph(replace(services(), corrector=b))
        got = [kinds(app.check(SANDHI))[0][1] for _ in range(4)]
        self.assertEqual((got, b.calls), (["error", "error", "unavailable", "unavailable"], 2))
        app.context.worker.reset()
        self.assertEqual(app.context.worker.status(), "ready")

    def test_worker(self):
        w = LLMWorker()
        self.assertEqual(w.call(lambda: 5, 1), 5)
        ev = threading.Event()
        with self.assertRaises(LLMTimeout):
            w.call(lambda: ev.wait(5), 0.05)
        with self.assertRaises(LLMBusy):
            w.call(lambda: 1, 1)
        ev.set()
        self.assertTrue(w.wait_idle(5))
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                w.call(lambda: sys.exit(1), 1)                                   # even SystemExit does not end the thread
        with self.assertRaises(LLMUnavailable):
            w.call(lambda: 1, 1)
        w.close()


class TestDisplay(unittest.TestCase):
    def test_rule_explanation_is_shown_directly(self):
        i = check(SANDHI)["display"]["items"][0]
        x = i["explanation"]
        self.assertEqual((i["correction"]["origin"], i["correction"]["warning"], x["visibility"], x["toggle"], x["warnings"]), ("rule", None, "shown", None, []))
        self.assertEqual((x["rule_id"], x["rule_chosen_by"], len(x["steps"])), ("MZ-VA-001", "matched_rule", 3))
        self.assertIn("அவனை", x["text_ta"])
        self.assertTrue(x["rule"]["rule_ta"] and x["source_reference"])
        self.assertIs(i["correction"]["independently_verified"], False)

    def test_ai_explanation_is_collapsed_with_warnings(self):
        def a(s, k, r):
            return ans("அக்கா வந்தாள்", ("வந்தான்", "வந்தாள்", "OTHER")) if k == "A" else expl("வந்தான்", "வந்தாள்", "MZ-SL-003")
        r = check("அக்கா வந்தான்", a)
        i = r["display"]["items"][0]
        x = i["explanation"]
        self.assertEqual(i["correction"]["warning"]["en"], "AI-generated suggestion. Not independently verified.")
        self.assertEqual((x["kind"], x["visibility"], x["toggle"]["en"], x["rule_chosen_by"]),
                         ("ai_generated", "collapsed", "View AI-generated explanation", "ai_unverified"))
        self.assertEqual(x["warnings"][0]["code"], "ai_explanation")
        self.assertTrue(r["display"]["corrected_text_contains_ai_suggestions"])
        self.assertEqual(r["display"]["corrected_text_rules_only"], "அக்கா வந்தான்")
        k = r["internal"]["ai_explanations"][0]
        self.assertEqual((k["offered_to_user"], k["explanation_tamil"], k["error_id"]), (True, x["text_ta"], 1))
        self.assertTrue(k["attempts"][0]["raw"])

    def test_unreliable_ai_explanation_is_kept_internally_only(self):
        def a(s, k, r):
            return ans("அக்கா வந்தாள்", ("வந்தான்", "வந்தாள்", "OTHER")) if k == "A" else expl("வந்தான்", "வந்தாள்", "NONE")
        r = check("அக்கா வந்தான்", a)
        x = r["display"]["items"][0]["explanation"]
        self.assertEqual((x["visibility"], x["message"]["code"], x["text_ta"], r["status"]), ("unavailable", "no_explanation", None, "ok"))
        k = r["internal"]["ai_explanations"][0]
        self.assertEqual(k["offered_to_user"], False)
        raw = k["attempts"][0]["raw"]
        self.assertIn("பொருந்தவில்லை", raw)
        self.assertNotIn("internal", R.public(r))
        self.assertNotIn("பொருந்தவில்லை", json.dumps(R.public(r), ensure_ascii=False))

    def test_letter_template_is_collapsed(self):
        r = check("எனக்கு தமில் தெரியும்", lambda s, k, r: ans(s.replace("தமில்", "தமிழ்"), ("தமில்", "தமிழ்", "NWE_SUB")))
        a, b = r["display"]["items"]
        self.assertEqual((a["explanation"]["visibility"], b["explanation"]["visibility"]), ("shown", "collapsed"))
        self.assertEqual((b["explanation"]["kind"], b["explanation"]["toggle"]["code"], b["correction"]["warning"]["code"]),
                         ("letter_template", "view_template_explanation", "ai_suggestion"))
        self.assertEqual(a["explanation"]["warnings"][0]["code"], "rule_word_changed_by_ai")       # the rule text names the next word, changed by the LLM
        self.assertEqual(r["display"]["corrected_text_rules_only"], "எனக்குத் தமில் தெரியும்")

    def test_schema_refuses_wrong_display(self):
        import jsonschema
        r = json.loads(json.dumps(check("எனக்கு தமில் தெரியும்", lambda s, k, r: ans(s.replace("தமில்", "தமிழ்"), ("தமில்", "தமிழ்", "NWE_SUB")))))

        def broken(f):
            x = json.loads(json.dumps(r))
            f(x["display"]["items"][1])
            with self.assertRaises(jsonschema.ValidationError):
                R.validate(x)
        broken(lambda i: i["correction"].update(warning=None))
        broken(lambda i: i["explanation"].update(visibility="shown"))
        broken(lambda i: i["correction"].update(independently_verified=True))

    def test_messages_are_bilingual(self):
        for m in R.MSG.values():
            self.assertTrue(m["en"] and any("஀" <= ch <= "௿" for ch in m["ta"]), m["code"])
        self.assertTrue(set(R.WARNING.values()) <= set(R.MSG))

    def test_no_text_is_sent_to_langsmith(self):
        import langsmith.utils as U
        seen = []

        class Spy:
            def predict(self, t):
                seen.append(U.tracing_is_enabled())
                return H.Pre(lambda t: []).predict(t)
        with mock.patch.dict(os.environ, {"LANGSMITH_TRACING": "true", "LANGCHAIN_TRACING_V2": "true"}):
            U.get_env_var.cache_clear()
            check("அவன் வந்தான்", classifier=Spy())
        U.get_env_var.cache_clear()
        self.assertFalse(any(seen))


class TestGpuCheckCode(unittest.TestCase):
    """The functions the notebook runs, with a mock LLM."""
    @staticmethod
    def a(s, k, r):
        if k == "A":
            return ans(s.replace("தமில்", "தமிழ்"), ("தமில்", "தமிழ்", "NWE_SUB")) if "தமில்" in s else ans(s)
        return expl("x", "y", "MZ-MY-002")

    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            st, items, log = ST.LocalStore(d), DEV[:12], lambda *a: None
            EV2.evaluate(st, H.phase8(self.a)[0], "dev", items, "cfg", log=log)
            old = H.phase8(lambda *a: self.fail("no new LLM call expected"))[0]
            before = {p: p.read_bytes() for p in Path(d).rglob("*") if p.is_file()}
            rep = P.replay(st, old, items, "cfg", log=log)
            self.assertTrue(rep["passed"], rep)
            self.assertEqual((rep["same_as_8_2_code"], rep["same_as_saved_output"], rep["llm_answers_missing"]), (12, 12, 0))
            self.assertEqual(before, {p: p.read_bytes() for p in Path(d).rglob("*") if p.is_file()})   # nothing written
            rel = P.save(st, {"replay": rep}, {})
            self.assertTrue(rel.startswith("prototype/v9.0/reports/"))
            one = next(Path(d).rglob("runs/v8.2.0_*/PF001.json"))                                      # a changed saved output is noticed
            x = json.loads(one.read_text(encoding="utf-8"))
            x["output"]["corrected_text"] += "!"
            one.write_text(json.dumps(x), encoding="utf-8")
            rep = P.replay(st, old, items, "cfg", log=log)
            self.assertEqual((rep["passed"], rep["same_as_saved_output"]), (False, 11))
            next(Path(d).rglob("llm_cache/*.json")).unlink()                                           # a missing answer is noticed, not generated
            rep = P.replay(st, old, items, "cfg", log=log)
            self.assertFalse(rep["passed"])
            self.assertGreater(rep["llm_answers_missing"], 0)

    def test_live_and_faults(self):
        rep = P.live(H.phase8(self.a)[0], log=lambda *a: None)
        self.assertTrue(rep["passed"], rep)
        self.assertEqual(rep["n"], 8)

        def slow(s, k, r):
            time.sleep(0.5)
            return ans(s)
        rep = P.faults(H.phase8(slow)[0], log=lambda *a: None)
        self.assertTrue(rep["passed"], [(q["case"], q["failures"]) for q in rep["rows"] if not q["passed"]])
        self.assertFalse(P.live(H.phase8(lambda *a: 1 / 0)[0], log=lambda *a: None)["passed"])          # a dead LLM must not pass

    def test_differences(self):
        self.assertEqual(P.differences({"a": [1, 0.5]}, {"a": [1, 0.50001]}, 1e-4), [])
        self.assertEqual(len(P.differences({"a": [1, 0.5], "b": 1}, {"a": [1, 0.6], "c": 1}, 1e-4)), 3)
        self.assertEqual(len(P.differences({"a": True}, {"a": 1})), 1)


if __name__ == "__main__":
    unittest.main()
