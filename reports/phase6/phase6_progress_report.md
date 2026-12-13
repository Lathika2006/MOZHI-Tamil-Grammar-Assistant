# Error classification: experiment report

Data, models, test results and limitations of the classification experiments.

## 1. Task and data

**Task**
- **Input:** one Tamil sentence.
- **Output:** 8 binary labels: RWE_M, RWE_KN (real-word errors); SE_VA, SE_VD (sandhi errors); NWE_INS, NWE_SUB, NWE_DEL, NWE_TPN (non-word errors).
- A sentence may carry labels from several families, but at most one label per family.
- An all-zero prediction means "no error detected".

**Dataset:** TamilSpell v1. Splits are group-disjoint, by sentence-group `component_id`, so no base sentence crosses splits.

| Split | Error sentences | Sentence groups | Distinct correct sentences | Error-free sentences used |
|---|---|---|---|---|
| train | 1,617,926 | 4,595 | 4,812 | 4,699 available |
| validation | 202,245 | 607 | 628 | 612 |
| test | 202,240 | 573 | 601 | 586 |

- Error-free examples are the distinct correct sentences of the same split, excluding the few that also occur as an incorrect sentence (113, 16 and 15).
- **Label prevalence** in the full splits is identical across train, validation and test (relative difference ≤ 0.02%):
  - RWE_M 47.1%, RWE_KN 8.9%, SE_VA 15.3%, SE_VD 15.4%;
  - NWE_INS 57.4%, NWE_SUB 34.7%, NWE_DEL 4.2%, NWE_TPN 3.5%.

**Training and evaluation subsets** (seed 42; nested 1k ⊂ 10k ⊂ 100k; error-free ≤ 10%, drawn from sampled groups only)

| Set | Examples | Error-free | Groups | Use |
|---|---|---|---|---|
| train_1k | 1,100 | 100 | 1,000 | pilot (P0) |
| train_10k | 11,000 | 1,000 | 4,595 | embedding and learning-rate comparison (E1) |
| train_100k | 104,699 | 4,699 | 4,595 | main experiment (M1) |
| val_dev_20k | 20,612 | 612 | 607 | early stopping and model selection |
| validation_full | 202,857 | 612 | 607 | threshold tuning and validation results |
| test_full | 202,826 | 586 | 573 | final held-out evaluation, used once |

- train_100k label prevalence (group-spread sampling):
  - RWE_M 43.3%, RWE_KN 11.7%, SE_VA 25.6%, SE_VD 24.5%;
  - NWE_INS 23.9%, NWE_SUB 23.9%, NWE_DEL 22.9%, NWE_TPN 21.6%.
- Subset checks: 26/26 PASS (nesting, no train/validation text overlap, all 8 labels present).

## 2. Models and hyperparameters

**IndicBERT v2 (primary)**

| Item | Value |
|---|---|
| Model | `ai4bharat/IndicBERTv2-MLM-only`, revision `8598f13f…` (MIT), BERT-base, 278.0M parameters |
| Head | linear layer, 8 sigmoid outputs |
| Loss | BCEWithLogits with per-label `pos_weight` = sqrt(neg/pos) on the training subset, capped at 10 (100k: 1.15–2.75) |
| Word embeddings (M1) | **frozen**; 86.0M of 278.0M parameters trainable (rule: frozen unless full fine-tuning ≥ 1 point better on 10k) |
| Optimizer | AdamW, lr **5e-5** (chosen from 2e-5 / 3e-5 / 5e-5 on 10k), weight decay 0.01 (not on bias/LayerNorm), eps 1e-8 |
| Schedule | linear warmup 6%, then linear decay to 0 |
| Batch / epochs | 64 / **2** (M1, 3,272 steps); 3 for P0 and E1 |
| Max length / clipping | 32 tokens (no sentence truncated; max 26) / gradient norm 1.0 |
| Precision / seed | fp16 (T4) / 42 |
| Evaluation and selection | val_dev every ¼ epoch, macro-F1 at 0.5, early-stopping patience 3; M1 best = final step 3272 |
| Hardware | Kaggle, NVIDIA T4 (GPU 0); 777.5 samples/s; peak 2.56 GB |

