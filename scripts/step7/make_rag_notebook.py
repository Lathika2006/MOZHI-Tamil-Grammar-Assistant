"""Generate rag.ipynb (MOZHI Phase 7 RAG notebook) from the cell definitions below.

    python scripts/step7/make_rag_notebook.py            -> writes ./rag.ipynb (refuses to overwrite without --force)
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


md("r7-00", r"""
# MOZHI — Phase 7: Retrieval-Augmented Grammar Evidence (RAG)

This notebook builds and evaluates MOZHI's retrieval layer over **Knowledge Base v1.2**:

- the three pretrained embedding models, used without fine-tuning;
- one versioned ChromaDB collection per model;
- classification-aware retrieval using the finished Phase 6 classifier (M1_100k, export_v2, v2 thresholds unchanged);
- development tuning, model and strategy comparison;
- a single, approval-gated final evaluation.

It produces **structured evidence only**. The LLM explanation, LangGraph agents and the dashboard come in later phases.

**Run order.** Run the sections in order, top to bottom. After a disconnect, reconnect and run again from §1: every finished stage is re-used from Google Drive after its fingerprint, size and MD5 are checked, so nothing is recomputed.

| Gate (set in §1) | Opens |
|---|---|
| `APPROVE_MODEL_DOWNLOADS` | §7–11: download the tokenizers and the three models (≈ 2.1 GB, to this runtime only) |
| `APPROVE_REBUILD` | §12: replace a collection whose fingerprint changed |
| `APPROVE_ANNOTATIONS` | §15: freeze the reviewed evaluation set (needed by §18–22) |
| `APPROVE_FINAL_EVALUATION` | §22: run the held-out final evaluation **once** |
| `APPROVE_LEASE_TAKEOVER` | §4: take over the Drive lease from a dead session |

**Where things live**

| What | Location |
|---|---|
| ChromaDB, model cache, temporary files | runtime-local disk (`/kaggle/tmp/mozhi_rag` or `/content/mozhi_rag`), **never** OneDrive or the Drive mount |
| Verified results and zip backups | `MyDrive/MOZHI/rag/` |
| Evaluation set | `MyDrive/MOZHI/data/rag_eval/v1/` |

**Hardware.** CPU is enough for every section. A GPU only speeds up §9–11 (embedding about 1,300 chunks and 236 queries).
""")

md("r7-01", r"""
## 1. Configuration and approvals
Edit **only** this cell. Every approval starts as `False`. After changing a value, re-run this cell, then the section you need.
""")
code("r7-02", r"""
# §1 Configuration and approvals (gates). Nothing irreversible happens while these are False.
APPROVE_MODEL_DOWNLOADS = False    # tokenizers + 3 embedding models (≈ 2.1 GB) on THIS remote runtime only
APPROVE_REBUILD = False            # replace a ChromaDB collection whose fingerprint no longer matches
APPROVE_ANNOTATIONS = False        # annotation_review.csv is fully reviewed -> §15 freezes the evaluation set
APPROVE_FINAL_EVALUATION = False   # §22: held-out final evaluation, runs ONCE with the frozen configuration
APPROVE_LEASE_TAKEOVER = False     # another session holds the lease but is known to be dead

DEVICE = None                      # None: GPU if available, else CPU. "cpu" forces CPU.
MODELS_TO_RUN = ["e5_base", "e5_small", "minilm"]   # §9-11 order; all three are needed for §19
CLEAR_MODEL_CACHE_AFTER_EMBEDDING = False            # True: delete the runtime model cache after §11 (frees ≈ 2 GB)
EXPECTED_MOZHI_RAG, EXPECTED_MOZHI6 = "7.0.1", "6.3.0"
print("approvals:", {k: v for k, v in globals().items() if k.startswith("APPROVE_")})
""")

md("r7-03", r"""
## 2. Dependencies
Installs only what the runtime lacks: `chromadb==1.5.9`, `langchain-text-splitters==1.2.0` and `psutil`. The preinstalled `torch`, `transformers` and `numpy` are left alone. If the cell asks you to restart, restart the runtime and run again from §1.
""")
code("r7-04", r"""
# §2 Dependencies (pinned; nothing preinstalled is upgraded on purpose).
import importlib, importlib.metadata as _md, subprocess, sys
PINS = {"chromadb": "1.5.9", "langchain-text-splitters": "1.2.0", "psutil": None}
_before = {p: (_md.version(p) if importlib.util.find_spec(p.replace("-", "_")) else None)
           for p in ("numpy", "transformers", "tokenizers", "huggingface_hub", "torch", "protobuf")}
