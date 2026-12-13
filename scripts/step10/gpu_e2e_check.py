"""Check of the complete path with the real models: laptop backend -> Google Drive -> Kaggle worker -> back.

    python scripts/step10/gpu_e2e_check.py

Run it while section 7 of mozhi_worker.ipynb is running. It sends 10 new sentences, then asks you once to stop and restart the
worker in the middle of a sentence. It needs about 15 to 20 minutes and writes reports/phase10/gpu_e2e_<time>.json.
The interruption part depends on pressing the stop button within about 30 seconds. gpu_recovery_check.py tests the same with one
sentence and without that; add --skip-interruption here when you use it.
This is a check of the software. Ten sentences are not an accuracy result; `expected` was written by an AI assistant.
"""
import argparse
import json
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    import uvicorn
    from mozhi_app import bridge as B, core, server
except ModuleNotFoundError as e:
    sys.exit(f"The Python package '{e.name}' is missing: python -m pip install -r scripts/step10/requirements.txt")
from mozhi_graph_901 import refine as RF

NEW = [("N1", "நேற்று மாலை பலத்த மழை பெய்தது", "no change"), ("N2", "நான் கடிதத்தை கொடுத்தேன்", "கடிதத்தைக்"),
       ("N3", "தபால்காரர் வீட்டுக்கு கடிதம் கொண்டுவந்தார்", "வீட்டுக்குக்"), ("N4", "எந்த புத்தகம் உனக்கு பிடிக்கும்", "எந்தப், உனக்குப்"),
       ("N5", "மரத்தில் குறங்கு தாவியது", "குரங்கு"), ("N6", "ஆசிரியர் பாடத்தை நன்றாக விலக்கினார்", "விளக்கினார்"),
       ("N7", "தோட்டத்தில் பல வண்ணப் பூக்கள் மலர்ந்துள்ளன", "no change"), ("N8", "மாணவிகள் நேற்று நாடகம் நடித்தான்", "நடித்தனர்"),
       ("N9", "அதற்க்கு நான் பொறுப்பல்ல", "அதற்கு"), ("N10", "இந்த செய்தியை கேட்டதும் அவன் அளுதான்", "இந்தச், செய்தியைக், அழுதான்")]