**Baseline: TF-IDF + One-vs-Rest LinearSVC**
- **Features:** character n-grams 2–5 within word boundaries (≤ 500k) plus word 1–2-grams on whitespace tokens (≤ 200k).
  - Sublinear TF, min_df 2, no lowercasing or accent stripping.
  - The vectorizer is fitted on the training subset only.
- **Hyperparameter selection:** grid C ∈ {0.03, 0.1, 0.3, 1.0} × class_weight ∈ {none, balanced}, selected by val_dev macro-F1 at score 0. The selected values are in each `BL_*/results/training_summary.json`.

**Thresholds (protocol v2, identical for both models)**
- **Objective:** per-label thresholds maximising macro-F1 on validation_full.
- **Limit:** error-free sentences flagged must not exceed the model's own count at its default threshold (0.5 or score 0).
- **Candidate grid:** 199 score quantiles plus the default plus a never-fire value.
- **Honest estimate:** 2-fold group-disjoint cross-fitting.
- **Final thresholds:** tuned once on all of validation; for M1, 87/612 error-free sentences flagged (limit 101).

**Final M1 thresholds**

| Label | Threshold |
|---|---|
| RWE_M | 0.3666 |
| RWE_KN | 0.4561 |
| SE_VA | 0.9817 |
| SE_VD | 0.9030 |
| NWE_INS | 0.2351 |
| NWE_SUB | 0.4985 |
| NWE_DEL | 0.9447 |
| NWE_TPN | 0.9731 |

## 4. Held-out test results (evaluated once, thresholds fixed on validation)

**Setup**
- test_full = 202,826 sentences, 586 of them error-free.
- IndicBERT weights: `best/` at step 3272, SHA-256 verified when loaded.

**Summary metrics**

| Model | Thresholds | macro-AP | macro-F1 | micro-F1 | weighted-F1 | exact match | Hamming | error-free flagged | family conflicts |
|---|---|---|---|---|---|---|---|---|---|
| **IndicBERT M1_100k** | **v2 (validation)** | **0.9014** | **0.8415** | **0.8536** | **0.8555** | **0.5912** | **0.0706** | **13.8% (81/586)** | 7.7% |
| IndicBERT M1_100k | default 0.5 | 0.9014 | 0.7855 | 0.8328 | 0.8394 | 0.5803 | 0.0793 | 15.5% | 6.4% |
| TF-IDF + LinearSVC BL_M1_100k | v2 (validation) | 0.8523 | 0.8283 | 0.8362 | 0.8410 | 0.5178 | 0.0784 | 32.3% (189/586) | 7.7% |
| TF-IDF + LinearSVC BL_M1_100k | default 0 | 0.8523 | 0.8008 | 0.8269 | 0.8325 | 0.5057 | 0.0828 | 32.8% | 9.9% |

**Per-label F1 on test (v2 thresholds)**

| Label | IndicBERT | Baseline | Δ (points) |
|---|---|---|---|
| RWE_M | **0.785** | 0.712 | +7.3 |
| RWE_KN | **0.672** | 0.554 | +11.8 |
| SE_VA | **0.983** | 0.976 | +0.7 |
| SE_VD | **0.974** | 0.965 | +0.9 |
| NWE_INS | 0.913 | **0.924** | −1.1 |
| NWE_SUB | 0.807 | **0.842** | −3.5 |
| NWE_DEL | 0.789 | **0.794** | −0.5 |
| NWE_TPN | 0.809 | **0.859** | −5.0 |

**Findings**
1. **IndicBERT is the better final model on test.**
   - Gains over the baseline: macro-F1 +1.3 points, micro-F1 +1.7, exact match +7.3, macro-AP +4.9.
   - It flags **less than half** as many error-free sentences (13.8% vs 32.3%).
