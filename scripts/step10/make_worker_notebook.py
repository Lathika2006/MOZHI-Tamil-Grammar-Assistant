"""Generate the Kaggle notebooks from the setup cells of langgraph_v90.ipynb (only read).

    python ... [--force]              mozhi_worker.ipynb. --force replaces it, including saved outputs: copy it first
    python ... --recovery [--force]   mozhi_recovery_test.ipynb, the interruption test
"""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECOVERY = "--recovery" in sys.argv
OUT = ROOT / ("mozhi_recovery_test.ipynb" if RECOVERY else "mozhi_worker.ipynb")
old = json.load(open(ROOT / "langgraph_v90.ipynb", encoding="utf-8"))
setup = ["".join(c["source"]) for c in old["cells"] if c["cell_type"] == "code"]
CELLS = []


def cell(kind, text):
    c = {"cell_type": kind, "id": f"w10-{len(CELLS):02d}", "metadata": {}, "source": text.strip("\n")}
    CELLS.append(c | ({"execution_count": None, "outputs": []} if kind == "code" else {}))


def swap(s, *pairs):
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit(f"langgraph_v90.ipynb changed: expected exactly one {a[:60]!r}")
        s = s.replace(a, b)
    return s


cell("markdown", """
# MOZHI worker: the AI part of the dashboard

This notebook runs on Kaggle and answers the sentences that the dashboard or the terminal sends from the laptop.

```
laptop: dashboard / terminal → MyDrive/MOZHI/prototype/v10/bridge/ → this notebook (IndicBERT, rules, E5, Qwen3-8B) → back the same way
```

Nothing is trained, no frozen file is changed, and no earlier evaluation is repeated. Sentences are deleted from the bridge folder after the answer has arrived (they stay in the Drive trash for up to 30 days).

**Upload first**, only the `.py` files:

| From the project folder | To Google Drive |
|---|---|
| `scripts/step9_1/mozhi_graph_901/` | `MyDrive/MOZHI/code/step9_1/mozhi_graph_901/` |
| `scripts/step10/mozhi_app/` | `MyDrive/MOZHI/code/step10/mozhi_app/` |

Then: choose a **T4**, set the approvals in §1 to `True`, and run §1 to §5. Run §6 once, for the check of version 9.0.1. Run §7 each time you want to use Hybrid AI mode.
""")
s1 = re.sub(r"APPROVE_GPU_CHECK = \w+ *#.*", "APPROVE_REPLAY = False            # §6: replay of the 63 development sentences, with saved LLM answers\n"
            "APPROVE_WORKER = False            # §7: answer sentences from the dashboard\n"
            "IDLE_MINUTES = 30                 # §7 stops by itself after this time without a sentence, to save GPU quota", setup[0])
s1 = re.sub(r"APPROVE_MODEL_DOWNLOADS = \w+ *#", "APPROVE_MODEL_DOWNLOADS = False   #", s1)
cell("code", s1 + '\nEXPECTED_GRAPH_CODE = "cd6a8a4b6c8fd297"          # mozhi_graph 9.0.0 as verified in Phase 9\nEXPECTED_901, EXPECTED_APP = "9.0.1", "10.0.0"')
cell("markdown", "## 2. Dependencies\nThe same versions as in Phase 9. If the cell asks for a restart, restart and run again from §1.")
cell("code", setup[1])
cell("markdown", "## 3. Runtime and GPU")
cell("code", setup[2])
cell("markdown", "## 4. Google Drive and code")
cell("code", swap(setup[3],
     ('"mozhi_graph": ("code", "step9", "mozhi_graph")}', '"mozhi_graph": ("code", "step9", "mozhi_graph"),\n         "mozhi_graph_901": ("code", "step9_1", "mozhi_graph_901"),\n         "mozhi_app": ("code", "step10", "mozhi_app")}'),
     ('("mozhi_graph", ("scripts", "step9", "mozhi_graph"))):', '("mozhi_graph", ("scripts", "step9", "mozhi_graph")),\n                       ("mozhi_graph_901", ("scripts", "step9_1", "mozhi_graph_901")),\n                       ("mozhi_app", ("scripts", "step10", "mozhi_app"))):'),
     ("mozhi_hybrid, mozhi_graph\n", "mozhi_hybrid, mozhi_graph, mozhi_graph_901, mozhi_app\n"),
     ("(mozhi_graph, EXPECTED_GRAPH)):", "(mozhi_graph, EXPECTED_GRAPH),\n                   (mozhi_graph_901, EXPECTED_901), (mozhi_app, EXPECTED_APP)):"),
     ("| mozhi_graph {mozhi_graph.__version__}", "| mozhi_graph {mozhi_graph_901.__version__} | mozhi_app {mozhi_app.__version__}"))
     + """
def second_store():
    # The heartbeat runs in its own thread, and one Drive connection must not be used by two threads.
    if PLATFORM != "kaggle":
        return mstore.LocalStore(DRIVE_MOZHI)
    c = Credentials.from_authorized_user_info(json.loads(_creds.to_json()), scopes=["https://www.googleapis.com/auth/drive"])
    return mstore.DriveStore(build("drive", "v3", credentials=c, cache_discovery=False), root="MOZHI")""")
