"""Unit tests for mozhi_llm (no model weights, no GPU, no network).

    PYTHONPATH=<pydeps with chromadb> python -m unittest scripts/step8/tests/test_mozhi_llm.py
Optional: MOZHI_QWEN_TOKENIZER=<dir with the Qwen2.5 tokenizer files> for the token-budget test.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "step8"), str(ROOT / "scripts" / "step7"), str(ROOT / "scripts" / "step6")]

from mozhi_llm import artifacts as A  # noqa: E402
from mozhi_llm import backends as B  # noqa: E402
from mozhi_llm import config as C  # noqa: E402
from mozhi_llm import eval_data as ED  # noqa: E402
from mozhi_llm import evidence as EV  # noqa: E402
from mozhi_llm import metrics as M  # noqa: E402
from mozhi_llm import prompts as PR  # noqa: E402
from mozhi_llm import runner as RN  # noqa: E402
from mozhi_llm import schema as S  # noqa: E402
from mozhi_llm import tamil_text as T  # noqa: E402
from mozhi_llm import validators as V  # noqa: E402

_KB = None


def kb():
    global _KB
    if _KB is None:
        from mozhi_rag import config as RC
        from mozhi_rag import knowledge_loader as KL
        _KB = KL.load_kb(str(ROOT / "knowledge_base" / "v1.2"), RC.KB_SHA256, log=lambda *a: None)
    return _KB


def ans(errors, corrected, conf="high"):
    return json.dumps({"errors": [dict(incorrect_text=a, corrected_text=b, error_category=c, other_category="none")
                                  for a, b, c in errors], "corrected_text": corrected, "confidence": conf},
                      ensure_ascii=False)


class TestTamilText(unittest.TestCase):
    def test_normalize_and_letters(self):
        self.assertEqual(T.normalize("  அவன்​  வந்தான் "), "அவன் வந்தான்")
        self.assertEqual(T.letters("பள்ளிக்குச்"), ["ப", "ள்", "ளி", "க்", "கு", "ச்"])
        self.assertGreater(T.tamil_ratio("இது தமிழ் text"), 0.6)

    def test_word_edits_spans(self):
        o, c = "அந்த பையன் பல் குடித்தான்", "அந்தப் பையன் பால் குடித்தான்"
        e = T.word_edits(o, c)
        self.assertEqual([(x.orig_text, x.corr_text) for x in e], [("அந்த", "அந்தப்"), ("பல்", "பால்")])
        self.assertEqual(o[e[1].char_start:e[1].char_end], "பல்")
        self.assertEqual(c[e[1].corr_char_start:e[1].corr_char_end], "பால்")

    def test_edit_types(self):
        self.assertIn("SE_VA", T.edit_types("கடைக்கு", "கடைக்குப்"))
        self.assertIn("SE_VD", T.edit_types("வந்துப்", "வந்து"))
        self.assertIn("RWE_M", T.edit_types("கரை", "கறை"))
        self.assertIn("RWE_KN", T.edit_types("பல்", "பால்"))
        self.assertIn("NWE_TPN", T.edit_types("ணவக்கம்", "வணக்கம்"))
        self.assertIn("RWE_M", T.edit_types("அண்ணன்", "அன்னன்"))            # doubled letter, positional pairing
        self.assertTrue({"NWE_DEL", "SE_VA"} <= T.edit_types("புத்கத்தை", "புத்தகத்தைப்"))
        self.assertEqual(T.narrow_with_lexicon({"SE_VA", "NWE_DEL"}, "கடைக்கு", {"கடைக்கு"}), {"SE_VA"})
        self.assertEqual(T.narrow_with_lexicon({"RWE_M", "NWE_SUB"}, "xyz", {"கடை"}), {"RWE_M", "NWE_SUB"})

    def test_letter_edit_metric(self):
        o, r = "அவன் கடைக்கு போனான்", "அவன் கடைக்குப் போனான்"
        g = T.letter_edits(o, r)
        self.assertEqual(len(g), 1)
        self.assertEqual(T.letter_edits(o, r), g)
        self.assertEqual(T.letter_distance(o, r), 1)


class TestSchema(unittest.TestCase):
    def test_validate(self):
        good = json.loads(ans([("கடைக்கு", "கடைக்குப்", "SE_VA")], "x"))
        self.assertEqual(S.validate(good, S.stage_a_schema()), [])
        bad = dict(good, errors=[dict(good["errors"][0], error_category="SPELLING")])
        self.assertTrue(S.validate(bad, S.stage_a_schema()))
        self.assertTrue(S.validate({"errors": []}, S.stage_a_schema()))

    def test_parse(self):
        self.assertEqual(S.parse_json('```json\n{"a": 1}\n```'), ({"a": 1}, None))
        self.assertEqual(S.parse_json('<think>x</think>{"a": 1}'), ({"a": 1}, None))
        self.assertEqual(S.parse_json('Here: {"a": 1} ok')[1], "extra text around the JSON object")
        self.assertIsNone(S.parse_json("not json")[0])


class TestValidators(unittest.TestCase):
    O = "அந்த பையன் பல் குடித்தான்"

    def test_good_multi_error(self):
        r = V.validate_stage_a(self.O, ans([("அந்த", "அந்தப்", "SE_VA"), ("பல்", "பால்", "RWE_KN")],
                                           "அந்தப் பையன் பால் குடித்தான்"))
        self.assertTrue(r["ok"], r["problems"])
        self.assertEqual([e["error_category"] for e in r["edits"]], ["SE_VA", "RWE_KN"])
        self.assertEqual(r["edits"][1]["error_location"]["char_start"], self.O.index("பல்"))

    def test_problems(self):
        r = V.validate_stage_a(self.O, ans([("பள்", "பால்", "RWE_KN")], "அந்த பையன் பால் குடித்தான்"))
        self.assertFalse(r["ok"])                                     # incorrect_text not in the sentence
        r = V.validate_stage_a(self.O, ans([], "அவன் நேற்று வீட்டுக்கு வந்து சாப்பிட்டான்"))
        self.assertFalse(r["ok"])                                     # over-edit
        self.assertFalse(V.validate_stage_a(self.O, "sorry")["ok"])
        r = V.validate_stage_a(self.O, ans([("பல்", "பால்", "RWE_KN")], self.O))
        self.assertFalse(r["ok"])                                     # listed but not applied

    def test_unlisted_and_category_fix(self):
        r = V.validate_stage_a(self.O, ans([], "அந்தப் பையன் பல் குடித்தான்"))
        self.assertTrue(r["ok"])
        self.assertEqual(r["edits"][0]["category_source"], "validator_inferred")
        r = V.validate_stage_a(self.O, ans([("அந்த", "அந்தப்", "RWE_M")], "அந்தப் பையன் பல் குடித்தான்"),
                               lexicon={"அந்த"})
        self.assertEqual(r["edits"][0]["error_category"], "SE_VA")
        self.assertEqual(r["edits"][0]["category_source"], "validator")

    def test_error_free(self):
        r = V.validate_stage_a("அவள் ஓடிச் சென்றாள்", ans([], "அவள் ஓடிச் சென்றாள்"))
        self.assertTrue(r["ok"])
        self.assertEqual(r["edits"], [])

    def _b(self, rid, expl, steps):
        return json.dumps({"rule_id": rid, "explanation_tamil": expl, "rule_application_steps": steps,
                           "evidence_fit": "direct"}, ensure_ascii=False)

    def test_stage_b(self):
        e = {"incorrect_text": "அந்த", "corrected_text": "அந்தப்", "error_category": "SE_VA"}
        rid = next(r for r, x in kb().entries.items() if "SE_VA" in x.labels and x.kind == "rule")
        ok = V.validate_stage_b(self._b(rid, "\"அந்த\" என்ற சுட்டின் பின் வல்லினம் வருவதால் \"அந்தப்\" என ப் மிகும்.",
                                        ["அந்த + பையன்", "அந்தப் பையன்"]), e, [rid], kb())
        self.assertTrue(ok["ok"], ok["problems"])
        self.assertEqual(ok["evidence_status"], "grounded")
        bad = V.validate_stage_b(self._b("MZ-ZZ-999", "\"அந்த\" தவறு, \"அந்தப்\" சரி.", ["அந்த", "அந்தப்"]), e, [rid], kb())
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["evidence_status"], "rejected_ungrounded")
        gen = V.validate_stage_b(self._b(rid, "வல்லினம் மிகும் இடங்கள் பல உள்ளன.", ["அந்த", "அந்தப்"]), e, [rid], kb())
        self.assertTrue(any("generic" in p for p in gen["problems"]))
        en = V.validate_stage_b(self._b(rid, "The word அந்த needs a consonant before பையன்.", ["அந்த", "அந்தப்"]),
                                e, [rid], kb())
        self.assertTrue(any("Tamil" in p for p in en["problems"]))
        none = V.validate_stage_b(self._b("NONE", "\"அந்த\" பின் \"அந்தப்\" என மாறும்.", ["அந்த", "அந்தப்"]), e, [rid], kb())
        self.assertEqual(none["evidence_status"], "no_kb_rule")

    def test_assemble_schema_and_kb_copy(self):
        a = V.validate_stage_a(self.O, ans([("அந்த", "அந்தப்", "SE_VA"), ("பல்", "பால்", "RWE_KN")],
                                           "அந்தப் பையன் பால் குடித்தான்"))
        rid = next(r for r, x in kb().entries.items() if "SE_VA" in x.labels and x.kind == "rule")
        ex = [{"ok": True, "rule_id": rid, "evidence_status": "grounded", "explanation_tamil": "x",
               "rule_application_steps": ["a", "b"], "warnings": []}, None]
        pred = {"predicted_labels": ["SE_VA"], "probabilities": {l: 0.9 if l == "SE_VA" else 0.01 for l in C.LABELS}}
        out = V.assemble_output(self.O, a, ex, kb(), pred=pred)
        self.assertEqual(S.validate(out, S.OUTPUT_SCHEMA), [])
        self.assertEqual(out["errors"][0]["applicable_rule"]["rule_ta"],
                         T.normalize(kb().entries[rid].fields["Grammar rule in Tamil"]))
        self.assertIsNone(out["errors"][1]["rule_id"])
        self.assertEqual({c["category"]: c["source"] for c in out["detected_categories"]},
                         {"SE_VA": "classifier+llm", "RWE_KN": "llm_only"})
        ab = V.assemble_output(self.O, a, [], kb(), abstained=True)
        self.assertEqual(ab["corrected_text"], self.O)
        self.assertEqual(ab["uncertainty"]["level"], "high")


class TestEvidencePrompts(unittest.TestCase):
    def test_compact_and_budget(self):
        rules = [EV.compact_rule(e) for e in kb().eligible()]
        for r in rules:
            self.assertLessEqual(len(r["rule_ta"]), EV.FIELD_LIMITS["rule_ta"])
        tok_dir = os.environ.get("MOZHI_QWEN_TOKENIZER")
        if tok_dir:
            from transformers import AutoTokenizer
            tok = AutoTokenizer.from_pretrained(tok_dir)
            n = sorted(len(tok(EV.render_rules([r]))["input_ids"]) for r in rules)
            self.assertLess(n[len(n) // 2], 700)
            msgs = PR.stage_a_messages("அந்த பையன் வந்தான்", None, rules[:5])
            self.assertLess(len(tok(msgs[0]["content"] + msgs[1]["content"])["input_ids"]), 6000)

    def test_labels_view(self):
        pred = {"predicted_labels": ["SE_VA"], "probabilities": {l: 0.9 for l in C.LABELS},
                "error_detection_status": "errors_detected"}
        self.assertIn("SE_VA", EV.render_labels(EV.label_view("predicted", pred, None)))
        self.assertIn("NO error", EV.render_labels(EV.label_view("predicted", {"predicted_labels": [],
                                                                               "probabilities": {}}, None)))
        self.assertEqual(EV.render_labels(EV.label_view(None, pred, None)), "")

    def test_prompt_example_not_an_input(self):
        ex = json.loads(PR.EXAMPLE)["sentence"]
        p = ROOT / "dataset" / "llm_eval" / "v1" / "inputs_new_draft.jsonl"
        texts = {x["text"] for x in ED.read_jsonl(p)} if p.exists() else set()
        rag = {json.loads(l)["text"] for l in open(ROOT / "dataset" / "rag_eval" / "v1" / "queries_all_draft.jsonl",
                                                    encoding="utf-8")}
        self.assertNotIn(ex, texts | rag)
        self.assertNotRegex(PR.EXAMPLE, r"MZ-[A-Z]{2}-\d{3}")


class TestEvalData(unittest.TestCase):
    def test_constructed_items(self):
        sys.path.insert(0, str(ROOT / "scripts" / "step8" / "llm_eval"))
        from constructed_learner_v1 import ITEMS
        for c in ITEMS:
            x = ED.constructed_item(c)
            if x["expected_labels"]:
                types = set()
                for e in T.word_edits(x["text"], x["reference"]):
                    types |= T.edit_types(e.orig_text, e.corr_text)
                self.assertTrue(set(x["expected_labels"]) <= types, (c["id"], types))
            self.assertEqual(x["text"] == x["reference"], not x["expected_categories"], c["id"])
        fams = {}
        for c in ITEMS:
            fams.setdefault(c["family"], set()).add(c["split"])
        self.assertTrue(all(len(v) == 1 for v in fams.values()))

    def test_checks_and_freeze(self):
        d = tempfile.mkdtemp()
        try:
            a = {"input_id": "X1", "text": "அ", "reference": "ஆ", "expected_categories": ["RWE_KN"], "group_id": "g1",
                 "split": "dev", "source": "constructed_learner_v1"}
            b = dict(a, input_id="X2", split="final", group_id="g1", text="இ")
            self.assertTrue(any("both" in p for p in ED.check_inputs([a], [b])))
            b["group_id"] = "g2"
            self.assertEqual(ED.check_inputs([a], [b]), [])
            ck = ED.freeze([a], [b], d, {})
            self.assertEqual(ED.load_frozen(d)[2]["fingerprint"], ck["fingerprint"])
            with self.assertRaises(FileExistsError):
                ED.freeze([a], [b], d, {})
            with open(os.path.join(d, "inputs_dev.jsonl"), "a", encoding="utf-8") as f:
                f.write("\n")
            with self.assertRaises(ValueError):
                ED.load_frozen(d)
        finally:
            shutil.rmtree(d)


class TestMetrics(unittest.TestCase):
    def _out(self, corrected, errors=()):
        return {"corrected_text": corrected, "errors": list(errors), "has_error": bool(errors),
                "uncertainty": {"level": "low", "reasons": []}}

    def test_rows(self):
        x = {"input_id": "a", "text": "அவன் கடைக்கு போனான்", "reference": "அவன் கடைக்குப் போனான்", "group_id": "g",
             "split": "final", "source": "s", "query_type": "single", "expected_categories": ["SE_VA"]}
        loc = {"char_start": 5, "char_end": 12, "word_start": 1, "word_end": 2}
        perfect = M.correction_row(x, self._out(x["reference"], [{"error_category": "SE_VA", "error_location": loc}]))
        none = M.correction_row(x, self._out(x["text"]))
        s = M.summarize_correction([perfect])
        self.assertEqual((s["f05_grapheme"], s["exact"], s["f05_loc"], s["f05_cat"]), (1.0, 1.0, 1.0, 1.0))
        self.assertEqual(M.summarize_correction([none])["f05_grapheme"], 0.0)
        ef = dict(x, input_id="b", reference=x["text"], expected_categories=[])
        fc = M.correction_row(ef, self._out(x["reference"]))
        self.assertEqual(M.summarize_correction([fc])["false_correction"], 1.0)

    def test_stats(self):
        h = M.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(h["a"], 0.03)
        self.assertAlmostEqual(h["b"], 0.06)
        rows_a = [{"input_id": str(i), "group": str(i), "v": 0.0} for i in range(20)]
        rows_b = [{"input_id": str(i), "group": str(i), "v": 1.0} for i in range(20)]
        st = lambda rs: sum(r["v"] for r in rs) / len(rs)  # noqa: E731
        r = M.paired_randomization(rows_a, rows_b, st, n_perm=500)
        self.assertEqual(r["diff"], 1.0)
        self.assertLess(r["p_value"], 0.01)


class _Ctx:
    def __init__(self, drive, local, platform="local", approvals=None):
        from mozhi6 import store as MS
        self.store = MS.LocalStore(drive, label="test drive")
        self.local, self.platform, self.session = local, platform, "test"
        self.approvals = approvals or C.Approvals()
        self.lease = None
        self.log = lambda *a: None
        self.stages = A.LLMStages(self.store, local, None, log=self.log)

    def p(self, *parts):
        return os.path.join(self.local, *parts)


class TestRunner(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.inputs = [{"input_id": f"I{i:03d}"} for i in range(60)]
        self.calls = []

    def tearDown(self):
        shutil.rmtree(self.d)

    def work(self, fail_after=None):
        def f(xs):
            if fail_after is not None and len(self.calls) >= fail_after:
                raise RuntimeError("simulated disconnect")
            self.calls.append([x["input_id"] for x in xs])
            return [{"input_id": x["input_id"], "v": 1} for x in xs]
        return f

    def test_resume_no_duplicates_and_reuse(self):
        spec = {"phase": "dev", "stage": "A", "model": "m", "condition": "B4", "r": 5}
        ctx = _Ctx(os.path.join(self.d, "drive"), os.path.join(self.d, "l1"))
        with self.assertRaises(RuntimeError):
            RN.Runner(ctx).run(spec, self.inputs, self.work(fail_after=3), chunk=10)
        first = sum(len(c) for c in self.calls)
        self.assertEqual(first, 25)          # shard 1 (10+10+5) done, shard 2 lost
        ctx2 = _Ctx(os.path.join(self.d, "drive"), os.path.join(self.d, "l2"))     # fresh runtime, empty disk
        out = RN.Runner(ctx2).run(spec, self.inputs, self.work(), chunk=10)
        ids = [i for c in self.calls for i in c]
        self.assertEqual(len(ids), len(set(ids)))                                   # nothing generated twice
        self.assertEqual(sorted(out["records"]), [x["input_id"] for x in self.inputs])
        n = len(self.calls)
        out2 = RN.Runner(_Ctx(os.path.join(self.d, "drive"), os.path.join(self.d, "l3"))).run(
            spec, self.inputs, self.work(), chunk=10)
        self.assertEqual(out2["status"], "reused")
        self.assertEqual(len(self.calls), n)                                        # complete run: no work at all

    def test_mixed_hardware_gate(self):
        spec = {"phase": "dev", "stage": "A", "model": "m", "condition": "B1", "r": 5}
        ctx = _Ctx(os.path.join(self.d, "drive"), os.path.join(self.d, "l1"))
        with self.assertRaises(RuntimeError):
            RN.Runner(ctx).run(spec, self.inputs, self.work(fail_after=1), chunk=10)
        rel = [p for p in Path(self.d, "drive").rglob("run.json")][0]
        j = json.loads(rel.read_text(encoding="utf-8"))
        j["hardware"]["gpu"] = "Tesla P100-PCIE-16GB"
        rel.write_text(json.dumps(j), encoding="utf-8")
        ctx2 = _Ctx(os.path.join(self.d, "drive"), os.path.join(self.d, "l2"))
        with self.assertRaises(B.GateClosed):
            RN.Runner(ctx2).run(spec, self.inputs, self.work(), chunk=10)
        ctx3 = _Ctx(os.path.join(self.d, "drive"), os.path.join(self.d, "l3"), approvals=C.Approvals(mixed_hardware=True))
        out = RN.Runner(ctx3).run(spec, self.inputs, self.work(), chunk=10)
        self.assertTrue(out["summary"]["hardware_mixed"])

    def test_config_change_is_a_new_run(self):
        ctx = _Ctx(os.path.join(self.d, "drive"), os.path.join(self.d, "l1"))
        a = RN.Runner(ctx).run({"phase": "dev", "stage": "A", "model": "m", "condition": "B4", "r": 5},
                               self.inputs, self.work(), chunk=30)
        b = RN.Runner(ctx).run({"phase": "dev", "stage": "A", "model": "m", "condition": "B4", "r": 3},
                               self.inputs, self.work(), chunk=30)
        self.assertNotEqual(a["run_id"], b["run_id"])
        self.assertEqual(len(self.calls), 6)          # 3 shards each, nothing shared


class TestBackends(unittest.TestCase):
    def test_mock_and_manager_single_model(self):
        loaded, closed = [], []

        class Fake(B.MockBackend):
            def load(self):
                loaded.append(self.spec.key)
                return super().load()

            def close(self):
                closed.append(self.spec.key)

        ctx = type("X", (), {"approvals": C.Approvals(), "log": print, "p": lambda self, *a: "."})()
        mm = B.ModelManager(ctx, "mock", lambda spec: Fake(spec, lambda r: "{}"))
        mm.get("qwen25_3b")
        mm.get("qwen25_3b")
        mm.get("qwen25_7b")
        self.assertEqual(loaded, ["qwen25_3b", "qwen25_7b"])
        self.assertEqual(closed, ["qwen25_3b"])                                     # released before the next load

    def test_download_gate(self):
        d = tempfile.mkdtemp()
        try:
            with self.assertRaises(B.GateClosed):
                B.ensure_weights(C.LLMS["qwen25_7b"], "vllm", d, allowed=False)
        finally:
            shutil.rmtree(d)

    def test_licences_recorded(self):
        self.assertEqual(C.LLMS["qwen25_3b"].license, "qwen-research")
        self.assertTrue(all(len(s.awq_revision) == 40 and len(s.base_revision) == 40 for s in C.LLMS.values()))

    def _fake_vllm(self, version, structured=True, llm=object):
        """Minimal stand-in for the vllm package (no install, no GPU). Swaps only the vllm entries of sys.modules."""
        import contextlib
        import types
        vl, sp = types.ModuleType("vllm"), types.ModuleType("vllm.sampling_params")
        vl.__version__ = version

        class SamplingParams:
            def __init__(self, **kw):
                self.kw = kw
        vl.SamplingParams, sp.SamplingParams = SamplingParams, SamplingParams

        class P:
            def __init__(self, json=None):
                self.json = json
        if structured:
            sp.StructuredOutputsParams = P
        else:
            sp.GuidedDecodingParams = P
        vl.LLM = llm
        cfg, att = types.ModuleType("vllm.config"), types.ModuleType("vllm.config.attention")

        class AttentionConfig:                          # mirrors vllm 0.18.1: a string backend name -> enum
            def __init__(self, backend=None):
                self.backend = None if backend in (None, "auto") else types.SimpleNamespace(name=backend.upper())
        att.AttentionConfig = AttentionConfig
        fake = {"vllm": vl, "vllm.sampling_params": sp, "vllm.config": cfg, "vllm.config.attention": att}

        @contextlib.contextmanager
        def ctx():
            old = {k: sys.modules.get(k) for k in fake}
            sys.modules.update(fake)
            try:
                yield
            finally:
                for k, v in old.items():
                    if v is None:
                        sys.modules.pop(k, None)
                    else:
                        sys.modules[k] = v
        return ctx()

    def test_vllm_structured_outputs_api(self):
        be = B.VLLMBackend(C.LLMS["qwen25_7b"], ".", C.INFERENCE)
        req = B.GenRequest("x", [], 10, S.stage_a_schema(), "A")
        with self._fake_vllm(C.VLLM_VERSION):           # pinned vLLM (>= 0.11)
            p = be._params(req)
            self.assertIn("structured_outputs", p.kw)
            self.assertEqual(p.kw["structured_outputs"].json, req.schema)
            self.assertEqual((p.kw["temperature"], p.kw["max_tokens"]), (C.DECODING["temperature"], 10))
            self.assertNotIn("structured_outputs", be._params(B.GenRequest("y", [], 5, None, "B")).kw)
        with self._fake_vllm("0.9.2", structured=False):  # older API still handled
            self.assertIn("guided_decoding", be._params(req).kw)

    def test_vllm_load_triton_attention_and_retry(self):
        import types
        from unittest import mock
        calls = []

        class FakeLLM:
            def __init__(self, **kw):
                calls.append(kw)
                if len(calls) == 1:
                    raise RuntimeError("Ninja build failed: cannot find -lcuda")     # first start fails
                self.llm_engine = types.SimpleNamespace(vllm_config=types.SimpleNamespace(
                    attention_config=kw["attention_config"]))

            def get_tokenizer(self):
                return None
        self.assertEqual(C.INFERENCE["attention_backend"], "TRITON_ATTN")
        be = B.VLLMBackend(C.LLMS["qwen25_7b"], ".", C.INFERENCE, log=lambda *a: None)
        stopped = []
        with self._fake_vllm(C.VLLM_VERSION, llm=FakeLLM), \
                mock.patch("torch.cuda.is_available", return_value=True), \
                mock.patch("torch.cuda.get_device_capability", return_value=(7, 5)), \
                mock.patch("torch.cuda.empty_cache"), \
                mock.patch.object(B, "dir_size", return_value=0), mock.patch.object(B, "gpu_memory", return_value={}), \
                mock.patch.object(B, "stop_engine_processes", side_effect=lambda log: stopped.append(1) or 0):
            be.load()
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(c["attention_config"].backend.name == "TRITON_ATTN" for c in calls))
        self.assertEqual((calls[0]["quantization"], calls[0]["dtype"]), ("awq", "float16"))
        self.assertTrue(calls[1]["enforce_eager"])
        self.assertEqual(be.stats["attention_backend"], "TRITON_ATTN")
        self.assertEqual(stopped, [1])                           # leftover engine processes cleaned after the failure
        self.assertEqual(B.hardware_signature("local")["attention_backend"], "TRITON_ATTN")

    def test_vllm_version_pinned(self):
        self.assertEqual(C.VLLM_VERSION, "0.18.1")
        be = B.VLLMBackend(C.LLMS["qwen25_7b"], ".", C.INFERENCE)
        with self._fake_vllm("0.9.2"):
            with self.assertRaises(B.GateClosed):
                be.load()                                    # a different vLLM never runs an experiment silently
        sig = B.hardware_signature("local")
        self.assertIn("python", sig)
        self.assertIn("attention_backend", B.SIGNATURE_KEYS)
        self.assertEqual(B.signature_diff(sig, dict(sig, vllm="0.9.2")), {"vllm": (sig.get("vllm"), "0.9.2")})


class TestCompat(unittest.TestCase):
    def _tokenizer_dir(self, cls_name):
        from tokenizers import Tokenizer, models, normalizers, pre_tokenizers, processors
        vocab = {t: i for i, t in enumerate(["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "நான்", "பள்ளி", "##க்கு",
                                             "சென்றான்", "அவன்"])}
        tk = Tokenizer(models.WordPiece(vocab, unk_token="[UNK]"))
        tk.normalizer = normalizers.NFC()
        tk.pre_tokenizer = pre_tokenizers.Whitespace()
        tk.post_processor = processors.TemplateProcessing(single="[CLS] $A [SEP]", special_tokens=[("[CLS]", 2), ("[SEP]", 3)])
        d = tempfile.mkdtemp()
        tk.save(os.path.join(d, "tokenizer.json"))
        json.dump({"tokenizer_class": cls_name, "backend": "tokenizers", "cls_token": "[CLS]", "sep_token": "[SEP]",
                   "pad_token": "[PAD]", "unk_token": "[UNK]", "mask_token": "[MASK]", "model_max_length": 512},
                  open(os.path.join(d, "tokenizer_config.json"), "w"))
        return d, tk

    def test_tokenizer_fallback_identical_ids(self):
        from mozhi_llm import compat
        d, tk = self._tokenizer_dir("NoSuchTokenizerClass")          # an unknown class, like TokenizersBackend on 4.x
        try:
            tok, how = compat.load_tokenizer(d)
            import transformers
            if int(transformers.__version__.split(".")[0]) < 5:            # 5.x loads unknown classes by itself
                self.assertIn("fallback", how)
            texts = ["அவன் பள்ளிக்கு சென்றான்", "நான் பள்ளிக்கு"]
            enc = tok(texts, padding=True, truncation=True, max_length=16)
            self.assertEqual(enc["input_ids"][0], tk.encode(texts[0]).ids)
            self.assertEqual(enc["input_ids"][0][0], 2)
            self.assertEqual(enc["input_ids"][0][-1], 3)
            self.assertEqual(enc["input_ids"][1][-1], 0)                     # padded with [PAD]
            self.assertEqual((tok.pad_token, tok.cls_token, tok.model_max_length), ("[PAD]", "[CLS]", 512))
        finally:
            shutil.rmtree(d)

    def test_adapter_leaves_stand_ins_alone(self):
        import types
        from mozhi_llm import compat
        fake = types.SimpleNamespace(MozhiBertClassifier=type("MozhiBertClassifier", (), {}))
        self.assertIs(compat.adapt_infer(fake), fake)

    def test_classifier_reproduction_check(self):
        from mozhi_llm import pipeline as P
        probs = {l: 0.1 for l in C.LABELS}
        ctx = type("X", (), {})()
        ctx.state = {"preds": {"q1": {"probabilities": probs, "predicted_labels": []}}}
        ok = P._classifier_reproduction(ctx, [{"query_id": "q1", "probabilities": dict(probs, RWE_M=0.1004),
                                               "predicted_labels": []}])
        self.assertEqual(ok["labels_identical"], 1)
        with self.assertRaises(RuntimeError):                         # probabilities drifted
            P._classifier_reproduction(ctx, [{"query_id": "q1", "probabilities": dict(probs, RWE_M=0.2),
                                              "predicted_labels": []}])
        with self.assertRaises(RuntimeError):                         # labels changed
            P._classifier_reproduction(ctx, [{"query_id": "q1", "probabilities": probs, "predicted_labels": ["RWE_M"]}])


if __name__ == "__main__":
    unittest.main()