_need = [f"{p}=={v}" if v else p for p, v in PINS.items()
         if importlib.util.find_spec(p.replace("-", "_")) is None or (v and _md.version(p) != v)]
if _need:
    print("installing:", _need)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "--upgrade-strategy", "only-if-needed", *_need])
_after = {p: (_md.version(p) if importlib.util.find_spec(p.replace("-", "_")) else None) for p in _before}
_changed = {p: (_before[p], _after[p]) for p in _before if _before[p] != _after[p]}
if _changed:
    print("RESTART NEEDED: preinstalled packages changed", _changed, "-> Runtime > Restart, then run from §1")
else:
    import chromadb, langchain_text_splitters, transformers, torch, numpy, huggingface_hub
    VERSIONS = {"python": sys.version.split()[0], "torch": torch.__version__, "transformers": transformers.__version__,
                "huggingface_hub": huggingface_hub.__version__, "numpy": numpy.__version__,
                "chromadb": chromadb.__version__, "langchain_text_splitters": _md.version("langchain-text-splitters")}
    print("versions:", VERSIONS)
""")

md("r7-05", r"""
## 3. Runtime detection
Detects Kaggle, Colab or local, and picks the runtime-local working folder. The cell refuses any folder inside OneDrive.
""")
code("r7-06", r"""
# §3 Runtime: platform, device, RAM, disk, local working folder.
import os, json, time, shutil, hashlib, gc, importlib.util
def _detect_platform():
    env = os.environ
    if env.get("KAGGLE_KERNEL_RUN_TYPE") or env.get("KAGGLE_URL_BASE") or os.path.isdir("/kaggle/working"):
        return "kaggle"
    if env.get("COLAB_RELEASE_TAG") or env.get("COLAB_GPU") is not None or importlib.util.find_spec("google.colab"):
        return "colab"
    return "local"
PLATFORM = _detect_platform()
LOCAL_ROOT = os.environ.get("MOZHI_RAG_LOCAL") or {
    "kaggle": "/kaggle/tmp/mozhi_rag" if os.path.isdir("/kaggle/tmp") else "/kaggle/working/mozhi_rag",
    "colab": "/content/mozhi_rag"}.get(PLATFORM, os.path.join(os.path.expanduser("~"), "mozhi_local"))
if "onedrive" in os.path.abspath(LOCAL_ROOT).lower():
    raise RuntimeError(f"{LOCAL_ROOT} is inside OneDrive: set MOZHI_RAG_LOCAL to a folder outside it")
os.makedirs(LOCAL_ROOT, exist_ok=True)
import torch, psutil
_gpu = torch.cuda.is_available()
DEVICE_USED = DEVICE or ("cuda" if _gpu else "cpu")
print(f"platform {PLATFORM} | device {DEVICE_USED}" + (f" ({torch.cuda.get_device_name(0)})" if _gpu else "") +
      f" | RAM {psutil.virtual_memory().total / 2**30:.1f} GB (available {psutil.virtual_memory().available / 2**30:.1f})"
      f" | {LOCAL_ROOT}: {shutil.disk_usage(LOCAL_ROOT).free / 1e9:.0f} GB free")
if shutil.disk_usage(LOCAL_ROOT).free < 6e9:
    print("WARNING: less than 6 GB free; the three models need about 2.1 GB plus caches")
""")

md("r7-07", r"""
## 4. Google Drive, code and session lease
Connection, as in `model.ipynb` §3:
- **Colab:** mounts Drive. In VS Code, use "Colab: Mount Google Drive to Server" if `drive.mount` fails.
- **Kaggle:** reads the Kaggle Secret `MOZHI_GDRIVE_TOKEN`. If Secrets are unavailable, it asks for the token in a hidden prompt. The token stays in memory only.
- **Local:** set `MOZHI_PROJECT` (project folder) and `MOZHI_DRIVE_ROOT` (a `MOZHI` folder) first.

