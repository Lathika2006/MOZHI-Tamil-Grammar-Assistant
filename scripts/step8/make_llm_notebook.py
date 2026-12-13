"""Generate llm.ipynb (MOZHI Phase 8: LLM correction and explanation) from the cell definitions below.

    python scripts/step8/make_llm_notebook.py            -> writes ./llm.ipynb (refuses to overwrite without --force)
"""
import json
import os
import sys

CELLS = []


def md(cid, text):
    CELLS.append({"cell_type": "markdown", "id": cid, "metadata": {}, "source": text.strip("\n")})


def code(cid, text):
    CELLS.append({"cell_type": "code", "id": cid, "metadata": {}, "execution_count": None, "outputs": [],
                  "source": text.strip("\n")})


md("l8-00", r"""
# MOZHI — Phase 8: LLM grammar correction and grounded explanation

This notebook adds the LLM layer on top of the **frozen** Phase 6 classifier and the **frozen** Phase 7 retrieval:

```
sentence → classifier (M1_100k, export_v2, frozen thresholds) → frozen RAG (E5-base, label-boosted, K = 10)
         → LLM Stage A: correction (JSON) → deterministic validation
         → LLM Stage B: one Tamil explanation per verified error, citing a retrieved rule
         → validation of the citation → final JSON (rule text and source copied from the KB, never from the LLM)
```

- **Candidates:** Qwen2.5-3B-Instruct, Qwen2.5-7B-Instruct, Qwen3-8B (non-thinking mode). Official AWQ 4-bit checkpoints, pinned revisions, no fine-tuning.
- **Experiments:** a model pilot on development inputs (§12) and model selection (§13), then the development ablations (§14): conditions B1–B5, 3 / 5 / 10 rules per prompt, and the single-call design. §15 freezes the configuration. The held-out final evaluation (§16) runs **once**.
- **Not here:** LangGraph, the API backend and the frontend. The functions in `mozhi_llm/nodes.py` are already shaped as graph nodes.

**Run order.** Run the cells in order from §1. After a disconnect, reconnect and run again from §1. Finished stages and finished parts of runs (query-level checkpoints) are re-used from Drive after verification, so nothing is generated twice.

| Gate (set in §1) | Opens | GPU |
|---|---|---|
| `APPROVE_MODEL_DOWNLOADS` | tokenizers, E5-base and the LLM weights, downloaded to **this runtime's disk only** | – |
| `APPROVE_EVAL_SET` | §7 freezes the Phase 8 evaluation set (after you check `review_new_inputs.csv`) | – |
| `APPROVE_GPU_SMOKE` | §11 smoke test: about 20 generations per model, plus measurements | yes |
| `APPROVE_PILOT` | §12 all development inputs × 3 models (B4, R = 5) | yes |
| `APPROVE_DEV_ABLATIONS` | §14 B1–B5, R ∈ {3, 10}, single-call (selected model, development inputs) | yes |
| `APPROVE_FINAL_EVALUATION` | §16 held-out final evaluation, **once**, frozen configuration | yes |
| `APPROVE_AI_JUDGE` | §18b AI-assisted rubric scoring by a different open model (reported as AI, not human) | yes |
| `APPROVE_REBUILD` | replace an artifact whose fingerprint changed (e.g. a different frozen configuration) | – |
| `APPROVE_MIXED_HARDWARE` | continue an unfinished run on a different GPU / software stack (recorded in the run) | – |
| `APPROVE_LEASE_TAKEOVER` | take over the Drive lease from a dead session | – |

**Hardware.** Use a **Kaggle T4** (one GPU is used) or a **Colab T4**. vLLM's AWQ kernels need compute capability 7.5 or higher, so a **P100 does not work** with `BACKEND = "vllm"`. On a P100, use `BACKEND = "hf"` (transformers + bitsandbytes 4-bit, much slower). Results from the two backends are never combined. §1–§10 run on CPU.

**Where things live**

| What | Location |
|---|---|
| LLM weights, E5-base, ChromaDB copy, temporary files | runtime-local disk (`/kaggle/tmp/mozhi_llm`, `/tmp/mozhi_llm` or `/content/mozhi_llm`); never Drive, never the laptop |
| Runs, checkpoints, manifests, reports | `MyDrive/MOZHI/llm/` |
| Evaluation inputs and word list | `MyDrive/MOZHI/data/llm_eval/v1/` |
| Phase 7 artifacts (read-only) | `MyDrive/MOZHI/rag/` — this notebook never writes there |
""")

