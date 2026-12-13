"""Generate langgraph_v90.ipynb from the setup cells of prototype_v82.ipynb (only read).   python ... [--force]"""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "langgraph_v90.ipynb"
old = json.load(open(ROOT / "prototype_v82.ipynb", encoding="utf-8"))
setup = ["".join(c["source"]) for c in old["cells"] if c["cell_type"] == "code"]
CELLS = []


def cell(kind, text):
    c = {"cell_type": kind, "id": f"g90-{len(CELLS):02d}", "metadata": {}, "source": text.strip("\n")}
    CELLS.append(c | ({"execution_count": None, "outputs": []} if kind == "code" else {}))


def swap(s, *pairs):
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit(f"prototype_v82.ipynb changed: expected exactly one {a[:60]!r}")
        s = s.replace(a, b)
    return s


cell("markdown", """
# MOZHI 9.0.0: check of the LangGraph pipeline with the real models

```
input check → IndicBERT classifier → grammar rules → [classifier again if a rule fired] → E5 + ChromaDB retrieval
            → Qwen3-8B (or rules only, if it is not available) → merge and checks → explanation → output → response
```

This notebook checks that the graph works with the real models and gives the same results as 8.2.0. It is **not** an accuracy evaluation: no held-out sentence is used, nothing is trained, and no frozen file is changed. It writes one report to `MyDrive/MOZHI/prototype/v9.0/reports/`.

| Check | What must hold |
|---|---|
| §6 Replay, 63 development sentences | The graph, the 8.2.0 code and the output saved in Phase 8.2 are identical. The saved LLM answers are used; none is generated. |
| §7 Live, 8 new sentences | Real LLM calls through the graph. The 8.2.0 code gives the same output from the same answers. |
| §8 Failures | LLM switched off, too slow and busy: the rule corrections still arrive, and the pipeline recovers. |

**Upload first:** `scripts/step9/mozhi_graph/*.py` to `MyDrive/MOZHI/code/step9/mozhi_graph/`. Everything else is already on Drive from Phase 8.2.

Use a **T4**. Expected time: about 30–40 minutes, most of it installation and model loading.
""")
s1 = re.sub(r"APPROVE_DEV_RUN.*\n(?:APPROVE_.*\n)+", "APPROVE_GPU_CHECK = False         # §6-§8: replay, 8 real sentences, failure checks\n", setup[0])
s1 = re.sub(r"APPROVE_MODEL_DOWNLOADS = \w+ *#", "APPROVE_MODEL_DOWNLOADS = False   #", s1)
cell("code", swap(s1, ("EXPECTED_HYBRID = ", "EXPECTED_HYBRID, EXPECTED_GRAPH = "), ('"8.1.0", "8.2.0"', '"8.1.0", "8.2.0", "9.0.0"'))
     + '\nEXPECTED_PIPELINE_CODE = "e9d9a62803ea77cf"       # mozhi_hybrid + mozhi_proto as evaluated in Phase 8.2')
cell("markdown", "## 2. Dependencies\nThe versions of Phase 8.2 plus LangGraph (free, open source). If the cell asks for a restart, restart and run again from §1.")
cell("code", swap(setup[1], ('PINS = {"chromadb": "1.5.9", "psutil": None}', 'PINS = {"chromadb": "1.5.9", "psutil": None, "langgraph": "1.1.3", "jsonschema": None}'),
                  ('"protobuf", "triton")', '"protobuf", "triton", "pydantic")'),
                  ('("xgrammar",)', '("xgrammar", "langgraph-checkpoint", "langchain-core", "langsmith")')))
cell("markdown", "## 3. Runtime and GPU")
cell("code", setup[2])
cell("markdown", "## 4. Google Drive and code")
s4 = re.sub(r"os\.path\s*\.join\(CODE_LOCAL, _pkg\)\)", "os.path.join(CODE_LOCAL, _pkg))", setup[3])
cell("code", swap(s4,
     ('"mozhi_hybrid": ("code", "step8_2", "mozhi_hybrid")}', '"mozhi_hybrid": ("code", "step8_2", "mozhi_hybrid"),\n         "mozhi_graph": ("code", "step9", "mozhi_graph")}'),
     ('("mozhi_hybrid", ("scripts", "step8_2", "mozhi_hybrid"))):', '("mozhi_hybrid", ("scripts", "step8_2", "mozhi_hybrid")),\n                       ("mozhi_graph", ("scripts", "step9", "mozhi_graph"))):'),
     ("mozhi_proto, mozhi_hybrid\n", "mozhi_proto, mozhi_hybrid, mozhi_graph\n"),
     ("(mozhi_hybrid, EXPECTED_HYBRID)):", "(mozhi_hybrid, EXPECTED_HYBRID), (mozhi_graph, EXPECTED_GRAPH)):"),
     ("mozhi_hybrid {mozhi_hybrid.__version__}", "mozhi_hybrid {mozhi_hybrid.__version__} | mozhi_graph {mozhi_graph.__version__}")))
