"""Experiment synchronisation between a runtime's local work folder and central storage (Google Drive).

Layout on central storage (unchanged from 6.0.x):
  experiments/tamilspell_v1/<exp>/config.json, logs/, results/, checkpoints/step_XXXXXXXXX/, best/, export/
  experiments/tamilspell_v1/<exp>/RUNNING.json           lease: which session is training this experiment
  experiments/tamilspell_v1/_archive_*/<exp>/            archived runs (never read for training)

Rules:
  * Training runs in the local work folder. After every local checkpoint, the new checkpoint is uploaded to
    "<step>.tmp", every file is verified (size + MD5), COMPLETE.json goes last, and the folder is then renamed to
    its final name. A local checkpoint may be deleted only after it is verified on central storage.
  * best/ is published as best.tmp -> best (the previous one is kept as best.prev until the checkpoint that
    refers to the new best has been uploaded), so a resumed run always finds the best weights its state names.
  * Central storage keeps the newest `keep_last` valid checkpoints (default 2) plus best/; older ones go to the
    Drive trash.
  * On (re)start, the newest valid checkpoint wins: the local one if it is at least as new (same session),
    otherwise the newest valid one on central storage is downloaded, verified with its SHA-256 manifest, and used.
    A corrupted or incomplete one is skipped and the previous one is tried.
  * Fresh starts and restarts need explicit approval; a finished experiment is never retrained; the uninterrupted
    reference run (resume_policy="forbid") is never resumed.
"""

import json
import os
import shutil
import time

from . import checkpoint as ck
from .data import read_json, write_json
from .store import StoreError, TransferError, _join

LEASE = "RUNNING.json"
LEASE_STALE_MINUTES = 45
ARCHIVE_OLD_LOOP = "_archive_v6.0.0_epoch_loop_bug"
ARCHIVE_RESTARTS = "_archive_restarted"


class NotApproved(RuntimeError):
    """A fresh start or restart was requested without approval."""


class LeaseHeld(RuntimeError):
    """Another session (possibly on the other platform) is training this experiment."""


def _now():
    return time.time()


def _utc(t):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t)) + " UTC"