Code is copied from `MyDrive/MOZHI/code/step6/mozhi6` (6.3.0) and `MyDrive/MOZHI/code/step7/mozhi_rag` (7.0.1).

A lease (`rag/RUNNING.json`) stops two runtimes writing at the same time. It expires 45 minutes after the last heartbeat.
""")
code("r7-08", r"""
# §4 Central storage, code, session lease. Re-run after every reconnect.
import sys
CODE_LOCAL = os.path.join(LOCAL_ROOT, "code")
for _pkg in ("mozhi6", "mozhi_rag"):
    shutil.rmtree(os.path.join(CODE_LOCAL, _pkg), ignore_errors=True)
    os.makedirs(os.path.join(CODE_LOCAL, _pkg))
_CODE = {"mozhi6": ("code", "step6", "mozhi6"), "mozhi_rag": ("code", "step7", "mozhi_rag")}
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
    for _pkg, _sub in (("mozhi6", ("scripts", "step6", "mozhi6")), ("mozhi_rag", ("scripts", "step7", "mozhi_rag"))):
        _src = os.path.join(_proj, *_sub)
        for f in os.listdir(_src):
            if f.endswith(".py"):
                shutil.copy2(os.path.join(_src, f), os.path.join(CODE_LOCAL, _pkg, f))

if CODE_LOCAL not in sys.path:
    sys.path.insert(0, CODE_LOCAL)
for m in [m for m in sys.modules if m.split(".")[0] in ("mozhi6", "mozhi_rag")]:
    del sys.modules[m]                                   # pick up re-uploaded code without a restart
import mozhi6, mozhi_rag
from mozhi6 import store as mstore, runtime as mrt
from mozhi_rag import config as C, pipeline as P, embeddings as EM, artifacts as A, report as RP
assert mozhi6.__version__ == EXPECTED_MOZHI6, f"mozhi6 {mozhi6.__version__} on Drive: upload {EXPECTED_MOZHI6}"
assert mozhi_rag.__version__ == EXPECTED_MOZHI_RAG, f"mozhi_rag {mozhi_rag.__version__} on Drive: upload {EXPECTED_MOZHI_RAG}"

STORE = (mstore.DriveStore(_svc, root="MOZHI") if PLATFORM == "kaggle" else
         mstore.LocalStore(DRIVE_MOZHI, label=f"MOZHI folder ({DRIVE_MOZHI})"))
SESSION = mrt.session_id(PLATFORM)
_t = f"{C.DRIVE['rag']}/_selftest/write_test_{SESSION}.json"
STORE.write_json(_t, {"session": SESSION, "time": time.time()})
assert STORE.read_json(_t)["session"] == SESSION
STORE.trash(_t)
LEASE = A.RagLease(STORE, PLATFORM, SESSION).acquire(takeover=APPROVE_LEASE_TAKEOVER)
APPROVALS = C.Approvals(download_models=APPROVE_MODEL_DOWNLOADS, rebuild_collections=APPROVE_REBUILD,
                        annotations_approved=APPROVE_ANNOTATIONS, final_evaluation=APPROVE_FINAL_EVALUATION,
                        takeover_lease=APPROVE_LEASE_TAKEOVER)
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
CTX = P.Ctx(platform=PLATFORM, store=STORE, local=LOCAL_ROOT, session=SESSION, approvals=APPROVALS, lease=LEASE,
            device=DEVICE)

def run(label, fn, *a, **kw):
    # Run one stage: approvals are re-read from §1 on every call; a closed gate prints its message instead of
    # failing the notebook; any other error propagates.
    CTX.approvals = C.Approvals(download_models=APPROVE_MODEL_DOWNLOADS, rebuild_collections=APPROVE_REBUILD,
                                annotations_approved=APPROVE_ANNOTATIONS, final_evaluation=APPROVE_FINAL_EVALUATION,
                                takeover_lease=APPROVE_LEASE_TAKEOVER)
    t0 = time.time()
    try:
        out = fn(*a, **kw)
    except P.GateClosed as e:
        print(f"GATE CLOSED [{label}]: {e}")
        return None
    LEASE.heartbeat()
    print(f"[{label}] done in {time.time() - t0:.1f}s | process RSS {EM.rss_mb()} MB")
    return out

