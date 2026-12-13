"""Atomic, checksummed, resumable checkpoints.

Layout:
  <ckpt_root>/step_000000123/              a valid, complete checkpoint
      model.safetensors, optimizer.pt, scheduler.pt, scaler.pt, rng.pt, state.json
      COMPLETE.json                        written LAST: size and SHA-256 of every file, plus metadata
  <ckpt_root>/step_000000123.tmp/          an incomplete write; always ignored and later removed

A checkpoint is valid only when its folder has the final name, COMPLETE.json parses, and every listed file exists
with the recorded size and SHA-256 hash. The newest valid checkpoint (optionally also required to match the
training-config hash) is used; invalid ones are reported and skipped, falling back to the previous checkpoint.

Note: on a Google Drive mount, deleted files go to the Drive trash and still use quota until the trash is emptied.
"""

import hashlib
import json
import os
import re
import shutil
import time

STEP_RE = re.compile(r"^step_(\d{9})$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""):
            h.update(b)
    return h.hexdigest()


def hash_file(path):
    """(sha256, md5) in one pass. MD5 is what Google Drive reports, so copies on Drive can be checked remotely."""
    h, m = hashlib.sha256(), hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""):
            h.update(b)
            m.update(b)
    return h.hexdigest(), m.hexdigest()


def _hash_ok(meta_hash, accepted):
    """accepted: None (no check), one hash, or a collection of accepted hashes."""
    if accepted is None:
        return True
    if isinstance(accepted, str):
        return meta_hash == accepted
    return meta_hash in set(accepted)


def dir_size(path):
    return sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(path) for f in fs)


def _fsync_dir_files(path):
    for name in os.listdir(path):
        p = os.path.join(path, name)
        if os.path.isfile(p):
            try:
                with open(p, "rb+") as f:
                    os.fsync(f.fileno())
            except OSError:
                pass


def save_checkpoint(ckpt_root, step, writers, meta, keep_last=2, log=print, can_delete=None):
    """writers: {filename: callable(path)}. Return (final_path, info). Never overwrites a valid checkpoint.
    can_delete(name) -> bool, if given, protects old checkpoints from pruning (e.g. until verified on Drive)."""
    os.makedirs(ckpt_root, exist_ok=True)
    final = os.path.join(ckpt_root, f"step_{step:09d}")
    if os.path.isdir(final) and validate_checkpoint(final, verify_hash=False)[0]:
        return final, {"skipped": "already exists"}
    t0 = time.time()
    tmp = final + ".tmp"
    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    if os.path.exists(final):                      # an invalid leftover with the final name
        shutil.rmtree(final)
    os.makedirs(tmp)
    for name, write in writers.items():
        write(os.path.join(tmp, name))
    _fsync_dir_files(tmp)
    manifest = {}
    for name in writers:
        sha, md5 = hash_file(os.path.join(tmp, name))
        manifest[name] = {"size": os.path.getsize(os.path.join(tmp, name)), "sha256": sha, "md5": md5}
    complete = dict(meta, step=step, files=manifest, saved_at=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(os.path.join(tmp, "COMPLETE.json.tmp"), "w", encoding="utf-8") as f:
        json.dump(complete, f, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(os.path.join(tmp, "COMPLETE.json.tmp"), os.path.join(tmp, "COMPLETE.json"))
    os.rename(tmp, final)
    size = dir_size(final)
    removed = prune(ckpt_root, keep_last, log=log, can_delete=can_delete)
    info = {"path": final, "size_bytes": size, "seconds": round(time.time() - t0, 2), "removed": removed}
    return final, info


def validate_checkpoint(path, verify_hash=True, config_hash=None):
    """Return (ok, reason, meta)."""
    name = os.path.basename(path.rstrip("/\\"))
    if not STEP_RE.match(name):
        return False, "not a final checkpoint name", None
    cpath = os.path.join(path, "COMPLETE.json")
    if not os.path.isfile(cpath):
        return False, "missing COMPLETE.json (incomplete write)", None
    try:
        with open(cpath, encoding="utf-8") as f:
            meta = json.load(f)
    except Exception as e:  # noqa: BLE001
        return False, f"unreadable COMPLETE.json ({type(e).__name__})", None
    if meta.get("step") != int(STEP_RE.match(name).group(1)):
        return False, "step mismatch", meta
    if not _hash_ok(meta.get("config_hash"), config_hash):
        return False, f"config hash {meta.get('config_hash')} is not the current configuration's", meta
    for fn, rec in meta.get("files", {}).items():
        p = os.path.join(path, fn)
        if not os.path.isfile(p):
            return False, f"missing file {fn}", meta
        if os.path.getsize(p) != rec["size"]:
            return False, f"size mismatch {fn}", meta
        if verify_hash and sha256_file(p) != rec["sha256"]:
            return False, f"checksum mismatch {fn}", meta
    return True, "ok", meta


def list_checkpoints(ckpt_root):
    """All entries that look like checkpoints (valid or not), newest step first."""
    if not os.path.isdir(ckpt_root):
        return []
    out = []
    for name in os.listdir(ckpt_root):
        m = re.match(r"^step_(\d{9})(\.tmp)?$", name)
        if m:
            out.append((int(m.group(1)), name, os.path.join(ckpt_root, name)))
    return sorted(out, key=lambda x: (-x[0], x[1]))


def find_latest_valid(ckpt_root, config_hash=None, log=print):
    """Newest valid checkpoint (full checksum verification), with fallback to older ones."""
    for step, name, path in list_checkpoints(ckpt_root):
        if name.endswith(".tmp"):
            log(f"  skip {name}: incomplete write (.tmp)")
            continue
        ok, reason, meta = validate_checkpoint(path, verify_hash=True, config_hash=config_hash)
        if ok:
            log(f"  latest valid checkpoint: {name}")
            return path, meta
        log(f"  skip {name}: {reason}")
    return None, None


def prune(ckpt_root, keep_last, log=print, can_delete=None):
    """Keep the newest `keep_last` valid checkpoints; remove older valid ones and stale .tmp folders.
    A valid checkpoint for which can_delete(name) is False is kept (e.g. not yet verified on Google Drive)."""
    removed, valid_seen, kept_unsynced = [], 0, []
    for step, name, path in list_checkpoints(ckpt_root):
        if name.endswith(".tmp"):
            shutil.rmtree(path, ignore_errors=True)
            removed.append(name)
            continue
        if validate_checkpoint(path, verify_hash=False)[0]:
            valid_seen += 1
            if valid_seen > keep_last:
                if can_delete is not None and not can_delete(name):
                    kept_unsynced.append(name)
                    continue
                shutil.rmtree(path, ignore_errors=True)
                removed.append(name)
        else:
            # Invalid final-named folders are left in place unless a newer valid one exists (kept for inspection)
            if valid_seen >= 1:
                shutil.rmtree(path, ignore_errors=True)
                removed.append(name)
    if removed:
        log(f"  pruned old/incomplete checkpoints: {removed}")
    if kept_unsynced:
        log(f"  kept (not yet verified on central storage): {kept_unsynced}")
    return removed


def atomic_replace_dir(src_tmp, dst):
    """Publish a fully written folder: dst -> dst.old, src_tmp -> dst, then remove dst.old."""
    old = dst + ".old"
    if os.path.exists(old):
        shutil.rmtree(old)
    if os.path.exists(dst):
        os.rename(dst, old)
    os.rename(src_tmp, dst)
    if os.path.exists(old):
        shutil.rmtree(old, ignore_errors=True)
