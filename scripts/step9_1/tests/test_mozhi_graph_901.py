"""Tests of the display version 9.0.1 (mock LLM, no GPU):  python scripts/step9_1/tests/test_mozhi_graph_901.py"""
import copy
import dataclasses
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "step9_1"))
_spec = importlib.util.spec_from_file_location("t9", ROOT / "scripts/step9/tests/test_mozhi_graph.py")
G9 = importlib.util.module_from_spec(_spec)                    # mock services and sentences of the 9.0.0 tests
_spec.loader.exec_module(G9)

from mozhi6 import store as ST  # noqa: E402
from mozhi_graph import graph as G0, parity as P  # noqa: E402
from mozhi_graph_901 import refine as RF, replay as RP  # noqa: E402

SHARED = ("schema", "request_id", "status", "unavailable_components", "warnings", "result")


def pair(text, answer=G9.same, labels=lambda t: []):
    a = G0.MozhiGraph(G9.services(answer, labels)).check(text, "id")
    b = RF.MozhiGraph(G9.services(answer, labels)).check(text, "id")
    RF.validate(json.loads(json.dumps(b, ensure_ascii=False)))
    return a, b


class Test901(unittest.TestCase):
    def test_only_the_display_wording_changes(self):
        texts = [x["text"] for x in G9.DEV] + [t for _, _, t in P.LIVE] + ["அழகானப் பெண்", "அதற்க்கு போனேன்", "அவன் வருகிரான்", "", "hello"]
        self.assertEqual(P.code_hash(), "cd6a8a4b6c8fd297")                                     # 9.0.0 itself is untouched
        changed = 0
        for name, b in G9.TestParity.behaviours().items():
            for t in texts:
                old, new = pair(t, b, lambda t: ["SE_VA"] if len(t) % 3 else [])
                for k in SHARED:
                    self.assertEqual(old[k], new[k], (name, t, k))
                x, y = copy.deepcopy(old["display"]), copy.deepcopy(new["display"])
                for i, j in zip(x["items"], y["items"], strict=True):
                    changed += i["explanation"]["text_ta"] != j["explanation"]["text_ta"]
                    for e in (i["explanation"], j["explanation"]):
                        for k in ("text_ta", "steps", "warnings", "scope_note"):
                            e.pop(k, None)
                self.assertEqual(x, y)
        self.assertGreater(changed, 100)

    def test_next_word_is_not_called_correct(self):
        for t, word, nxt in (("அவனுக்கு தமில் பாடம் பிடிக்கும்", "அவனுக்குத்", "தமில்"), ("அழகானப் பெண்", "அழகான", "பெண்")):
            old, new = pair(t, labels=lambda t: ["NWE_DEL"])
            o, x = old["display"]["items"][0]["explanation"], new["display"]["items"][0]["explanation"]
            self.assertIn(f'"{word} {nxt}"', o["text_ta"])
            self.assertTrue(x["text_ta"].endswith(f'வடிவம் "{word}".'))
            self.assertNotIn("சரியான வடிவம்", x["text_ta"])
            self.assertNotIn(nxt, x["steps"][-1])
            self.assertEqual(x["steps"][:-1], o["steps"][:-1])
            self.assertEqual(x["scope_note"]["code"], "joining_only")
            self.assertIn("other_error_possible", [w["code"] for w in x["warnings"]])
        _, sure = pair("நான் அவளை கூப்பிட்டேன்")
        self.assertEqual(sure["display"]["items"][0]["explanation"]["warnings"], [])            # no open error, no warning

    def test_result_is_never_changed_through_a_shared_list(self):
        raw = G0.MozhiGraph(G9.services()).check("அவனுக்கு தமில் பாடம்", "id")
        before = copy.deepcopy(raw)
        new = RF.refine(raw)
        self.assertEqual(raw, before)
        self.assertEqual(new["result"], before["result"])
        self.assertEqual(RF.refine(new), new)                                                   # a second call changes nothing

    def test_reasons(self):
        _, r = pair(G9.SANDHI, lambda s, k, q: "not json")
        self.assertEqual(r["status"], "degraded")
        self.assertEqual([(x["component"], x["kind"]) for x in r["status_reasons"]], [("llm_correction", "invalid_answer")])
        _, r = pair("hello")
        self.assertEqual((r["status"], r["status_reasons"][0]["kind"]), ("failed", "not_tamil"))
        _, r = pair(G9.SANDHI)
        self.assertEqual((r["status"], r["status_reasons"]), ("ok", []))

    def test_replay_names_the_reason(self):
        """Like PF050: the saved LLM answer is invalid twice, the output is the same, the status is degraded."""
        from mozhi_hybrid import evaluate as EV2, flow as FL
        bad = "ஊசி கீழே விழுந்தது"
        items = [{"input_id": f"X{n}", "text": t} for n, t in enumerate(["அவனை பார்த்தேன்", bad, "அவன் வந்தான்"])]
        with tempfile.TemporaryDirectory() as d:
            st = ST.LocalStore(d)
            ph8 = G9.H.phase8(lambda s, k, r: "not json" if s == bad else G9.ans(s))[0]
            ph8.backend = Saving(ph8.backend, st, f"{EV2.ROOT}/llm_cache", EV2)
            sv = FL.from_phase8(ph8)
            base = f"{EV2.ROOT}/runs/v8.2.0_{EV2._sha([items, 'cfg', EV2.code_hash()])[:12]}"
            for x in items:
                st.write_json(f"{base}/{x['input_id']}.json", {"output": FL.run(x["text"], sv)})
            rep = RP.replay(st, ph8, items, "cfg", log=lambda *a: None)
            self.assertEqual((rep["same_as_8_2_code"], rep["same_as_saved_output"], rep["passed"]), (3, 3, True))
            self.assertEqual(rep["status_counts"], {"ok": 2, "degraded": 1, "failed": 0})
            q = rep["not_ok"][0]
            self.assertEqual((q["text"], q["reasons"][0]["kind"]), (bad, "invalid_answer"))
            self.assertEqual(len(q["reasons"][0]["rejected_answers"]), 2)
            self.assertIn("not json", q["reasons"][0]["rejected_answers"][0]["answer_start"])
            rel = RP.save(st, rep, {})
            self.assertTrue(rel.startswith("prototype/v10/reports/replay_901_"))


class Saving:
    """Writes the mock answers as the 8.2.0 runs saved the real ones."""
    def __init__(self, be, st, folder, ev):
        self.be, self.st, self.folder, self.ev = be, st, folder, ev

    def generate(self, reqs):
        out = self.be.generate(reqs)
        for r, g in zip(reqs, out):
            self.st.write_json(f"{self.folder}/{self.ev._sha(['cfg', r.messages, r.max_tokens, r.schema])[:32]}.json", dataclasses.asdict(g))
        return out


if __name__ == "__main__":
    unittest.main()