md("l8-01", r"""
## 1. Configuration and approvals
Edit **only** this cell. Every approval starts as `False`. After changing a value, re-run this cell and then the section you need. The `run()` helper re-reads the approvals on every call.
""")
code("l8-02", r"""
# §1 Configuration and approvals (gates). No GPU inference happens while the GPU gates are False.
APPROVE_MODEL_DOWNLOADS = False    # tokenizers (MBs), E5-base (≈1.1 GB), LLM weights (2.7-6.1 GB each), runtime disk only
APPROVE_EVAL_SET = False           # review_new_inputs.csv checked -> §7 freezes the evaluation set
APPROVE_GPU_SMOKE = False          # §11 smoke test (first real GPU inference)
APPROVE_PILOT = False              # §12 model pilot, development inputs
APPROVE_DEV_ABLATIONS = False      # §14 development ablations
APPROVE_FINAL_EVALUATION = False   # §16 held-out final evaluation, ONCE
APPROVE_AI_JUDGE = False           # §18b AI-assisted rubric scoring
APPROVE_REBUILD = False            # replace an artifact whose fingerprint changed
APPROVE_MIXED_HARDWARE = False     # resume an unfinished run on different hardware / software (documented in the run)
APPROVE_LEASE_TAKEOVER = False     # another session holds the lease but is known to be dead
RUN_DEMO = False                   # §20: a few interactive sentences with the frozen configuration (small GPU use)

BACKEND = "vllm"                   # "vllm" (AWQ, T4 or newer) | "hf" (transformers + bitsandbytes 4-bit; P100 fallback)
CANDIDATES = ["qwen25_3b", "qwen25_7b", "qwen3_8b"]   # order of §11-12 (smallest first); all three are compared
DEVICE = None                      # CPU parts (classifier, E5 query embeddings): None -> CPU
EXPECTED_RAG_FINAL_CONFIG = "9e6290a4d74595ba"        # frozen Phase 7 configuration (rag/eval/final_config.json)
EXPECTED_MOZHI_LLM, EXPECTED_MOZHI_RAG, EXPECTED_MOZHI6 = "8.0.0", "7.0.1", "6.3.0"
print("approvals:", {k: v for k, v in globals().items() if k.startswith("APPROVE_")}, "| backend", BACKEND)
""")

md("l8-03", r"""
## 2. Dependencies
- Always: `chromadb==1.5.9` (to open the frozen Phase 7 collection) and `psutil`.
- `BACKEND = "vllm"`: `vllm==0.18.1`.
  - It supports Python 3.10–3.13 (Kaggle 3.13, Colab 3.12).
  - On a T4 it runs the V1 engine with Triton attention in float16.
  - AWQ works from compute capability 7.5, and JSON output is enforced through structured outputs (xgrammar).
  - It installs `torch==2.10.0` and `transformers<5`. If that changes the preinstalled versions, the cell asks for **one restart**: restart, then run again from §1, and the check passes without reinstalling.
- `BACKEND = "hf"`: `bitsandbytes` and `accelerate`.

Every version (Python, torch, CUDA, vLLM, transformers, xgrammar, Triton) is recorded with each run. Runs are never mixed across software versions without `APPROVE_MIXED_HARDWARE`.
""")
code("l8-04", r"""
# §2 Dependencies.
import importlib, importlib.metadata as _md, subprocess, sys
def _v(p):
    try:
        return _md.version(p)
    except _md.PackageNotFoundError:
        return None
VLLM_PIN = "0.18.1"                                   # = mozhi_llm.config.VLLM_VERSION (checked again when a model loads)
if BACKEND == "vllm" and not ((3, 10) <= sys.version_info[:2] <= (3, 13)):
    raise RuntimeError(f"Python {sys.version.split()[0]}: vllm=={VLLM_PIN} supports Python 3.10-3.13")
PINS = {"chromadb": "1.5.9", "psutil": None}
PINS.update({"vllm": VLLM_PIN} if BACKEND == "vllm" else {"bitsandbytes": None, "accelerate": None})
_watch = ("torch", "transformers", "tokenizers", "numpy", "huggingface_hub", "protobuf", "triton")
_before = {p: _v(p) for p in _watch}
_need = [f"{p}=={v}" if v else p for p, v in PINS.items() if _v(p) is None or (v and _v(p) != v)]
if _need:
    print(f"Python {sys.version.split()[0]} | installing: {_need} (several minutes for vllm)")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *_need])
_changed = {p: (_before[p], _v(p)) for p in _watch if _before[p] != _v(p)}
if _changed:
    print("RESTART NEEDED: preinstalled packages changed", _changed, "\n-> Restart the runtime (Kaggle: Run > Restart & "
          "clear outputs; Colab: Runtime > Restart session), then run again from §1. This happens once per runtime.")
else:
    VERSIONS = {"python": sys.version.split()[0]} | {p: _v(p) for p in _watch + tuple(PINS) + ("xgrammar",)}
    print("versions:", VERSIONS)
""")