class ExperimentSync:
    def __init__(self, store, local_root, platform, session, remote_root="experiments/tamilspell_v1", log=print,
                 keep_last=2):
        self.store, self.local_root, self.platform, self.session = store, local_root, platform, session
        self.remote_root, self.log, self.keep_last = remote_root, log, keep_last
        self.verified = {}          # exp -> set of checkpoint names verified on central storage
        self.failures = {}          # exp -> consecutive sync failures
        os.makedirs(local_root, exist_ok=True)

    # ------------------------------------------------------------------ paths
    def rel(self, exp, *parts):
        return _join(self.remote_root, exp, *parts)

    def local(self, exp, *parts):
        return os.path.join(self.local_root, exp, *parts)

    # ------------------------------------------------------------------ remote inspection
    def remote_experiments(self):
        return [e.name for e in self.store.listdir(self.remote_root) if e.is_dir and not e.name.startswith("_")]

    def remote_archives(self):
        out = []
        for e in self.store.listdir(self.remote_root):
            if e.is_dir and e.name.startswith("_archive"):
                out += [f"{e.name}/{x.name}" for x in self.store.listdir(_join(self.remote_root, e.name)) if x.is_dir]
        return out

    def remote_checkpoints(self, exp, accepted=None):
        """Every checkpoint-like folder, newest first, with a cheap remote validity check (sizes, and MD5 where
        the manifest and the store both have it). The SHA-256 check happens after download."""
        out = []
        croot = self.rel(exp, "checkpoints")
        entries = self.store.listdir(croot)
        for e in entries:
            if not e.is_dir:
                continue
            name = e.name
            m = ck.STEP_RE.match(name)
            tmp = name.endswith(".tmp") and ck.STEP_RE.match(name[:-4])
            if not (m or tmp):
                continue
            step = int((m or tmp).group(1))
            rec = {"name": name, "step": step, "valid": False, "reason": "", "meta": None}
            out.append(rec)
            if tmp:
                rec["reason"] = "incomplete upload (.tmp)"
                continue
            files = {x.name: x for x in self.store.listdir(_join(croot, name)) if not x.is_dir}
            if "COMPLETE.json" not in files:
                rec["reason"] = "missing COMPLETE.json"
                continue
            meta = self.store.read_json(_join(croot, name, "COMPLETE.json"))
            rec["meta"] = meta
            if not meta or meta.get("step") != step:
                rec["reason"] = "unreadable COMPLETE.json or step mismatch"
                continue
            if not ck._hash_ok(meta.get("config_hash"), accepted):
                rec["reason"] = f"config hash {meta.get('config_hash')} not accepted"
                continue
            bad = None
            for fn, r in meta.get("files", {}).items():
                x = files.get(fn)
                if x is None:
                    bad = f"missing {fn}"
                elif x.size != r["size"]:
                    bad = f"size mismatch {fn}"
                elif x.md5 and r.get("md5") and x.md5 != r["md5"]:
                    bad = f"MD5 mismatch {fn}"
                if bad:
                    break
            rec["valid"], rec["reason"] = (bad is None), (bad or "ok")
        out.sort(key=lambda r: (-r["step"], r["name"]))
        return out

    def _remote_best(self, exp):
        """best/, best.prev, best.tmp on central storage: [(name, meta, ok)]."""
        out = []
        for name in ("best", "best.prev", "best.tmp"):
            meta = self.store.read_json(self.rel(exp, name, "best_meta.json"))
            if meta is None:
                continue
            rec = (meta.get("files") or {}).get("model.safetensors")
            e = self.store.stat(self.rel(exp, name, "model.safetensors"))
            ok = e is not None and (rec is None or (e.size == rec["size"] and (not e.md5 or e.md5 == rec["md5"])))
            out.append((name, meta, ok))
        return out

    def lease(self, exp):
        return self.store.read_json(self.rel(exp, LEASE))

    def finalized_v2(self, exp, kind=None):
        """Threshold protocol v2 done: v2 results and the export_v2/ folder (with its marker) are on central storage."""
        kind = kind or ("baseline" if exp.startswith("BL_") else "bert")
        marker = "mozhi_baseline.json" if kind == "baseline" else "mozhi_classifier.json"
        return bool(self.store.exists(self.rel(exp, "results", "thresholds_v2.json"))
                    and self.store.exists(self.rel(exp, "results", "validation_full_metrics_v2.json"))
                    and self.store.exists(self.rel(exp, "export_v2", marker)))

    def status(self, exp, spec=None):
        """Classify one experiment from what is saved on central storage. spec: {"kind", "resume_policy"}."""
        spec = spec or {}
        kind = spec.get("kind") or ("baseline" if exp.startswith("BL_") else "bert")
        r = {"exp": exp, "kind": kind, "state": "NOT STARTED", "detail": "", "resume_from": None,
             "finalized": False, "finalized_v2": False, "lease": None}
        if not self.store.isdir(self.rel(exp)):
            return r
        r["finalized_v2"] = self.finalized_v2(exp, kind)
        res = self.rel(exp, "results")
        summary = self.store.read_json(_join(res, "training_summary.json"))
        val = self.store.exists(_join(res, "validation_full_metrics.json"))
        if kind == "baseline":
            has_model = self.store.exists(self.rel(exp, "model", "baseline.joblib"))
            exported = self.store.exists(self.rel(exp, "export", "mozhi_baseline.json"))
            r["finalized"] = bool(has_model and val and exported)
            if r["finalized"]:
                r["state"], r["detail"] = "COMPLETED", "trained, evaluated on validation, exported"
            elif has_model and summary:
                r["state"], r["detail"] = "TRAINED", "model saved; validation evaluation/export still to do"
            else:
                r["state"], r["detail"] = "INCOMPLETE", "folder exists but no saved model (nothing to resume)"
            return r
        cfg = self.store.read_json(self.rel(exp, "config.json"))
        lease = self.lease(exp)
        if lease and not lease.get("released"):
            age = (_now() - lease.get("heartbeat", 0)) / 60
            r["lease"] = f"{lease.get('platform')} session, heartbeat {age:.0f} min ago"
        if cfg is None:
            r["state"], r["detail"] = "INCOMPLETE", "folder without config.json"
            return r
        if "training_loop_version" not in cfg:
            r["state"] = "INVALID"
            r["detail"] = "written by mozhi6 6.0.0 (faulty epoch loop); never reused; archive before rerunning"
            return r
        ckpts = self.remote_checkpoints(exp, accepted=None)
        valid = [c for c in ckpts if c["valid"]]
        if summary:
            res_ = summary.get("result", {})
            sched = summary.get("schedule", {})
            if res_.get("global_step", 0) > sched.get("total_steps", 1e18):
                r["state"], r["detail"] = "INVALID", "ran past its scheduled steps"
                return r
            if spec.get("resume_policy") == "forbid" and res_.get("resumes", 0) > 0:
                r["state"], r["detail"] = "INVALID", "reference run was resumed; it must be uninterrupted"
                return r
            r["state"] = "COMPLETED"
            r["detail"] = (f"{res_.get('stop_reason')}; step {res_.get('global_step')}/{sched.get('total_steps')}; "
                           f"best val_dev macro-F1 {summary['result'].get('best_val_dev_macro_f1', float('nan')):.4f} "
                           f"at step {res_.get('best_step')}; resumes {res_.get('resumes')}")
            r["finalized"] = bool(val and self.store.exists(self.rel(exp, "export", "mozhi_classifier.json")))
            return r
        if valid:
            c = valid[0]
            st = self._remote_state(exp, c["name"])
            where = (f"step {c['step']} (epoch {st.get('epoch')}, batch {st.get('batch_in_epoch')})" if st
                     else f"step {c['step']}")
            r["resume_from"] = c["step"]
            if spec.get("resume_policy") == "forbid" and not (st or {}).get("finished"):
                r["state"] = "INTERRUPTED REFERENCE"
                r["detail"] = f"stopped at {where}; must NOT be resumed: archive and restart (needs approval)"
            else:
                r["state"], r["detail"] = "INCOMPLETE", f"resumable from {where}"
            skipped = [f"{x['name']} ({x['reason']})" for x in ckpts if not x["valid"]]
            if skipped:
                r["detail"] += "; skipped: " + ", ".join(skipped)
            return r
        r["state"] = "INCOMPLETE"
        r["detail"] = "started but no valid checkpoint (" + (", ".join(f"{x['name']}: {x['reason']}" for x in ckpts)
                                                              or "none saved") + "); a rerun is a restart"
        return r

    def _remote_state(self, exp, ckpt_name):
        tmp = os.path.join(self.local_root, "_tmp_state.json")
        try:
            self.store.download(self.rel(exp, "checkpoints", ckpt_name, "state.json"), tmp)
            return read_json(tmp)
        except (TransferError, StoreError, OSError):
            return None
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def inventory(self, specs, show=True):
        """Status of every experiment on central storage plus the planned ones in `specs` (exp -> spec)."""
        names = list(dict.fromkeys(list(specs) + sorted(self.remote_experiments())))
        rows = [self.status(e, specs.get(e)) for e in names]
        archived = self.remote_archives()
        if show:
            self.log(f"Experiment status on {self.store.describe()}/{self.remote_root}")
            self.log(f"{'experiment':<26} {'state':<22} {'final':<6} detail")
            for r in rows:
                fin = "v2" if r.get("finalized_v2") else ("v1" if r["finalized"] else "-")
                self.log(f"{r['exp']:<26} {r['state']:<22} {fin:<6} {r['detail']}"
                         + (f" | LEASE: {r['lease']}" if r["lease"] else ""))
            self.log("archived (never used for training): " + (", ".join(archived) if archived else "none"))
        return rows, archived

    # ------------------------------------------------------------------ leases
    def acquire_lease(self, exp, takeover=False):
        cur = self.lease(exp)
        if cur and not cur.get("released") and cur.get("session") != self.session:
            age = (_now() - cur.get("heartbeat", 0)) / 60
            if age < LEASE_STALE_MINUTES and not takeover:
                raise LeaseHeld(
                    f"{exp} is being trained by another session ({cur.get('platform')}, {cur.get('host')}), last "
                    f"heartbeat {age:.0f} min ago. Do not run it on two platforms at once. If that session is "
                    f"dead (e.g. Colab disconnected), wait {LEASE_STALE_MINUTES - age:.0f} min or call "
                    f"train('{exp}', takeover=True).")
            self.log(f"  taking over the lease of {exp} from {cur.get('platform')} (heartbeat {age:.0f} min ago)")
        self._write_lease(exp, started=_now())

    def _write_lease(self, exp, started=None, released=False):
        cur = self.lease(exp) or {}
        self.store.write_json(self.rel(exp, LEASE), {
            "session": self.session, "platform": self.platform, "host": self.session.split("-")[1],
            "started": started or cur.get("started", _now()), "heartbeat": _now(),
            "heartbeat_utc": _utc(_now()), "released": released})

    def release_lease(self, exp):
        try:
            cur = self.lease(exp)
            if cur and cur.get("session") == self.session:
                self._write_lease(exp, released=True)
        except Exception as e:  # noqa: BLE001
            self.log(f"  note: lease of {exp} not released ({type(e).__name__}); it expires after "
                     f"{LEASE_STALE_MINUTES} min")

    # ------------------------------------------------------------------ pull (before training)
    def prepare_bert(self, exp, accepted):
        """Make the local folder hold the newest valid state of `exp`. Returns a description dict."""
        ldir = self.local(exp)
        lpath, lmeta = (ck.find_latest_valid(os.path.join(ldir, "checkpoints"), config_hash=accepted,
                                             log=lambda *_: None) if os.path.isdir(ldir) else (None, None))
        lstep = lmeta["step"] if lmeta else -1
        remote = [c for c in self.remote_checkpoints(exp, accepted) if c["valid"]]
        rstep = remote[0]["step"] if remote else -1
        if lstep >= 0 and lstep >= rstep:
            self.verified.setdefault(exp, set()).update(c["name"] for c in remote)
            self.log(f"  using the local checkpoint step {lstep} (central storage has "
                     f"{'step ' + str(rstep) if rstep >= 0 else 'none'})")
            return {"source": "local", "step": lstep}
        if os.path.isdir(ldir):
            shutil.rmtree(ldir)
        os.makedirs(ldir)
        for f in ("config.json",):
            if self.store.exists(self.rel(exp, f)):
                self.store.download(self.rel(exp, f), os.path.join(ldir, f))
        for p, _ in self.store.walk_files(self.rel(exp, "logs")):
            self.store.download(self.rel(exp, "logs", p), os.path.join(ldir, "logs", *p.split("/")))
        if not remote:
            return {"source": "none", "step": -1}
        for c in remote:
            name = c["name"]
            dst = os.path.join(ldir, "checkpoints", name)
            part = dst + ".download"
            if os.path.isdir(part):
                shutil.rmtree(part)
            t0 = time.time()
            try:
                self.store.download_tree(self.rel(exp, "checkpoints", name), part)
                os.rename(part, dst)
                ok, why, _ = ck.validate_checkpoint(dst, verify_hash=True, config_hash=accepted)
            except (TransferError, StoreError, OSError) as e:
                ok, why = False, f"{type(e).__name__}: {e}"
            if ok:
                self.verified.setdefault(exp, set()).add(name)
                self.verified[exp].update(x["name"] for x in remote)
                st = read_json(os.path.join(dst, "state.json"))
                self.log(f"  downloaded {exp}/{name} from {self.store.describe()} in {time.time() - t0:.0f}s "
                         f"(SHA-256 verified): epoch {st.get('epoch')}, batch {st.get('batch_in_epoch')}, "
                         f"global step {st.get('global_step')}")
                self._pull_best(exp, st.get("best_step", -1))
                return {"source": "store", "step": c["step"], "epoch": st.get("epoch"),
                        "batch_in_epoch": st.get("batch_in_epoch")}
            self.log(f"  checkpoint {name} on central storage failed verification ({why}); trying the previous one")
            for p in (dst, part):
                if os.path.isdir(p):
                    shutil.rmtree(p)
        return {"source": "none", "step": -1}

    def _pull_best(self, exp, best_step):
        if best_step is None or best_step < 0:
            return
        cands = self._remote_best(exp)
        for name, meta, ok in cands:
            if ok and meta.get("step") == best_step:
                dst = self.local(exp, "best")
                if os.path.isdir(dst):
                    shutil.rmtree(dst)
                self.store.download_tree(self.rel(exp, name), dst)
                rec = (meta.get("files") or {}).get("model.safetensors")
                if rec and ck.sha256_file(os.path.join(dst, "model.safetensors")) != rec["sha256"]:
                    shutil.rmtree(dst)
                    continue
                self.log(f"  best weights (step {best_step}) restored from {name}/")
                return
        self.log(f"  WARNING: no copy of the best weights of step {best_step} on central storage "
                 f"(found: {[(n, m.get('step')) for n, m, _ in cands]})")

    # ------------------------------------------------------------------ push (during/after training)
    def can_delete(self, exp):
        return lambda name: name in self.verified.get(exp, set())

    def push_checkpoints(self, exp, accepted=None):
        """Upload local valid checkpoints (the newest keep_last) that are not yet verified on central storage."""
        ldir = self.local(exp, "checkpoints")
        local = [(s, n, p) for s, n, p in ck.list_checkpoints(ldir)
                 if not n.endswith(".tmp") and ck.validate_checkpoint(p, verify_hash=False)[0]][: self.keep_last]
        remote = {c["name"]: c for c in self.remote_checkpoints(exp, accepted)}
        ver = self.verified.setdefault(exp, set())
        uploaded = []
        for step, name, path in sorted(local):                     # oldest first: the newest ends up last
            lm = read_json(os.path.join(path, "COMPLETE.json"))
            rc = remote.get(name)
            if rc and rc["valid"] and rc["meta"] and rc["meta"].get("files") == lm.get("files"):
                ver.add(name)                                       # already there: no duplicate upload
                continue
            base = self.rel(exp, "checkpoints")
            if self.store.exists(_join(base, name + ".tmp")):
                self.store.trash(_join(base, name + ".tmp"))
            self.store.upload_tree(path, _join(base, name + ".tmp"), last=("COMPLETE.json",), skip_if_same=False)
            if self.store.exists(_join(base, name)):
                self.store.trash(_join(base, name))                # an invalid leftover with the final name
            self.store.rename(_join(base, name + ".tmp"), name)
            ver.add(name)
            uploaded.append(name)
        return uploaded

    def prune_remote(self, exp, accepted=None):
        base = self.rel(exp, "checkpoints")
        valid_seen, removed = 0, []
        for c in self.remote_checkpoints(exp, accepted=None):
            ok_cfg = c["meta"] is not None and ck._hash_ok(c["meta"].get("config_hash"), accepted)
            if c["valid"] and ok_cfg:
                valid_seen += 1
                if valid_seen > self.keep_last:
                    self.store.trash(_join(base, c["name"]))
                    removed.append(c["name"])
            elif c["name"].endswith(".tmp") or (valid_seen >= 1 and not c["valid"]):
                self.store.trash(_join(base, c["name"]))
                removed.append(c["name"])
        for n in removed:
            self.verified.get(exp, set()).discard(n)
        return removed

    def push_best(self, exp):
        """Publish local best/ if it differs from central storage's best/ (keeps best.prev until confirmed)."""
        lb = self.local(exp, "best")
        lm = read_json(os.path.join(lb, "best_meta.json")) if os.path.isfile(os.path.join(lb, "best_meta.json")) else None
        if not lm:
            return False
        rm = self.store.read_json(self.rel(exp, "best", "best_meta.json"))
        if rm and rm.get("step") == lm.get("step") and rm.get("files") == lm.get("files"):
            return False
        self.store.publish_dir(lb, self.rel(exp, "best"), last=("best_meta.json",), keep_prev=True)
        return True

    def confirm_best(self, exp):
        if self.store.exists(self.rel(exp, "best.prev")):
            self.store.trash(self.rel(exp, "best.prev"))

    def push_files(self, exp, subdirs=("logs", "results"), files=("config.json",)):
        n = 0
        ldir = self.local(exp)
        for f in files:                      # config.json is written once and never overwritten
            if os.path.isfile(os.path.join(ldir, f)) and not self.store.exists(self.rel(exp, f)):
                n += self.store.upload(os.path.join(ldir, f), self.rel(exp, f)) == "uploaded"
        for d in subdirs:
            if os.path.isdir(os.path.join(ldir, d)):
                n += self.store.upload_tree(os.path.join(ldir, d), self.rel(exp, d))["uploaded"]
        return n

    def sync_bert(self, exp, accepted=None, final=False):
        t0 = time.time()
        self.store.makedirs(self.rel(exp))
        best_changed = self.push_best(exp)
        up = self.push_checkpoints(exp, accepted)
        self.confirm_best(exp)
        pruned = self.prune_remote(exp, accepted)
        self.push_files(exp)
        if final:
            self.release_lease(exp)
        else:
            self._write_lease(exp)
        self.failures[exp] = 0
        self.log(f"  synced to {self.store.describe()} in {time.time() - t0:.0f}s: uploaded {up or 'no new'} "
                 f"checkpoint(s){', best weights' if best_changed else ''}"
                 f"{'; trashed ' + str(pruned) if pruned else ''} (verified)")

    def hooks(self, exp, accepted):
        sync = self

        class _Hooks:
            def can_delete(self, name):
                return name in sync.verified.get(exp, set())

            def after_checkpoint(self, exp_dir, name, reason):
                try:
                    sync.sync_bert(exp, accepted, final=False)
                except Exception as e:  # noqa: BLE001  (network, quota, credentials)
                    sync.failures[exp] = sync.failures.get(exp, 0) + 1
                    sync.log(f"  WARNING: copying {name} to central storage FAILED ({type(e).__name__}: "
                             f"{str(e)[:200]}). Training continues; the local copy is kept and the upload is "
                             f"retried at the next checkpoint (failure {sync.failures[exp]} in a row).")
                    free = shutil.disk_usage(exp_dir).free
                    size = ck.dir_size(os.path.join(exp_dir, "checkpoints", name))
                    if free < 3 * size:
                        raise RuntimeError(
                            "Central storage has been unreachable and the local disk is nearly full. Training is "
                            "stopped to protect the unsynced checkpoints. Fix the connection or the credentials, "
                            "then re-run the cell: it resumes from the local checkpoint.") from e

            def after_summary(self, exp_dir):
                last = None
                for _ in range(3):
                    try:
                        sync.sync_bert(exp, accepted, final=True)
                        return
                    except Exception as e:  # noqa: BLE001
                        last = e
                        time.sleep(5)
                sync.log(f"  WARNING: final upload failed ({type(last).__name__}: {last}). Re-run the same cell to "
                         f"retry: a finished experiment only uploads its results.")

        return _Hooks()

    # ------------------------------------------------------------------ results
    def pull_results(self, exp, best=False, export=False, export_v2=False):
        """Download config, logs and results (and optionally best/ or export/) for reporting/evaluation."""
        ldir = self.local(exp)
        os.makedirs(ldir, exist_ok=True)
        for f in ("config.json",):
            if self.store.exists(self.rel(exp, f)):
                self.store.download(self.rel(exp, f), os.path.join(ldir, f))
        subs = ["logs", "results"] + (["model"] if exp.startswith("BL_") else [])
        if export:
            subs.append("export")
        if export_v2:
            subs.append("export_v2")
        for d in subs:
            for p, e in self.store.walk_files(self.rel(exp, d)):
                lp = os.path.join(ldir, d, *p.split("/"))
                if os.path.isfile(lp) and os.path.getsize(lp) == e.size:
                    continue
                self.store.download(self.rel(exp, d, p), lp)
        if best:
            summ = read_json(os.path.join(ldir, "results", "training_summary.json"))
            self._pull_best(exp, summ["result"]["best_step"])
        return ldir

    def push_results(self, exp, export=False, model=False):
        n = self.push_files(exp, subdirs=("results",), files=())
        if model and os.path.isdir(self.local(exp, "model")):
            self.store.publish_dir(self.local(exp, "model"), self.rel(exp, "model"))
        if export and os.path.isdir(self.local(exp, "export")):
            self.store.publish_dir(self.local(exp, "export"), self.rel(exp, "export"),
                                   last=("mozhi_classifier.json", "mozhi_baseline.json"))
        return n

    # ------------------------------------------------------------------ archive (never delete)
    def archive(self, exp, archive_dir, reason):
        dst_parent = _join(self.remote_root, archive_dir)
        name = exp
        if self.store.exists(_join(dst_parent, name)):
            name = f"{exp}__{time.strftime('%Y%m%d_%H%M%S', time.gmtime())}"
        self.store.move(self.rel(exp), dst_parent, new_name=name)
        self.store.write_json(_join(dst_parent, name, "ARCHIVED.json"),
                              {"exp": exp, "reason": reason, "archived_utc": _utc(_now()),
                               "by_session": self.session})
        if os.path.isdir(self.local(exp)):
            shutil.rmtree(self.local(exp))
        self.log(f"archived {exp} -> {dst_parent}/{name} ({reason})")
        return _join(dst_parent, name)


