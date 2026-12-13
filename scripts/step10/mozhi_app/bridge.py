"""Job folder on Google Drive between the laptop (client) and the Kaggle worker.

    MyDrive/MOZHI/prototype/v10/bridge/
        worker.json            written by the worker about every 15 s: who, sequence number, state, real or simulated model
        requests/<id>.json     written once by the client
        claims/<id>.json       written by the worker before it starts
        responses/<id>.json    written once by the worker

Every file has exactly one writer and its own unique name, so requests cannot interfere with each other. The answer repeats
the request ID and a hash of the sentence; the client refuses anything that does not match. Clocks of the two machines are
never compared closely: the worker counts as online when its sequence number changes.
After delivery the three files of that request go to the Drive trash. Nothing outside the bridge folder is written or trashed.
"""
from __future__ import annotations

import hashlib
import os
import re
import threading
import time
import uuid
from pathlib import Path

from . import add_project_paths
from .core import envelope, msg

add_project_paths()
from mozhi6 import store as ST  # noqa: E402
from mozhi_graph_901 import refine as RF  # noqa: E402
from mozhi_llm import tamil_text as T  # noqa: E402

BRIDGE = "prototype/v10/bridge"
FOLDERS = ("requests", "claims", "responses")
JOB, ANSWER, WORKER = "mozhi.job/1", "mozhi.job.answer/1", "mozhi.worker/1"
ID = re.compile(r"^\d{8}T\d{6}-[0-9a-f]{12}$")
ONLINE_S = 60.0                  # no new sequence number for this long: offline
ACTIVE = ("waiting", "running", "interrupted")

ERROR = {m["code"]: m for m in [
    msg("worker_offline", "Hybrid AI is offline at the moment. Start the Kaggle worker to use it; the rules-only result is available.",
        "கலப்பு AI தற்போது இணைப்பில் இல்லை. பயன்படுத்த Kaggle worker-ஐத் தொடங்கவும்; விதிகள் மட்டும் கொண்ட முடிவு கிடைக்கிறது."),
    msg("worker_lost", "The connection to the AI worker could not be restored in time. The rules-only result remains available.",
        "AI worker உடனான இணைப்பை உரிய நேரத்தில் மீட்டெடுக்க முடியவில்லை. விதிகள் மட்டும் கொண்ட முடிவு தொடர்ந்து கிடைக்கும்."),
    msg("timeout", "The AI check exceeded the time limit. The rules-only result remains available.",
        "AI சரிபார்ப்பு கால வரம்பைக் கடந்தது. விதிகள் மட்டும் கொண்ட முடிவு தொடர்ந்து கிடைக்கும்."),
    msg("worker_error", "The AI worker could not process this sentence.", "AI worker-ஆல் இந்த வாக்கியத்தைச் செயல்படுத்த முடியவில்லை."),
    msg("bad_answer", "The answer of the AI worker did not pass the integrity check and was not used.", "AI worker அனுப்பிய விடை முழுமைச் சரிபார்ப்பில் தேறாததால் பயன்படுத்தப்படவில்லை."),
    msg("drive_error", "Google Drive cannot be reached. Check the internet connection and the access token.",
        "Google Drive-ஐ அணுக முடியவில்லை. இணைய இணைப்பையும் அணுகல் அனுமதியையும் சரிபார்க்கவும்."),
    msg("too_many_jobs", "Several sentences are already in the queue. Please wait for a result first.",
        "பல வாக்கியங்கள் ஏற்கனவே வரிசையில் உள்ளன. முதலில் ஒரு முடிவுக்காகக் காத்திருக்கவும்."),
    msg("not_connected", "The Kaggle connection is switched off. Start the dashboard with --hybrid to use it.",
        "Kaggle இணைப்பு அணைக்கப்பட்டுள்ளது. பயன்படுத்த dashboard-ஐ --hybrid உடன் தொடங்கவும்."),
]}


def digest(text: str) -> str:
    return hashlib.sha256(T.normalize(text).encode("utf-8")).hexdigest()


def new_id() -> str:
    return time.strftime("%Y%m%dT%H%M%S", time.gmtime()) + "-" + uuid.uuid4().hex[:12]


def age_s(job_id: str) -> float:
    import calendar
    return time.time() - calendar.timegm(time.strptime(job_id[:15], "%Y%m%dT%H%M%S"))


def trash(store, folder: str, job_id: str):
    """The only way this package removes a file."""
    if folder not in FOLDERS or not ID.match(job_id):
        raise ValueError(f"refused to remove {folder}/{job_id}")
    store.trash(f"{BRIDGE}/{folder}/{job_id}.json")


def job_ids(store, folder: str) -> list:
    return sorted(e.name[:-5] for e in store.listdir(f"{BRIDGE}/{folder}") if e.name.endswith(".json") and ID.match(e.name[:-5]))


