# Rule retrieval: experiment report

Final configuration, results and limitations of the retrieval experiments.

## J2. Final RAG configuration (frozen, fingerprint `9e6290a4d74595ba`)

| Item | Value |
|---|---|
| Knowledge base | MOZHI Tamil Grammar KB v1.2 (103 entries, 100 eligible) |
| Embedding model | `intfloat/multilingual-e5-base` @ `d128750597153bb5987e10b1c3493a34e5a4502a` (`query:`/`passage:` prefixes) |
| Chunking | `e5_fields_v1` (208 chunks) |
| Vector store | ChromaDB 1.5.9, collection `mozhi_kb12_e5_base_e5_fields_v1_f04bcee9`, cosine, `ef_search` 1024 |
| Strategy | `label_boosted` |
| Parameters | n_candidates 20, m_per_label 5, λ 0.05, related_weight 0.5, λ_cross 0.0, taxonomy exclude, uncertain_factor 1.0, **K = 10** |
| Classifier | Phase 6 M1_100k `export_v2`, thresholds unchanged; predictions cached once |

## J3. Final results (supplied runtime evidence; 135 scored final queries, 118 groups)

**Embedding models (label_boosted, lenient MRR@10):**

| Model | MRR |
|---|---|
| E5-base | 0.4072 |
| E5-small | 0.3747 |
| MiniLM | 0.2116 |

**Strategies (E5-base, lenient MRR@10):**

| Strategy | MRR |
|---|---|
| Semantic only | 0.2459 |
| Label-filtered | 0.3784 |
| **Label-boosted (production)** | **0.4072** |
| Oracle-boosted (gold labels; reference only) | 0.5582 |

**Production retrieval (E5-base, label_boosted, ChromaDB):**

| Measure | Value |
|---|---|
| MRR, lenient | 0.4072 |
| MRR, strict | 0.3694 |
| Hit@1, lenient | 0.2593 |
| Hit@3, lenient | 0.4889 |
| Hit@5, lenient | 0.6148 |
| Hit@10, lenient | 0.7407 |
| Hit@10, strict | 0.6741 |
| Recall@10, lenient | 0.4633 |
| nDCG@10 | 0.3772 |

All 25 error-free final queries received no-error predictions and no label boosting.

**Paired comparisons on the final queries** (pre-specified in C8; computed by the audit cell from the saved per-query rows; group bootstrap and sign-flip permutation; Holm-adjusted over the six primary-metric tests):

| Comparison | Holm p | Reading |
|---|---|---|
| E5-base vs E5-small | 0.2857 | **not significant** |
| E5-base vs MiniLM | 0.0006 | significant |
| Label-boosted vs semantic | 0.0006 | significant |
| Label-filtered vs semantic | 0.0006 | significant |
| Label-boosted vs label-filtered | 0.0992 | **not significant** |
| Oracle-boosted vs label-boosted | 0.0006 | significant: classifier errors cost retrieval quality |

**Conclusions supported by the evidence:**

- Classification-guided retrieval, boosted or filtered, clearly outperforms semantic-only retrieval.
- **No significant difference** was shown between boosted and filtered after correction. Boosting is kept for production because it never removes rules: filtering can hide relevant rules when the classifier is wrong, and it is the pre-registered design. Boosting is not claimed to be superior.
- **E5-base was not significantly better than E5-small.** It was selected by the pre-registered dev rule, and E5-small is a defensible lighter alternative.
- The oracle gap (0.5582 vs 0.4072) measures the loss from imperfect classifier predictions.

## J4. Limitations (to be reported with the results)

1. **Annotation is AI-assisted** (Claude). There was no independent Tamil grammar expert validation. The constructed queries were AI-written and AI-reviewed.
2. **Coverage is imperfect.** About 26% of scored final queries have no lenient-relevant rule in the top 10 (Hit@10 0.7407), and only about 46% of the relevant rules are recovered (Recall@10). Grammar outside the KB (பண்புத்தொகை, இலக்கணப்போலி and others) cannot be retrieved.
3. **Retrieval quality does not establish correction or explanation accuracy.** Those are Phase 8 questions and need their own evaluation.
4. **The sets are small.** 67 dev and 160 final queries; short, templated TamilSpell sentences (median 4 words); single-label SE_VA only from constructed queries. Model and strategy selection is noisy.
5. **The classifier is fixed** (test macro-F1 0.8415, error-free false-alarm rate 0.1382) and cannot detect out-of-label errors.
6. **The KB is AI-compiled and source-checked**, not expert-reviewed.
7. **Precision and backends.** Per-query CSVs are rounded to 4 decimals (effect ≤ 5e-5). Only the selected model was run through ChromaDB; the other models used exact search, and exact search and HNSW agreed after the 7.0.1 fix.
8. **Latency** figures are from one Kaggle CPU environment.