# ====================================================================== training / evaluation wrappers
def _train_bert(sync, cfg, approved=False, takeover=False, log=print):
    """Run, resume or skip one IndicBERT experiment, keeping central storage up to date."""
    from . import bert
    exp = cfg.exp_id
    spec = {"kind": "bert", "resume_policy": cfg.resume_policy}
    st = sync.status(exp, spec)
    log(f"[{exp}] status on central storage: {st['state']} {('- ' + st['detail']) if st['detail'] else ''}")
    if st["state"] == "INVALID":
        raise RuntimeError(f"[{exp}] is INVALID ({st['detail']}). It is never resumed. To rerun it: approve, "
                           "then archive it in section 10.0 and run this cell again.")
    stored = sync.store.read_json(sync.rel(exp, "config.json"))
    if stored is None and os.path.isfile(sync.local(exp, "config.json")):
        stored = read_json(sync.local(exp, "config.json"))
    accepted = bert.accepted_hashes(cfg, stored)      # raises if the requested settings differ from the saved ones
    if st["state"] == "COMPLETED":
        sync.pull_results(exp)
        log(f"[{exp}] already completed: skipped (no retraining)")
        return read_json(sync.local(exp, "results", "training_summary.json"))
    lpath, _ = (ck.find_latest_valid(sync.local(exp, "checkpoints"), config_hash=accepted, log=lambda *_: None)
                if os.path.isdir(sync.local(exp, "checkpoints")) else (None, None))
    resumable = st["resume_from"] is not None or lpath is not None
    if st["state"] == "INTERRUPTED REFERENCE":
        raise bert.ResumeForbidden(f"[{exp}] {st['detail']}")
    if not resumable and not approved:
        what = "a restart (it was started before but has no valid checkpoint)" if stored else "a fresh start"
        raise NotApproved(f"[{exp}] needs {what}. Add '{exp}' to APPROVED in section 0 once it is approved.")
    sync.acquire_lease(exp, takeover=takeover)
    try:
        info = sync.prepare_bert(exp, accepted)
        if info["source"] == "none" and resumable:
            raise RuntimeError(f"[{exp}] a checkpoint was expected but none could be restored (all failed "
                               "verification). Nothing was started; check section 9b.")
        summary = bert.run_training(cfg, sync.local(exp), log=log, sync=sync.hooks(exp, accepted),
                                    platform=sync.platform)
        return summary
    except bert.SimulatedInterruption:
        sync.release_lease(exp)
        raise
    except BaseException:
        try:                                 # keep whatever is safely on disk; never fails the original error
            sync.sync_bert(exp, accepted, final=True)
        except Exception as e:  # noqa: BLE001
            log(f"  (upload after the error failed too: {type(e).__name__})")
        raise


