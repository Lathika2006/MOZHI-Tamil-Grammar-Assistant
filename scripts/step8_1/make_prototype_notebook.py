"""Generate prototype_v81.ipynb from the tested setup cells of llm.ipynb (which is only read) plus the fresh-example check.

    python scripts/step8_1/make_prototype_notebook.py [--force]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "prototype_v81.ipynb"
old = json.load(open(ROOT / "llm.ipynb", encoding="utf-8"))
src = {i: "".join(old["cells"][i]["source"]) for i in (4, 6, 8)}
CELLS = []


def cell(kind, text):
    c = {"cell_type": kind, "id": f"p81-{len(CELLS):02d}", "metadata": {}, "source": text.strip("\n")}
    CELLS.append(c | ({"execution_count": None, "outputs": []} if kind == "code" else {}))


def swap(s, *pairs):
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit(f"llm.ipynb changed: expected exactly one {a[:60]!r}")
        s = s.replace(a, b)
    return s


cell("markdown", """
# MOZHI prototype 8.1.0: real-model check of the four fixes

Runs the single-sentence path (classifier → retrieval → Qwen3-8B correction → checks → explanation) on 63 fresh sentences.

- The classifier, retrieval, LLM, prompts and settings are the frozen ones. Only the checks and the output format are new (`mozhi_proto` 8.1.0).
- Results go **only** to `MyDrive/MOZHI/prototype/v8.1/`. Nothing is written to `llm/` or `rag/`.
- The sentences are AI-drafted. Check `review_fresh_examples.csv` before quoting any number.

**Upload first** (Google Drive):

| From the project folder | To |
|---|---|
| `scripts/step8_1/mozhi_proto/*.py` | `MyDrive/MOZHI/code/step8_1/mozhi_proto/` |
| `dataset/prototype_eval/v1/fresh_examples.jsonl` | `MyDrive/MOZHI/data/prototype_eval/v1/` |

Use a **T4**. Run the cells in order. After a disconnect, run again from §1: finished sentences are read back from Drive.
""")
cell("code", """
# §1 Settings. Nothing is downloaded and no GPU is used while the two approvals are False.
APPROVE_MODEL_DOWNLOADS = False    # E5-base and Qwen3-8B-AWQ, this runtime's disk only
APPROVE_GPU_RUN = False            # 63 sentences, one LLM
BACKEND = "vllm"
EXPECTED_RAG_FINAL_CONFIG = "9e6290a4d74595ba"
EXPECTED_LLM_CONFIG = "6d951b3ca5576402"
EXPECTED_MOZHI_LLM, EXPECTED_MOZHI_RAG, EXPECTED_MOZHI6, EXPECTED_PROTO = "8.0.0", "7.0.1", "6.3.0", "8.1.0"
""")
cell("markdown", "## 2. Dependencies\nSame versions as Phase 8. If the cell asks for a restart, restart and run again from §1.")
cell("code", src[4])
cell("markdown", "## 3. Runtime and GPU")
cell("code", src[6])
cell("markdown", "## 4. Google Drive and code")
s = swap(src[8],
         ('"mozhi_llm": ("code", "step8", "mozhi_llm")}', '"mozhi_llm": ("code", "step8", "mozhi_llm"),\n         "mozhi_proto": ("code", "step8_1", "mozhi_proto")}'),
         ('("mozhi_llm", ("scripts", "step8", "mozhi_llm"))):', '("mozhi_llm", ("scripts", "step8", "mozhi_llm")),\n                       ("mozhi_proto", ("scripts", "step8_1", "mozhi_proto"))):'),
         ("import mozhi6, mozhi_rag, mozhi_llm\n", "import mozhi6, mozhi_rag, mozhi_llm, mozhi_proto\n"),
         ("(mozhi_llm, EXPECTED_MOZHI_LLM)):", "(mozhi_llm, EXPECTED_MOZHI_LLM),\n                   (mozhi_proto, EXPECTED_PROTO)):"))
head, _ = s.split("SESSION = mrt.session_id(PLATFORM)")
cell("code", head + """SESSION = mrt.session_id(PLATFORM)
CTX = P.Ctx(platform=PLATFORM, store=STORE, local=LOCAL_ROOT, session=SESSION, backend_name=BACKEND, candidates=["qwen3_8b"],
            approvals=C.Approvals(download_models=APPROVE_MODEL_DOWNLOADS), expected_rag_fp=EXPECTED_RAG_FINAL_CONFIG)
