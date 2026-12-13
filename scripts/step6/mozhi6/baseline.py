"""TF-IDF + One-vs-Rest LinearSVC baseline (scikit-learn).

* Features: character n-grams (2-5, within word boundaries) plus word unigrams and bigrams.
  - Words are split on whitespace only (token_pattern \\S+). scikit-learn's default token pattern splits Tamil
    words at vowel signs and the pulli, because those are not \\w characters.
  - No lowercasing and no accent stripping: both would damage Tamil text.
  - Sublinear TF, min_df=2, float32 sparse matrices; never densified.
* The vectorizer is fitted on the training subset only.
* Model selection over C and class_weight uses val_dev macro-F1 at the default decision threshold (score >= 0).
* LinearSVC outputs are decision SCORES, not probabilities. Per-label score thresholds are tuned on the full
  validation split, exactly as for IndicBERT.
"""

import itertools
import os
import shutil
import time

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion
from sklearn.svm import LinearSVC

from . import checkpoint as ck
from .data import LABELS, environment_info, normalize_text, read_json, write_json
from .metrics import binarize, compute_metrics, headline, per_label_line, pr_curves, tune_thresholds

DEFAULT_GRID = {"C": [0.03, 0.1, 0.3, 1.0], "class_weight": [None, "balanced"]}


def build_vectorizer(char_max_features=500_000, word_max_features=200_000):
    common = dict(lowercase=False, strip_accents=None, sublinear_tf=True, min_df=2, dtype=np.float32)
    return FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), max_features=char_max_features, **common)),
        ("word", TfidfVectorizer(analyzer="word", token_pattern=r"\S+", ngram_range=(1, 2),
                                 max_features=word_max_features, **common)),
    ])


def _texts(ex):
    return [normalize_text(t) for t in ex.text]


def run_baseline(exp_id, train, val_dev, exp_dir, grid=None, seed=42, n_jobs=-1, log=print):
    """Fit the TF-IDF features and select C / class_weight on val_dev. Saves the model to <exp_dir>/model."""
    grid = grid or DEFAULT_GRID
    if os.path.isfile(os.path.join(exp_dir, "model", "baseline.joblib")):
        log(f"[{exp_id}] already trained: {exp_dir}/model (delete the experiment folder to retrain)")
        return read_json(os.path.join(exp_dir, "results", "training_summary.json"))
    os.makedirs(exp_dir, exist_ok=True)
    t0 = time.time()
    vec = build_vectorizer()
    Xtr = vec.fit_transform(_texts(train))
    Xvd = vec.transform(_texts(val_dev))
    t_feat = time.time() - t0
    log(f"[{exp_id}] TF-IDF fitted on {len(train)} training examples: {Xtr.shape[1]} features, "
        f"{Xtr.nnz / Xtr.shape[0]:.0f} non-zeros/row ({t_feat:.1f}s)")
    results, best = [], None
    for C, cw in itertools.product(grid["C"], grid["class_weight"]):
        t1 = time.time()
        clf = OneVsRestClassifier(LinearSVC(C=C, class_weight=cw, dual="auto", max_iter=5000, random_state=seed),
                                  n_jobs=n_jobs).fit(Xtr, train.y)
        s = clf.decision_function(Xvd)
        m = compute_metrics(val_dev.y, binarize(s, np.zeros(len(LABELS))), s, val_dev.example_type)
        rec = {"C": C, "class_weight": cw, "fit_seconds": round(time.time() - t1, 1),
               "val_dev_macro_f1": m["macro_f1"], "val_dev_micro_f1": m["micro_f1"],
               "val_dev_exact_match": m["exact_match_accuracy"],
               "val_dev_error_free_false_alarm_rate": m.get("error_free_false_alarm_rate"),
               "per_label_f1": {l: m["per_label"][l]["f1"] for l in LABELS}}
        results.append(rec)
        log(f"  C={C:<5} class_weight={str(cw):<8} val_dev {headline(m)} ({rec['fit_seconds']}s)")
        if best is None or m["macro_f1"] > best[0] + 1e-9:
            best = (m["macro_f1"], C, cw, clf, m)
    _, C, cw, clf, m = best
    tmp = os.path.join(exp_dir, "model.tmp")
    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    joblib.dump({"vectorizer": vec, "classifier": clf, "labels": LABELS}, os.path.join(tmp, "baseline.joblib"),
                compress=3)
    ck.atomic_replace_dir(tmp, os.path.join(exp_dir, "model"))
    summary = {"exp_id": exp_id, "model": "TF-IDF (char_wb 2-5 + word 1-2) + One-vs-Rest LinearSVC",
               "environment": environment_info(), "seed": seed, "grid": grid, "grid_results": results,
               "selected": {"C": C, "class_weight": cw, "val_dev_metrics_at_score_0": m},
               "features": {"n_features": int(Xtr.shape[1]), "nnz_per_row": round(Xtr.nnz / Xtr.shape[0], 1),
                            "char_ngram_range": [2, 5], "word_ngram_range": [1, 2]},
               "data": {"train": train.stats(), "val_dev": val_dev.stats()},
               "speed": {"feature_seconds": round(t_feat, 1), "total_seconds": round(time.time() - t0, 1)},
               "note": "LinearSVC decision scores are not calibrated probabilities."}
    write_json(os.path.join(exp_dir, "results", "training_summary.json"), summary)
    log(f"[{exp_id}] selected C={C}, class_weight={cw}: val_dev macroF1={m['macro_f1']:.4f}")
    return summary


