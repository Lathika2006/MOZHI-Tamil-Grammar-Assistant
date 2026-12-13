"""Resumable, checkpointed LLM runs.

A RUN is one (phase, stage, model, condition, R, ...) configuration over a fixed list of inputs; its fingerprint
covers everything that can change a generated answer. Inputs are processed in fixed shards (sorted input IDs):

  MyDrive/MOZHI/llm/runs/<phase>/<run_id>/run.json                 configuration + first hardware signature
                                          progress.json            finished shards with size / MD5 / SHA-256
                                          shard_003.jsonl           one record per input (complete shard)
                                          shard_004.partial.jsonl   finished inputs of the shard in progress
  MyDrive/MOZHI/llm/manifests/run_<run_id>.json                    written last, when every shard is done

Every finished chunk of inputs is uploaded (verified) as the shard's partial file, so a disconnect loses at most
one chunk. On resume, verified shards and partial records are re-used; only missing inputs are generated, the
model is not even loaded when nothing is missing, and an input is never generated twice. A run resumed on a
different GPU or software stack stops unless APPROVE_MIXED_HARDWARE is set; the difference is then recorded per
shard and reported (results are never silently combined).
"""
from __future__ import annotations

import json
import os
import time

from . import backends as B
from . import config as C


def run_id(spec: dict) -> tuple:
    fp = C.fingerprint(spec)[:12]
    name = "_".join(str(spec.get(k)) for k in ("stage", "model", "condition") if spec.get(k)) + \
        (f"_R{spec['r']}" if spec.get("r") else "")
    return f"{name}_{fp}", fp


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                break                       # a truncated last line of an interrupted write
    return out


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(path + ".tmp", path)
    return path


