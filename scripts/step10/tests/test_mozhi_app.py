"""Tests of the Phase 10 application. SIMULATED: a fake Google Drive in memory and a stand-in instead of the AI models.

    python scripts/step10/tests/test_mozhi_app.py
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import simulated_worker as SIM  # noqa: E402

from mozhi6 import store as ST  # noqa: E402
from mozhi_app import bridge as B, core, evaluation, server, terminal, worker as W  # noqa: E402

ROOT, NONE = SIM.ROOT, lambda *a: None
S1, S2 = "எனக்கு தமில் தெரியும்", "நான் அவளை கூப்பிட்டேன்"


class FakeDrive(ST.DriveStore):
    """The real DriveStore code on a Drive that lives in memory. `down` makes every call fail like a lost connection."""
    def __init__(self, files=None, lock=None):
        self.files = files if files is not None else {}
        self.lock, self.down = lock or threading.Lock(), False
        super().__init__(service=None, log=NONE, retries=0, backoff=0, sleep=NONE, create_root=True)

    def twin(self):
        return FakeDrive(self.files, self.lock)

    def names(self):
        with self.lock:
            return sorted(f["name"] for f in self.files.values() if not f["trashed"] and f["mimeType"] != ST.FOLDER_MIME)

    def _go(self):
        if self.down:
            raise ConnectionError("no internet")

    def _pub(self, f):
        return {k: v for k, v in f.items() if k not in ("data", "trashed")}

    def _new(self, parent, name, mime, data=None):
        f = {"id": uuid.uuid4().hex, "name": name, "mimeType": mime, "parents": [parent], "createdTime": str(time.time()), "trashed": False, "data": data}
        if data is not None:
            f |= {"size": len(data), "md5Checksum": hashlib.md5(data).hexdigest()}
        self.files[f["id"]] = f
        return self._pub(f)

    def _api_list(self, parent_id, name=None):
        self._go()
        with self.lock:
            return [self._pub(f) for f in self.files.values() if f["parents"] == [parent_id] and not f["trashed"] and name in (None, f["name"])]

    def _api_create_folder(self, parent_id, name):
        self._go()
        with self.lock:
            return self._new(parent_id, name, ST.FOLDER_MIME)

    def _api_upload(self, local_path, parent_id, name, file_id=None):
        self._go()
        data = Path(local_path).read_bytes()
        with self.lock:
            if file_id is None:
                return self._new(parent_id, name, "application/octet-stream", data)
            self.files[file_id] |= {"data": data, "size": len(data), "md5Checksum": hashlib.md5(data).hexdigest()}
            return self._pub(self.files[file_id])

    def _api_download(self, file_id, fh: io.BytesIO):
        self._go()
        with self.lock:
            fh.write(self.files[file_id]["data"])

    def _api_update(self, file_id, body=None, add_parents=None, remove_parents=None):
        self._go()
        with self.lock:
            self.files[file_id] |= body or {}
            return self._pub(self.files[file_id])


def until(f, limit=20.0):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        x = f()
        if x:
            return x
        time.sleep(0.02)
    raise AssertionError("timeout in the test")


class Base(unittest.TestCase):
    def setUp(self):
        self.drive, self.clients, self.workers = FakeDrive(), [], []

    def tearDown(self):
        for w, t in self.workers:
            w._stop.set()
            w.replaced = True
            t.join(5)
        for c in self.clients:
            c.close()

    def client(self, **kw):
        c = B.BridgeClient(kw.pop("factory", None) or self.drive.twin, **({"poll_s": 0.05, "beat_s": 0.1, "online_s": 1.0} | kw))
        self.clients.append(c)
        return c

    def worker(self, delay=0.0, on_call=None, start=True, watch_s=0.5, **kw):
        w = W.BridgeWorker(self.drive.twin(), self.drive.twin(), SIM.simulated_app(delay, on_call), **({"real_model": False, "hardware": "test", "log": NONE,
                           "beat_s": 0.1, "poll_s": 0.05} | kw))
        t = threading.Thread(target=w.run, kwargs={"idle_s": 60, "watch_s": watch_s}, daemon=True)
        if start:
            t.start()
            self.workers.append((w, t))
        return w

    def online(self, c):
        until(lambda: c.worker()["state"] == "online")

    def ended(self, c, j, limit=20.0):
        return until(lambda: (x := c.get(j["id"]))["state"] in ("done", "failed") and x, limit)

    def check_same(self, env, text):
        want = SIM.simulated_app().check(text)
        self.assertEqual(env["response"]["display"], json.loads(json.dumps(want["display"])))
        self.assertEqual(env["response"]["result"], json.loads(json.dumps(want["result"])))


class TestBridge(Base):
    def test_one_sentence(self):
        self.worker()
        c = self.client()
        self.online(c)
        self.assertIs(c.worker()["real_model"], False)
        j = self.ended(c, c.submit(S1))
        self.assertEqual((j["state"], j["attempt"], j["error"]), ("done", 1, None))
        self.check_same(j["result"], S1)
        self.assertTrue(j["result"]["simulated"])
        self.assertFalse(j["result"]["live"])
        self.assertEqual(j["result"]["label"]["code"], "simulated")                        # a stand-in can never look like a real result
        self.assertNotIn("internal", j["result"]["response"])
        until(lambda: self.drive.names() == ["worker.json"])                              # request, claim and answer are gone
        real = [x for x in self.drive.files.values() if x["data"] and S1.encode() in x["data"] and not x["trashed"]]
        self.assertEqual(real, [])

    def test_real_flag_gives_the_live_label(self):
        self.worker(real_model=True)
        c = self.client()
        self.online(c)
        r = self.ended(c, c.submit(S2))["result"]
        self.assertEqual((r["live"], r["simulated"], r["label"]["code"]), (True, False, "full_ai"))

    def test_many_at_once_do_not_mix(self):
        self.worker(delay=0.01)
        a, b = self.client(max_active=10), self.client(max_active=10)                      # two dashboards
        self.online(a)
        self.online(b)
        texts = [f"{S1} {n}" for n in range(8)] + [f"{S2} {n}" for n in range(4)]
        jobs = {}

        def send(c, t):
            jobs[(c, t)] = c.submit(t)
        ts = [threading.Thread(target=send, args=(c, t)) for c, part in ((a, texts[:8]), (b, texts[4:])) for t in part]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(len({j["id"] for j in jobs.values()}), 16)
        for (c, t), j in jobs.items():
            r = self.ended(c, j, 60)["result"]
            self.assertEqual((r["response"]["request_id"], r["response"]["display"]["original_text"]), (j["id"], t))
            self.check_same(r, t)

    def test_duplicates_and_limit(self):
        calls = []
        self.worker(delay=0.3, on_call=lambda s, k: calls.append(s))
        c = self.client(max_active=2)
        self.online(c)
        a, b = c.submit(S1), c.submit("  " + S1 + " ")
        self.assertEqual((a["id"], a["duplicate"], b["duplicate"]), (b["id"], False, True))
        c.submit(S2)
        self.assertEqual(c.submit("அவன் வந்தான்")["error"]["code"], "too_many_jobs")
        self.ended(c, a)
        self.assertEqual(len([s for s in calls if "தமி" in s]), 1)
        self.assertNotEqual(c.submit(S1)["id"], a["id"])                                   # after the answer it is a new question

    def test_no_worker(self):
        c = self.client()
        until(lambda: c.worker()["state"] == "offline")
        self.assertEqual(c.submit(S1)["error"]["code"], "worker_offline")
        self.assertEqual(self.drive.names(), [])
        c2 = self.client()
        j = c2.submit(S1)                                                                   # sent before the first look at the Drive
        if "id" in j:
            j = self.ended(c2, j)
        self.assertEqual(j["error"]["code"], "worker_offline")
        self.assertFalse(any("bridge" == f["name"] for f in self.drive.files.values()))     # the laptop alone creates no folders

    def test_stale_worker_file(self):
        self.drive.write_json(f"{B.BRIDGE}/worker.json", {"schema": B.WORKER, "worker_id": "old", "seq": 9, "state": "ready", "time": time.time() - 3600})
        c = self.client()
        until(lambda: c.worker()["state"] != "connecting")
        self.assertEqual(c.worker()["state"], "offline")

    def test_worker_dies_and_the_next_one_continues(self):
        first = self.worker(start=False)
        first.app = mock.Mock()
        first.app.context.worker.status.return_value = "ready"

        def dies(text, jid):
            raise SystemExit                                                                # the session ends: no sign-off
        first.app.check.side_effect = dies
        c = self.client(online_s=0.6)

        def session():
            first.beat(take_over=True)
            for f in B.FOLDERS:
                first.store.makedirs(f"{B.BRIDGE}/{f}")
            until(lambda: B.job_ids(first.store, "requests") or first.beat())
            try:
                first.process(B.job_ids(first.store, "requests")[0])
            except SystemExit:
                pass
        t = threading.Thread(target=session)
        t.start()
        self.online(c)
        j = c.submit(S1)
        t.join(20)
        until(lambda: c.get(j["id"])["state"] == "interrupted")
        self.assertEqual(len(self.drive.names()), 3)                                        # worker.json, request and claim stay
        self.worker()
        x = self.ended(c, j)
        self.assertEqual((x["state"], x["attempt"]), ("done", 2))
        self.check_same(x["result"], S1)

    def test_two_interruptions_are_enough(self):
        w = self.worker(start=False)
        jid = B.new_id()
        w.store.write_json(f"{B.BRIDGE}/requests/{jid}.json", {"schema": B.JOB, "id": jid, "text": S1, "sha256": B.digest(S1)})
        w.store.write_json(f"{B.BRIDGE}/claims/{jid}.json", {"id": jid, "attempt": 2})
        self.assertEqual(w.process(jid), "interrupted_twice")
        self.assertEqual(w.store.read_json(f"{B.BRIDGE}/responses/{jid}.json")["error"], "interrupted_twice")

    def test_stop_button(self):
        w = self.worker(start=False)
        with mock.patch.object(w, "process", side_effect=KeyboardInterrupt):
            w.store.write_json(f"{B.BRIDGE}/requests/{B.new_id()}.json", {})
            self.assertIn("interrupted", w.run(idle_s=5, watch_s=0.1))
        self.assertEqual(self.drive.read_json(f"{B.BRIDGE}/worker.json")["state"], "stopped")
        c = self.client()
        until(lambda: c.worker()["state"] == "offline")

    def test_worker_never_returns(self):
        w = self.worker(delay=0)
        c = self.client(lost_s=0.5, online_s=0.5)
        self.online(c)
        with mock.patch.object(w, "process", side_effect=lambda j: time.sleep(0.2)):       # takes the request and never answers
            j = c.submit(S1)
            until(lambda: B.job_ids(self.drive, "requests"))
            w._stop.set()
            x = self.ended(c, j)
        self.assertEqual(x["error"]["code"], "worker_lost")
        until(lambda: not B.job_ids(self.drive, "requests"))                                # withdrawn: a later worker does not start it

    def test_timeout(self):
        self.worker(delay=3)
        c = self.client(timeout_s=0.8)
        self.online(c)
        self.assertEqual(self.ended(c, c.submit(S1))["error"]["code"], "timeout")

    def test_drive_goes_down_and_returns(self):
        self.worker(delay=0.5)
        mine = self.drive.twin()
        c = self.client(factory=lambda: mine)
        self.online(c)
        j = c.submit(S1)
        until(lambda: B.job_ids(self.drive, "requests"))
        mine.down = True
        until(lambda: c.worker()["state"] == "drive_error")
        self.assertEqual(c.submit(S2)["error"]["code"], "drive_error")
        mine.down = False
        self.assertEqual(self.ended(c, j)["state"], "done")
        self.online(c)

    def test_worker_survives_a_drive_failure(self):
        w = self.worker()
        c = self.client(online_s=5)
        self.online(c)
        w.store.down = True
        j = c.submit(S1)
        time.sleep(0.3)
        w.store.down = False
        self.assertEqual(self.ended(c, j)["state"], "done")

    def test_wrong_answers_are_refused(self):
        good = {"schema": B.ANSWER, "sha256": B.digest(S1), "error": None, "real_model": True}
        r = core.R.public(SIM.simulated_app().check(S1, "x"))
        other = core.R.public(SIM.simulated_app().check(S2, "x"))
        cases = {"other id": lambda i: good | {"id": "someone", "response": r | {"request_id": i}},
                 "other sentence": lambda i: good | {"id": i, "response": other | {"request_id": i}},
                 "other request": lambda i: good | {"id": i, "response": r},
                 "other hash": lambda i: good | {"id": i, "sha256": "0", "response": r | {"request_id": i}},
                 "no result": lambda i: good | {"id": i}, "bad schema": lambda i: good | {"id": i, "response": r | {"request_id": i, "display": {}}},
                 "not json": lambda i: None}
        for name, f in cases.items():
            c = self.client(online_s=60)
            self.drive.write_json(f"{B.BRIDGE}/worker.json", {"worker_id": "w", "seq": 1, "state": "ready", "time": time.time(), "real_model": True})
            self.online(c)
            j = c.submit(S1)
            until(lambda: j["id"] in B.job_ids(self.drive, "requests"))
            rel = f"{B.BRIDGE}/responses/{j['id']}.json"
            self.drive.write_json(rel, f(j["id"])) if f(j["id"]) else self.drive.write_bytes(rel, b"{broken")
            x = self.ended(c, j)
            self.assertEqual((name, x["result"], x["error"]["code"]), (name, None, "bad_answer"))
            c.close()

    def test_damaged_request(self):
        w = self.worker(start=False)
        jid = B.new_id()
        w.store.write_json(f"{B.BRIDGE}/requests/{jid}.json", {"schema": B.JOB, "id": jid, "text": S1, "sha256": "0"})
        self.assertEqual(w.process(jid), "bad_request")

    def test_second_worker_refuses(self):
        self.worker()
        until(lambda: self.drive.read_json(f"{B.BRIDGE}/worker.json"))
        with self.assertRaises(W.WorkerActive):
            self.worker(start=False).check_alone(1.0)

    def test_only_bridge_files_are_removed(self):
        for folder, name in (("../runs", B.new_id()), ("requests", "final_results"), ("requests", "../../x"), ("", B.new_id())):
            with self.assertRaises(ValueError):
                B.trash(self.drive, folder, name)
        keep = ["prototype/v8.2/runs/a.json", f"{B.BRIDGE}/requests/notes.json", "reports/x.json"]
        for k in keep:
            self.drive.write_json(k, {})
        old = "20260101T000000-" + "a" * 12
        for f in B.FOLDERS:
            self.drive.write_json(f"{B.BRIDGE}/{f}/{old}.json", {})
        new = B.new_id()
        self.drive.write_json(f"{B.BRIDGE}/requests/{new}.json", {})
        self.worker(start=False).sweep()
        self.assertEqual(self.drive.names(), sorted(["a.json", "notes.json", "x.json", new + ".json"]))
        src = "".join((ROOT / "scripts/step10/mozhi_app" / n).read_text(encoding="utf-8") for n in ("bridge.py", "worker.py", "server.py", "core.py"))
        self.assertEqual(src.count("store.trash("), 1)

    def test_failed_llm_gets_another_chance(self):
        w = self.worker(start=False, cooldown_s=0.0)
        g = mock.Mock(status=mock.Mock(return_value="unavailable"))
        w.app = mock.Mock()
        w.app.context.worker = g
        w._ready_llm()
        g.reset.assert_not_called()
        time.sleep(0.02)
        w._ready_llm()
        g.reset.assert_called_once()

    def test_token_place(self):
        with tempfile.TemporaryDirectory() as d:
            ok, bad = Path(d) / "t.json", ROOT / "dashboard" / "t.json"
            ok.write_text("{}")
            with mock.patch.dict(os.environ, {"MOZHI_GDRIVE_TOKEN_FILE": str(ok)}):
                self.assertEqual(B.token_file(), ok.resolve())
            with mock.patch.dict(os.environ, {"MOZHI_GDRIVE_TOKEN_FILE": str(bad)}), self.assertRaisesRegex(RuntimeError, "must not"):
                B.token_file()


class TestServer(Base):
    def api(self, bridge=None):
        from starlette.testclient import TestClient
        return TestClient(server.create_app(bridge=bridge))

    def test_rules_only(self):
        a = self.api()
        self.assertEqual(a.get("/api/health").json()["full_ai"], {"state": "not_connected"})
        d = a.post("/api/check", json={"text": S2, "mode": "rules_only"}).json()
        e = d["rules"]
        self.assertEqual((e["mode"], e["live"], d["job"], d["ai_error"]), ("rules_only", True, None, None))
        self.assertEqual(e["response"]["display"]["corrected_text"], "நான் அவளைக் கூப்பிட்டேன்")
        self.assertTrue(all(u.startswith("http") for s in e["sources"]["1"]["sources"] for u in s["links"]))
        self.assertEqual(a.post("/api/check", json={"text": S2, "mode": "full_ai"}).json()["ai_error"]["code"], "not_connected")

    def test_input_errors(self):
        a = self.api()
        for t, code in (("", "empty_input"), ("hello", "not_tamil"), ("அ " * 200, "input_too_long")):
            r = a.post("/api/check", json={"text": t, "mode": "rules_only"}).json()["rules"]["response"]
            self.assertEqual((r["status"], r["display"]["message"]["code"]), ("failed", code))
        for body in ({"text": "ரகசியம்" * 1000, "mode": "rules_only"}, {"text": "அ", "mode": "x"}, {"mode": "rules_only"}):
            r = a.post("/api/check", json=body)
            self.assertEqual((r.status_code, r.json()["error"]["code"]), (422, "bad_request"))
            self.assertNotIn("ரகசியம்", r.text)
        self.assertEqual(a.get("/api/jobs/unknown").status_code, 404)
        self.assertEqual(a.get("/api/replay/unknown").status_code, 404)
        for bad in ("unknown", "..%2F..%2Frag.ipynb", "conditions_final.png"):
            self.assertEqual(a.get("/api/figures/" + bad).status_code, 404)
        self.assertEqual(a.get("/api/health", headers={"host": "evil.example"}).status_code, 400)
        self.assertIn("script-src 'self'", a.get("/").headers["content-security-policy"])

    def test_backend_error_message(self):
        from starlette.testclient import TestClient
        rules = mock.Mock()
        rules.check.side_effect = RuntimeError("secret detail")
        r = TestClient(server.create_app(rules=rules), raise_server_exceptions=False).post("/api/check", json={"text": S1, "mode": "rules_only"})
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (500, "server_error"))
        self.assertNotIn("secret", r.text)

    def test_full_mode(self):
        self.worker(delay=0.05)
        c = self.client()
        self.online(c)
        a = self.api(c)
        d = a.post("/api/check", json={"text": S1, "mode": "full_ai"}).json()
        self.assertEqual(d["rules"]["mode"], "rules_only")                                  # first answer at once, labelled as rules only
        j = until(lambda: (x := a.get("/api/jobs/" + d["job"]["id"]).json())["state"] == "done" and x)
        self.check_same(j["result"], S1)
        self.assertEqual(a.post("/api/check", json={"text": "hello", "mode": "full_ai"}).json()["job"], None)   # refused input is not sent

    def test_replay(self):
        a = self.api()
        xs = a.get("/api/replay").json()
        self.assertEqual(len(xs), 11)
        src = {q["id"]: q["response"] for q in json.loads(next(ROOT.glob("reports/phase9/reports-*/reports/gpu_check_*.json")).read_text(encoding="utf-8"))["live"]["rows"]}
        for x in xs:
            e = a.get("/api/replay/" + x["id"]).json()
            self.assertEqual((e["mode"], e["live"], e["label"]["code"]), ("replay", False, "replay"))
            self.assertTrue(e["provenance"]["source"] and e["provenance"]["recorded"])
            self.assertTrue(x["comment"]["en"].startswith("Note by the AI assistant") and x["comment"]["ta"] and x["title"]["ta"])
            if x["id"] in src:
                self.assertEqual(e["response"]["result"], src[x["id"]]["result"])
            words, d = x["text"].split(), e["response"]["display"]
            self.assertEqual(len(words), len(d["corrected_text"].split()))
            for i in d["items"]:
                self.assertEqual(" ".join(words[i["location"]["word_start"]:i["location"]["word_end"]]).strip(".,"), i["incorrect_text"].strip(".,"))

    def test_evaluation(self):
        d = self.api().get("/api/evaluation").json()
        f = {s["name"]: s for s in d["correction"]["systems"]}
        self.assertAlmostEqual(f["8.2.0 (with grammar rules)"]["f05"], .6813, 4)
        self.assertAlmostEqual(f["8.1.0 (classifier + RAG + LLM)"]["f05"], .3271, 4)
        self.assertEqual(f["Rules only"]["kind"], "post-hoc")
        self.assertEqual([r["value"] for r in d["classifier"]["rows"]], [.8415, .8283])
        self.assertEqual([r["value"] for r in d["retrieval"]["rows"]], [.2459, .3784, .4072])
        for x in d["figures"]:
            self.assertEqual(self.api().get("/api/figures/" + x["name"]).headers["content-type"], "image/png")


class TestTerminal(unittest.TestCase):
    def cli(self, *a, **kw):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/step10/mozhi_cli.py"), *a], capture_output=True, encoding="utf-8", timeout=90, **kw)
        return r.returncode, r.stdout, r.stderr

    def test_same_information_as_the_dashboard(self):
        v = terminal.View("en", show_ai=True, links=True)
        flat = lambda s: "".join(s.split())  # noqa: E731
        for x in core.ReplayLibrary().items:
            e = core.ReplayLibrary().get(x)
            out, d = flat(v.result(e)), e["response"]["display"]
            for i in d["items"]:
                ex = i["explanation"]
                for want in [i["incorrect_text"], i["corrected_text"], i["category"]["name_en"], i["correction"]["label"]["en"], ex["text_ta"], *ex["steps"],
                             ex["rule_id"], ex["rule"]["rule_ta"], *(n["en"] for n in e["presentation"]["items"][str(i["error_id"])]),
                             *(u for s in e["sources"][str(i["error_id"])]["sources"] for u in s["links"])]:
                    self.assertIn(flat(want), out, (x, want))
            for n in [e["presentation"]["message"], *e["presentation"]["notes"]]:
                self.assertIn(flat(n["en"]), out)
            for p in d["possible_errors"]:
                self.assertIn(flat(p["category"]["name_en"]), out)
            self.assertIn("Thisisnotaliverun", out)

    def test_ai_explanation_is_hidden_by_default(self):
        e = core.ReplayLibrary().get("L4")
        x = e["response"]["display"]["items"][0]["explanation"]
        for lang in ("en", "ta"):
            out = terminal.View(lang).result(e)
            self.assertNotIn(x["steps"][1], out)
            self.assertIn(x["toggle"][lang], out)
        self.assertIn("<AI suggestion>", terminal.View().result(e))

    def test_general_notices_appear_once(self):
        for a in ((S2,), ("--mode", "replay", "--example", "D1", "--show-ai")):
            out = " ".join(self.cli(*a)[1].split())
            for n in core.FOOTER:
                self.assertEqual(out.count(n["en"]), 1, n["code"])
            for old in ("Not independently verified.", "have not been validated", "do not treat it as a grammar rule", "not a guarantee"):
                self.assertNotIn(old, out)

    def test_wording(self):
        """The pipeline's warnings stay in the data; the interface shows the general notices in the footer only."""
        e = core.ReplayLibrary().get("L4")
        i = e["response"]["display"]["items"][0]
        self.assertTrue(i["correction"]["warning"] and i["explanation"]["warnings"])
        for x in core.ReplayLibrary().items:
            p = core.ReplayLibrary().get(x)["presentation"]
            self.assertNotIn("not_expert_validated", [n["code"] for n in p["notes"]])
        self.assertEqual(core.ReplayLibrary().get("L5")["presentation"]["message"]["en"], "No errors were detected.")
        rules = core.RulesEngine()
        self.assertEqual(rules.check("அவன் வந்தான்")["presentation"]["message"]["code"], "rules_clear")
        p = rules.check(S2)["presentation"]
        self.assertIn("Other errors may remain", p["message"]["en"])                        # said once, so not again in the notes
        self.assertEqual([n["code"] for n in p["notes"]], ["rules_note"])
        self.assertIn("Tamil", rules.check("hello")["presentation"]["message"]["en"])
        js = (core.ROOT / "dashboard/static/app.js").read_text(encoding="utf-8")
        for n in core.FOOTER:
            self.assertIn(f'f_{n["code"]}: ["{n["en"]}",\n    "{n["ta"]}"]', js)
        page = js + "".join(json.dumps(x, ensure_ascii=False) for x in (core.LABEL, B.ERROR))
        self.assertNotRegex(page, r"(?i)full AI|முழு AI")
        r = json.loads(json.dumps(e["response"]))                                           # a result that could not be checked completely says so
        r["display"]["outcome"], r["display"]["message"], r["warnings"] = "check_incomplete", core.R.MSG["check_incomplete"], [core.R.MSG["rules_only"]]
        p = core.presentation("full_ai", r)
        self.assertEqual((p["message"]["code"], [n["code"] for n in p["notes"]]), ("check_incomplete", ["rules_only"]))

    def test_commands(self):
        rc, out, _ = self.cli(S2)
        self.assertEqual(rc, 0)
        self.assertIn("அவளைக்", out)
        self.assertIn("Rules only", out)
        rc, out, _ = self.cli(S2, "--json")
        self.assertEqual(json.loads(out)["mode"], "rules_only")
        self.assertEqual(self.cli("hello")[0], 1)
        rc, out, _ = self.cli("--mode", "replay")
        self.assertIn("L4", out)
        self.assertEqual(self.cli(S1, "--mode", "replay")[0], 1)                            # replay never answers for a new sentence
        rc, out, _ = self.cli("--evaluation")
        self.assertIn("0.681", out)
        self.assertIn("fig8_conditions_final.png", out)
        rc, out, _ = self.cli(input=S2 + "\n\n")
        self.assertIn("அவளைக்", out)

    def test_full_mode_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            rc, out, err = self.cli(S1, "--mode", "full", "--bridge-folder", d)
            self.assertEqual(rc, 2)
            self.assertIn("offline", err)
            self.assertIn("Rules only", out)                                                # falls back, and says so
            w = W.BridgeWorker(ST.LocalStore(d), ST.LocalStore(d), SIM.simulated_app(), False, "test", NONE, beat_s=0.3, poll_s=0.1)
            t = threading.Thread(target=w.run, kwargs={"idle_s": 60, "watch_s": 0.5}, daemon=True)
            t.start()
            until(lambda: w.seq)
            rc, out, err = self.cli(S1, "--mode", "full", "--bridge-folder", d)
            self.assertEqual(rc, 0, err)
            self.assertIn("தமிழ்", out)
            self.assertIn("Simulation", out)
            self.assertIn("SIMULATION", self.cli("--status", "--bridge-folder", d)[1])
            w._stop.set()
            w.replaced = True
            t.join(5)


if __name__ == "__main__":
    unittest.main()