def load_baseline(exp_dir):
    return joblib.load(os.path.join(exp_dir, "model", "baseline.joblib"))


def score_examples(exp_dir, examples):
    """LinearSVC decision scores of the saved model (no refitting). Returns (scores, info)."""
    b = load_baseline(exp_dir)
    t0 = time.time()
    s = b["classifier"].decision_function(b["vectorizer"].transform(_texts(examples)))
    secs = time.time() - t0
    exp_id = os.path.basename(exp_dir.rstrip("/\\"))
    info = {"exp_id": exp_id, "inference_seconds": round(secs, 1),
            "inference_sentences_per_second": round(len(examples) / max(secs, 1e-9), 1),
            "score_type": "LinearSVC decision function (uncalibrated)"}
    return np.asarray(s, dtype=np.float64), info


def evaluate_split(exp_dir, examples, split_name, thresholds=None, tune=False, log=print, suffix=""):
    s, info = score_examples(exp_dir, examples)
    exp_id = info["exp_id"]
    res = {**info, "split": split_name, "data": examples.stats()}
    res["at_0.5"] = compute_metrics(examples.y, binarize(s, np.zeros(len(LABELS))), s, examples.example_type)
    res["at_0.5"]["note"] = "default decision threshold for LinearSVC is score >= 0 (key kept for uniformity)"
    if tune:
        thr, _ = tune_thresholds(examples.y, s, kind="score")
        res["tuned_thresholds"] = dict(zip(LABELS, thr.tolist()))
        thresholds = thr
    if thresholds is not None:
        thr = np.array([thresholds[l] for l in LABELS]) if isinstance(thresholds, dict) else np.asarray(thresholds)
        res["thresholds_used"] = dict(zip(LABELS, thr.tolist()))
        res["at_tuned"] = compute_metrics(examples.y, binarize(s, thr), s, examples.example_type)
    res["pr_curves"] = pr_curves(examples.y, s)
    if thresholds is not None and suffix:
        res["threshold_protocol"] = "thresholds tuned on validation only (see validation_full_metrics_v2.json)"
    out = os.path.join(exp_dir, "results")
    write_json(os.path.join(out, f"{split_name}_metrics{suffix}.json"), res)
    np.savez_compressed(os.path.join(out, f"{split_name}_scores{suffix}.npz"), scores=s.astype(np.float32),
                        y=examples.y, example_id=np.array(examples.example_id))
    log(f"[{exp_id}] {split_name} @score>=0 : {headline(res['at_0.5'])}")
    if "at_tuned" in res:
        log(f"[{exp_id}] {split_name} @tuned    : {headline(res['at_tuned'])}")
        log(f"   per-label F1 (tuned): {per_label_line(res['at_tuned'])}")
    return res


def export_baseline(exp_dir, thresholds, validation_result, log=print, dst_name="export",
                    threshold_source="per-label F1-optimal decision-score thresholds on the full validation split",
                    extra=None):
    v = validation_result.get("at_tuned") or validation_result["at_0.5"]
    tmp = os.path.join(exp_dir, dst_name + ".tmp")
    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    shutil.copy2(os.path.join(exp_dir, "model", "baseline.joblib"), os.path.join(tmp, "baseline.joblib"))
    summ = read_json(os.path.join(exp_dir, "results", "training_summary.json"))
    write_json(os.path.join(tmp, "mozhi_baseline.json"), {
        "task": "Tamil multi-label error classification baseline (MOZHI Phase 6)", "labels": LABELS,
        "model": summ["model"], "selected": {k: summ["selected"][k] for k in ("C", "class_weight")},
        "score_thresholds": dict(zip(LABELS, [float(thresholds[l]) for l in LABELS])),
        "threshold_source": threshold_source,
        "outputs": "decision scores (NOT calibrated probabilities)",
        "input_normalization": "Unicode NFC; collapse whitespace; strip (zero-width characters preserved)",
        "error_free_detection": {"supported": v.get("error_free_examples", 0) > 0,
                                 "validation_false_alarm_rate": v.get("error_free_false_alarm_rate")},
        "validation_summary": {k: v[k] for k in ("exact_match_accuracy", "micro_f1", "macro_f1", "weighted_f1",
                                                 "hamming_loss")},
        **(extra or {}),
    })
    dst = os.path.join(exp_dir, dst_name)
    ck.atomic_replace_dir(tmp, dst)
    log(f"[{os.path.basename(exp_dir)}] exported to {dst}")
    return dst


THRESHOLD_SOURCE_V2 = ("threshold protocol v2: per-label decision-score thresholds maximising macro-F1 on the full "
                       "validation split, with error-free false alarms limited to the model's own count at the "
                       "default threshold (score 0) on the same validation data; validation summary = 2-fold "
                       "group-disjoint cross-fitted estimate")


def evaluate_v2(exp_dir, examples, log=print):
    """Threshold protocol v2 for the saved baseline (no refitting) and export to export_v2/. Earlier results
    (validation_full_metrics.json, export/) are left untouched."""
    from .metrics import save_protocol_results
    s, info = score_examples(exp_dir, examples)
    res, thr = save_protocol_results(exp_dir, examples, s, "score", info, log=log)
    export_baseline(exp_dir, res["final_thresholds"], {"at_tuned": res["crossfit_constrained"]}, log=log,
                    dst_name="export_v2", threshold_source=THRESHOLD_SOURCE_V2,
                    extra={"threshold_protocol": res["protocol"], "false_alarm_limit": res["final_tuning"]})
    return res
