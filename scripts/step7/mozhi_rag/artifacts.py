"""Stage manifests, verified publish/restore on central storage, and a lease against concurrent sessions.

A stage (chunks, embeddings for one model, a ChromaDB backup, classifier predictions, query embeddings, an
evaluation run) is COMPLETE when its manifest on central storage (Google Drive) has the expected fingerprint and
every listed file exists there with the recorded size and MD5. Files are uploaded first (each upload is verified by
size and MD5 by mozhi6.store), the manifest last; so an interrupted publish never looks complete. Local temporary
copies are deleted only after the remote copies have been re-verified.
"""
from __future__ import annotations

import os
import socket
import time

from . import config as C

LEASE_STALE_MINUTES = 45


class LeaseHeld(RuntimeError):
    pass


class StageIncomplete(RuntimeError):
    pass


def _now():
    return time.time()


def _utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t or _now()))


def md5_local(path):
    import hashlib
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# --------------------------------------------------------------------------------------------------- lease
class RagLease:
    """One writer at a time for MyDrive/MOZHI/rag. A lease older than LEASE_STALE_MINUTES without a heartbeat is
    considered dead (e.g. a disconnected Colab) and may be taken over explicitly."""

    def __init__(self, store, platform: str, session: str, rel: str = C.DRIVE["lease"], log=print):
        self.store, self.platform, self.session, self.rel, self.log = store, platform, session, rel, log

    def current(self):
        return self.store.read_json(self.rel)

    def acquire(self, takeover=False):
        cur = self.current()
        if cur and not cur.get("released") and cur.get("session") != self.session:
            age = (_now() - cur.get("heartbeat", 0)) / 60
            if age < LEASE_STALE_MINUTES and not takeover:
                raise LeaseHeld(f"another session ({cur.get('platform')}, {cur.get('host')}) is writing RAG artifacts "
                                f"(heartbeat {age:.0f} min ago). Do not run rag.ipynb in two runtimes at once. If that "
                                f"session is dead, wait {LEASE_STALE_MINUTES - age:.0f} min or set "
                                f"APPROVE_LEASE_TAKEOVER = True.")
            self.log(f"taking over the RAG lease from {cur.get('platform')} (heartbeat {age:.0f} min ago)")
        self._write(started=_now())
        return self

    def _write(self, started=None, released=False):
        cur = self.current() or {}
        self.store.write_json(self.rel, {
            "session": self.session, "platform": self.platform, "host": socket.gethostname()[:30],
            "started": started or cur.get("started", _now()), "heartbeat": _now(), "heartbeat_utc": _utc(),
            "released": released, "code_version": C.VERSION})

    def heartbeat(self):
        cur = self.current()
        if cur and cur.get("session") not in (None, self.session) and not cur.get("released"):
            raise LeaseHeld(f"the RAG lease now belongs to another session ({cur.get('platform')}); stop here")
        self._write()

    def release(self):
        try:
            cur = self.current()
            if cur and cur.get("session") == self.session:
                self._write(released=True)
        except Exception as e:  # noqa: BLE001
            self.log(f"note: lease not released ({type(e).__name__}); it expires after {LEASE_STALE_MINUTES} min")


# --------------------------------------------------------------------------------------------------- stages
class Stages:
    def __init__(self, store, local_root: str, lease: RagLease | None = None, log=print):
        self.store, self.local_root, self.lease, self.log = store, local_root, lease, log

    def manifest_rel(self, stage):
        return f"{C.DRIVE['manifests']}/{stage}.json"

    def remote_manifest(self, stage):
        return self.store.read_json(self.manifest_rel(stage))

    def check(self, stage: str, fingerprint: str) -> tuple[bool, str]:
        man = self.remote_manifest(stage)
        if not man:
            return False, "no manifest"
        if man.get("fingerprint") != fingerprint:
            return False, f"fingerprint {str(man.get('fingerprint'))[:12]} != {fingerprint[:12]}"
        if man.get("status") != "complete":
            return False, f"status {man.get('status')}"
        for rel, rec in man.get("files", {}).items():
            e = self.store.stat(rel)
            if e is None or e.is_dir:
                return False, f"missing {rel}"
            if e.size is not None and e.size != rec["size"]:
                return False, f"size differs for {rel}"
            if self.store.md5(rel) != rec["md5"]:
                return False, f"MD5 differs for {rel}"
        return True, "complete"

    def publish(self, stage: str, fingerprint: str, files: dict, summary: dict | None = None) -> dict:
        """files: {remote_rel: local_path}. Upload (verified), then write the manifest last."""
        if self.lease:
            self.lease.heartbeat()
        recs = {}
        for rel, lp in sorted(files.items()):
            r = self.store.upload(lp, rel, skip_if_same=True)
            recs[rel] = {"size": os.path.getsize(lp), "md5": md5_local(lp), "sha256": C.sha256_file(lp),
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

    def restore(self, stage: str, fingerprint: str, local_dir: str) -> dict:
        """Download every file of a complete stage into local_dir (SHA-256 verified); skip files already present."""
        ok, why = self.check(stage, fingerprint)
        if not ok:
            raise StageIncomplete(f"{stage}: {why}")
        man = self.remote_manifest(stage)
        os.makedirs(local_dir, exist_ok=True)
        n_dl = 0
        for rel, rec in man["files"].items():
            lp = os.path.join(local_dir, rec.get("local_name") or os.path.basename(rel))
            if os.path.exists(lp) and os.path.getsize(lp) == rec["size"] and C.sha256_file(lp) == rec["sha256"]:
                continue
            self.store.download(rel, lp)
            if C.sha256_file(lp) != rec["sha256"]:
                os.remove(lp)
                raise StageIncomplete(f"{stage}: SHA-256 mismatch after downloading {rel}")
            n_dl += 1
        self.log(f"[{stage}] restored to {local_dir} ({n_dl} downloaded, {len(man['files']) - n_dl} already local)")
        return man

    def cleanup_local(self, stage: str, fingerprint: str, local_paths) -> int:
        """Delete runtime-local temporary copies, but only after the remote stage re-verifies."""
        ok, why = self.check(stage, fingerprint)
        if not ok:
            raise StageIncomplete(f"{stage}: remote copy not verified ({why}); local files kept")
        tmp_root = os.path.abspath(os.path.join(self.local_root, "tmp"))
        n = 0
        for p in local_paths:
            ap = os.path.abspath(p)
            if not ap.startswith(tmp_root):
                raise ValueError(f"refusing to delete {p}: only files under {tmp_root} are temporary")
            if os.path.isfile(ap):
                os.remove(ap)
                n += 1
        return n
