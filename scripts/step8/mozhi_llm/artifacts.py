"""Phase 8 stage manifests and the session lease, built on the verified Phase 7 mechanism (mozhi_rag.artifacts).

A stage is COMPLETE when its manifest under MyDrive/MOZHI/llm/manifests has the expected fingerprint and every file
it lists exists on Drive with the recorded size and MD5. Files are uploaded first (each verified by mozhi6.store),
the manifest last. The lease llm/RUNNING.json is separate from the Phase 7 lease, so rag artifacts stay untouched.
"""
from __future__ import annotations

import os
import socket
import time

from mozhi_rag import artifacts as RA

from . import config as C

LEASE_STALE_MINUTES = 45
StageIncomplete = RA.StageIncomplete


def _utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t or time.time()))


class LeaseHeld(RuntimeError):
    pass


class LLMLease:
    """One writer at a time for MyDrive/MOZHI/llm (same rules as the Phase 7 lease)."""

    def __init__(self, store, platform: str, session: str, rel: str = C.DRIVE["lease"], log=print):
        self.store, self.platform, self.session, self.rel, self.log = store, platform, session, rel, log

    def current(self):
        return self.store.read_json(self.rel)

    def acquire(self, takeover=False):
        cur = self.current()
        if cur and not cur.get("released") and cur.get("session") != self.session:
            age = (time.time() - cur.get("heartbeat", 0)) / 60
            if age < LEASE_STALE_MINUTES and not takeover:
                raise LeaseHeld(f"another session ({cur.get('platform')}, {cur.get('host')}) is writing LLM artifacts "
                                f"(heartbeat {age:.0f} min ago). Do not run llm.ipynb in two runtimes at once. If that "
                                f"session is dead, wait {LEASE_STALE_MINUTES - age:.0f} min or set "
                                "APPROVE_LEASE_TAKEOVER = True.")
            self.log(f"taking over the LLM lease from {cur.get('platform')} (heartbeat {age:.0f} min ago)")
        self._write(started=time.time())
        return self

    def _write(self, started=None, released=False):
        cur = self.current() or {}
        self.store.write_json(self.rel, {
            "session": self.session, "platform": self.platform, "host": socket.gethostname()[:30],
            "started": started or cur.get("started", time.time()), "heartbeat": time.time(),
            "heartbeat_utc": _utc(), "released": released, "code_version": C.VERSION})

    def heartbeat(self):
        cur = self.current()
        if cur and cur.get("session") not in (None, self.session) and not cur.get("released"):
            raise LeaseHeld(f"the LLM lease now belongs to another session ({cur.get('platform')}); stop here")
        self._write()

    def release(self):
        try:
            cur = self.current()
            if cur and cur.get("session") == self.session:
                self._write(released=True)
        except Exception as e:  # noqa: BLE001
            self.log(f"note: lease not released ({type(e).__name__}); it expires after {LEASE_STALE_MINUTES} min")


class LLMStages(RA.Stages):
    """Phase 7 Stages with the manifest folder llm/manifests and the Phase 8 code version."""

    def manifest_rel(self, stage):
        return f"{C.DRIVE['manifests']}/{stage}.json"

    def publish(self, stage: str, fingerprint: str, files: dict, summary: dict | None = None) -> dict:
        if self.lease:
            self.lease.heartbeat()
        recs = {}
        for rel, lp in sorted(files.items()):
            r = self.store.upload(lp, rel, skip_if_same=True)
            recs[rel] = {"size": os.path.getsize(lp), "md5": C.md5_file(lp), "sha256": C.sha256_file(lp),
                         "local_name": os.path.basename(lp), "upload": r}
        man = {"stage": stage, "fingerprint": fingerprint, "status": "complete", "created_utc": _utc(),
               "session": getattr(self.lease, "session", None), "code_version": C.VERSION, "files": recs,
               "summary": summary or {}}
        self.store.write_json(self.manifest_rel(stage), man)
        ok, why = self.check(stage, fingerprint)
        if not ok:
            raise StageIncomplete(f"{stage}: published but verification failed ({why})")
        self.log(f"[{stage}] published and verified: {len(recs)} files, "
                 f"{sum(r['size'] for r in recs.values()) / 1e6:.2f} MB")
        return man


def rag_stages(store, local_root: str, log=print) -> RA.Stages:
    """Read-only access to Phase 7 stages (check / restore). Phase 8 never publishes into rag/."""
    st = RA.Stages(store, local_root, None, log=log)

    def _no_publish(*a, **k):
        raise PermissionError("Phase 8 must not write Phase 7 artifacts")
    st.publish = _no_publish
    st.cleanup_local = _no_publish
    return st
