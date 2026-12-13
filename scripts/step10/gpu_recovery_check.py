"""Interruption and recovery with the real models, with ONE sentence:

    python scripts/step10/gpu_recovery_check.py

Run it while section 6 of mozhi_recovery_test.ipynb waits on Kaggle. Nobody has to press a button at the right moment: the
notebook interrupts its own worker while the language model is writing, waits, and starts a new worker. This script sends the
sentence, watches what the laptop sees and writes reports/phase10/gpu_recovery_<time>.json. It needs about 5 to 10 minutes.
It is a check of the software, not an accuracy result.
"""
import argparse
import json
import sys
import time
from pathlib import Path

try:
    from mozhi_app import bridge as B, core
except ModuleNotFoundError as e:
    sys.exit(f"The Python package '{e.name}' is missing: python -m pip install -r scripts/step10/requirements.txt")
from mozhi_graph_901 import refine as RF

TEXT = "என் தங்கைக்கு புதிய சைக்கிள் கிடைத்தது"
SAY = {"waiting": "waiting in the queue", "running": "the AI models are working", "interrupted": "the laptop noticed the interruption; the sentence stays in the queue",
       "done": "answer received", "failed": "failed"}


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bridge-folder", help=argparse.SUPPRESS)            # tests: a local folder instead of Google Drive
    p.add_argument("--out", help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.bridge_folder:
        from mozhi6 import store as ST
        factory, kw = (lambda: ST.LocalStore(a.bridge_folder)), {"poll_s": 0.3, "beat_s": 0.5, "online_s": 8.0}
    else:
        factory, kw = B.drive_store, {}
    c = B.BridgeClient(factory, timeout_s=2700, lost_s=2400, **kw)
    try:
        print("connecting ...", flush=True)
        end = time.monotonic() + 120
        while (w := c.worker())["state"] != "online" and time.monotonic() < end:
            time.sleep(0.5)
        if w["state"] != "online":
            sys.exit("The worker is not online. Run mozhi_recovery_test.ipynb up to section 6 and wait for 'REAL MODELS'.")
        simulated = w["real_model"] is not True
        print("SIMULATION, not the real models" if simulated else "REAL MODELS", "|", w["hardware"])
        rule_text = core.RulesEngine().check(TEXT)["response"]["display"]["corrected_text_rules_only"]
        t0, started = time.monotonic(), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        j, seen = c.submit(TEXT), []
        if "id" not in j:
            sys.exit(f"The sentence could not be sent: {j['error']['en']}")
        while True:
            j = c.get(j["id"])
            if not seen or (j["state"], j["attempt"]) != (seen[-1]["state"], seen[-1]["attempt"]):
                seen.append({"seconds": round(time.monotonic() - t0, 1), "state": j["state"], "attempt": j["attempt"], "worker": c.worker()["worker_id"]})
                print(f"{seen[-1]['seconds']:7.1f} s | {SAY[j['state']]}" + (f" (attempt {j['attempt']})" if j["attempt"] else ""), flush=True)
            if j["state"] not in B.ACTIVE:
                break
            time.sleep(0.2)
        checks = {"interruption_noticed": any(x["state"] == "interrupted" for x in seen), "answer_arrived": j["state"] == "done",
                  "answered_on_second_attempt": j["attempt"] == 2}
        if j["state"] == "done":
            r = j["result"]["response"]
            RF.validate(r)
            checks |= {"answered_by_a_new_worker": j["result"]["provenance"]["worker"] not in (None, w["worker_id"]), "same_request_id": r["request_id"] == j["id"],
                       "same_sentence": r["display"]["original_text"] == TEXT, "same_rule_corrections_as_on_the_laptop": r["display"]["corrected_text_rules_only"] == rule_text,
                       "label_matches_the_worker": j["result"]["simulated"] == simulated, "complete_answer": r["status"] == "ok"}
        c.close()                                                         # from here on, this thread may use a connection of its own
        store = factory()
        for _ in range(10):                                               # removing three files on Drive takes a few seconds
            left = [f for f in B.FOLDERS if j["id"] in B.job_ids(store, f)]
            if not left:
                break
            time.sleep(2)
        checks["bridge_files_removed"] = not left
        ok = len(checks) == 10 and all(checks.values())
        rep = {"check": "interruption and recovery", "simulated": simulated, "passed": ok,
               "note": "The notebook sent the interrupt signal of the stop button to its own worker. Software check with one sentence, not an accuracy result.",
               "started": started, "minutes": round((time.monotonic() - t0) / 60, 1), "first_worker": w, "checks": checks, "timeline": seen, "text": TEXT,
               "error": j["error"], "result": j["result"]}
        out = Path(a.out) if a.out else core.ROOT / "reports" / "phase10"
        out.mkdir(parents=True, exist_ok=True)
        f = out / f"{'simulated' if simulated else 'gpu'}_recovery_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
        f.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        for k, v in checks.items():
            print(f"  {'yes' if v else 'NO '}  {k.replace('_', ' ')}")
        if checks["answer_arrived"] and j["attempt"] == 1:
            print("The worker was not interrupted. Is mozhi_worker.ipynb running instead of mozhi_recovery_test.ipynb?")
        print(f"{'PASS' if ok else 'NOT PASSED'}{' (simulation)' if simulated else ''} | saved: {f}")
        return 0 if ok else 1
    finally:
        c.close()


if __name__ == "__main__":
    sys.exit(main())