STOP = ["பெரிய கடைக்கு சென்று பழம் வாங்கினோம்", "எனக்கு தண்ணீர் வேண்டும்", "அவருக்கு பெரிய வீடு உள்ளது"]


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--skip-interruption", action="store_true")
    p.add_argument("--bridge-folder", help=argparse.SUPPRESS)
    p.add_argument("--out", help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.bridge_folder:
        from mozhi6 import store as ST
        factory, kw = (lambda: ST.LocalStore(a.bridge_folder)), {"poll_s": 0.3, "beat_s": 1.0, "online_s": 8.0}
    else:
        factory, kw = B.drive_store, {}
    client, second = B.BridgeClient(factory, timeout_s=1800, lost_s=1500, **kw), B.BridgeClient(factory, timeout_s=1800, **kw)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    srv = uvicorn.Server(uvicorn.Config(server.create_app(bridge=client), host="127.0.0.1", port=port, log_level="error"))
    threading.Thread(target=srv.run, daemon=True).start()

    def api(path, body=None):
        q = urllib.request.Request(f"http://127.0.0.1:{port}/api/{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
        for n in range(20):
            try:
                return json.load(urllib.request.urlopen(q, timeout=60))
            except urllib.error.HTTPError:
                raise
            except OSError:
                if n == 19:
                    raise
                time.sleep(0.5)

    print("connecting ...")
    w = {}
    for _ in range(180):
        w = api("health")["full_ai"]
        if w["state"] == "online":
            break
        time.sleep(0.5)
    print("worker:", w)
    if w["state"] != "online":
        sys.exit("The worker is not online. Run section 7 of mozhi_worker.ipynb first.")
    simulated = w["real_model"] is not True
    print("SIMULATION, not the real models" if simulated else "REAL MODELS")
    rules, rows, checks = core.RulesEngine(), [], {}

    def judge(name, text, expected, j, seconds, how):
        """Software checks only: right request, right sentence, valid display, same rule corrections as on the laptop."""
        ok, why = j["state"] == "done", []
        if ok:
            r = j["result"]["response"]
            RF.validate(r)
            local = rules.check(text)["response"]["display"]["corrected_text_rules_only"]
            for label, good in (("request ID", r["request_id"] == j["id"]), ("sentence", r["display"]["original_text"] == text), ("version", r["versions"]["graph"] == "9.0.1"),
                                ("rule corrections", r["display"]["corrected_text_rules_only"] == local), ("label", j["result"]["simulated"] == simulated),
                                ("AI parts marked", all(i["correction"]["warning"] and i["explanation"]["visibility"] != "shown" for i in r["display"]["items"] if i["correction"]["origin"] == "ai"))):
                if not good:
                    why.append(label)
        else:
            why.append((j["error"] or {}).get("code", j["state"]))
        d = j["result"]["response"]["display"] if ok else {}
        rows.append({"id": name, "text": text, "expected_by_ai_assistant": expected, "how": how, "passed": not why, "problems": why, "seconds": round(seconds, 1), "attempt": j["attempt"],
                     "result": j["result"]})
        print(f"{name:4} {'PATH OK' if not why else 'FAILED ' + str(why)} {seconds:6.1f} s | {text} -> {d.get('corrected_text')} | expected: {expected}")
        return not why

    def wait(get, jid, states=("done", "failed")):
        while (j := get(jid))["state"] not in states:
            time.sleep(0.5)
        return j

    t00 = time.time()
    for name, text, exp in NEW[:7]:                                         # one after another, through the HTTP backend like the dashboard
        t = time.time()
        a1 = api("check", {"text": text, "mode": "full_ai"})
        j = wait(lambda i: api("jobs/" + i), a1["job"]["id"]) if a1["job"] else {"state": "failed", "error": a1["ai_error"], "attempt": 0, "result": None, "id": None}
        judge(name, text, exp, j, time.time() - t, "HTTP backend")
    print("three sentences at the same time, from two programs, one of them sent twice ...")
    while second.worker()["state"] != "online":
        time.sleep(0.5)
    t, jobs = time.time(), []
    for (name, text, exp), c in zip(NEW[7:], (client, second, client)):
        jobs.append((name, text, exp, c, c.submit(text)))
    dup = client.submit(NEW[7][1])
    checks["duplicate_not_sent_twice"] = dup.get("id") == jobs[0][4].get("id") and dup.get("duplicate") is True
    for name, text, exp, c, j in jobs:
        judge(name, text, exp, wait(c.get, j["id"]) if "id" in j else {"state": "failed", "error": j["error"], "attempt": 0, "result": None, "id": None}, time.time() - t, "at the same time")
    checks["interruption_and_recovery"] = None
    if not a.skip_interruption:
        for text in STOP:
            print("\n>>> INTERRUPTION TEST. Get ready: when the next line appears, press the STOP button of section 7 on Kaggle.")
            time.sleep(0 if a.bridge_folder else 8)
            t, j = time.time(), client.submit(text)
            if "id" not in j:
                print("could not be sent:", j["error"]["en"])
                break
            wait(client.get, j["id"], ("running", "done", "failed", "interrupted"))
            print(">>> PRESS STOP NOW", flush=True)
            x = wait(client.get, j["id"], ("interrupted", "done", "failed"))
            if x["state"] != "interrupted":
                print("the sentence was finished before the stop; trying once more with another sentence")
                continue
            print(">>> The interruption was noticed. Now run section 7 AGAIN. If the models have to be loaded again, this takes a few minutes.", flush=True)
            x = wait(client.get, j["id"])
            good = judge("STOP", text, "answered after the restart", x, time.time() - t, "worker stopped and started again")
            checks["interruption_and_recovery"] = good and x["attempt"] == 2
            break
    rep = {"check": "end to end", "simulated": simulated, "note": "software check, not an accuracy result; nothing was reviewed by a Tamil expert",
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t00)), "minutes": round((time.time() - t00) / 60, 1), "worker": w, "checks": checks,
           "sentences_passed": sum(r["passed"] for r in rows), "n": len(rows), "passed": all(r["passed"] for r in rows) and all(v is True for v in checks.values()), "rows": rows}
    out = Path(a.out) if a.out else core.ROOT / "reports" / "phase10"
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"{'simulated' if simulated else 'gpu'}_e2e_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
    f.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{'PASS' if rep['passed'] else 'NOT PASSED'} | sentences {rep['sentences_passed']}/{rep['n']} | {checks} | saved: {f}")
    srv.should_exit = True
    client.close()
    second.close()
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