2. **The gains are in context-dependent errors.**
   - IndicBERT is clearly better on real-word errors (RWE_M +7.3, RWE_KN +11.8), which require sentence context.
   - The character-n-gram baseline remains better on surface non-word errors, especially transposition (−5.0) and substitution (−3.5).
   - The two models are therefore complementary. An ensemble was not part of the approved plan and was not tested.
3. **Validation transferred to test.**
   - M1 macro-F1 was 0.8423 on validation (cross-fitted) and 0.8415 on test.
   - Error-free false alarms were 14.4% on validation and 13.8% on test.
   - The baseline went from 0.8370 to 0.8283.
   - Thresholds tuned only on validation did not over-fit.
4. **Threshold tuning helped both models without raising false alarms.** On test, IndicBERT macro-F1 rose from 0.7855 to 0.8415 (+5.6) and the baseline from 0.8008 to 0.8283 (+2.8). False alarms went down for both (IndicBERT 15.5% → 13.8%; baseline 32.8% → 32.3%).
5. **Hardest label:** RWE_KN, at 0.672 for IndicBERT and 0.554 for the baseline.

## 5. Learning curve and design comparisons (validation)
- **Learning curve (v2 macro-F1)** for 1k → 10k → 100k:
  - IndicBERT: 0.339 → 0.732 → 0.842;
  - baseline: 0.635 → 0.734 → 0.837.
- The baseline is far better with little data; the models are level at 10k; IndicBERT leads at 100k. Macro-AP shows the same pattern: IndicBERT 0.468 → 0.782 → 0.899, baseline 0.666 → 0.782 → 0.863.
- The IndicBERT 1k point used lr 3e-5; the others used 5e-5.
- **Embeddings (10k, lr 3e-5, val_dev):** full fine-tuning 0.7228 vs frozen 0.7188, a gap below the 1-point rule. Frozen is about 2× faster (779 vs 404 samples/s) and uses half the GPU memory (2.5 vs 5.2 GB).
- **Learning rate (10k, frozen, val_dev):** 2e-5 0.6344; 3e-5 0.7188; **5e-5 0.7604**.

## 8. Limitations
- **Synthetic errors.** All errors are generated on about 6,000 base sentences (4,812 train, 628 validation, 601 test distinct correct sentences). Groups are disjoint across splits, but performance on real learner or OCR text has not been measured.
- **Error-free false alarms.** IndicBERT still flags 13.8% of error-free test sentences. This rate rests on only 586 test (612 validation) error-free sentences, so it is uncertain by about ±1.4 points. The RAG stage should treat predictions as hints, not verdicts.
- **Single seed.** Each configuration was trained once (seed 42).
  - Version 6.3.0 (section 10) adds confidence intervals and significance tests over the **test sentences**: a paired group bootstrap and a permutation test, from the saved predictions.
  - These cover sampling variation in the test data only, not variation between training runs (seeds), which was not measured.
- **Constrained search spaces.**
  - Learning rate 5e-5 is the top of the approved grid.
  - Full fine-tuning was tested only at 3e-5.
  - M1 used 2 epochs and was still improving slightly at the end.
- **Independent sigmoid outputs.** They can predict two labels from one family, which never occurs in the data (7.7% of test sentences for IndicBERT).
- **Threshold limit.** The false-alarm limit is relative to each model's default threshold, so the baseline was allowed a higher false-alarm rate.
- **Label mix.** Validation and test share the same natural label mix as train. Text with a different error distribution may need re-tuned thresholds.
- **Hardware.** Results come from one GPU type (T4, fp16) and library set (torch 2.11, transformers 5.20). Bit-exact reproducibility across hardware is not claimed.
- **Baseline score type.** The baseline's scores are uncalibrated SVM decision values; IndicBERT's probabilities were not calibrated either.