print(f"{STORE.describe()} | mozhi_proto {mozhi_proto.__version__} | hardware {B.hardware_signature(PLATFORM)}")
""")
cell("markdown", "## 5. Frozen settings and fresh sentences (read-only)")
cell("code", """
# §5 Frozen Phase 7 assets, frozen LLM configuration, word list, fresh sentences.
P.s06_phase7_assets(CTX)
_cfg = STORE.read_json(f"{C.DRIVE['config']}/final_llm_config.json")
assert _cfg and _cfg["fingerprint"] == EXPECTED_LLM_CONFIG, "final_llm_config.json is missing or different"
CTX.state["final_cfg"] = _cfg
_lex = CTX.p("llm_eval", "lexicon_train_v1.txt.gz")
P._fetch(CTX, f"{C.DRIVE['llm_eval']}/lexicon_train_v1.txt.gz", _lex)
assert C.sha256_file(_lex) == STORE.read_json(f"{C.DRIVE['llm_eval']}/lexicon_summary.json")["sha256"]
from mozhi_llm import eval_data as ED
CTX.state["lexicon"] = ED.load_lexicon(_lex)
_fx = CTX.p("llm_eval", "fresh_examples.jsonl")
P._fetch(CTX, "data/prototype_eval/v1/fresh_examples.jsonl", _fx)
FRESH = ED.read_jsonl(_fx)
print(len(FRESH), "fresh sentences |", _cfg["model"], "R =", _cfg["r"], "|", _cfg["fingerprint"])
""")
cell("markdown", "## 6. Run the fresh sentences (GPU)\nEach sentence is saved on Drive as soon as it is finished.")
cell("code", """
# §6 Real-model check.
from mozhi_proto import flow as FL, fresh_check as FC
REPORT = None
if not (APPROVE_MODEL_DOWNLOADS and APPROVE_GPU_RUN):
    print("not started: set both approvals in §1 to True, re-run §1 and §4-§5, then this cell")
else:
    from mozhi6 import infer as minfer
    SV = FL.from_phase8(P.demo_services(CTX, minfer))
    REPORT = FC.run(STORE, SV, FRESH, _cfg["fingerprint"], {"versions": VERSIONS, "hardware": B.hardware_signature(PLATFORM)})
    print(f"saved: MyDrive/MOZHI/{FC.ROOT}/runs/{REPORT['run_id']}/")
    print(json.dumps(REPORT["summary"], ensure_ascii=False, indent=1))
""")
cell("markdown", "## 7. Read some outputs and release the GPU")
cell("code", """
# §7 Outputs in short form, then release.
if REPORT:
    for x in FRESH:
        r = STORE.read_json(f"{FC.ROOT}/runs/{REPORT['run_id']}/records/{x['input_id']}.json")
        o = r.get("output")
        print(x["input_id"], "|", x["text"], "|", r["error"] if not o else f"{o['status']} | {o['suggested_text']}")
CTX.models.release()
""")
if OUT.exists() and "--force" not in sys.argv:
    raise SystemExit(f"{OUT.name} exists (use --force)")
json.dump({"cells": CELLS, "metadata": old["metadata"], "nbformat": 4, "nbformat_minor": 5}, open(OUT, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
import ast
for c in CELLS:
    if c["cell_type"] == "code":
        ast.parse(c["source"])
print("wrote", OUT.name, len(CELLS), "cells")