cell("markdown", "## 5. Frozen settings and development sentences (read-only)")
s5 = setup[4]
cell("code", s5[:s5.index("from mozhi_hybrid import evaluate")] + """from mozhi_hybrid import evaluate as EVL, flow as FL2
from mozhi_graph import parity as PAR, response as RESP
assert EVL.code_hash() == EXPECTED_PIPELINE_CODE, f"mozhi_hybrid / mozhi_proto on Drive differ from Phase 8.2: {EVL.code_hash()}"
DEV, _ = EVL.load_items(STORE.read_bytes("data/prototype_eval/v1/fresh_examples.jsonl").decode("utf-8"))
META = {"versions": VERSIONS, "hardware": B.hardware_signature(PLATFORM), "llm_config": _cfg["fingerprint"], "rag_config": EXPECTED_RAG_FINAL_CONFIG}
print(f"{len(DEV)} development sentences | {_cfg['model']} R = {_cfg['r']} | {_cfg['fingerprint']} | pipeline {EVL.code_hash()} | graph {PAR.code_hash()}")

SV8, REPORTS = None, {}
def services():
    # Classifier, E5, ChromaDB, KB and Qwen3-8B, loaded once.
    global SV8
    if SV8 is None:
        from mozhi6 import infer as minfer
        SV8 = P.demo_services(CTX, minfer)
    return SV8
def ready():
    if not (APPROVE_MODEL_DOWNLOADS and APPROVE_GPU_CHECK):
        print("not started: set APPROVE_MODEL_DOWNLOADS and APPROVE_GPU_CHECK to True in §1, then run §1 and this cell")
        return False
    CTX.approvals = C.Approvals(download_models=True)
    return True
""")
cell("markdown", "## 6. Replay of the development sentences\nClassifier, E5, ChromaDB and the rules run for real; the LLM answers come from Phase 8.2.")
cell("code", """
# §6 Replay.
if ready():
    REPORTS["replay"] = PAR.replay(STORE, services(), DEV, _cfg["fingerprint"])
    _r = REPORTS["replay"]
    print({k: v for k, v in _r.items() if k != "rows"})
    for _x in [q for q in _r["rows"] if q["graph_vs_8_2_code"] or q["graph_vs_saved_output"]][:10]:
        print(json.dumps(_x, ensure_ascii=False)[:1500])
""")
cell("markdown", "## 7. New sentences with real LLM calls (GPU)\nRead the outputs, but do not count them as accuracy results: eight sentences cannot show that.")
cell("code", """
# §7 Live.
if ready():
    REPORTS["live"] = PAR.live(services())
    _r = REPORTS["live"]
    print({k: v for k, v in _r.items() if k != "rows"})
    for _x in _r["rows"]:
        _d = _x["response"]["display"]
        print(f"\\n{_x['id']} {_x['case']} | {_d['outcome']}\\n  {_d['original_text']}\\n  {_d['corrected_text']}")
        for _i in _d["items"]:
            _e = _i["explanation"]
            print(f"  - {_i['incorrect_text']} → {_i['corrected_text']} | {_i['correction']['label']['en']} | explanation: {_e['kind']}, {_e['visibility']} | {_e['rule_id']}")
        if _x["differences"]:
            print("  DIFFERENT FROM 8.2.0:", _x["differences"][:5])
    for _n in ("L3", "L8"):                                          # two complete responses, as the dashboard would receive them
        print(json.dumps(RESP.public(next(q for q in _r["rows"] if q["id"] == _n)["response"]), ensure_ascii=False, indent=1))
""")
cell("markdown", "## 8. Failure checks (GPU)\nThe time limit is set very low on purpose for one request. The cell then waits until that LLM call has ended.")
cell("code", """
# §8 Failures.
if ready():
    REPORTS["faults"] = PAR.faults(services())
    print("passed:", REPORTS["faults"]["passed"])
""")
cell("markdown", "## 9. Save the report")
cell("code", """
# §9 Report. Each run writes a new file.
if set(REPORTS) == {"replay", "live", "faults"}:
    _rel = PAR.save(STORE, REPORTS, META)
    print({k: ("PASS" if v["passed"] else "FAIL") for k, v in REPORTS.items()})
    print("saved:", "MyDrive/MOZHI/" + _rel)
else:
    print("run §6, §7 and §8 first; done:", sorted(REPORTS))
""")
cell("markdown", "## 10. Release the GPU\nThen stop the session.")
cell("code", "# §10\nCTX.models.release()\nSV8 = None")
if OUT.exists() and "--force" not in sys.argv:
    raise SystemExit(f"{OUT.name} exists (use --force)")
for c in CELLS:
    if c["cell_type"] == "code":
        ast.parse(c["source"])
json.dump({"cells": CELLS, "metadata": old["metadata"], "nbformat": 4, "nbformat_minor": 5}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", OUT.name, len(CELLS), "cells")