cell("markdown", "## 5. Frozen settings (read-only)")
s5 = setup[4]
cell("code", swap(s5[:s5.index("def ready():")], ("from mozhi_graph import parity as PAR, response as RESP\n", "from mozhi_graph import parity as PAR\nfrom mozhi_graph_901 import refine as RF901, replay as RP901\nfrom mozhi_app import worker as BW\n"),
                  ("SV8, REPORTS = None, {}", 'assert PAR.code_hash() == EXPECTED_GRAPH_CODE, f"mozhi_graph on Drive differs from Phase 9: {PAR.code_hash()}"\n\nSV8 = WAPP = None'))
     + """def ready(flag, name):
    if not (APPROVE_MODEL_DOWNLOADS and flag):
        print(f"not started: set APPROVE_MODEL_DOWNLOADS and {name} to True in §1, then run §1 and this cell")
        return False
    CTX.approvals = C.Approvals(download_models=True)
    return True""")
cell("markdown", """
## 6. Check of version 9.0.1 (once)
Version 9.0.1 changes only the wording of rule explanations. This replay confirms that all 63 development outputs are still identical to Phase 8.2, and it records why a status is not `ok`. The LLM answers come from Phase 8.2; none is generated.
""")
cell("code", """
# §6 Replay with 9.0.1. Writes one new file.
if ready(APPROVE_REPLAY, "APPROVE_REPLAY"):
    _r = RP901.replay(STORE, services(), DEV, _cfg["fingerprint"])
    print({k: v for k, v in _r.items() if k not in ("rows", "not_ok")})
    for _x in _r["not_ok"]:
        print(json.dumps(_x, ensure_ascii=False, indent=1))
    print("PASS" if _r["passed"] else "FAIL", "| saved:", "MyDrive/MOZHI/" + RP901.save(STORE, _r, META))
""")
cell("markdown", """
## 7. Worker
Leave this cell running while you use the dashboard. The stop button ends it; run the cell again to continue. A sentence that was interrupted is taken up again.

The stop button can also end the language model. The cell therefore checks one short sentence when it starts and loads the models again if they do not answer (about 3 minutes).

The output shows only request numbers and times, never the sentences.
""")
WORKER_APP = """def worker_app():
    # The same pipeline object is used again after a stop, so that two LLM calls can never run at the same time.
    global WAPP, SV8
    for _try in (1, 2):
        if WAPP is None:
            WAPP = RF901.MozhiGraph(FL2.from_phase8(services()))
        WAPP.context.worker.wait_idle(600)
        WAPP.context.worker.reset()
        _t = time.time()
        _bad = [f for f in WAPP.check("அவன் வந்தான்")["internal"]["failures"] if f["kind"] != "invalid_answer"]
        if not _bad:
            print(f"models answer ({time.time() - _t:.0f} s)")
            return WAPP
        print("the models do not answer:", [(f["component"], f["kind"], f["detail"]) for f in _bad])
        WAPP.context.worker.close()
        CTX.models.release()
        WAPP = SV8 = None
    raise RuntimeError("the models do not answer after loading them again: restart the session and run again from §1")

if ready(APPROVE_WORKER, "APPROVE_WORKER"):
    _app = worker_app()
    _real = BACKEND == "vllm" and GPU is not None and type(services().backend).__name__ != "MockBackend"
    _hw = f"Kaggle, {GPU['name']}" if GPU else "no GPU"
"""
cell("code", "# §7 Worker. Real models only: with any stand-in the dashboard would show \"Simulation\".\n" + WORKER_APP + """    BW.BridgeWorker(STORE, second_store(), _app, real_model=_real, hardware=_hw).run(idle_s=IDLE_MINUTES * 60)
""")
cell("markdown", "## 8. Release the GPU\nThen stop the Kaggle session; otherwise it keeps using your weekly GPU hours.")
cell("code", """
# §8
if WAPP is not None:
    WAPP.context.worker.close()
CTX.models.release()
WAPP = SV8 = None
""")
if RECOVERY:
    setup_cells, release = CELLS[1:10], CELLS[-1]["source"].replace("# §8", "# §7")
    CELLS = []
    cell("markdown", """
# MOZHI recovery test: a worker is interrupted and continues

This notebook tests one thing with the real models: a sentence is interrupted while Qwen3-8B is working on it, and a new worker finishes it. Nothing is trained, no frozen file is changed and no evaluation is repeated. The code on Google Drive is the code of `mozhi_worker.ipynb`; nothing has to be uploaded.

1. Stop `mozhi_worker.ipynb` if it is running. Only one worker can be active.
2. Choose a **T4**, set the two approvals in §1 to `True` and run §1 to §5.
3. Run §6. When it shows `REAL MODELS`, start this on the laptop, in the project folder:

```
python scripts/step10/gpu_recovery_check.py
```

4. Do not press anything. §6 interrupts itself, restarts and ends with `PASS`. The script on the laptop also ends with `PASS` and saves the report.
5. Run §7 and stop the Kaggle session.
""")
    for c in setup_cells:
        cell(c["cell_type"], re.sub(r"APPROVE_REPLAY = .*\n|IDLE_MINUTES = .*\n?", "", c["source"]).replace("# §7: answer sentences from the dashboard", "# §6: one sentence for the recovery test"))
    cell("markdown", """
## 6. Interruption and recovery
The worker receives one sentence. Five seconds after the language model has started, the cell sends itself the same signal as the stop button of the notebook. This also ends the language model, as the real stop button does, so the models are loaded again. After a pause of 45 seconds a new worker takes the waiting sentence.
""")
    cell("code", "# §6 Interruption and recovery, one sentence.\nimport signal, threading, _thread\n\n" + WORKER_APP + """
    def _press_stop():
        # Jupyter's stop button sends SIGINT to the process group of the kernel. The kernel leads its own group.
        if hasattr(os, "killpg") and os.getpgrp() == os.getpid():
            os.killpg(os.getpgrp(), signal.SIGINT)
        else:
            _thread.interrupt_main()

    def _interrupt_once(w, info):
        while w.state != "stopped":
            _job = w.current
            if _job and w.app.context.worker.status() == "busy":
                time.sleep(STOP_AFTER_S)
                if w.current == _job and w.app.context.worker.status() == "busy":
                    info["interrupted_request"] = _job
                    print(f"interrupting {_job} while the language model is working", flush=True)
                    _press_stop()
                return
            time.sleep(0.1)

    STOP_AFTER_S, PAUSE_S = 5, 45
    _info = {}
    _w1 = BW.BridgeWorker(STORE, second_store(), _app, real_model=_real, hardware=_hw)
    threading.Thread(target=_interrupt_once, args=(_w1, _info), daemon=True).start()
    print("When the next line shows 'ready', run on the laptop:  python scripts/step10/gpu_recovery_check.py", flush=True)
    _why = _w1.run(idle_s=1800, max_jobs=1)
    if "interrupted" not in _why or "interrupted_request" not in _info:
        print("NOT PASSED: the sentence was not interrupted |", _why, _info)
    else:
        print(f"first worker {_w1.id} was interrupted; a new one starts in {PAUSE_S} s", flush=True)
        time.sleep(PAUSE_S)
        _before = WAPP
        _app = worker_app()
        _info["models_loaded_again"] = WAPP is not _before
        _w2 = BW.BridgeWorker(STORE, second_store(), _app, real_model=_real, hardware=_hw)
        _w2.run(idle_s=300, max_jobs=1)
        _info |= {"first_worker": _w1.id, "second_worker": _w2.id, "finished_by_second_worker": _w2.count}
        print(_info)
        print("PASS" if _w1.count == 0 and _w2.count == 1 else "NOT PASSED", "| the report is written on the laptop")
""")
    cell("markdown", "## 7. Release the GPU\nThen stop the Kaggle session; otherwise it keeps using your weekly GPU hours.")
    cell("code", release)
if OUT.exists() and "--force" not in sys.argv:
    raise SystemExit(f"{OUT.name} exists (use --force)")
for c in CELLS:
    if c["cell_type"] == "code":
        ast.parse(c["source"])
meta = {k: v for k, v in old["metadata"].items() if k in ("kernelspec", "language_info")}
for n, c in enumerate(CELLS):
    c["id"] = f"{'r10' if RECOVERY else 'w10'}-{n:02d}"
json.dump({"cells": CELLS, "metadata": meta, "nbformat": 4, "nbformat_minor": 5}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", OUT.name, len(CELLS), "cells")