md("l8-05", r"""
## 3. Runtime and GPU
Detects Kaggle, Colab or local and picks the runtime-local working folder (never inside OneDrive). It also reports the GPU, its compute capability and memory, RAM, and free disk.
""")
code("l8-06", r"""
# §3 Runtime: platform, GPU, RAM, disk, local working folder.
import os, json, time, shutil, gc, hashlib, importlib.util
def _detect_platform():
    env = os.environ
    if env.get("KAGGLE_KERNEL_RUN_TYPE") or env.get("KAGGLE_URL_BASE") or os.path.isdir("/kaggle/working"):
        return "kaggle"
    if env.get("COLAB_RELEASE_TAG") or env.get("COLAB_GPU") is not None or importlib.util.find_spec("google.colab"):
        return "colab"
    return "local"
PLATFORM = _detect_platform()
def _local_root():
    if os.environ.get("MOZHI_LLM_LOCAL"):
        return os.environ["MOZHI_LLM_LOCAL"]
    if PLATFORM == "kaggle":
        for c in ("/kaggle/tmp/mozhi_llm", "/tmp/mozhi_llm", "/kaggle/working/mozhi_llm"):
            try:
                os.makedirs(c, exist_ok=True)
                return c
            except OSError:
                pass
    return "/content/mozhi_llm" if PLATFORM == "colab" else os.path.join(os.path.expanduser("~"), "mozhi_local_llm")
LOCAL_ROOT = _local_root()
if "onedrive" in os.path.abspath(LOCAL_ROOT).lower():
    raise RuntimeError(f"{LOCAL_ROOT} is inside OneDrive: set MOZHI_LLM_LOCAL to a folder outside it")
os.makedirs(LOCAL_ROOT, exist_ok=True)
os.environ["HF_HOME"] = os.path.join(LOCAL_ROOT, "hf_home")          # every Hugging Face download stays on this disk
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("VLLM_NO_USAGE_STATS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch, psutil
GPU = None
if torch.cuda.is_available():
    _p = torch.cuda.get_device_properties(0)
    GPU = {"name": _p.name, "cc": f"{_p.major}.{_p.minor}", "memory_gb": round(_p.total_memory / 2**30, 1),
           "count": torch.cuda.device_count()}
print(f"platform {PLATFORM} | GPU {GPU} | RAM {psutil.virtual_memory().total / 2**30:.1f} GB "
      f"(available {psutil.virtual_memory().available / 2**30:.1f}) | {LOCAL_ROOT}: "
      f"{shutil.disk_usage(LOCAL_ROOT).free / 1e9:.0f} GB free")
if GPU and BACKEND == "vllm" and tuple(map(int, GPU["cc"].split("."))) < (7, 5):
    print(f"WARNING: {GPU['name']} (compute capability {GPU['cc']}) cannot run vLLM AWQ. Switch to a T4, or set "
          "BACKEND = 'hf' in §1 (slower; its results form a separate series).")
if not GPU:
    print("no GPU: §1-§10 and §13, §15, §17-§19, §21 work on CPU; §11, §12, §14, §16, §18b, §20 need a GPU")
if shutil.disk_usage(LOCAL_ROOT).free < 15e9:
    print("WARNING: less than 15 GB free; one AWQ model needs up to 6.1 GB (16.4 GB for the 'hf' backend)")
""")

