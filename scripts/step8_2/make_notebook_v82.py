"""Generate prototype_v82.ipynb from the setup cells of prototype_v81.ipynb (only read).   python ... [--force]"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "prototype_v82.ipynb"
old = json.load(open(ROOT / "prototype_v81.ipynb", encoding="utf-8"))
setup = ["".join(c["source"]) for c in old["cells"] if c["cell_type"] == "code"]
CELLS = []


def cell(kind, text):
    c = {"cell_type": kind, "id": f"p82-{len(CELLS):02d}", "metadata": {}, "source": text.strip("\n")}
    CELLS.append(c | ({"execution_count": None, "outputs": []} if kind == "code" else {}))


def swap(s, *pairs):
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit(f"prototype_v81.ipynb changed: expected exactly one {a[:60]!r}")
        s = s.replace(a, b)
    return s


cell("markdown", """
# MOZHI 8.2.0: hybrid correction compared with 8.1.0

```
sentence → IndicBERT classifier → sandhi rules (KB) → [classifier again if a rule fired] → E5 + ChromaDB retrieval
         → Qwen3-8B corrects what is left → conflict check → explanation (template; Qwen only where no template fits) → output
```

- Both versions run on the same sentences with the same frozen models, prompts and settings. Identical LLM calls are generated once and shared.
- Everything is saved after each sentence in `MyDrive/MOZHI/prototype/v8.2/`. After a disconnect, run again from §1: nothing is generated twice. Nothing is written to `llm/`, `rag/` or `prototype/v8.1/`.
- §6 is a development run (63 sentences already seen while building). **§7 is the held-out comparison (171 new sentences).** Do not change code or sentences after looking at §7.
- The sentences are not expert-checked. The optional review CSV is applied when it is uploaded **before the first run of §7**; afterwards the set is frozen.

**Upload first** (Google Drive):

| From the project folder | To |
|---|---|
| `scripts/step8_2/mozhi_hybrid/*.py` | `MyDrive/MOZHI/code/step8_2/mozhi_hybrid/` |
| `scripts/step8_1/mozhi_proto/*.py` | `MyDrive/MOZHI/code/step8_1/mozhi_proto/` |
| `dataset/prototype_eval/v1/fresh_examples.jsonl` | `MyDrive/MOZHI/data/prototype_eval/v1/` |
| `dataset/prototype_eval/v2/final_examples.jsonl` | `MyDrive/MOZHI/data/prototype_eval/v2/` |
| `dataset/prototype_eval/v2/review_final_examples.csv` (if you checked it) | `MyDrive/MOZHI/data/prototype_eval/v2/` |

Use a **T4**. Expected time: §2–§5 about 15 min, §6 about 35 min, §7 about 85 min, §8 about 45 min.
""")
cell("code", swap(setup[0],
     ("APPROVE_GPU_RUN = False            # 63 sentences, one LLM", "APPROVE_DEV_RUN = False            # §6: 63 development sentences, about 35 min\n"
      "APPROVE_FINAL_RUN = False          # §7: 171 held-out sentences, about 85 min\n"
      "APPROVE_ABLATIONS = False          # §8: 8.2.0 without RAG and without the classifier, about 45 min"),
     ("while the two approvals are False", "while the approvals are False"), ('EXPECTED_PROTO = "8.0.0"', 'EXPECTED_PROTO, EXPECTED_HYBRID = "8.0.0"'),
     ('"8.1.0"', '"8.1.0", "8.2.0"')))
cell("markdown", "## 2. Dependencies\nSame versions as Phase 8. If the cell asks for a restart, restart and run again from §1.")
cell("code", setup[1])
cell("markdown", "## 3. Runtime and GPU")
cell("code", setup[2])
cell("markdown", "## 4. Google Drive and code")
cell("code", swap(setup[3],
     ('"mozhi_proto": ("code", "step8_1", "mozhi_proto")}', '"mozhi_proto": ("code", "step8_1", "mozhi_proto"),\n         "mozhi_hybrid": ("code", "step8_2", "mozhi_hybrid")}'),
     ('("mozhi_proto", ("scripts", "step8_1", "mozhi_proto"))):', '("mozhi_proto", ("scripts", "step8_1", "mozhi_proto")),\n                       ("mozhi_hybrid", ("scripts", "step8_2", "mozhi_hybrid"))):'),
     ("import mozhi6, mozhi_rag, mozhi_llm, mozhi_proto\n", "import mozhi6, mozhi_rag, mozhi_llm, mozhi_proto, mozhi_hybrid\n"),
     ("(mozhi_proto, EXPECTED_PROTO)):", "(mozhi_proto, EXPECTED_PROTO), (mozhi_hybrid, EXPECTED_HYBRID)):"),
     ("mozhi_proto {mozhi_proto.__version__}", "mozhi_proto {mozhi_proto.__version__} | mozhi_hybrid {mozhi_hybrid.__version__}")))
cell("markdown", "## 5. Frozen settings and sentences (read-only)")
s5 = setup[4]
cell("code", s5[:s5.index("_fx = CTX.p(")] + """from mozhi_hybrid import evaluate as EVL, flow as FL2
def _text(rel):
    b = STORE.read_bytes(rel)
    return b.decode("utf-8") if b is not None else None
