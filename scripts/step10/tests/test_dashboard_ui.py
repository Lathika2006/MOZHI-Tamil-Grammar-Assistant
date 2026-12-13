"""Dashboard in a real browser with a SIMULATED worker. Needs `pip install playwright` and Chrome or Edge.

    python scripts/step10/tests/test_dashboard_ui.py [folder for screenshots]
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SHOTS = Path(sys.argv.pop(1)) if len(sys.argv) > 1 and not sys.argv[1].startswith(("-", "Test")) else None
S1, S2 = "எனக்கு தமில் தெரியும்", "நான் அவளை கூப்பிட்டேன்"


def start(*a):
    return subprocess.Popen([sys.executable, *map(str, a)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class TestUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        cls.url, cls.dir = f"http://127.0.0.1:{port}/", tempfile.mkdtemp()
        cls.back = start(ROOT / "scripts/step10/run_dashboard.py", "--port", port, "--bridge-folder", cls.dir)
        for _ in range(100):
            try:
                urllib.request.urlopen(cls.url + "api/health")
                break
            except OSError:
                time.sleep(0.2)
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch(channel="chrome")
        except Exception:  # noqa: BLE001
            cls.browser = cls.pw.chromium.launch(channel="msedge")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.back.terminate()

    def setUp(self):
        self.ctx = self.browser.new_context(viewport={"width": 1200, "height": 900}, color_scheme="light")
        self.p, self.problems = self.ctx.new_page(), []
        self.p.on("console", lambda m: self.problems.append(m.text) if m.type == "error" else None)
        self.p.on("pageerror", lambda e: self.problems.append(str(e)))
        self.hosts = set()
        self.p.on("request", lambda r: self.hosts.add(r.url.split("/")[2]))
        self.p.goto(self.url)

    def tearDown(self):
        self.assertEqual(self.problems, [])
        self.assertEqual(self.hosts, {self.url.split("/")[2]})                              # nothing is loaded from the internet
        self.ctx.close()

    def shot(self, name):
        if SHOTS:
            SHOTS.mkdir(parents=True, exist_ok=True)
            self.p.screenshot(path=SHOTS / f"{name}.png", full_page=True)

    def mode(self, v):
        self.p.locator(f"input[value={v}]").check(force=True)

    def send(self, text):
        self.p.fill("#text", text)
        self.p.click("#go")

    def no_sideways_scroll(self):
        self.assertLessEqual(self.p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

    def footer_only(self):
        """General notices stand in the footer, and only there."""
        foot, body = self.p.locator("footer"), self.p.locator("main")
        for s in ("academic research prototype", "not yet been validated by a Tamil language expert", "not independently verified", "does not confirm"):
            expect(foot).to_contain_text(s)
            expect(body).not_to_contain_text(s)
        self.assertTrue(foot.is_visible())
        self.assertEqual(self.p.locator("#result .warn").count(), 0)
        for s in ("ndependently verified", "unverified", "may be wrong", "not a guarantee"):
            expect(body).not_to_contain_text(s)

    def test_rules_only(self):
        self.send(S2)
        b = self.p.locator(".banner")
        expect(b).to_contain_text("Rules only")
        expect(self.p.locator(".sentence").nth(1)).to_contain_text("அவளைக்")
        it = self.p.locator(".item.rule")
        for s in ("இரண்டாம் வேற்றுமை", "MZ-VA-001", "SE_VA", "Step by step", "Rule-based correction", "only how the two words join"):
            expect(it).to_contain_text(s)
        self.assertGreaterEqual(it.locator("ol li").count(), 3)
        self.assertTrue(it.locator("ol").is_visible())                                      # rule explanation directly visible
        it.locator("summary").click()
        self.assertTrue(it.locator("details a").first.get_attribute("href").startswith("https://"))
        expect(self.p.locator("#notes")).to_contain_text("built-in grammar rules")
        self.footer_only()
        self.shot("1_rules_only")
        self.send("hello")
        expect(self.p.locator("#result .problem")).to_contain_text("in Tamil")
        self.assertEqual(self.p.locator(".item").count(), 0)

    def test_text_is_never_html(self):
        self.send('அவனை பார்த்தேன் <img/src=x/onerror=alert(1)>')
        expect(self.p.locator(".sentence").first).to_contain_text("<img")
        self.assertEqual(self.p.locator("#result img").count(), 0)

    def test_replay(self):
        self.mode("replay")
        self.assertTrue(self.p.locator("#form").is_hidden())
        self.assertEqual(self.p.locator("#library button").count(), 11)
        self.p.click("#library button[data-id=L4]")
        b = self.p.locator(".banner.replay")
        expect(b).to_contain_text("This is not a live run")
        expect(b).to_contain_text("2026-12-13")
        expect(b).to_contain_text("The AI suggestion and its explanation are incorrect here")
        it = self.p.locator(".item.ai")
        expect(it.locator(".tag")).to_have_text("AI suggestion")
        expect(self.p.locator(".legend")).to_contain_text("AI suggestion")
        d = it.locator("details.ai-text")
        self.assertIsNone(d.get_attribute("open"))                                          # collapsed by default
        self.assertFalse(d.locator("ol").is_visible())
        expect(d.locator("summary").first).to_have_text("View AI-generated explanation")
        self.shot("2_replay_ai_collapsed")
        d.locator("summary").first.click()
        self.assertTrue(d.locator("ol").is_visible())
        self.footer_only()
        self.p.check("#only")
        expect(self.p.locator(".sentence").nth(1)).to_contain_text("சென்ரனர்")
        self.p.uncheck("#only")
        self.p.click("#lang")
        self.assertIsNotNone(self.p.locator("details.ai-text").get_attribute("open"))   # stays open when the language changes
        expect(self.p.locator(".banner")).to_contain_text("நேரடி இயக்கம் அல்ல")
        expect(self.p.locator("footer")).to_contain_text("தனியாகச் சரிபார்க்கப்படவில்லை")
        expect(self.p.locator("main")).not_to_contain_text("சரிபார்க்கப்படவில்லை")
        self.shot("3_replay_tamil")
        self.p.click("#lang")
        self.p.click("#library button[data-id=D1]")
        expect(self.p.locator(".item")).to_have_count(2)
        expect(self.p.locator(".item.rule .note").last).to_contain_text("changed by an AI suggestion")
        expect(self.p.locator(".item.rule .tag")).to_have_text("Rule-based correction")
        self.shot("4_replay_rule_and_ai")
        self.p.click("#library button[data-id=L3]")
        expect(self.p.locator("#possible")).to_contain_text("position in the sentence not identified")
        expect(self.p.locator(".outcome")).to_contain_text("Other errors may remain")
        self.mode("rules_only")
        self.assertEqual(self.p.locator("#result > *").count(), 0)                          # a saved result never stays under another mode

    def test_full_ai(self):
        expect(self.p.locator(".modes")).to_contain_text("Hybrid AI")
        self.mode("full_ai")
        expect(self.p.locator("#ai-state")).to_contain_text("Offline", timeout=15000)
        self.send(S1)
        expect(self.p.locator("#error")).to_contain_text("Start the Kaggle worker", timeout=15000)
        expect(self.p.locator(".banner")).to_contain_text("Rules only")
        self.shot("5_worker_offline")
        sim = ROOT / "scripts/step10/tests/simulated_worker.py"
        w = start(sim, self.dir, "--delay", 5)
        try:
            expect(self.p.locator("#ai-state")).to_contain_text("Simulation", timeout=40000)
            self.send(S1)
            expect(self.p.locator(".steps li.now")).to_contain_text("AI models working", timeout=20000)
            expect(self.p.locator(".banner")).to_contain_text("First result from the rules")
            self.shot("6_progress")
            w.kill()                                                                        # the worker disappears in mid-sentence
            w.wait()
            expect(self.p.locator("#progress .warn")).to_contain_text("Your sentence stays in the queue", timeout=90000)
            self.shot("7_interrupted")
            w = start(sim, self.dir, "--delay", 1)
            expect(self.p.locator(".banner.sim")).to_contain_text("This is not a real result", timeout=90000)
            expect(self.p.locator(".banner.sim")).to_contain_text("resumed after an interruption")
            expect(self.p.locator(".sentence").nth(1)).to_contain_text("தமிழ்")
            self.shot("8_simulated_result")
            self.send(S2)
            self.p.click("#stop")
            self.assertTrue(self.p.locator("#progress").is_hidden())
            expect(self.p.locator(".banner")).to_contain_text("Rules only")
        finally:
            w.kill()

    def test_evaluation_and_about(self):
        self.p.click("nav a[data-page=results]")
        r = self.p.locator("#page-results")
        for s in ("0.681", "0.327", "post-hoc", "0.8415", "0.4072", "63 of 63", "has not been carried out yet", "Nothing was computed again"):
            expect(r).to_contain_text(s)
        self.p.locator("figure").last.scroll_into_view_if_needed()
        for i in range(4):
            img = self.p.locator("figure img").nth(i)
            img.scroll_into_view_if_needed()
            self.p.wait_for_function("i => document.querySelectorAll('figure img')[i].naturalWidth > 0", arg=i)
        self.shot("9_evaluation")
        self.p.click("nav a[data-page=about]")
        expect(self.p.locator("#page-about")).to_contain_text("How MOZHI checks a sentence")
        self.shot("10_about")

    def test_phone_and_dark(self):
        self.p.set_viewport_size({"width": 375, "height": 800})
        self.p.click("#theme")
        self.mode("replay")
        self.p.click("#library button[data-id=L7]")
        expect(self.p.locator(".item")).to_have_count(2)
        self.no_sideways_scroll()
        self.shot("11_phone_dark")
        self.p.click("nav a[data-page=results]")
        expect(self.p.locator("figure")).to_have_count(4)
        self.no_sideways_scroll()
        self.shot("12_phone_evaluation")
        self.assertEqual(self.p.evaluate("document.documentElement.dataset.theme"), "dark")

    def test_keyboard_and_backend_down(self):
        self.p.fill("#text", S2)
        self.p.press("#text", "Enter")
        expect(self.p.locator(".item")).to_have_count(1)
        self.p.route("**/api/check", lambda r: r.fulfill(status=500, content_type="application/json", body=json.dumps({"error": {"code": "x", "en": "The backend had an error.", "ta": "x"}})))
        self.send(S2)
        expect(self.p.locator("#error")).to_contain_text("backend had an error")
        self.problems[:] = [x for x in self.problems if "500" not in x]


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    unittest.main()
