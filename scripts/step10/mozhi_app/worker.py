"""Kaggle side of the bridge: takes one request at a time and answers it with the full pipeline.

Interrupted work: a claim without an answer means that an earlier worker stopped in the middle. The request is taken once
more; after a second interruption it is answered with an error, so that one sentence cannot block the queue for ever.
"""
from __future__ import annotations

import threading
import time
import uuid

from . import __version__, add_project_paths
from .bridge import ANSWER, BRIDGE, JOB, WORKER, age_s, digest, job_ids, trash

add_project_paths()
from mozhi_graph import response as R  # noqa: E402
from mozhi_graph_901 import __version__ as V901, refine as RF  # noqa: E402

MAX_ATTEMPTS = 2
OLD_S = 3600.0                   # a request or answer that nobody has collected for an hour


class WorkerActive(RuntimeError):
    pass


class BridgeWorker:
    """store: used by the main loop. beat_store: a second connection for the heartbeat thread (a Drive connection is not thread-safe).
    real_model: False for every stand-in; the dashboard then labels the results as a simulation."""

    def __init__(self, store, beat_store, app, real_model: bool, hardware: str = "", log=print, beat_s=15.0, poll_s=3.0, cooldown_s=60.0):
        self.store, self.beat_store, self.app, self.real, self.hardware, self.log = store, beat_store, app, bool(real_model), hardware, log
        self.beat_s, self.poll_s, self.cooldown_s = beat_s, poll_s, cooldown_s
        self.id, self.seq, self.current, self.state = uuid.uuid4().hex[:10], 0, None, "ready"
        self.replaced, self._down_since, self.count = False, None, 0
        self._stop, self._beat_lock = threading.Event(), threading.Lock()

    # ------------------------------------------------------------------------------------------ heartbeat
    def beat(self, take_over=False):
        with self._beat_lock:
            rel = f"{BRIDGE}/worker.json"
            if not take_over:
                cur = self.beat_store.read_json(rel)
                if cur and cur.get("worker_id") != self.id:
                    self.replaced = True
                    return
            self.seq += 1
            self.beat_store.write_json(rel, {"schema": WORKER, "worker_id": self.id, "seq": self.seq, "time": time.time(), "state": self.state,
                                             "current": self.current, "real_model": self.real, "llm": self.app.context.worker.status(),
                                             "hardware": self.hardware, "versions": {"app": __version__, "graph": V901, "pipeline": "8.2.0"}})

    def _beats(self):
        while not self._stop.wait(self.beat_s):
            try:
                self.beat()
            except Exception as e:  # noqa: BLE001
                self.log(f"heartbeat: {type(e).__name__}; trying again")

    def check_alone(self, watch_s=40.0):
        """Refuses to start while another worker is alive: its sequence number would change."""
        rel = f"{BRIDGE}/worker.json"
        a = self.store.read_json(rel)
        if not a or a.get("state") == "stopped" or abs(time.time() - a.get("time", 0)) > 600:
            return
        self.log(f"an earlier worker did not sign off; watching it for {watch_s:.0f} s")
        end = time.monotonic() + watch_s
        while time.monotonic() < end:
            time.sleep(min(5, watch_s / 8))
            b = self.store.read_json(rel)
            if b and b.get("state") == "stopped":
                return
            if b and (b.get("worker_id"), b.get("seq")) != (a.get("worker_id"), a.get("seq")):
                raise WorkerActive("another MOZHI worker is running: stop it first")

    # ------------------------------------------------------------------------------------------ work
    def sweep(self):
        """Removes requests, claims and answers of this bridge that are older than an hour."""
        for folder in ("requests", "claims", "responses"):
            for j in job_ids(self.store, folder):
                if age_s(j) > OLD_S:
                    trash(self.store, folder, j)

    def _answer(self, jid, sha, attempt, response=None, error=None):
        self.store.write_json(f"{BRIDGE}/responses/{jid}.json",
                              {"schema": ANSWER, "id": jid, "sha256": sha, "worker_id": self.id, "real_model": self.real, "hardware": self.hardware,
                               "attempt": attempt, "finished": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "error": error, "response": response})

    def process(self, jid: str) -> str:
        q = self.store.read_json(f"{BRIDGE}/requests/{jid}.json")
        if q is None:
            return "withdrawn"
        attempt = (self.store.read_json(f"{BRIDGE}/claims/{jid}.json") or {}).get("attempt", 0) + 1
        text, sha = q.get("text"), q.get("sha256")
        if q.get("schema") != JOB or q.get("id") != jid or not isinstance(text, str) or digest(text) != sha:
            self._answer(jid, sha, attempt, error="bad_request")
            return "bad_request"
        if attempt > MAX_ATTEMPTS:
            self._answer(jid, sha, attempt - 1, error="interrupted_twice")
            return "interrupted_twice"
        self.store.write_json(f"{BRIDGE}/claims/{jid}.json", {"id": jid, "worker_id": self.id, "attempt": attempt})
        self.current, self.state = jid, "busy"
        self._beat_now()
        try:
            self._ready_llm()
            r = self.app.check(text, jid)
            RF.validate(r)
            if self.store.read_json(f"{BRIDGE}/requests/{jid}.json") is None:
                trash(self.store, "claims", jid)
                return "withdrawn"
            self._answer(jid, sha, attempt, response=R.public(r))
            return r["status"]
        finally:
            self.current, self.state = None, "ready"

    def _ready_llm(self):
        """Wait for a call that an interruption left behind, and give a failed LLM another chance after a pause."""
        w = self.app.context.worker
        w.wait_idle(300)
        if w.status() != "unavailable":
            self._down_since = None
        elif self._down_since is None:
            self._down_since = time.monotonic()
        elif time.monotonic() - self._down_since > self.cooldown_s:
            w.reset()
            self._down_since = None

    def _beat_now(self):
        try:
            self.beat()
        except Exception as e:  # noqa: BLE001
            self.log(f"heartbeat: {type(e).__name__}; trying again")

    def run(self, idle_s: float = 1800.0, watch_s=40.0, max_jobs: int | None = None):
        """Until idle_s without a request, an interruption (stop button), or max_jobs."""
        self.check_alone(watch_s)
        for f in ("requests", "claims", "responses"):
            self.store.makedirs(f"{BRIDGE}/{f}")
        self.sweep()
        self.beat(take_over=True)
        t = threading.Thread(target=self._beats, name="mozhi-beat", daemon=True)
        t.start()
        self.log(f"worker {self.id} ready | {'REAL MODELS' if self.real else 'SIMULATION, not the real models'} | stops after {idle_s / 60:.0f} min without work")
        last, errors, why = time.monotonic(), 0, "idle"
        try:
            while time.monotonic() - last < idle_s:
                if self.replaced:
                    why = "another worker took over"
                    break
                try:
                    done = set(job_ids(self.store, "responses"))
                    todo = [j for j in job_ids(self.store, "requests") if j not in done]
                    for j in todo[:1]:                                # oldest first; look again after each one
                        t0 = time.monotonic()
                        state = self.process(j)
                        self.count += 1
                        last = time.monotonic()
                        self.log(f"{j}: {state} in {last - t0:.1f} s")           # never the sentence itself
                    errors = 0
                except Exception as e:  # noqa: BLE001 - Drive trouble; the request stays and is taken again
                    errors += 1
                    self.log(f"{type(e).__name__}: {str(e)[:160]} ({errors}/10)")
                    if errors >= 10:
                        why = "too many errors"
                        break
                    time.sleep(min(self.poll_s * errors, 30))
                    continue
                if max_jobs is not None and self.count >= max_jobs:
                    why = "max_jobs reached"
                    break
                if not todo:
                    time.sleep(self.poll_s)
        except KeyboardInterrupt:
            why = "interrupted by the user; run the cell again to continue"
        finally:
            self._stop.set()
            t.join(self.beat_s + 10)
            self.state, self.current = "stopped", None
            if not self.replaced:
                self._beat_now()
            self.log(f"worker stopped: {why} | requests handled: {self.count}")
        return why