md("l8-07", r"""
## 4. Google Drive, code and session lease
Connection, as in `model.ipynb` and `rag.ipynb`:
- **Colab:** mounts Drive.
- **Kaggle:** reads the Kaggle Secret `MOZHI_GDRIVE_TOKEN`, or asks for it in a hidden prompt. The token stays in memory only.
- **Local:** set `MOZHI_PROJECT` and `MOZHI_DRIVE_ROOT` first.

Code is copied from:
- `MyDrive/MOZHI/code/step6/mozhi6` (6.3.0)
- `code/step7/mozhi_rag` (7.0.1)
- `code/step8/mozhi_llm` (8.0.0)

A lease, `llm/RUNNING.json`, stops two runtimes writing Phase 8 results at the same time. It expires 45 minutes after the last heartbeat. Phase 7 artifacts are opened **read-only**: the code refuses any write under `rag/`.
""")
code("l8-08", r"""
# §4 Central storage, code, session lease. Re-run after every reconnect.
import sys
CODE_LOCAL = os.path.join(LOCAL_ROOT, "code")
_CODE = {"mozhi6": ("code", "step6", "mozhi6"), "mozhi_rag": ("code", "step7", "mozhi_rag"),
         "mozhi_llm": ("code", "step8", "mozhi_llm")}
for _pkg in _CODE:
    shutil.rmtree(os.path.join(CODE_LOCAL, _pkg), ignore_errors=True)
    os.makedirs(os.path.join(CODE_LOCAL, _pkg))
_svc = None
if PLATFORM == "colab":
    if not os.path.isdir("/content/drive/MyDrive"):
        try:
            from google.colab import drive
            drive.mount("/content/drive")
        except Exception as e:
            print("drive.mount failed:", type(e).__name__, e,
                  "\nUse the VS Code command palette: 'Colab: Mount Google Drive to Server', then re-run this cell.")
            raise
    DRIVE_MOZHI = "/content/drive/MyDrive/MOZHI"
    for _pkg, _parts in _CODE.items():
        _src = os.path.join(DRIVE_MOZHI, *_parts)
        for f in os.listdir(_src):
            if f.endswith(".py"):
                shutil.copy2(os.path.join(_src, f), os.path.join(CODE_LOCAL, _pkg, f))
elif PLATFORM == "kaggle":
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    def _drive_token():
        try:
            from kaggle_secrets import UserSecretsClient
            v = UserSecretsClient().get_secret("MOZHI_GDRIVE_TOKEN")
            if v:
                print("Drive token: Kaggle Secret MOZHI_GDRIVE_TOKEN")
                return v
        except Exception as e:
            print(f"Kaggle Secret not readable here ({type(e).__name__}); asking for the token instead")
        import getpass
        return getpass.getpass("Paste the MOZHI Drive token (one line; input hidden), then press Enter: ")
    _creds = Credentials.from_authorized_user_info(json.loads(_drive_token()),
                                                   scopes=["https://www.googleapis.com/auth/drive"])
    try:
        _creds.refresh(Request())
    except Exception:
        raise RuntimeError("Google rejected the Drive token (expired or revoked). Create a new one with "
                           "scripts/step6/drive_auth_local.py and update the Kaggle Secret.") from None
    _svc = build("drive", "v3", credentials=_creds, cache_discovery=False)
    def _fetch_code(svc, parts, dest):
        fid = "root"
        for name in ("MOZHI",) + parts:
            r = svc.files().list(q=f"'{fid}' in parents and name = '{name}' and trashed = false and "
                                   "mimeType = 'application/vnd.google-apps.folder'", fields="files(id)").execute()
            if len(r["files"]) != 1:
                raise RuntimeError(f"MyDrive/MOZHI/.../{name}: expected 1 folder, found {len(r['files'])}")
            fid = r["files"][0]["id"]
        for f in svc.files().list(q=f"'{fid}' in parents and trashed = false", pageSize=1000,
                                  fields="files(id,name,md5Checksum)").execute()["files"]:
            if f["name"].endswith(".py"):
                data = svc.files().get_media(fileId=f["id"]).execute()
                if hashlib.md5(data).hexdigest() != f["md5Checksum"]:
                    raise RuntimeError(f"download of {f['name']} failed verification")
                with open(os.path.join(dest, f["name"]), "wb") as fh:
                    fh.write(data)
    for _pkg, _parts in _CODE.items():
        _fetch_code(_svc, _parts, os.path.join(CODE_LOCAL, _pkg))
else:
    _proj = os.environ.get("MOZHI_PROJECT")
    DRIVE_MOZHI = os.environ.get("MOZHI_DRIVE_ROOT")
    if not (_proj and DRIVE_MOZHI):
        raise RuntimeError("local run: set MOZHI_PROJECT (project folder) and MOZHI_DRIVE_ROOT (a MOZHI folder)")
    for _pkg, _sub in (("mozhi6", ("scripts", "step6", "mozhi6")), ("mozhi_rag", ("scripts", "step7", "mozhi_rag")),
                       ("mozhi_llm", ("scripts", "step8", "mozhi_llm"))):
        _src = os.path.join(_proj, *_sub)
        for f in os.listdir(_src):
            if f.endswith(".py"):
                shutil.copy2(os.path.join(_src, f), os.path.join(CODE_LOCAL, _pkg, f))

if CODE_LOCAL not in sys.path:
    sys.path.insert(0, CODE_LOCAL)
for m in [m for m in sys.modules if m.split(".")[0] in _CODE]:
    del sys.modules[m]                                   # pick up re-uploaded code without a restart
import mozhi6, mozhi_rag, mozhi_llm
from mozhi6 import store as mstore, runtime as mrt
from mozhi_rag import embeddings as EM
from mozhi_llm import config as C, pipeline as P, artifacts as A, backends as B, nodes as N, budget as BU
for _m, _want in ((mozhi6, EXPECTED_MOZHI6), (mozhi_rag, EXPECTED_MOZHI_RAG), (mozhi_llm, EXPECTED_MOZHI_LLM)):
    assert _m.__version__ == _want, f"{_m.__name__} {_m.__version__} on Drive: upload {_want}"
if BACKEND not in ("vllm", "hf"):
    raise ValueError("BACKEND must be 'vllm' or 'hf'")

STORE = (mstore.DriveStore(_svc, root="MOZHI") if PLATFORM == "kaggle" else
         mstore.LocalStore(DRIVE_MOZHI, label=f"MOZHI folder ({DRIVE_MOZHI})"))
SESSION = mrt.session_id(PLATFORM)
_t = f"{C.DRIVE['llm']}/_selftest/write_test_{SESSION}.json"
STORE.write_json(_t, {"session": SESSION, "time": time.time()})
assert STORE.read_json(_t)["session"] == SESSION
STORE.trash(_t)
LEASE = A.LLMLease(STORE, PLATFORM, SESSION).acquire(takeover=APPROVE_LEASE_TAKEOVER)

def _approvals():
    return C.Approvals(download_models=APPROVE_MODEL_DOWNLOADS, eval_set=APPROVE_EVAL_SET, gpu_smoke=APPROVE_GPU_SMOKE,
                       pilot=APPROVE_PILOT, dev_ablations=APPROVE_DEV_ABLATIONS,
                       final_evaluation=APPROVE_FINAL_EVALUATION, ai_judge=APPROVE_AI_JUDGE, rebuild=APPROVE_REBUILD,
                       mixed_hardware=APPROVE_MIXED_HARDWARE, takeover_lease=APPROVE_LEASE_TAKEOVER)
CTX = P.Ctx(platform=PLATFORM, store=STORE, local=LOCAL_ROOT, session=SESSION, approvals=_approvals(), lease=LEASE,
            backend_name=BACKEND, candidates=list(CANDIDATES), expected_rag_fp=EXPECTED_RAG_FINAL_CONFIG, device=DEVICE)

def run(label, fn, *a, **kw):
    # One stage: approvals re-read from §1; a closed gate prints its message instead of failing; other errors propagate.
    CTX.approvals = _approvals()
    t0 = time.time()
    try:
        out = fn(*a, **kw)
    except P.GateClosed as e:
        print(f"GATE CLOSED [{label}]: {e}")
        return None
    LEASE.heartbeat()
    print(f"[{label}] done in {time.time() - t0:.1f}s | process RSS {EM.rss_mb()} MB | GPU {B.gpu_memory()}")
    return out

print(f"central storage: {STORE.describe()} (write/read test OK) | session {SESSION}")
print(f"mozhi6 {mozhi6.__version__}, mozhi_rag {mozhi_rag.__version__}, mozhi_llm {mozhi_llm.__version__} | "
      f"local folder {LOCAL_ROOT} | lease acquired | hardware {B.hardware_signature(PLATFORM)}")
""")