print(f"central storage: {STORE.describe()} (write/read test OK) | session {SESSION}")
print(f"mozhi6 {mozhi6.__version__}, mozhi_rag {mozhi_rag.__version__} | local folder {LOCAL_ROOT} | lease acquired")
""")

md("r7-09", r"""
## 5. Artifact status and restore
Lists every stage already finished on Drive. Each later section restores its own stage when the fingerprint matches, verifying size and MD5, and the SHA-256 after download. So this cell only reports; it changes nothing.
""")
code("r7-10", r"""
# §5 What is already on Drive (read-only overview).
_rows = []
for e in STORE.listdir(C.DRIVE["manifests"]):
    m = STORE.read_json(f"{C.DRIVE['manifests']}/{e.name}") or {}
    _rows.append((e.name[:-5], m.get("status"), str(m.get("fingerprint"))[:16], m.get("created_utc"), len(m.get("files", {}))))
print(f"{len(_rows)} finished stages on Drive" + (":" if _rows else " (fresh start)"))
for r in sorted(_rows):
    print(f"   {r[0]:22s} {r[1]:9s} fp {r[2]:16s} {r[3]}  {r[4]} files")
for rel in (f"{C.DRIVE['kb']}/{C.KB_MD}", f"{C.DRIVE['kb']}/{C.KB_CSV}", f"{C.DRIVE['rag_eval']}/queries_all_draft.jsonl",
            f"{C.DRIVE['rag_eval']}/annotation_review.csv", f"{C.DRIVE['classifier_export']}/mozhi_classifier.json"):
    print(f"   {'present' if STORE.stat(rel) else 'MISSING'}  {rel}")
# Created by later stages; absent until then (not an error):
for rel, by in ((f"{C.DRIVE['rag_eval']}/checksums.json", "§15 when the reviewed annotations are approved and frozen"),
                (f"{C.DRIVE['eval']}/final_config.json", "§21 when the development configuration is frozen")):
    print(f"   {'present' if STORE.stat(rel) else 'not yet'}  {rel}" + ("" if STORE.stat(rel) else f"  (created by {by})"))
""")

md("r7-11", r"""
## 6. Knowledge base v1.2: load and validate
Downloads the Markdown and CSV, checks their SHA-256 against the values recorded when v1.2 was validated, and parses the Markdown twice (LangChain header splitter and a regex parser) and cross-checks them.

Expected: **103 entries, 100 eligible, 3 excluded** (MZ-NW-002, MZ-NW-004, MZ-WG-005), Markdown equal to CSV, 0 pending labels.

The PDF, validation report, checklist and changelog are documentation and are **not** embedded.
""")
code("r7-12", r"""
# §6 Knowledge base.
KB_REPORT = run("§6 KB", P.s06_knowledge_base, CTX)
if KB_REPORT:
    print({k: KB_REPORT[k] for k in ("entries", "eligible", "excluded", "label_role_counts", "label_mapping_status",
                                     "expert_review_status")})
""")

md("r7-13", r"""
## 7. Rule-aware chunking
Each eligible entry gives one **rule** chunk and one **example** chunk. A chunk is split further only if it is too long for the model, at field boundaries with RecursiveCharacterTextSplitter, counted in the model's own tokens. References go to metadata only.

| Config | Used by | Limit | Expected (local check, real tokenizers) |
|---|---|---|---|
| `e5_fields_v1` | both E5 models | 512 tokens | 208 chunks; max 510 tokens |
| `minilm128_v1` | MiniLM | 128 tokens | 875 chunks; max 126 tokens |