class Runner:
    def __init__(self, ctx):
        self.ctx = ctx

    def run(self, spec: dict, inputs: list, work, chunk: int | None = None, needs_model: str | None = None,
            label: str = "") -> dict:
        """work(input_list) -> [record with 'input_id'] (it may load a model lazily). Returns
        {'records': {input_id: record}, 'run_id', 'status', 'summary'}."""
        ctx = self.ctx
        ids = sorted(x["input_id"] for x in inputs)
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate input IDs in a run")
        spec = dict(spec, input_ids=C.fingerprint(ids)[:16], n_inputs=len(ids))
        rid, fp = run_id(spec)
        phase = spec["phase"]
        rel = f"{C.DRIVE['runs']}/{phase}/{rid}"
        ldir = ctx.p("runs", phase, rid)
        os.makedirs(ldir, exist_ok=True)
        stage = f"run_{rid}"
        by_id = {x["input_id"]: x for x in inputs}
        shards = [ids[i:i + C.SHARD_SIZE] for i in range(0, len(ids), C.SHARD_SIZE)]
        tag = label or rid

        ok, why = ctx.stages.check(stage, fp)
        if ok:
            ctx.stages.restore(stage, fp, ldir)
            recs = {}
            for k in range(len(shards)):
                for r in read_jsonl(os.path.join(ldir, f"shard_{k:03d}.jsonl")):
                    recs[r["input_id"]] = r
            if set(recs) != set(ids):
                raise A_Incomplete(f"{rid}: restored records do not match the input list")
            man = ctx.stages.remote_manifest(stage)
            ctx.log(f"[{tag}] complete on Drive: {len(recs)} records re-used, nothing generated")
            return {"records": recs, "run_id": rid, "fingerprint": fp, "status": "reused",
                    "summary": man.get("summary", {})}

        sig = B.hardware_signature(ctx.platform)
        remote_run = ctx.store.read_json(f"{rel}/run.json")
        if remote_run is None:
            remote_run = {"run_id": rid, "fingerprint": fp, "spec": spec, "hardware": sig,
                          "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "session": ctx.session}
            ctx.store.write_json(f"{rel}/run.json", remote_run)
        elif remote_run.get("fingerprint") != fp:
            raise RuntimeError(f"{rel}/run.json belongs to another configuration")
        diff = B.signature_diff(remote_run["hardware"], sig)
        if diff and not ctx.approvals.mixed_hardware:
            raise B.GateClosed(f"[{tag}] this run was started on different hardware/software {diff}. Resume on the "
                               "same setup, or set APPROVE_MIXED_HARDWARE = True to continue (the difference is "
                               "recorded per shard and reported).")
        progress = ctx.store.read_json(f"{rel}/progress.json") or {"run_id": rid, "fingerprint": fp, "shards": {}}

        recs, generated, reused = {}, 0, 0
        t_run = time.time()
        for k, sh in enumerate(shards):
            name = f"shard_{k:03d}.jsonl"
            lp = os.path.join(ldir, name)
            prec = progress["shards"].get(name)
            if prec and ctx.store.md5(f"{rel}/{name}") == prec["md5"]:
                if not (os.path.exists(lp) and C.md5_file(lp) == prec["md5"]):
                    ctx.store.download(f"{rel}/{name}", lp)
                rows = read_jsonl(lp)
                if sorted(r["input_id"] for r in rows) != sh or any(r.get("run_fp") != fp for r in rows):
                    raise RuntimeError(f"{rel}/{name} does not match its shard")
                recs.update({r["input_id"]: r for r in rows})
                reused += len(rows)
                continue
            done = {}
            if os.path.exists(lp):                                   # complete locally, upload had failed
                done = {r["input_id"]: r for r in read_jsonl(lp) if r.get("run_fp") == fp}
            ppath, prel = lp.replace(".jsonl", ".partial.jsonl"), f"{rel}/{name.replace('.jsonl', '.partial.jsonl')}"
            if len(done) < len(sh):
                if ctx.store.stat(prel) is not None:
                    ctx.store.download(prel, ppath + ".remote")
                    done.update({r["input_id"]: r for r in read_jsonl(ppath + ".remote") if r.get("run_fp") == fp})
                if os.path.exists(ppath):
                    done.update({r["input_id"]: r for r in read_jsonl(ppath) if r.get("run_fp") == fp})
                done = {i: r for i, r in done.items() if i in sh}
                reused += len(done)
            todo = [i for i in sh if i not in done]
            step = chunk or C.SHARD_SIZE
            for j in range(0, len(todo), step):
                part = todo[j:j + step]
                if ctx.lease:
                    ctx.lease.heartbeat()
                t0 = time.time()
                out = work([by_id[i] for i in part])
                got = {r["input_id"]: r for r in out}
                if set(got) != set(part):
                    raise RuntimeError(f"[{tag}] work returned {sorted(got)[:3]}... for {part[:3]}...")
                for r in got.values():
                    r.update(run_fp=fp, run_id=rid, hardware=sig.get("gpu"), platform=ctx.platform)
                done.update(got)
                generated += len(part)
                write_jsonl(ppath, [done[i] for i in sh if i in done])
                ctx.store.upload(ppath, prel, skip_if_same=False)
                ctx.log(f"[{tag}] shard {k + 1}/{len(shards)}: {len(done)}/{len(sh)} inputs "
                        f"({time.time() - t0:.1f}s for {len(part)}; checkpoint uploaded)")
            write_jsonl(lp, [done[i] for i in sh])
            ctx.store.upload(lp, f"{rel}/{name}", skip_if_same=False)
            progress["shards"][name] = {"md5": C.md5_file(lp), "sha256": C.sha256_file(lp), "size": os.path.getsize(lp),
                                        "n": len(sh), "hardware": sig, "platform": ctx.platform,
                                        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            ctx.store.write_json(f"{rel}/progress.json", progress)
            if ctx.store.stat(prel) is not None:
                ctx.store.trash(prel)
            for p in (ppath, ppath + ".remote"):
                if os.path.exists(p):
                    os.remove(p)
            recs.update(done)
        if sorted(recs) != ids:
            raise RuntimeError(f"[{tag}] records do not cover the inputs exactly once")
        hw = {json.dumps({k: v["hardware"].get(k) for k in B.SIGNATURE_KEYS}, sort_keys=True)
              for v in list(progress["shards"].values()) + [{"hardware": remote_run["hardware"]}]}
        summary = {"n": len(recs), "generated_this_session": generated, "reused_records": reused,
                   "hardware_mixed": len(hw) > 1, "hardware": [json.loads(h) for h in sorted(hw)],
                   "platforms": sorted({v["platform"] for v in progress["shards"].values()}),
                   "session_seconds": round(time.time() - t_run, 1)}
        write_jsonl_run = os.path.join(ldir, "run.json")
        with open(write_jsonl_run, "w", encoding="utf-8") as f:
            json.dump(remote_run | {"summary": summary}, f, ensure_ascii=False, indent=1)
        files = {f"{rel}/shard_{k:03d}.jsonl": os.path.join(ldir, f"shard_{k:03d}.jsonl") for k in range(len(shards))}
        files[f"{rel}/run_final.json"] = write_jsonl_run
        ctx.stages.publish(stage, fp, files, summary=summary | {"spec": spec})
        if summary["hardware_mixed"]:
            ctx.log(f"[{tag}] NOTE: shards were generated on different hardware/software: {summary['hardware']}")
        return {"records": recs, "run_id": rid, "fingerprint": fp, "status": "computed", "summary": summary}


class A_Incomplete(RuntimeError):
    pass