md("l8-09", r"""
## 5. Status
Lists the Phase 8 stages already finished on Drive and the inputs this notebook needs. It changes nothing.
""")
code("l8-10", r"""
# §5 What is already on Drive (read-only overview).
_rows = []
for e in STORE.listdir(C.DRIVE["manifests"]):
    m = STORE.read_json(f"{C.DRIVE['manifests']}/{e.name}") or {}
    _rows.append((e.name[:-5], m.get("status"), str(m.get("fingerprint"))[:16], m.get("created_utc"), len(m.get("files", {}))))
print(f"{len(_rows)} finished Phase 8 stages on Drive" + (":" if _rows else " (fresh start)"))
for r in sorted(_rows):
    print(f"   {r[0]:40s} {str(r[1]):9s} fp {r[2]:16s} {r[3]}  {r[4]} files")
from mozhi_rag import config as RC
for rel in ([f"{C.DRIVE['llm_eval']}/{n}" for n in C.LLM_EVAL_FILES] +
            [f"{RC.DRIVE['eval']}/final_config.json", f"{RC.DRIVE['classifier_export']}/mozhi_classifier.json"]):
    print(f"   {'present' if STORE.stat(rel) else 'MISSING'}  {rel}")
for rel, by in ((f"{C.DRIVE['llm_eval']}/checksums.json", "§7 after APPROVE_EVAL_SET"),
                (f"{C.DRIVE['config']}/final_llm_config.json", "§15"),
                (f"{C.DRIVE['manifests']}/final_eval.json", "§16 after APPROVE_FINAL_EVALUATION")):
    print(f"   {'present' if STORE.stat(rel) else 'not yet'}  {rel}" + ("" if STORE.stat(rel) else f"  (created by {by})"))
""")