Only the tokenizer files are downloaded here, a few MB. They need `APPROVE_MODEL_DOWNLOADS` unless already cached.
""")
code("r7-14", r"""
# §7 Chunking (re-used from Drive when the KB, configuration and tokenizer are unchanged).
CHUNK_SUMMARY = run("§7 chunking", P.s07_chunking, CTX)
if CHUNK_SUMMARY:
    for k, v in CHUNK_SUMMARY.items():
        print(f"   {k}: {v['n_chunks']} chunks | tokens {v['tokens']} | fingerprint {v['chunks_fingerprint']}")
""")

md("r7-15", r"""
## 8. Tokenizer validation
For each model, every chunk and every evaluation query is counted with that model's tokenizer, including the 2 special tokens and the `passage: ` / `query: ` prefix for E5. MiniLM has no prefix. The section stops if anything exceeds the limit or if a count differs from §7. Nothing is ever truncated.
""")
code("r7-16", r"""
# §8 Tokenizer validation (needs the draft queries from Drive).
if "chunks" in CTX.state:
    P.load_draft_queries(CTX)
    TOK_REPORT = run("§8 tokenizers", P.s08_tokenizers, CTX, CTX.state["draft_queries"])
""")

for num, key, name in ((9, "e5_base", "multilingual-e5-base"), (10, "e5_small", "multilingual-e5-small"),
                       (11, "minilm", "paraphrase-multilingual-MiniLM-L12-v2")):
    spec_line = {"e5_base": "768-dim, 1112 MB, MIT", "e5_small": "384-dim, 471 MB, MIT",
                 "minilm": "384-dim, 471 MB, Apache-2.0"}[key]
    md(f"r7-{2 * num + 1:02d}", f"""
## {num}. Embeddings: {name}
Pinned revision from `config.MODELS['{key}']` ({spec_line}).

Steps:
- loads **only this model**, then mean pooling and L2 normalisation;
- embeds its chunks (prefix `passage: ` for E5) and all 236 evaluation queries (`query: `), the queries one at a time to measure latency;
- publishes the embeddings to Drive, verified, and releases the model.

On a resumed run with matching fingerprints, the model is **not** loaded.
""")
    extra = ""
    if num == 11:
        extra = """
if CLEAR_MODEL_CACHE_AFTER_EMBEDDING or shutil.disk_usage(LOCAL_ROOT).free < 3e9:
    P.clear_local_models(CTX)      # later sections never load an embedding model again"""
    code(f"r7-{2 * num + 2:02d}", f"""
# §{num} {name}
if "{key}" in MODELS_TO_RUN:
    EMB_{key.upper()} = run("§{num} {key}", P.s_embed, CTX, "{key}")
    gc.collect()
    if EMB_{key.upper()}:
        print({{k: EMB_{key.upper()}[k] for k in ("status", "n_chunks", "dim", "embed_seconds", "query_latency", "model_disk_mb")}})
else:
    print("skipped ({key} not in MODELS_TO_RUN)"){extra}
""")

md("r7-25", r"""
## 12. ChromaDB: build, verify, back up
For each model, this section works with one collection, `mozhi_kb12_<model>_<chunking>_<fingerprint>`, held on runtime-local disk:
1. **Build or reuse.** A collection whose fingerprint changed is only replaced with `APPROVE_REBUILD`.
2. **Verify:**
   - count, IDs, stored embeddings, documents, metadata types;
   - every chunk retrieves itself first;
   - HNSW agrees with exact search on all queries: top-10 overlap of at least 0.99, or every difference is an exact cosine tie.

Every collection is searched with `ef_search = 1024` (from 7.0.1). That is larger than the biggest collection (875 chunks), so the HNSW graph search is effectively exhaustive. ChromaDB's default of 100 let MiniLM miss true neighbours (overlap 0.9814). The setting applies at search time: collections built earlier are updated when opened, without a rebuild or re-embedding.
3. **Back up.** After the client is closed, the collection is zipped, the zip is checked by opening it in a scratch folder, then uploaded with size and MD5 verification. The local temporary zip is deleted only after the Drive copy re-verifies.
""")
code("r7-26", r"""
# §12 ChromaDB per model.
CHROMA = {}
for _k in [k for k in C.MODEL_ORDER if k in CTX.state.get("emb", {})]:
    CHROMA[_k] = run(f"§12 chroma {_k}", P.s12_chroma, CTX, _k)
""")

