"""SIMULATION for tests without a GPU: the real worker code with a stand-in instead of the AI models.

    python scripts/step10/tests/simulated_worker.py <folder> [--delay 6] [--idle 600]

and, in a second window:  python scripts/step10/run_dashboard.py --open --bridge-folder <folder>
The stand-in knows three words. Its answers are marked as a simulation everywhere and say nothing about the real models.
"""
import argparse
import importlib.util
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "step10"))
from mozhi_app import worker as W  # noqa: E402

from mozhi6 import store as ST  # noqa: E402
from mozhi_graph_901 import refine as RF  # noqa: E402
from mozhi_hybrid import flow as FL  # noqa: E402

_spec = importlib.util.spec_from_file_location("t82", ROOT / "scripts/step8_2/tests/test_mozhi_hybrid.py")
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
WORDS = {"தமில்": ("தமிழ்", "NWE_SUB"), "பாடசாளை": ("பாடசாலை", "NWE_SUB"), "வந்தான்": ("வந்தாள்", "OTHER")}


def simulated_app(delay=0.0, on_call=None):
    def answer(s, kind, request):
        if on_call:
            on_call(s, kind)
        time.sleep(delay)
        hit = next((w for w in s.split() if w in WORDS), None)
        if kind == "A":
            return H.ans(s.replace(hit, WORDS[hit][0]), (hit, *WORDS[hit])) if hit else H.ans(s)
        return H.expl("வந்தான்", "வந்தாள்", "MZ-SL-003")
    return RF.MozhiGraph(FL.from_phase8(H.phase8(answer, lambda t: [])[0]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("--delay", type=float, default=6)
    p.add_argument("--idle", type=float, default=600)
    a = p.parse_args()
    W.BridgeWorker(ST.LocalStore(a.folder), ST.LocalStore(a.folder), simulated_app(a.delay), real_model=False,
                   hardware="stand-in, no GPU", beat_s=2, poll_s=0.5).run(idle_s=a.idle, watch_s=6)