def token_file() -> Path:
    """Drive token of drive_auth_local.py. It must stay outside the project folder and outside OneDrive."""
    p = Path(os.environ.get("MOZHI_GDRIVE_TOKEN_FILE") or Path.home() / "mozhi_secrets" / "mozhi_gdrive_token.json").resolve()
    if "onedrive" in str(p).lower() or Path(__file__).resolve().parents[3] in p.parents:
        raise RuntimeError("the Drive token must not be inside the project folder or OneDrive")
    if not p.is_file():
        raise RuntimeError("no Drive token found: run scripts/step6/drive_auth_local.py, or set MOZHI_GDRIVE_TOKEN_FILE")
    return p


def drive_store():
    import json
    return ST.DriveStore.from_token_info(json.loads(token_file().read_text(encoding="utf-8")), log=lambda *a: None, retries=2)


class BridgeClient:
    """Runs all Drive calls in one background thread. submit(), get() and worker() only read and change memory, so a page never waits for Drive."""

    def __init__(self, store_factory, poll_s=3.0, beat_s=8.0, timeout_s=900.0, lost_s=600.0, online_s=ONLINE_S, max_active=5,
                 clock=time.monotonic, start=True):
        self.factory, self.poll_s, self.beat_s, self.timeout_s, self.lost_s = store_factory, poll_s, beat_s, timeout_s, lost_s
        self.online_s, self.max_active, self.clock = online_s, max_active, clock
        self.store, self.jobs, self._lock = None, {}, threading.RLock()
        self._beat, self._seq, self._seq_at, self._first, self._next_beat = None, None, None, True, 0.0
        self.link_error, self._asked, self._unsent = None, clock(), []
        self._wake, self._stop = threading.Event(), False
        self._thread = threading.Thread(target=self._loop, name="mozhi-bridge", daemon=True)
        if start:
            self._thread.start()

    # ------------------------------------------------------------------------------------------ for the server
    def worker(self) -> dict:
        """state: connecting | online | offline | drive_error. `busy` and `real_model` come from the worker."""
        with self._lock:
            self._asked = self.clock()
            b = self._beat or {}
            if self.link_error:
                state = "drive_error"
            elif self._first:
                state = "connecting"
            else:
                state = "online" if self._online() else "offline"
            return {"state": state, "busy": bool(b.get("current")) and state == "online", "real_model": b.get("real_model"), "worker_id": b.get("worker_id"),
                    "llm": b.get("llm"), "hardware": b.get("hardware"), "versions": b.get("versions")}

    def _online(self) -> bool:
        b = self._beat
        return bool(b and b.get("state") in ("ready", "busy") and self._seq_at is not None and self.clock() - self._seq_at <= self.online_s)

    def submit(self, text: str) -> dict:
        """A job, or {"error": ...}. The same sentence is not sent twice while its first request is still open."""
        key, st = digest(text), self.worker()["state"]
        with self._lock:
            for j in self.jobs.values():
                if j["key"] == key and j["state"] in ACTIVE:
                    return self._view(j) | {"duplicate": True}
            if st in ("offline", "drive_error"):
                return {"error": ERROR["worker_offline" if st == "offline" else "drive_error"]}
            if sum(j["state"] in ACTIVE for j in self.jobs.values()) >= self.max_active:
                return {"error": ERROR["too_many_jobs"]}
            jid = new_id()
            self.jobs[jid] = {"id": jid, "key": key, "text": T.normalize(text), "state": "waiting", "sent": False, "seen": False, "at": self.clock(), "lost_at": None,
                              "started": None, "ended": None, "attempt": 0, "error": None, "result": None}
            for old in [k for k, j in self.jobs.items() if j["state"] not in ACTIVE][:-50]:
                del self.jobs[old]
        self._wake.set()
        return self._view(self.jobs[jid]) | {"duplicate": False}

    def get(self, job_id: str) -> dict | None:
        with self._lock:
            self._asked = self.clock()
            j = self.jobs.get(job_id)
            return self._view(j) if j else None

    def _view(self, j) -> dict:
        end = j["ended"] if j["ended"] is not None else self.clock()
        return {"id": j["id"], "state": j["state"], "elapsed_s": round(end - j["at"], 1), "attempt": j["attempt"], "error": j["error"], "result": j["result"]}

    def close(self):
        self._stop = True
        self._wake.set()
        if self._thread.is_alive():
            self._thread.join(10)

    # ------------------------------------------------------------------------------------------ background thread
    def _loop(self):
        wait = self.poll_s
        while not self._stop:
            try:
                self.tick()
                wait = self.poll_s
            except Exception as e:  # noqa: BLE001 - Drive or network trouble: say so, keep the jobs, try again
                with self._lock:
                    self.link_error = type(e).__name__
                wait = min(wait * 2, 30)
                self._expire()
            self._wake.wait(wait)
            self._wake.clear()

    def tick(self):
        """One round. Called by the thread, and directly by the tests."""
        if self.store is None:
            self.store = self.factory()
        with self._lock:
            active = [j for j in self.jobs.values() if j["state"] in ACTIVE]
            look = bool(active) or self.clock() - self._asked < 120 or self._first
        if not look:                                                  # nobody is watching: the next question starts with a fresh look
            self._first, self._next_beat = True, 0.0
        elif self.clock() >= self._next_beat:
            b = self.store.read_json(f"{BRIDGE}/worker.json")
            with self._lock:
                self._next_beat = self.clock() + self.beat_s
                mark = (b or {}).get("worker_id"), (b or {}).get("seq")
                # the first look cannot see a change, so it trusts the time stamp with a wide margin
                fresh = b and (self._seq != mark if not self._first else abs(time.time() - b.get("time", 0)) < 150)
                if fresh:
                    self._seq_at = self.clock()
                self._beat, self._seq, self._first, self.link_error = b, mark, False, None
        for j in active:
            if not j["sent"] and self._online():                      # only the worker creates the folders
                self.store.write_json(f"{BRIDGE}/requests/{j['id']}.json",
                                      {"schema": JOB, "id": j["id"], "text": j["text"], "sha256": digest(j["text"])})
                j["sent"] = True
        if active:
            done, claimed = set(job_ids(self.store, "responses")), set(job_ids(self.store, "claims"))
            for j in active:
                if j["id"] in done:
                    self._deliver(j)
                elif j["id"] in claimed:
                    if j["state"] != "running" or j["lost_at"] is not None:
                        c = self.store.read_json(f"{BRIDGE}/claims/{j['id']}.json") or {}
                        j["attempt"] = c.get("attempt", j["attempt"])
                    j["started"] = j["started"] or self.clock()
                    self._alive(j, "running")
                else:
                    self._alive(j, "waiting")
        while self._unsent:
            self._clean(self._unsent.pop())
        self.link_error = None
        self._expire()

    def _alive(self, j, state):
        with self._lock:
            if self._online():
                j["state"], j["lost_at"], j["seen"] = state, None, True
            elif not self._first and not j["seen"]:                   # there was no worker when the sentence was sent
                self._end(j, "failed", error=ERROR["worker_offline"])
                self._unsent.append(j)
            elif not self._first:
                j["state"], j["lost_at"] = "interrupted", j["lost_at"] if j["lost_at"] is not None else self.clock()

    def _expire(self):
        with self._lock:
            late = [(j, "timeout") for j in self.jobs.values() if j["state"] in ACTIVE and self.clock() - j["at"] > self.timeout_s]
            late += [(j, "worker_lost") for j in self.jobs.values()
                     if j["state"] in ACTIVE and j["lost_at"] is not None and self.clock() - j["lost_at"] > self.lost_s and (j, "timeout") not in late]
            for j, code in late:
                self._end(j, "failed", error=ERROR[code])
        for j, _ in late:
            self._clean(j)                                            # also withdraws the request, so the worker skips it

    def _deliver(self, j):
        a = self.store.read_json(f"{BRIDGE}/responses/{j['id']}.json") or {}
        err, result = None, None
        try:
            if a.get("schema") != ANSWER or a.get("id") != j["id"] or a.get("sha256") != digest(j["text"]):
                raise ValueError("the answer belongs to another request")
            if a.get("error"):
                err = ERROR["worker_error"]
            else:
                r = a["response"]
                RF.validate(r)
                if r["request_id"] != j["id"] or T.normalize(r["display"]["original_text"] or "") != j["text"]:
                    raise ValueError("the response belongs to another sentence")
                result = envelope("full_ai", r, {"worker": a.get("worker_id"), "hardware": a.get("hardware"), "finished": a.get("finished"),
                                                 "attempt": a.get("attempt")}, simulated=a.get("real_model") is not True)
        except Exception:  # noqa: BLE001
            err = ERROR["bad_answer"]
        with self._lock:
            j["attempt"] = a.get("attempt", j["attempt"])
            self._end(j, "failed" if err else "done", error=err, result=result)
        self._clean(j)

    def _end(self, j, state, error=None, result=None):
        j.update(state=state, error=error, result=result, ended=self.clock())

    def _clean(self, j):
        if not j["sent"] or self.store is None:
            return
        for folder in FOLDERS:                                        # the request first: without it the worker does nothing
            try:
                trash(self.store, folder, j["id"])
            except Exception:  # noqa: BLE001 - left-overs are swept by the worker later
                pass
