"""MOZHI Phase 6: Tamil multi-label error classification (IndicBERT v2 and the TF-IDF + LinearSVC baseline).

Modules:
  data        dataset loading, labels and text normalization
  metrics     multi-label metrics and threshold tuning
  checkpoint  atomic, checksummed, resumable checkpoints
  bert        IndicBERT fine-tuning with automatic resume
  baseline    TF-IDF + One-vs-Rest LinearSVC
  infer       reloading exported models and structured inference
  report      experiment logs, comparison tables and plots
  stats       group-bootstrap confidence intervals and paired permutation tests (saved predictions only)
  paper       IEEE figures (300 dpi PNG + vector PDF) and LaTeX tables from saved results
  runtime     platform detection (Colab / Kaggle / local) and work folders
  store       central storage on Google Drive (Colab mount or Drive API), verified transfers
  remote      experiment sync, status inventory, leases, approval gates
"""

__version__ = "6.3.0"