def _finalize_bert(sync, exp, ds_validation, log=print):
    """Evaluate the best model on the full validation split (thresholds tuned there) and export it. Skipped if
    central storage already has both results."""
    from . import bert
    st = sync.status(exp)
    if st["finalized"]:
        log(f"[{exp}] already evaluated on validation and exported: skipped")
        sync.pull_results(exp)
        return read_json(sync.local(exp, "results", "validation_full_metrics.json"))
    if st["state"] != "COMPLETED":
        raise RuntimeError(f"[{exp}] cannot be finalized: {st['state']} ({st['detail']})")
    sync.pull_results(exp, best=True)
    d = sync.local(exp)
    r = bert.evaluate_split(d, ds_validation, "validation_full", tune=True, log=log)
    bert.export_model(d, r["tuned_thresholds"], r, log=log)
    sync.push_results(exp, export=True)
    log(f"[{exp}] validation results and export copied to {sync.store.describe()} (verified)")
    return r


def _run_baseline(sync, exp, train, val_dev, val_full, approved=False, log=print):
    """Train/evaluate/export a TF-IDF + LinearSVC baseline, or skip it if already done on central storage."""
    from . import baseline as mbase
    st = sync.status(exp, {"kind": "baseline"})
    log(f"[{exp}] status on central storage: {st['state']} - {st['detail']}")
    if st["state"] == "COMPLETED":
        sync.pull_results(exp)
        log(f"[{exp}] already completed: skipped (nothing recomputed)")
        return read_json(sync.local(exp, "results", "validation_full_metrics.json"))
    d = sync.local(exp)
    if st["state"] == "TRAINED":
        sync.pull_results(exp)                               # includes model/
    else:
        if not approved:
            raise NotApproved(f"[{exp}] needs a {'restart' if st['state'] == 'INCOMPLETE' else 'fresh start'}. "
                              f"Add '{exp}' to APPROVED in section 0 once it is approved.")
        if os.path.isdir(d):
            shutil.rmtree(d)
        mbase.run_baseline(exp, train, val_dev, d, log=log)
        sync.push_results(exp, model=True)
    r = mbase.evaluate_split(d, val_full, "validation_full", tune=True, log=log)
    mbase.export_baseline(d, r["tuned_thresholds"], r, log=log)
    sync.push_results(exp, export=True)
    log(f"[{exp}] results, model and export copied to {sync.store.describe()} (verified)")
    return r