md("r7-27", r"""
## 13. Semantic retrieval check
Plain semantic retrieval with no labels, for each model. The cell:
- compares ChromaDB (HNSW) with exact cosine search on all queries;
- shows the top 5 rules for 3 development queries.

This is a sanity check, not an evaluation.
""")
code("r7-28", r"""
# §13 Semantic retrieval sanity check.
SEM = run("§13 semantic", P.s13_semantic, CTX)
""")

md("r7-29", r"""
## 14. Evaluation queries: preparation checks
Loads the draft set from `data/rag_eval/v1`: 236 queries, 70 dev and 166 final, grouped 30/70 by component or construction family.

It checks:
- unique IDs;
- no group in both splits;
- only eligible rule IDs;
- no constructed query copying KB examples;
- the build confirms that the classification test split was never read;
- query embeddings match this exact query set.
""")
code("r7-30", r"""
# §14 Evaluation query checks.
Q_REPORT = run("§14 queries", P.s14_queries, CTX)
""")

md("r7-31", r"""
## 15. Annotation review and freezing
Every draft annotation was produced automatically, by heuristics or by an AI, and is **not expert-validated**.

**To complete the review:**
1. Download `MyDrive/MOZHI/data/rag_eval/v1/annotation_review.csv`.
2. Follow `annotation_guidelines.md`: set `review_status` (approved / corrected / rejected) and `reviewer` on every row.
3. Upload the file again under the same name.
4. Set `APPROVE_ANNOTATIONS = True` in §1, re-run §1, then this cell (approvals are re-read on every section).

The cell validates every row, then freezes `queries_dev.jsonl`, `queries_final.jsonl` and `checksums.json`. A frozen set cannot be overwritten. Later runs simply verify it.
""")
code("r7-32", r"""
# §15 Annotation gate / frozen evaluation set.
FROZEN = run("§15 annotations", P.s15_annotations, CTX)
""")

md("r7-33", r"""
## 16. Classifier inference (CPU, once)
Uses the finished Phase 6 model `M1_100k/export_v2` exactly as exported:
- no retraining;
- thresholds unchanged, and checked against the export metadata;
- the classification test split is not touched.

It predicts all 236 evaluation queries once on CPU and saves every probability and threshold to Drive. Retrieval experiments only read these saved predictions.
""")
code("r7-34", r"""
# §16 Classifier predictions for the evaluation queries.
from mozhi6 import infer as minfer
PRED_META = run("§16 classifier", P.s16_classifier, CTX, minfer)
gc.collect()
""")

md("r7-35", r"""
## 17. Classification-aware retrieval: examples
Shows how the four modes treat a few **development** queries, and writes example evidence packages: `schema mozhi.rag.evidence/1`, with the 7 output fields of the final MOZHI answer.

| Mode | Use |
|---|---|
| semantic | baseline |
| label-filtered | experimental; can exclude relevant rules |
| **label-boosted** | production: predicted labels add a small bonus, nothing is removed |
| oracle | reference only; uses gold labels |
""")
code("r7-36", r"""
# §17 Example evidence packages (development queries only).
_demo_model = next((k for k in ("e5_small", "e5_base", "minilm") if k in CTX.state.get("emb", {})), None)
EVIDENCE_EXAMPLES = run("§17 demo", P.s17_demo, CTX, _demo_model) if _demo_model else None
""")

md("r7-37", r"""
## 18. Development evaluation and tuning
This section uses **development queries only** and needs the frozen set from §15. For each model:
- `label_boosted`: grid search (`config.TUNING_GRID`); `semantic` and `label_filtered`: their own small grids;
- `oracle_boosted` reuses the label-boosted configuration, so it is never tuned on gold labels;
- K for the evidence package: the smallest K whose dev Hit@K reaches 90% of Hit@10.

All of these rules were fixed before any real result. Ties go to the simpler configuration. The tuned configuration is also run through ChromaDB and compared with exact search.
""")
code("r7-38", r"""
# §18 Development evaluation per model.
DEV = {}
for _k in [k for k in C.MODEL_ORDER if k in CTX.state.get("emb", {})]:
    DEV[_k] = run(f"§18 dev {_k}", P.s18_dev, CTX, _k)
""")