md("l8-11", r"""
## 6. Frozen Phase 7 assets (read-only)
Restores and verifies the following, each against the fingerprints in `rag/eval/final_config.json` (expected `9e6290a4d74595ba`):
- KB v1.2 (SHA-256);
- the E5-base chunk embeddings;
- the stored query embeddings;
- the ChromaDB collection (208 chunks), from its verified zip;
- the cached Phase 6 classifier predictions;
- the frozen RAG evaluation set.

Nothing is re-embedded or re-indexed, and nothing is written to `rag/`.
""")
code("l8-12", r"""
# §6 Phase 7 assets (CPU).
P7 = run("§6 Phase 7 assets", P.s06_phase7_assets, CTX)
""")

md("l8-13", r"""
## 7. Phase 8 evaluation set
Builds the evaluation inputs and freezes them once.

| Source | Split | Inputs |
|---|---|---|
| frozen RAG queries (no change) | dev | 67 |
| frozen RAG queries (no change) | final | 160 |
| TamilSpell test split (approved for Phase 8) | final | 140 |
| constructed learner-style sentences | dev | 32 |
| constructed learner-style sentences | final | 23 |

The learner sentences are **AI-drafted**. Before freezing, check `review_new_inputs.csv` in `MyDrive/MOZHI/data/llm_eval/v1/`: set `review_status` to `approved`, `corrected` (with the corrected columns) or `rejected`, then set `APPROVE_EVAL_SET = True`. Dev and final never share a base sentence. Final inputs are used only in §16–§19.
""")
code("l8-14", r"""
# §7 Evaluation set (frozen once; afterwards restored and verified).
EVAL = run("§7 evaluation set", P.s07_eval_set, CTX)
""")

md("l8-15", r"""
## 8. Word list and token efficiency
- **Word list:** 3,458 word types from the TamilSpell **training** split. It is a weak support signal only, used to narrow non-word categories when a word is known. Words missing from it are never rejected.
- **Token efficiency:** for each candidate, Tamil tokens per word on the evaluation inputs, and tokens per compact KB rule. Only tokenizer files are downloaded (a few MB, needs `APPROVE_MODEL_DOWNLOADS`).
""")
code("l8-16", r"""
# §8 Word list + tokens per word (CPU).
TOKENS = run("§8 word list and tokens", P.s08_lexicon_tokens, CTX)
""")

md("l8-17", r"""
## 9. Classifier predictions for the new inputs (CPU, once)
The frozen Phase 6 classifier (`M1_100k/export_v2`, v2 thresholds unchanged) predicts on the 195 new inputs. Predictions for the RAG queries are re-used from the Phase 7 cache. The export fingerprint and thresholds are checked against Phase 7.
""")
code("l8-18", r"""
# §9 Classifier (CPU).
from mozhi6 import infer as minfer
PREDS = run("§9 classifier", P.s09_classifier, CTX, minfer)
""")

md("l8-19", r"""
## 10. Retrieval evidence (frozen Phase 7 retrieval, CPU)
- **Embedding.** E5-base embeds the new inputs. First it re-embeds 5 stored Phase 7 queries and must reproduce them (cosine ≥ 0.999).
- **Modes.** Every input then gets the top-10 rules in three modes:
  - label-boosted: the proposed setting, using classifier predictions;
  - semantic: for B3;
  - oracle-boosted: gold labels, for the B5 reference.
- **Checks.** ChromaDB is checked against exact search, and the frozen Phase 7 final evidence must be reproduced.
""")
code("l8-20", r"""
# §10 Evidence (CPU; E5-base ≈ 1.1 GB download to this runtime the first time).
EVIDENCE = run("§10 evidence", P.s10_evidence, CTX)
""")

