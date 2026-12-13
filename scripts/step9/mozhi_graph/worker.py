"""Runs every LLM call in one thread with a time limit.

A vLLM call cannot be stopped safely from outside. After a timeout the request goes on without the LLM, the late answer is
thrown away, and the worker reports "busy" until the call has really ended. Two errors in a row open the circuit: the LLM
is then skipped until reset().
"""
from __future__ import annotations

import queue
import threading
import time


class LLMBusy(RuntimeError):
    pass


class LLMTimeout(RuntimeError):
    pass


class LLMUnavailable(RuntimeError):
    pass


class LLMWorker:
    def __init__(self, max_failures: int = 2):
        self.max_failures, self.failures = max_failures, 0
        self._lock, self._q, self._busy, self._thread = threading.Lock(), queue.Queue(), False, None

    def status(self) -> str:
        with self._lock:
            return "busy" if self._busy else "unavailable" if self.failures >= self.max_failures else "ready"

    def reset(self):
        with self._lock:
            self.failures = 0

    def _loop(self):
        while (item := self._q.get()) is not None:
            fn, job = item
            try:
                job["value"] = fn()
            except BaseException as e:  # noqa: BLE001 - handed to the caller; the thread must survive
                job["error"] = e
            with self._lock:
                self.failures = self.failures + 1 if "error" in job else 0
                self._busy = False
            job["done"].set()

    def call(self, fn, limit: float | None = None):
        with self._lock:
            if self._busy:
                raise LLMBusy("an earlier LLM call is still running")
            if self.failures >= self.max_failures:
                raise LLMUnavailable(f"{self.failures} LLM errors in a row")
            self._busy = True
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._loop, name="mozhi-llm", daemon=True)
                self._thread.start()
        job = {"done": threading.Event()}
        self._q.put((fn, job))
        if not job["done"].wait(limit):
            raise LLMTimeout(f"no answer within {limit:g} s")
        if "error" in job:
            e = job["error"]
            raise e if isinstance(e, Exception) else RuntimeError(f"{type(e).__name__}: {e}")
        return job["value"]

    def wait_idle(self, limit: float) -> bool:
        end = time.monotonic() + limit
        while self.status() == "busy" and time.monotonic() < end:
            time.sleep(0.05)
        return self.status() != "busy"

    def close(self):
        self._q.put(None)