V2_RESULT_FILES = ("validation_full_metrics_v2.json", "thresholds_v2.json", "validation_full_scores_v2.npz")


def _finalize_v2(sync, exp, ds_validation, log=print):
    """Threshold protocol v2 for one trained experiment (IndicBERT or baseline): score the saved model on the full
    validation split, tune thresholds there (never on test), export to export_v2/ and upload.
    No training or refitting. Earlier files (validation_full_metrics.json, export/, best/, checkpoints/) are never
    modified. Skipped if already done; if an earlier attempt stopped after uploading its v2 results, those results
    are reused, and only the export is redone."""
    from . import baseline as mbase
    from . import bert
    kind = "baseline" if exp.startswith("BL_") else "bert"
    if getattr(ds_validation, "name", "") != "validation_full":
        raise ValueError(f"[{exp}] the v2 protocol runs on the full validation split only")
    st = sync.status(exp, {"kind": kind})
    if st["finalized_v2"]:
        sync.pull_results(exp)
        log(f"[{exp}] threshold protocol v2 already done: skipped (nothing recomputed)")
        return read_json(sync.local(exp, "results", "validation_full_metrics_v2.json"))
    ok_state = ("COMPLETED", "TRAINED") if kind == "baseline" else ("COMPLETED",)
    if st["state"] not in ok_state:
        raise RuntimeError(f"[{exp}] cannot be evaluated: {st['state']} ({st['detail']}). Nothing is trained here.")
    sync.pull_results(exp, best=(kind == "bert"))          # baselines: results/ + model/
    d = sync.local(exp)
    remote_has = [f for f in V2_RESULT_FILES if sync.store.exists(sync.rel(exp, "results", f))]
    if remote_has and len(remote_has) == len(V2_RESULT_FILES):
        res = read_json(os.path.join(d, "results", V2_RESULT_FILES[0]))
        log(f"[{exp}] v2 results found on {sync.store.describe()}: reused; exporting with their thresholds")
        if kind == "bert":
            bert.export_model(d, res["final_thresholds"], {"at_tuned": res["crossfit_constrained"]}, log=log,
                              dst_name="export_v2", threshold_source=bert.THRESHOLD_SOURCE_V2,
                              extra={"threshold_protocol": res["protocol"], "false_alarm_limit": res["final_tuning"]})
        else:
            mbase.export_baseline(d, res["final_thresholds"], {"at_tuned": res["crossfit_constrained"]}, log=log,
                                  dst_name="export_v2", threshold_source=mbase.THRESHOLD_SOURCE_V2,
                                  extra={"threshold_protocol": res["protocol"],
                                         "false_alarm_limit": res["final_tuning"]})
    else:
        if remote_has:
            raise RuntimeError(f"[{exp}] central storage has only part of the v2 results ({remote_has}). Nothing "
                               f"was changed; check the folder before continuing.")
        for f in V2_RESULT_FILES:                           # stale local copies from an attempt that never uploaded
            p = os.path.join(d, "results", f)
            if os.path.exists(p):
                os.remove(p)
        res = (bert if kind == "bert" else mbase).evaluate_v2(d, ds_validation, log=log)
    for f in V2_RESULT_FILES:                               # new files only; v1 files are unchanged and skipped
        lp, rel = os.path.join(d, "results", f), sync.rel(exp, "results", f)
        if not sync.store.exists(rel):
            sync.store.upload(lp, rel)
    marker = "mozhi_baseline.json" if kind == "baseline" else "mozhi_classifier.json"
    sync.store.publish_dir(os.path.join(d, "export_v2"), sync.rel(exp, "export_v2"), last=(marker,))
    if not sync.finalized_v2(exp, kind):
        raise RuntimeError(f"[{exp}] upload of the v2 results could not be confirmed; re-run this cell")
    log(f"[{exp}] v2 results and export_v2/ copied to {sync.store.describe()} (verified)")
    return res


def _routed(fn):
    """Send the sync object's messages to the same log as the wrapper's (one ordered output)."""
    def wrapper(sync, *a, log=print, **kw):
        prev = sync.log
        sync.log = log
        try:
            return fn(sync, *a, log=log, **kw)
        finally:
            sync.log = prev
    wrapper.__name__ = fn.__name__.lstrip("_")
    wrapper.__doc__ = fn.__doc__
    return wrapper


train_bert = _routed(_train_bert)
finalize_bert = _routed(_finalize_bert)
run_baseline = _routed(_run_baseline)
finalize_v2 = _routed(_finalize_v2)