for _rel in ("data/prototype_eval/v1/fresh_examples.jsonl", "data/prototype_eval/v2/final_examples.jsonl"):
    assert STORE.stat(_rel), f"upload MyDrive/MOZHI/{_rel} first"
DEV, _ = EVL.load_items(_text("data/prototype_eval/v1/fresh_examples.jsonl"))
FINAL, REVIEW = EVL.load_items(_text("data/prototype_eval/v2/final_examples.jsonl"), _text("data/prototype_eval/v2/review_final_examples.csv"))
META = {"versions": VERSIONS, "hardware": B.hardware_signature(PLATFORM), "review": REVIEW}
print(f"{len(DEV)} development and {len(FINAL)} held-out sentences | review of the held-out set: {REVIEW}")
print(_cfg["model"], "R =", _cfg["r"], "|", _cfg["fingerprint"], "| code", EVL.code_hash())

SV8 = None
def services():
    # Classifier, E5, ChromaDB, KB and Qwen3-8B, loaded once.
    global SV8
    if SV8 is None:
        from mozhi6 import infer as minfer
        SV8 = P.demo_services(CTX, minfer)
    return SV8
def ready(flag, name):
    if not (APPROVE_MODEL_DOWNLOADS and flag):
        print(f"not started: set APPROVE_MODEL_DOWNLOADS and {name} to True in §1, then run §1 and this cell")
        return False
    CTX.approvals = C.Approvals(download_models=True)
    return True
""")
cell("markdown", "## 6. Development run (GPU)\nChecks that both versions work with the real model. Look at the failures and a few outputs before §7.")
cell("code", """
# §6 Development sentences.
DEV_REPORT = None
if ready(APPROVE_DEV_RUN, "APPROVE_DEV_RUN"):
    DEV_REPORT = EVL.evaluate(STORE, services(), "dev", DEV, _cfg["fingerprint"], meta=META)
    print(EVL.table(DEV_REPORT))
    print("saved:", "MyDrive/MOZHI/" + DEV_REPORT["path"] + ".json")
    _sv = FL2.from_phase8(SV8, EVL.CachedBackend(SV8.backend, STORE, _cfg["fingerprint"]))
    for x in DEV[:1] + DEV[40:42]:                                     # complete outputs, answered from the cache
        print(json.dumps(FL2.run(x["text"], _sv), ensure_ascii=False, indent=1))
""")
cell("markdown", "## 7. Held-out comparison (GPU)\nThe sentences are frozen at the first run. The primary measure is letter-level F0.5 (8.2.0 minus 8.1.0).")
cell("code", """
# §7 Held-out comparison of 8.1.0 and 8.2.0.
REPORT = None
if ready(APPROVE_FINAL_RUN, "APPROVE_FINAL_RUN"):
    print("held-out set:", EVL.freeze_final(STORE, FINAL, REVIEW))
    REPORT = EVL.evaluate(STORE, services(), "final", FINAL, _cfg["fingerprint"], meta=META)
    for _s in ("all", "sandhi_errors", "no_sandhi_error", "two_or_more_errors", "source:tamilspell_unused", "source:real_phrases", "source:drafted_v2"):
        print(EVL.table(REPORT, _s), "\\n")
    print(json.dumps({k: REPORT["results"][k] for k in ("primary", "secondary", "sentences", "explanations")}, ensure_ascii=False, indent=1))
    print("saved:", "MyDrive/MOZHI/" + REPORT["path"] + ".json, _rating_sheet.csv, _rating_key.csv")
""")
cell("markdown", "## 8. Contribution of the classifier and of RAG (GPU, optional)\nRuns 8.2.0 without retrieved rules, and without the classifier, on the same held-out sentences. §7 results are read from Drive, not repeated.")
cell("code", """
# §8 Ablations.
if ready(APPROVE_FINAL_RUN and APPROVE_ABLATIONS, "APPROVE_FINAL_RUN and APPROVE_ABLATIONS"):
    EVL.freeze_final(STORE, FINAL, REVIEW)
    ABL = EVL.evaluate(STORE, services(), "final", FINAL, _cfg["fingerprint"], ablations=True, meta=META)
    print(EVL.table(ABL))
    print(json.dumps(ABL["results"]["contribution"], ensure_ascii=False, indent=1))
""")
cell("markdown", "## 9. Release the GPU\nThen stop the session.")
cell("code", "# §9\nCTX.models.release()\nSV8 = None")
if OUT.exists() and "--force" not in sys.argv:
    raise SystemExit(f"{OUT.name} exists (use --force)")
for c in CELLS:
    if c["cell_type"] == "code":
        ast.parse(c["source"])
json.dump({"cells": CELLS, "metadata": old["metadata"], "nbformat": 4, "nbformat_minor": 5}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", OUT.name, len(CELLS), "cells")