md("l8-21", r"""
## 11. GPU smoke test — first real GPU inference (`APPROVE_GPU_SMOKE`)
For each candidate in turn:
1. Download the pinned AWQ weights to the runtime disk. Other Qwen snapshots are deleted first if the disk is short.
2. Load the model and run 8 Stage A, 4 Stage B and 4 single-call generations, plus one single request.
3. Measure load time, GPU memory, latency, prompt and output tokens, JSON validity and disk.
4. Release the GPU before the next model.

From these measurements the section prints **GPU-hour estimates** for §12, §14 and §16. Read them before approving the next gate.

If a model does not release GPU memory, the next one refuses to load and asks for a runtime restart. Finished models are then skipped.
""")
code("l8-22", r"""
# §11 Smoke test (GPU; gated).
SMOKE = run("§11 smoke test", P.s11_smoke, CTX)
""")

md("l8-23", r"""
## 12. Model pilot on development inputs (`APPROVE_PILOT`)
Each candidate runs condition **B4** (classifier + classifier-guided RAG) with R = 5 rules:
- **Stage A** (correction) on all development inputs;
- **Stage B** (explanation) on 40 development inputs with errors.

Runs are written to Drive in shards of 25 inputs with query-level checkpoints. After a disconnect, re-run this cell: completed inputs are re-used and only missing ones are generated.
""")
code("l8-24", r"""
# §12 Pilot (GPU; gated). One model on the GPU at a time.
PILOT = run("§12 pilot", P.s12_pilot, CTX)
""")

md("l8-25", r"""
## 13. Model selection (development only, pre-registered rule)
1. Exclude a model if its JSON validity on the first try is below 0.95, or its false-correction rate is above 0.20.
2. Among the rest, take the best development grapheme F0.5.
3. Within 0.02 of the best, prefer the faster model (median seconds per input), then the more permissive licence. Qwen2.5-3B uses the Qwen Research licence (non-commercial); the other two are Apache-2.0.

Final inputs are not used.
""")
code("l8-26", r"""
# §13 Selection (CPU, from saved runs).
SELECTION = run("§13 selection", P.s13_select_model, CTX)
""")

md("l8-27", r"""
## 14. Development ablations (`APPROVE_DEV_ABLATIONS`)
With the selected model, on development inputs:

| Condition | What the model is given |
|---|---|
| B1 | LLM only |
| B2 | + classifier |
| B3 | + semantic RAG |
| B4 | + classifier-guided RAG (proposed) |
| B5 | oracle labels + RAG (reference) |

Also run:
- R = 3 and R = 10 rules per prompt (R = 5 comes from §12);
- Stage B for B3 and for both R values;
- the single-call design.

B0 is "no change" and needs no generation.
""")
code("l8-28", r"""
# §14 Development ablations (GPU; gated).
ABLATIONS = run("§14 development ablations", P.s14_dev_ablations, CTX)
""")

md("l8-29", r"""
## 15. Freeze the LLM configuration
Picks R by the pre-registered rule: the best development F0.5 for B4, and within 0.01 the smaller R.

It writes `llm/config/final_llm_config.json` with model, backend, quantisation, R, prompts, decoding, inference settings and every input fingerprint. A different configuration later needs `APPROVE_REBUILD`, and the change is reported.
""")
code("l8-30", r"""
# §15 Freeze (CPU).
FINAL_CFG = run("§15 freeze", P.s15_freeze_config, CTX)
if FINAL_CFG:
    print({k: FINAL_CFG[k] for k in ("model", "backend", "r", "architecture", "fingerprint")})
""")

md("l8-31", r"""
## 16. Held-out final evaluation — once (`APPROVE_FINAL_EVALUATION`)
With the frozen configuration, on the final inputs, it runs Stage A for B1–B5 and Stage B for B4 and B3.

Before it runs anything it checks that the evaluation set, evidence, predictions, word list, prompts, backend and generation logic all equal the frozen values.

Once it is complete, a marker on Drive makes every later call **restore** the results instead of running again, even with the approval still `True`.

Read the GPU estimate (§11) first. After a disconnect, re-run: only missing inputs are generated.
""")
code("l8-32", r"""
# §16 Final evaluation (GPU; gated; runs once).
FINAL_RUNS = run("§16 final evaluation", P.s16_final, CTX)
""")