md("r7-39", r"""
## 19. Model comparison (development)
Selection rule, fixed in advance: among the models within **0.02 MRR@10 (lenient)** of the best development score, choose the one with the lowest median query-embedding latency; if still tied, the smallest on disk. A bigger model is never assumed to be better.

The table also reports Hit@K, P@K, R@K, nDCG, category relevance, embedding time, latency, RAM, model size and storage. Writes `table_model_comparison_dev.csv` and figures.
""")
code("r7-40", r"""
# §19 Model comparison and selection (development queries only).
MODEL_SEL = run("§19 models", P.s19_models, CTX)
if MODEL_SEL:
    print(RP.markdown_table(MODEL_SEL["table"], ["model", "mrr_lenient", "hit_lenient@1", "hit_lenient@5", "ndcg@5",
                                                  "query_embed_median_ms", "embed_chunks_per_s", "model_disk_mb",
                                                  "chroma_storage_mb", "rss_after_load_mb"]))
""")

md("r7-41", r"""
## 20. Retrieval strategy comparison (development, selected model)
Compares semantic, label-filtered and label-boosted retrieval, with oracle as a reference. For each pair it gives paired differences with a 95% group-bootstrap CI and a sign-flip permutation p-value, and results by query type.

Oracle is called an upper bound only if the numbers show it.
""")
code("r7-42", r"""
# §20 Strategy comparison.
STRATEGY = run("§20 strategies", P.s20_strategies, CTX)
""")

md("r7-43", r"""
## 21. Freeze the final configuration
Writes `rag/eval/final_config.json`: the selected model, collection, production configuration and K, every model's tuned configurations, and all fingerprints. Once frozen it cannot change, because the final evaluation must use exactly this.
""")
code("r7-44", r"""
# §21 Final configuration.
FINAL_CONFIG = run("§21 freeze config", P.s21_freeze_config, CTX)
""")

md("r7-45", r"""
## 22. Final evaluation (explicit approval)
Runs only when `APPROVE_FINAL_EVALUATION = True`, after §15 and §21. It runs **once**: a later run restores the saved results and never re-runs.

Uses the held-out final queries, all models and modes with their frozen configurations, plus the production path: selected model, label-boosted, **ChromaDB**. Writes the per-query rows and the evidence package for every final query.
""")
code("r7-46", r"""
# §22 Final evaluation (gated; runs once).
FINAL = run("§22 final evaluation", P.s22_final, CTX)
""")

md("r7-47", r"""
## 23. Results, figures and reports
Writes CSV tables and IEEE-style figures (PDF and PNG, Phase 6 palette) to `rag/reports`. It includes the final tables only if §22 has run. Every number comes from saved per-query rows.
""")
code("r7-48", r"""
# §23 Tables and figures.
REPORT_FILES = run("§23 reports", P.s23_reports, CTX)
if REPORT_FILES:
    print("\n".join("   " + f for f in REPORT_FILES))
""")

md("r7-49", r"""
## 24. Backup verification and release
Re-checks every stage manifest on Drive by size and MD5, writes `backup_verification.json`, and releases the lease.

Afterwards you can delete the runtime. Everything needed to resume is on Drive.
""")
code("r7-50", r"""
# §24 Verify all Drive artifacts, then release the lease.
VERIFY = run("§24 verify", P.s24_verify, CTX)
LEASE.release()
print("lease released; safe to stop this runtime")
""")


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    out = os.path.join(root, "rag.ipynb")
    if os.path.exists(out) and "--force" not in sys.argv:
        sys.exit(f"{out} exists: pass --force to regenerate it")
    for c in CELLS:
        lines = c["source"].split("\n")
        c["source"] = [l + "\n" for l in lines[:-1]] + [lines[-1]]
    nb = {"cells": CELLS, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                       "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    with open(out + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
    os.replace(out + ".tmp", out)
    n_code = sum(c["cell_type"] == "code" for c in CELLS)
    print(f"wrote {out}: {len(CELLS)} cells ({n_code} code)")


if __name__ == "__main__":
    main()
