# MOZHI: Explainable Tamil Grammar Correction

MOZHI (மொழி) checks Tamil sentences, suggests corrections and explains the grammar rule behind each rule-based correction. It combines deterministic sandhi and spelling rules, a fine-tuned IndicBERT error classifier, rule retrieval and a large language model in one pipeline, with a web dashboard and a command-line interface.

![A sentence with one rule-based correction and one AI suggestion](reports/phase10/screenshots/rule_and_ai_result.png)

> **Research prototype.** The rules, corrections and explanations have not yet been validated by a Tamil language expert. AI-generated content is not independently verified. See [Known limitations](#known-limitations).

## Contents

- [Problem statement](#problem-statement)
- [Objectives](#objectives)
- [Key features](#key-features)
- [System architecture](#system-architecture)
- [Technologies](#technologies)
- [Installation](#installation)
- [Usage](#usage)
- [Hybrid AI mode](#hybrid-ai-mode)
- [Experimental results](#experimental-results)
- [Project structure](#project-structure)
- [Tests](#tests)
- [Known limitations](#known-limitations)
- [Future enhancements](#future-enhancements)
- [Licence and sources](#licence-and-sources)
- [References and acknowledgements](#references-and-acknowledgements)

## Problem statement

Written Tamil marks many word boundaries with sandhi: a consonant is added or left out depending on the grammar of the neighbouring words. Similar-sounding letters and short and long vowels cause further errors, and many of these produce another valid word. A dictionary check cannot find such errors, and a corrected word alone does not tell the writer which rule applies. Language models can suggest corrections, but their suggestions and explanations are not always right.

MOZHI studies how far grammar rules, an error classifier, rule retrieval and a language model can be combined so that corrections come with a traceable reason.

## Objectives

- Detect and correct common Tamil errors: sandhi (joining), spelling and real-word errors.
- Explain each rule-based correction with the matching rule, its application to the sentence and its source.
- Keep rule-based corrections and AI suggestions clearly apart.
- Measure what each component contributes, including where it does not help.
- Use only free software and free computing services.

## Key features

- **Three modes:** rules only (local, immediate), Hybrid AI (rules and AI models on a GPU) and saved results (recorded model outputs, always marked as not live).
- **Explanations for the actual sentence:** rule, steps, rule ID and source references.
- **Clear labels:** every correction is marked "Rule-based correction" or "AI suggestion". AI-generated explanations stay closed until opened.
- **Open uncertainty:** partial corrections and possible errors are reported as such.
- **Fault tolerance:** the rule result stays available when the AI models are offline, and an interrupted request is resumed by the next worker.
- **Two interfaces:** a responsive dashboard with English and Tamil labels, light and dark, and a terminal program with the same information.

## System architecture

```mermaid
flowchart LR
    S[Tamil sentence] --> C[IndicBERT<br/>error classifier]
    C --> R[Sandhi and<br/>spelling rules]
    R --> E[Rule retrieval<br/>E5 + ChromaDB]
    E --> L[Qwen3-8B<br/>further suggestions]
    L --> V[Validation<br/>and merging]
    V --> X[Explanations]
    X --> O[Structured result]
```

1. **Classifier:** estimates which of eight error categories are present.
2. **Rules:** correct sandhi errors and some fixed spellings. Rules-only mode uses just this step and needs no AI model.
3. **Retrieval:** finds related entries in a Tamil grammar knowledge base, guided by the predicted categories.
4. **Language model:** suggests further corrections.
5. **Validation:** removes changes that fail the safety checks. Rule corrections are explained from rule templates.

LangGraph connects the steps and handles failures of single components. The dashboard and the terminal use a local FastAPI backend and Python package. In Hybrid AI mode they exchange request files with a GPU worker through Google Drive, so no public server is needed.

| Category | Error type |
|---|---|
| `SE_VA`, `SE_VD` | Sandhi: missing or extra joining consonant |
| `NWE_INS`, `NWE_DEL`, `NWE_SUB`, `NWE_TPN` | Non-word: extra, missing, wrong or swapped letter |
| `RWE_M`, `RWE_KN` | Real-word: similar-sounding letters, short and long vowels |

### Dashboard

| Rules only | Hybrid AI, saved result |
|---|---|
| ![Result of the rules-only mode](reports/phase10/screenshots/rules_only_result.png) | ![Result with a rule-based correction and an AI suggestion](reports/phase10/screenshots/rule_and_ai_result.png) |

## Technologies

| Area | Used |
|---|---|
| Classification | IndicBERT v2, PyTorch, Transformers; TF-IDF + LinearSVC as the baseline |
| Retrieval | multilingual-E5-base, ChromaDB |
| Language model | Qwen3-8B-AWQ with vLLM, without fine-tuning |
| Orchestration | LangGraph, JSON Schema |
| Application | FastAPI, Uvicorn, HTML, CSS, JavaScript |
| Computing | Local computer for rules and interface; Kaggle T4 GPU for the AI models |

## Installation

Requirements: Python 3.11 or newer. Rules-only mode, saved results and the evaluation page need no GPU and no internet connection.

```bash
git clone https://github.com/Lathika2006/MOZHI-Tamil-Grammar-Assistant.git
cd MOZHI-Tamil-Grammar-Assistant
python -m pip install -r scripts/step10/requirements.txt
```

## Usage

### Dashboard

```bash
python scripts/step10/run_dashboard.py --open
```

The dashboard opens at `http://127.0.0.1:8010/` and is reachable only from the same computer. Use `--port` to choose another port and Ctrl+C to stop.

### Terminal

```bash
# one sentence, rules only
python scripts/step10/mozhi_cli.py "நான் அவளை கூப்பிட்டேன்"

# Hybrid AI (needs a running GPU worker)
python scripts/step10/mozhi_cli.py "நான் அவளை கூப்பிட்டேன்" --mode hybrid

# list the recorded results, and show one with its AI explanation
python scripts/step10/mozhi_cli.py --mode replay
python scripts/step10/mozhi_cli.py --mode replay --example L4 --show-ai

# saved evaluation results
python scripts/step10/mozhi_cli.py --evaluation
```

| Option | Effect |
|---|---|
| `--lang ta` | Tamil labels |
| `--links` | Web addresses of the rule sources |
| `--json` | Complete structured result |
| `--status` | Shows whether the GPU worker is online |

### Example

```text
Original:   நான் அவளை கூப்பிட்டேன்
Corrected:  நான் அவளைக் கூப்பிட்டேன்

அவளை -> அவளைக்    Rule-based correction, category SE_VA, rule MZ-VA-001
  1. அவளை + கூப்பிட்டேன்
  2. இரண்டாம் வேற்றுமை உருபு 'ஐ' + வல்லினம் 'க' → 'க்' மிகும்
  3. அவளை + க் = அவளைக்
```

## Hybrid AI mode

This mode needs a Kaggle account with a T4 GPU, a Google Drive account and the trained project artifacts: the exported classifier, the rule embeddings and the saved configurations. They are not included in the repository. See [Model artifacts](#model-artifacts).

1. Create an OAuth client of type "Desktop app" in Google Cloud and run `python scripts/step6/drive_auth_local.py --client <client-file>` once. It creates an access token in `mozhi_secrets` in your user folder. Set `MOZHI_GDRIVE_TOKEN_FILE` if you keep the token elsewhere.
2. Add the token to Kaggle as a secret, as described in the script.
3. Copy the files listed at the top of `mozhi_worker.ipynb` to Google Drive.
4. Run `mozhi_worker.ipynb` with a T4 GPU, sections 1 to 5 and then 7. Section 6 is an optional consistency check.
5. Start the dashboard with the connection:

```bash
python scripts/step10/run_dashboard.py --open --hybrid
```

A sentence usually takes 30 to 60 seconds. Stop the worker and the Kaggle session afterwards to save GPU time.

### Model artifacts

The base models are downloaded from Hugging Face by the notebooks. The other artifacts have to be created, in this order. All of them are stored in the folder `MOZHI` of your Google Drive.

| Step | Run | Result |
|---|---|---|
| 1 | Obtain [TamilSpell](https://discovery.dundee.ac.uk/en/datasets/tamilspell-a-tamil-spelling-error-corpus/) and place its text files in `dataset/raw/tamilspell/` | Raw data |
| 2 | `preprocess_tamilspell.py`, `clean_tamilspell.py`, `merge_tamilspell.py`, then the scripts in `scripts/step4/`, `step5/` and `step6/step6_make_subsets.py` | Data splits and training subsets |
| 3 | `model.ipynb` (GPU) | Classifier in `experiments/tamilspell_v1/M1_100k/export_v2/` |
| 4 | `scripts/step7/rag_eval/build_eval_queries.py`, then `rag.ipynb` | Rule embeddings and ChromaDB collection in `rag/` |
| 5 | `scripts/step8/llm_eval/build_llm_eval.py`, then `llm.ipynb` (GPU) | Word list in `data/llm_eval/v1/`, configuration in `llm/config/` |
| 6 | `scripts/step8_1/build_fresh_examples.py` | Development sentences for the consistency check |

- Each script and notebook describes its inputs and the files to upload at the top.
- Duplicate rows were removed between cleaning and merging. The script for that step is not available, so a rebuilt dataset may differ from the one used here. Step 4 marks remaining duplicates.
- The worker compares fingerprints with the original configuration. With newly created artifacts and the public edition of the knowledge base, the expected values in section 1 of `mozhi_worker.ipynb` may need to be changed.
- The complete rebuild has not been repeated on a fresh account.

### Security and privacy

- The token grants access to the whole Google Drive of the account. Use a separate account if possible, and never commit the token or the OAuth client file. The program refuses a token inside the project folder.
- In Hybrid AI mode, sentences pass through your Google Drive and Kaggle session. Request files are moved to the Drive trash after delivery. In the other modes, sentences stay on the computer.

### Troubleshooting

| Message | Solution |
|---|---|
| A Python package is missing | Run the installation command again |
| Hybrid AI is offline | Start section 7 of `mozhi_worker.ipynb`; the status updates within about a minute |
| Google Drive cannot be reached | Check the internet connection and the token |
| The Kaggle worker is not connected | Run section 7 again; the sentence continues if the worker is back within 10 minutes |

## Experimental results

All values come from saved evaluation runs. The three experiments use different data and cannot be compared with each other.

### Error classification

TamilSpell test split, 202,826 sentences. Both models were trained on the same 100,000-sentence subset.

| Model | Macro-F1 | Macro-AP | Exact match | Error-free sentences flagged |
|---|---|---|---|---|
| **IndicBERT v2** | **0.8415** | **0.9014** | **0.5912** | **13.8%** |
| TF-IDF + LinearSVC | 0.8283 | 0.8523 | 0.5178 | 32.3% |

IndicBERT is stronger on real-word errors. The baseline is stronger on non-word errors.

### Rule retrieval

135 held-out queries, multilingual-E5-base.

| Strategy | MRR@10 |
|---|---|
| Semantic search only | 0.2459 |
| Filtered by predicted category | 0.3784 |
| **Boosted by predicted category** | **0.4072** |

Both classifier-guided strategies are significantly better than semantic search alone (Holm-adjusted p = 0.0006). The difference between them is not significant (p = 0.099).

### Correction

Held-out set of 161 sentences, 120 of them with errors. F0.5 is measured on letters.

| System | Precision | Recall | F0.5 | Fully corrected | Correct sentences changed |
|---|---|---|---|---|---|
| Classifier + retrieval + LLM | 0.50 | 0.14 | 0.327 | 14 of 120 | 2 of 41 |
| Rules only (post-hoc) | 1.00 | 0.29 | 0.676 | 27 of 120 | 0 of 41 |
| **Full hybrid system** | 0.80 | 0.42 | **0.681** | **41 of 120** | **0 of 41** |

- Adding the grammar rules improved F0.5 by 0.354 (95% CI 0.265 to 0.460, p < 0.001).
- The improvement is confined to sentences with sandhi errors. Sentences with only other errors did not improve (9 of 58 fully corrected before and after).
- The full system and the rules alone do not differ significantly in F0.5 (post-hoc, p = 0.70). The full system corrected 14 more sentences completely.

### System check

These checks concern the software, not accuracy. With the real models on a Kaggle T4, 63 of 63 development outputs were reproduced, 10 of 10 new sentences passed through the complete path, and a deliberately interrupted request was completed by a second worker.

## Project structure

| Path | Content |
|---|---|
| `dashboard/` | Web interface and recorded examples |
| `knowledge_base/` | Tamil grammar rules with sources (public edition) |
| `*_tamilspell.py`, `scripts/step3/` to `step5/` | Dataset preparation |
| `scripts/step6/` | Training subsets, classifier training and evaluation |
| `scripts/step7/` | Rule retrieval |
| `scripts/step8/`, `step8_1/`, `step8_2/` | Language model, grammar rules, hybrid correction |
| `scripts/step9/`, `step9_1/` | LangGraph pipeline and structured output |
| `scripts/step10/` | Backend, Drive connection, GPU worker, terminal program, tests |
| `reports/` | Experiment reports and saved results |
| `*.ipynb` | Training, evaluation and worker notebooks |

The knowledge base is a public edition. In 54 of its 103 entries, some explanations or examples are withheld because they contain phrases from cited sources for which permission has not been obtained. The corrections of the grammar rules do not depend on these fields. The experiments used the complete version, so retrieval results with the public edition may differ.

The datasets, the assembled evaluation sets and the model weights are not part of the repository. The notebooks are published without their outputs.

## Tests

```bash
python -m pip install httpx playwright
python scripts/step10/tests/test_mozhi_app.py
python scripts/step10/tests/test_dashboard_ui.py      # needs Chrome or Edge
```

These tests use a stand-in for the AI models and need no GPU. The test files in the other `scripts/` folders also need evaluation data that is not published. `gpu_e2e_check.py` and `gpu_recovery_check.py` in `scripts/step10/` repeat the system check with the real models.

## Known limitations

- **Coverage:** 41 of 120 sentences with errors were fully corrected. Spelling, agreement and meaning errors are often not detected, and some sandhi errors are missed too.
- **No expert validation:** no Tamil expert or other human reviewer has scored the rules, corrections or explanations.
- **Evaluation data:** the correction set is small and was reviewed with AI assistance. About half of its sentences were drafted by the AI assistant that also drafted the rules.
- **Synthetic training data:** the classifier was trained on generated errors. Its performance on real learner text has not been measured.
- **AI explanations:** explanations written by the language model are often incorrect. They are therefore closed by default and labelled.
- **Hybrid AI mode:** it processes one sentence at a time and depends on a Kaggle session.
- **Interface:** the Tamil labels have not been reviewed, and the evaluation page is in English only.

## Future enhancements

- Expert review of the rules, test data and explanations
- A larger independent test set with real learner sentences
- Better correction of non-word and real-word errors
- Sandhi rules for compound words and further contexts
- A study with Tamil learners
- A hosted version without a manual GPU session

## Licence and sources

No licence has been added to this repository yet. Until one is added, no permission to reuse the code or the knowledge base is granted. See [NOTICE.md](NOTICE.md) for the sources and terms of third-party material.

## References and acknowledgements

- **TamilSpell:** Yazhmozhi V M, *TamilSpell: A Tamil Spelling Error Corpus*, University of Dundee. The error categories of MOZHI follow this corpus.
- **Related thesis:** Yazhmozhi V M, *A Neuro-Symbolic Approach to Address Sandhi and Context-Sensitive Errors in Tamil*, PhD thesis, University of Dundee, 2026.
- **Error-annotated Tamil data:** D. Murugesapillai, A. Ravinthirarasa, G. Dias and K. Sarveswaran, [Neural-based Tamil Grammar Error Detection](https://aclanthology.org/2021.pail-1.4), PAIL 2021 (related work).
- **Grammar sources:** Tamil Virtual Academy lessons, Tamil Nadu State Board textbooks, Nannūl and Tolkāppiyam in Tamil Wikisource, and the other works listed in the bibliography of the [knowledge base](knowledge_base/v1.2/MOZHI_Tamil_Grammar_Knowledge_Base.md).
- **Models:** [IndicBERT v2](https://huggingface.co/ai4bharat/IndicBERTv2-MLM-only) (AI4Bharat), [multilingual-E5-base](https://huggingface.co/intfloat/multilingual-e5-base) and [Qwen3-8B-AWQ](https://huggingface.co/Qwen/Qwen3-8B-AWQ) (Qwen).
- **Software:** PyTorch, Transformers, scikit-learn, vLLM, ChromaDB, LangGraph and FastAPI.

The knowledge base, the code and the test sentences were prepared with the help of an AI assistant.