md("l8-33", r"""
## 17. Final metrics and statistics
For every condition, overall and per source (RAG queries, TamilSpell test, learner sentences):
- correction F0.5 (letters, words, location, category), exact match, CER and the false-correction rate;
- for B4 and B3: explanation validity, grounding and citation agreement;
- group bootstrap 95% CIs.

Paired approximate-randomisation tests are run for B4 vs B1, B2 and B3, and B5 vs B4, with Holm correction.

All of these are **automatic** metrics. Explanation quality comes from §18.
""")
code("l8-34", r"""
# §17 Metrics (CPU, from saved runs).
RESULTS = run("§17 metrics", P.s17_metrics, CTX)
""")

md("l8-35", r"""
## 18. Explanation rubric (manual) and AI-assisted scoring
**§18** exports `llm/rubric/rubric_sheet.csv` and `rubric_guide.md`: 60 stratified B4 explanations from the final set.
- Score them on the 0–2 scale in the guide.
- Fill `rater_id` and `rater_type`: `self`, `teacher`, `expert` or `other`.
- Save as `rubric_scored.csv` in the same folder and re-run §18.

Results are reported **separately per rater type**. Expert validation is claimed only for rows with `rater_type = expert`.

**§18b** (`APPROVE_AI_JUDGE`) scores the same items with a *different* open model. These scores are reported as AI-assisted, never as human.
""")
code("l8-36", r"""
# §18 Rubric export / import (CPU).
RUBRIC = run("§18 rubric", P.s18_rubric, CTX)
""")
code("l8-37", r"""
# §18b AI-assisted rubric scoring (GPU; gated; optional).
AI_JUDGE = run("§18b AI judge", P.s18b_ai_judge, CTX)
""")

md("l8-38", r"""
## 19. Tables and figures
CSV tables at full precision and IEEE-style figures (PDF and PNG) go to `llm/reports`:
- `fig8_model_comparison_dev`
- `fig8_conditions_dev`
- `fig8_rules_per_prompt_dev`
- `fig8_conditions_final`

Final tables appear only after §16. Every number comes from saved per-input rows.
""")
code("l8-39", r"""
# §19 Reports (CPU).
REPORT_FILES = run("§19 reports", P.s19_reports, CTX)
if REPORT_FILES:
    print("\n".join("   " + f for f in REPORT_FILES))
""")

md("l8-40", r"""
## 20. Interactive path (optional, `RUN_DEMO`)
Runs a few sentences through the LangGraph-ready nodes with the frozen configuration:

normalize → classify → retrieve → correct → verify → explain → verify → assemble

This prints the final JSON for each sentence. It loads the classifier, E5-base and the selected LLM.
""")
code("l8-41", r"""
# §20 Demo (GPU; only if RUN_DEMO).
if RUN_DEMO and "final_cfg" in CTX.state:
    _sv = P.demo_services(CTX, minfer)
    for _s in ["நான் நேற்று கடைக்கு போனேன்", "அவள் அழகான பாடல் பாடினாள்"]:
        print(json.dumps(N.run(_s, _sv), ensure_ascii=False, indent=1)[:3000])
    CTX.models.release()
else:
    print("demo skipped (set RUN_DEMO = True after §15)")
""")

md("l8-42", r"""
## 21. Backup verification and release
Re-checks every Phase 8 stage manifest on Drive (size and MD5), writes `backup_verification.json`, releases the GPU and the lease. Afterwards the runtime can be deleted: everything needed to resume is on Drive.
""")
code("l8-43", r"""
# §21 Verify, release.
VERIFY = run("§21 verify", P.s21_verify, CTX)
CTX.models.release()
LEASE.release()
print("GPU and lease released; safe to stop this runtime")
""")


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    out = os.path.join(root, "llm.ipynb")
    if os.path.exists(out) and "--force" not in sys.argv:
        sys.exit(f"{out} exists: pass --force to regenerate it")
    for c in CELLS:
        lines = c["source"].split("\n")
        c["source"] = [l + "\n" for l in lines[:-1]] + [lines[-1]]
    nb = {"cells": CELLS, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                       "language_info": {"name": "python"}, "accelerator": "GPU"},
          "nbformat": 4, "nbformat_minor": 5}
    with open(out + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
    os.replace(out + ".tmp", out)
    n_code = sum(c["cell_type"] == "code" for c in CELLS)
    print(f"wrote {out}: {len(CELLS)} cells ({n_code} code)")


if __name__ == "__main__":
    main()
