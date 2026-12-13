"""Unit tests for mozhi_rag (no model downloads, no network). Run from the project root:

    python -m unittest discover -s scripts/step7/tests -v

Real XLM-R tokenizers are used when MOZHI_TOKENIZER_DIRS points at local tokenizer folders
(e5=<dir>;minilm=<dir>); otherwise those tests are skipped. ChromaDB tests are skipped if chromadb is missing.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "step7"))
sys.path.insert(0, str(ROOT / "scripts" / "step6"))

import numpy as np  # noqa: E402

from mozhi_rag import chunking as CH  # noqa: E402
from mozhi_rag import classifier_bridge as CB  # noqa: E402
from mozhi_rag import config as C  # noqa: E402
from mozhi_rag import embeddings as EM  # noqa: E402
from mozhi_rag import eval_queries as EQ  # noqa: E402
from mozhi_rag import evaluation as EV  # noqa: E402
from mozhi_rag import knowledge_loader as KL  # noqa: E402
from mozhi_rag import retriever as RT  # noqa: E402

KB_DIR = ROOT / "knowledge_base" / "v1.2"
TMP_BASE = os.environ.get("MOZHI_TEST_TMP") or tempfile.gettempdir()


def _tok_dirs():
    out = {}
    for part in os.environ.get("MOZHI_TOKENIZER_DIRS", "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _has(mod):
    try:
        __import__(mod)
        return True
    except ImportError:
        return False


class KBTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KL.load_kb(KB_DIR, C.KB_SHA256, log=lambda *a: None)

    def test_parsing_and_counts(self):
        rep = KL.validate_kb(self.kb)
        self.assertEqual(rep["entries"], 103)
        self.assertEqual(rep["eligible"], 100)
        self.assertEqual(sorted(rep["excluded"]), sorted(C.KB_EXPECTED["excluded"]))

    def test_markdown_csv_consistency(self):
        for rid, e in self.kb.entries.items():
            self.assertEqual(e.csv_row["rule_id"] if "rule_id" in e.csv_row else rid, rid)
            self.assertEqual(e.title_ta, e.fields.get("Rule title in Tamil", e.title_ta))

    def test_eligibility(self):
        for rid in C.KB_EXPECTED["excluded"]:
            self.assertFalse(self.kb.entries[rid].eligible)
            self.assertEqual(self.kb.entries[rid].expert_review_status, "manual_review_pending")
        self.assertTrue(all(e.expert_review_status == "not_reviewed_by_tamil_expert" for e in self.kb.eligible()))

    def test_label_mapping_semantics(self):
        self.assertEqual(self.kb.label_card("SE_VA").rule_id, "MZ-TX-004")
        self.assertIn("SE_VA", self.kb.entries["MZ-VA-002"].labels)
        self.assertIn("SE_VD", self.kb.entries["MZ-VD-001"].labels)
        self.assertEqual(self.kb.entries["MZ-SN-004"].labels, ["SE_VA"])
        self.assertIn("ADDED", C.LABEL_SEMANTICS["SE_VA"])
        self.assertIn("DELETED", C.LABEL_SEMANTICS["SE_VD"])
        self.assertIn("INSERTED", C.LABEL_SEMANTICS["NWE_INS"])
        roles = {e.label_role for e in self.kb.eligible()}
        self.assertEqual(roles, {"primary", "related", "none"})

    def test_checksum_mismatch_refused(self):
        with self.assertRaises(KL.KBValidationError):
            KL.load_kb(KB_DIR, {C.KB_MD: "0" * 64, C.KB_CSV: C.KB_SHA256[C.KB_CSV]}, log=lambda *a: None)

    def test_unicode_nfc(self):
        import unicodedata
        for e in self.kb.eligible():
            for v in e.fields.values():
                self.assertEqual(unicodedata.normalize("NFC", v), v, e.rule_id)

    def test_example_strings_for_leakage(self):
        s = KL.kb_example_strings(self.kb)
        self.assertGreater(len(s), 500)
        self.assertTrue(all(len(x[2]) >= 4 for x in s))


class ChunkingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KL.load_kb(KB_DIR, C.KB_SHA256, log=lambda *a: None)

    def counter(self, max_tokens, prefix=""):
        return CH.TokenCounter(EM.MockTokenizer(), prefix, max_tokens, "mock")

    def test_chunks_within_limit_deterministic_and_complete(self):
        if not _has("langchain_text_splitters"):
            self.skipTest("langchain-text-splitters not installed")
        c1, st = CH.build_chunks(self.kb, "minilm128_v1", self.counter(128), log=lambda *a: None)
        c2, _ = CH.build_chunks(self.kb, "minilm128_v1", self.counter(128), log=lambda *a: None)
        self.assertEqual([c.chunk_id for c in c1], [c.chunk_id for c in c2])
        self.assertEqual(CH.chunks_fingerprint(c1), CH.chunks_fingerprint(c2))
        self.assertTrue(all(c.n_tokens <= 128 for c in c1))
        self.assertEqual(st["tokens"]["over_limit"], 0)
        self.assertEqual(len({c.chunk_id for c in c1}), len(c1))
        self.assertEqual(len({c.text_sha256 for c in c1}), len(c1))          # dedupe
        self.assertEqual({c.rule_id for c in c1}, {e.rule_id for e in self.kb.eligible()})
        for c in c1:
            self.assertTrue(c.text.startswith(c.rule_id + " | "))           # header repeated on every part
            self.assertNotIn("Reference source", c.text)                    # references -> metadata only

    def test_overflow_raises_not_truncates(self):
        if not _has("langchain_text_splitters"):
            self.skipTest("langchain-text-splitters not installed")
        with self.assertRaises(CH.ChunkOverflow):
            CH.chunk_entry(self.kb.entries["MZ-VA-002"], "minilm128_v1", self.counter(20))

    def test_metadata_types(self):
        if not _has("langchain_text_splitters"):
            self.skipTest("langchain-text-splitters not installed")
        e = self.kb.entries["MZ-VA-002"]
        c = CH.chunk_entry(e, "e5_fields_v1", self.counter(512, "passage: "))[0]
        md = CH.chunk_metadata(c, e, self.kb, "e5_small")
        self.assertIs(md["label_SE_VA"], True)
        self.assertIs(md["label_SE_VD"], False)
        for k, t in CH.METADATA_TYPES.items():
            self.assertIs(type(md[k]), t, k)
        for k in ("chunk_id", "rule_id", "rule_title_ta", "chunk_type", "category", "source_reference",
                  "retrieval_eligibility", "label_mapping_status", "expert_review_status", "kb_version",
                  "embedding_model", "chunking_config"):
            self.assertIn(k, md)
        self.assertTrue(all(isinstance(v, (str, int, float, bool)) for v in md.values()))

    def test_real_tokenizers(self):
        dirs = _tok_dirs()
        if not dirs or not _has("transformers") or not _has("langchain_text_splitters"):
            self.skipTest("set MOZHI_TOKENIZER_DIRS=e5=<dir>;minilm=<dir> to run")
        from transformers import AutoTokenizer
        for key, cfg, prefix, lim in (("e5", "e5_fields_v1", "passage: ", 512), ("minilm", "minilm128_v1", "", 128)):
            tok = AutoTokenizer.from_pretrained(dirs[key])
            ctr = CH.TokenCounter(tok, prefix, lim, key)
            self.assertEqual(ctr.special_tokens, 2)
            chunks, st = CH.build_chunks(self.kb, cfg, ctr, log=lambda *a: None)
            self.assertLessEqual(st["tokens"]["max"], lim)
            for c in chunks[:30]:
                ids = tok(prefix + c.text, truncation=False)["input_ids"]
                self.assertEqual(len(ids), c.n_tokens)


class RetrievalTests(unittest.TestCase):
    """A tiny synthetic KB + exact backend: ranking, boosting, multi-label, error-free, rule dedupe."""

    @classmethod
    def setUpClass(cls):
        cls.kb = KL.load_kb(KB_DIR, C.KB_SHA256, log=lambda *a: None)
        rids = ["MZ-VA-002", "MZ-VD-001", "MZ-MY-002", "MZ-SL-004", "MZ-TX-004", "MZ-SN-004"]
        cls.ids, cls.rids, vecs = [], [], []
        rng = np.random.default_rng(0)
        for r in rids:
            for part in (1, 2):
                cls.ids.append(f"{r}::rule::{part:02d}")
                cls.rids.append(r)
                v = rng.normal(size=16)
                vecs.append(v / np.linalg.norm(v))
        cls.E = np.array(vecs, np.float32)
        labs = [cls.kb.entries[r].labels for r in cls.rids]
        cls.ret = RT.Retriever(cls.kb, RT.ExactBackend(cls.ids, cls.rids, cls.E, labs))

    def pred(self, **probs):
        p = {l: 0.01 for l in C.LABELS} | probs
        return {"probabilities": p, "thresholds": {l: 0.5 for l in C.LABELS}}

    def test_semantic_rule_dedupe_and_order(self):
        q = self.E[self.rids.index("MZ-MY-002")]
        res = self.ret.retrieve(q, C.RetrievalConfig(mode="semantic"))
        top = res.top(10)
        self.assertEqual(top[0], "MZ-MY-002")
        self.assertEqual(len(top), len(set(top)))                          # one entry per rule
        self.assertNotIn("MZ-TX-004", top)                                 # taxonomy excluded, kept aside
        self.assertIn("MZ-TX-004", [r for r, _ in res.taxonomy_hits])
        self.assertEqual(res.status, "semantic_only")

    def test_boost_promotes_but_never_removes(self):
        q = self.E[self.rids.index("MZ-MY-002")]
        sem = self.ret.retrieve(q, C.RetrievalConfig(mode="semantic"))
        b = self.ret.retrieve(q, C.RetrievalConfig(mode="label_boosted", lam=5.0), pred=self.pred(SE_VA=0.9))
        self.assertEqual(b.status, "errors_predicted")
        self.assertEqual(set(sem.top(100)) - set(b.top(100)), set())        # nothing excluded
        self.assertIn(b.top(1)[0], ("MZ-VA-002", "MZ-SN-004"))
        self.assertGreater(b.ranked[0].boost, 0)

    def test_multi_label_and_filtered_fallback(self):
        q = self.E[0]
        b = self.ret.retrieve(q, C.RetrievalConfig(mode="label_boosted", lam=5.0),
                              pred=self.pred(SE_VA=0.9, RWE_M=0.8))
        self.assertEqual(set(b.top(3)) & {"MZ-VA-002", "MZ-MY-002"}, {"MZ-VA-002", "MZ-MY-002"})
        f = self.ret.retrieve(q, C.RetrievalConfig(mode="label_filtered"), pred=self.pred(SE_VD=0.9))
        self.assertTrue(set(f.top(10)) <= {r for r in self.rids if "SE_VD" in self.kb.entries[r].labels})
        f0 = self.ret.retrieve(q, C.RetrievalConfig(mode="label_filtered"), pred=self.pred())
        self.assertEqual(f0.status, "no_error_predicted")
        self.assertGreater(len(f0.top(10)), 1)                             # falls back to semantic search

    def test_error_free_and_uncertain(self):
        q = self.E[3]
        r0 = self.ret.retrieve(q, C.RetrievalConfig(mode="label_boosted"), pred=self.pred())
        self.assertEqual(r0.status, "no_error_predicted")
        self.assertTrue(all(h.boost == 0 for h in r0.ranked))
        ru = self.ret.retrieve(q, C.RetrievalConfig(mode="label_boosted", uncertain_factor=0.5),
                               pred=self.pred(SE_VD=0.3))
        self.assertEqual(ru.status, "uncertain")
        self.assertAlmostEqual(ru.label_states["SE_VD"][1], 0.6, places=3)
        ev = RT.build_evidence(r0, self.kb, "அது பெரிய மரம்", self.pred(), 3)
        self.assertTrue(all(r["low_confidence"] for r in ev["rules"]))
        self.assertEqual(len(ev["output_template"]), 7)
        self.assertEqual(ev["phase8_todo"], ["corrected_sentence", "grammar_explanation", "rule_application"])

    def test_oracle_and_evidence_verbatim(self):
        q = self.E[0]
        o = self.ret.retrieve(q, C.RetrievalConfig(mode="oracle_boosted"), gold_labels=["SE_VA"])
        self.assertEqual(o.status, "oracle_labels")
        ev = RT.build_evidence(o, self.kb, "x", None, 3)
        r = ev["rules"][0]
        self.assertEqual(r["grammar_rule_ta"], self.kb.entries[r["rule_id"]].fields["Grammar rule in Tamil"])
        self.assertTrue(any("oracle" in n for n in ev["notes"]))
        self.assertEqual(ev["output_template"]["rule_reference"]["heading_ta"], "ஆதாரம்")


class MetricTests(unittest.TestCase):
    def test_rule_metrics(self):
        m = EV.rule_metrics(["A", "B", "C", "D"], {"B": 2, "D": 1}, k_values=[1, 3])
        self.assertEqual(m["hit_strict@1"], 0.0)
        self.assertEqual(m["hit_strict@3"], 1.0)
        self.assertAlmostEqual(m["mrr_strict"], 0.5)
        self.assertAlmostEqual(m["mrr_lenient"], 0.5)
        self.assertAlmostEqual(m["r_lenient@3"], 0.5)
        self.assertAlmostEqual(m["p_lenient@3"], 1 / 3)
        ideal = 3 / math.log2(2) + 1 / math.log2(3)
        self.assertAlmostEqual(m["ndcg@3"], (3 / math.log2(3)) / ideal)

    def test_error_free_not_scored(self):
        class R:
            ranked, mode, status, seconds = [], "label_boosted", "no_error_predicted", 0.0
        row = EV.query_row({"query_id": "q", "query_type": "error_free", "source": "s", "group_id": "g",
                            "relevance": {}}, R(), None)
        self.assertFalse(row["scored"])
        self.assertEqual(row["flag_no_error"], 1.0)

    def test_group_bootstrap_and_paired(self):
        rows = [{"group": f"g{i % 5}", "m": float(i % 2), "scored": True, "query_id": f"q{i}"} for i in range(20)]
        s = EV.group_bootstrap(rows, "m", n_boot=200)
        self.assertAlmostEqual(s["mean"], 0.5)
        self.assertLessEqual(s["ci"][0], s["mean"])
        b = [dict(r, m=r["m"] + 0.1) for r in rows]
        c = EV.paired_compare(rows, b, "m", n_boot=200, n_perm=200)
        self.assertAlmostEqual(c["diff_mean"], 0.1)

    def test_select_model_prefers_cheaper_within_tolerance(self):
        sel = EV.select_model({"e5_base": 0.70, "e5_small": 0.69, "minilm": 0.60},
                              {"e5_base": {"query_embed_median_ms": 40, "model_disk_mb": 1100},
                               "e5_small": {"query_embed_median_ms": 15, "model_disk_mb": 470},
                               "minilm": {"query_embed_median_ms": 10, "model_disk_mb": 470}})
        self.assertEqual(sel["selected"], "e5_small")

    def test_select_k(self):
        self.assertEqual(EV.select_k({1: 0.4, 3: 0.7, 5: 0.8, 10: 0.85}), 5)
        self.assertEqual(EV.select_k({1: 0.0, 3: 0.0, 5: 0.0, 10: 0.0}), 1)

    def test_tuning_refuses_non_dev(self):
        with self.assertRaises(ValueError):
            EV.tune_on_dev(None, [{"split": "final"}], {}, {}, None)

    def test_label_states(self):
        st = CB.label_states({l: 0.0 for l in C.LABELS} | {"SE_VA": 0.6, "RWE_M": 0.3},
                             {l: 0.5 for l in C.LABELS}, 0.5)
        self.assertEqual(st["SE_VA"], ("confident", 1.0))
        self.assertEqual(st["RWE_M"][0], "uncertain")
        self.assertNotIn("SE_VD", st)


class QueryTests(unittest.TestCase):
    def test_letter_segmentation_and_heuristics(self):
        self.assertEqual(EQ.letters("தங்கைக்கு"), ["த", "ங்", "கை", "க்", "கு"])
        rel, why = EQ.draft_relevance("தங்கைக்கு புத்தகம்", "தங்கைக்குப் புத்தகம்", ["SE_VA"])
        self.assertEqual(rel.get("MZ-VA-002"), 2)
        rel, _ = EQ.draft_relevance("வீட்டிலிருந்துக் கொடு", "வீட்டிலிருந்து கொடு", ["SE_VD"])
        self.assertEqual(rel.get("MZ-VD-014"), 2)
        rel, _ = EQ.draft_relevance("கிடுக் கிடு", "கிடு கிடு", ["SE_VD"])
        self.assertEqual(rel.get("MZ-VD-013"), 2)

    def test_refuses_test_split(self):
        with self.assertRaises(ValueError):
            EQ.sample_validation("x/test.csv", "y/error_free_validation.csv")

    def test_split_is_grouped(self):
        qs = [{"query_id": f"q{i}", "group_id": f"g{i // 3}", "query_type": "single"} for i in range(60)]
        EQ.split_dev_final(qs)
        g = {}
        for q in qs:
            g.setdefault(q["group_id"], set()).add(q["split"])
        self.assertTrue(all(len(v) == 1 for v in g.values()))
        self.assertAlmostEqual(sum(q["split"] == "dev" for q in qs) / 60, 0.3, delta=0.1)

    def test_review_and_freeze(self):
        d = tempfile.mkdtemp(dir=TMP_BASE)
        try:
            qs = [{"query_id": "q1", "text": "a", "source": "s", "query_type": "single", "split": "dev",
                   "expected_labels": ["SE_VA"], "relevance": {"MZ-VA-002": 2}, "group_id": "g1"},
                  {"query_id": "q2", "text": "b", "source": "s", "query_type": "error_free", "split": "final",
                   "expected_labels": [], "relevance": {}, "group_id": "g2"}]
            p = os.path.join(d, "r.csv")
            EQ.write_review_csv(qs, p)
            with self.assertRaises(ValueError):                         # still pending
                EQ.apply_review(qs, p, {"MZ-VA-002", "MZ-VA-001"})
            import csv
            rows = list(csv.DictReader(open(p, encoding="utf-8-sig")))
            rows[0].update(review_status="corrected", reviewer="T", corrected_relevant_rule_ids="MZ-VA-001:2")
            rows[1].update(review_status="approved", reviewer="T")
            with open(p, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=EQ.REVIEW_COLUMNS)
                w.writeheader()
                w.writerows(rows)
            out, st = EQ.apply_review(qs, p, {"MZ-VA-002", "MZ-VA-001"})
            self.assertEqual(out[0]["relevance"], {"MZ-VA-001": 2})
            EQ.freeze(out, d, st)
            with self.assertRaises(FileExistsError):
                EQ.freeze(out, d, st)
            dev, fin, ck = EQ.load_frozen(d)
            self.assertEqual((len(dev), len(fin)), (1, 1))
            with open(os.path.join(d, "queries_dev.jsonl"), "a", encoding="utf-8") as f:
                f.write("\n")
            with self.assertRaises(ValueError):
                EQ.load_frozen(d)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_bad_relevance_string(self):
        with self.assertRaises(ValueError):
            EQ.rel_from_str("MZ-VA-02:2")
        with self.assertRaises(ValueError):
            EQ.rel_from_str("MZ-NW-002:2", valid_ids={"MZ-VA-002"})

    def test_leakage(self):
        rows = EQ.leakage_check([{"query_id": "q", "source": "c", "text": "அவள் பூ பறித்தாள்", "corrected_text": ""}],
                                [("MZ-VA-013", "x", "அவள் பூ பறித்தாள்")])
        self.assertEqual(rows[0]["flag"], "exact")


class StorageTests(unittest.TestCase):
    """Stage publish/check/restore, lease and config gates against a local store (mozhi6.store.LocalStore)."""

    def setUp(self):
        from mozhi6 import store as S
        self.dir = tempfile.mkdtemp(dir=TMP_BASE)
        self.store = S.LocalStore(os.path.join(self.dir, "drive"), label="sim")
        self.local = os.path.join(self.dir, "local")
        os.makedirs(os.path.join(self.local, "tmp"))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_publish_check_restore_resume(self):
        from mozhi_rag import artifacts as A
        st = A.Stages(self.store, self.local, log=lambda *a: None)
        f = os.path.join(self.local, "tmp", "x.bin")
        open(f, "wb").write(b"abc" * 1000)
        self.assertEqual(st.check("s", "fp1")[0], False)
        st.publish("s", "fp1", {"rag/x/x.bin": f})
        self.assertEqual(st.check("s", "fp1"), (True, "complete"))
        self.assertFalse(st.check("s", "fp2")[0])                           # config change -> recompute
        self.assertEqual(st.cleanup_local("s", "fp1", [f]), 1)
        st.restore("s", "fp1", os.path.join(self.local, "r"))
        self.assertEqual(open(os.path.join(self.local, "r", "x.bin"), "rb").read(), b"abc" * 1000)
        open(os.path.join(self.dir, "drive", "rag", "x", "x.bin"), "wb").write(b"corrupt")
        self.assertFalse(st.check("s", "fp1")[0])                           # size/MD5 verification

    def test_cleanup_only_under_tmp(self):
        from mozhi_rag import artifacts as A
        st = A.Stages(self.store, self.local, log=lambda *a: None)
        f = os.path.join(self.local, "tmp", "y.bin")
        open(f, "wb").write(b"y")
        st.publish("t", "fp", {"rag/y.bin": f})
        other = os.path.join(self.local, "keep.bin")
        open(other, "wb").write(b"k")
        with self.assertRaises(ValueError):
            st.cleanup_local("t", "fp", [other])

    def test_lease(self):
        from mozhi_rag import artifacts as A
        a = A.RagLease(self.store, "kaggle", "S1", log=lambda *a: None).acquire()
        with self.assertRaises(A.LeaseHeld):
            A.RagLease(self.store, "colab", "S2", log=lambda *a: None).acquire()
        A.RagLease(self.store, "colab", "S2", log=lambda *a: None).acquire(takeover=True)
        with self.assertRaises(A.LeaseHeld):
            a.heartbeat()

    def test_onedrive_refused_and_approvals_default_closed(self):
        with self.assertRaises(RuntimeError):
            C.assert_not_onedrive(r"C:\Users\x\OneDrive\Desktop\chroma")
        ap = C.Approvals()
        self.assertFalse(any([ap.download_models, ap.rebuild_collections, ap.annotations_approved,
                              ap.final_evaluation, ap.takeover_lease]))

    def test_download_needs_approval(self):
        spec = C.MODELS["e5_small"]
        if not _has("huggingface_hub"):
            self.skipTest("huggingface_hub missing")
        os.environ["HF_HUB_OFFLINE"] = "1"
        try:
            with self.assertRaises(PermissionError):
                EM.download_model(spec, os.path.join(self.local, "hf"), allowed=False, log=lambda *a: None)
        finally:
            os.environ.pop("HF_HUB_OFFLINE", None)

    def test_chroma_build_verify_mismatch_backup(self):
        if not _has("chromadb"):
            self.skipTest("chromadb not installed")
        from mozhi_rag import vector_store as VS
        rng = np.random.default_rng(1)
        E = rng.normal(size=(30, 8)).astype(np.float32)
        E /= np.linalg.norm(E, axis=1, keepdims=True)
        ids = [f"MZ-VA-{i:03d}::rule::01" for i in range(30)]
        docs = [f"doc {i}" for i in range(30)]
        metas = [{"rule_id": i.split("::")[0], "chunk_type": "rule", "part": 1, "n_parts": 1, "n_tokens": 5,
                  "is_supplementary": False, **{f"label_{l}": l == "SE_VA" for l in C.LABELS}} for i in ids]
        man = {"fingerprint": "fpA", "dim": 8, "kb_version": "1.2", "model": {"hf_id": "mock"}}
        pdir = os.path.join(self.local, "chroma", "c1")
        idx = VS.ChromaIndex(pdir, "mozhi_test", log=lambda *a: None)
        self.assertEqual(idx.build_or_reuse(ids, E, docs, metas, man)[0], "built")
        self.assertEqual(idx.build_or_reuse(ids, E, docs, metas, man)[0], "reused")
        with self.assertRaises(VS.CollectionMismatch):
            idx.build_or_reuse(ids, E, docs, metas, man | {"fingerprint": "fpB"})
        hits = idx.query([E[3]], 3, where={"label_SE_VA": True})[0]
        self.assertEqual(hits[0][0], ids[3])
        idx.close()
        z = VS.backup_zip(pdir, os.path.join(self.local, "tmp", "c1.zip"))
        self.assertEqual(VS.verify_zip_opens(os.path.join(self.local, "tmp", "c1.zip"), "mozhi_test", 30,
                                             self.local)["count"], 30)
        VS.restore_zip(os.path.join(self.local, "tmp", "c1.zip"), os.path.join(self.local, "chroma", "c2"), z["sha256"])
        idx2 = VS.ChromaIndex(os.path.join(self.local, "chroma", "c2"), "mozhi_test", log=lambda *a: None)
        self.assertEqual(idx2.verify(ids, E, docs, metas)["result"], "pass")
        idx2.close()

    # ---- 7.0.1: HNSW search accuracy (MiniLM agreement failure on Kaggle, 0.9814 < 0.99)
    @staticmethod
    def _clustered(n=875, dim=64, n_rules=100, seed=3):
        """Near-duplicate-heavy, anisotropic vectors like short chunks sharing a rule header."""
        rng = np.random.default_rng(seed)
        base = rng.normal(size=dim) * 3
        rules = [base + 0.25 * rng.normal(size=dim) for _ in range(n_rules)]
        E = np.array([r + 0.05 * rng.normal(size=dim) for r in rules for _ in range(n // n_rules + 1)][:n], np.float32)
        E /= np.linalg.norm(E, axis=1, keepdims=True)
        Q = np.array([base + 0.3 * rng.normal(size=dim) for _ in range(236)], np.float32)
        Q /= np.linalg.norm(Q, axis=1, keepdims=True)
        ids = [f"MZ-VA-{i // 9:03d}::rule::{i % 9 + 1:02d}" for i in range(n)]
        metas = [{"rule_id": i.split("::")[0], "chunk_type": "rule", "part": 1, "n_parts": 1, "n_tokens": 5,
                  "is_supplementary": False, **{f"label_{l}": False for l in C.LABELS}} for i in ids]
        return E, Q, ids, [f"doc {i}" for i in range(n)], metas

    def test_chroma_hnsw_config_and_agreement(self):
        if not _has("chromadb"):
            self.skipTest("chromadb not installed")
        from mozhi_rag import vector_store as VS
        E, Q, ids, docs, metas = self._clustered()
        man = {"fingerprint": "fpH", "dim": E.shape[1], "kb_version": "1.2", "model": {"hf_id": "mock"}}
        idx = VS.ChromaIndex(os.path.join(self.local, "chroma", "h1"), "mozhi_hnsw", log=lambda *a: None)
        status, _ = idx.build_or_reuse(ids, E, docs, metas, man)
        rep = idx.verify(ids, E, docs, metas, query_vecs=Q)
        self.assertEqual(status, "built")
        self.assertEqual(rep["hnsw"]["space"], "cosine")
        self.assertEqual(rep["hnsw"]["ef_search"], C.HNSW_EF_SEARCH)
        self.assertEqual(rep["hnsw"]["ef_construction"], C.HNSW_BUILD["ef_construction"])
        self.assertEqual(rep["hnsw"]["max_neighbors"], C.HNSW_BUILD["max_neighbors"])
        ag = rep["bruteforce_agreement"]
        self.assertGreaterEqual(ag["mean_overlap"], C.AGREEMENT_MIN_OVERLAP)
        self.assertLessEqual(ag["max_cosine_gap"], C.TIE_TOLERANCE)       # every difference is an exact tie
        self.assertEqual(ag["tie_aware_mean_overlap"], 1.0)
        self.assertEqual(idx.manifest()["hnsw"]["space"], "cosine")
        idx.close()

    def test_chroma_low_ef_search_is_detected(self):
        """The check itself must catch an inaccurate index (ef_search 5 on clustered data)."""
        if not _has("chromadb"):
            self.skipTest("chromadb not installed")
        from mozhi_rag import vector_store as VS
        E, Q, ids, docs, metas = self._clustered()
        man = {"fingerprint": "fpL", "dim": E.shape[1], "kb_version": "1.2", "model": {"hf_id": "mock"}}
        old = C.HNSW_EF_SEARCH
        C.HNSW_EF_SEARCH = 5
        try:
            idx = VS.ChromaIndex(os.path.join(self.local, "chroma", "low"), "mozhi_low", log=lambda *a: None)
            with self.assertRaises(VS.IntegrityError):
                idx.build_or_reuse(ids, E, docs, metas, man)
                idx.verify(ids, E, docs, metas, query_vecs=Q)
            idx.close()
        finally:
            C.HNSW_EF_SEARCH = old

    def test_chroma_700_collection_upgraded_in_place(self):
        """A collection built by 7.0.0 (legacy metadata, ef_search 100) is re-used: ef_search is raised on open,
        persists, and no vector, document, metadata or fingerprint changes (no rebuild, no re-embedding)."""
        if not _has("chromadb"):
            self.skipTest("chromadb not installed")
        import chromadb
        from chromadb.config import Settings
        from mozhi_rag import vector_store as VS
        E, Q, ids, docs, metas = self._clustered(seed=5)
        pdir = os.path.join(self.local, "chroma", "old")
        cl = chromadb.PersistentClient(path=pdir, settings=Settings(anonymized_telemetry=False))
        col = cl.create_collection("mozhi_old", embedding_function=None, metadata={"hnsw:space": "cosine"})
        for s0 in range(0, len(ids), 256):
            col.add(ids=ids[s0:s0 + 256], embeddings=E[s0:s0 + 256].tolist(), documents=docs[s0:s0 + 256],
                    metadatas=metas[s0:s0 + 256])
        self.assertEqual(col.configuration["hnsw"]["ef_search"], 100)
        man = {"fingerprint": "fpOld", "dim": E.shape[1], "kb_version": "1.2", "model": {"hf_id": "mock"}}
        with open(os.path.join(pdir, VS.MANIFEST), "w", encoding="utf-8") as f:
            json.dump(man, f)
        del col, cl
        VS.ChromaIndex(pdir, "x").close()                     # release the 7.0.0-style client (clears the cache)
        logs = []
        idx = VS.ChromaIndex(pdir, "mozhi_old", log=logs.append)
        status, _ = idx.build_or_reuse(ids, E, docs, metas, man)
        rep = idx.verify(ids, E, docs, metas, query_vecs=Q)
        self.assertEqual(status, "reused")
        self.assertEqual(rep["hnsw"]["ef_search"], C.HNSW_EF_SEARCH)
        self.assertLessEqual(rep["max_abs_embedding_diff"], 1e-6)     # float32 round trip only
        self.assertTrue(any("ef_search 100 ->" in m for m in logs))
        idx.close()
        logs2 = []
        idx = VS.ChromaIndex(pdir, "mozhi_old", log=logs2.append)
        self.assertEqual(idx.collection().configuration["hnsw"]["ef_search"], C.HNSW_EF_SEARCH)
        self.assertFalse(any("ef_search" in m for m in logs2))   # persisted: no second change
        self.assertEqual(idx.manifest()["fingerprint"], "fpOld")
        idx.close()

    def test_chroma_exact_ties_pass(self):
        """Identical vectors tie exactly; whichever copy HNSW returns is correct (tie-aware overlap 1)."""
        if not _has("chromadb"):
            self.skipTest("chromadb not installed")
        from mozhi_rag import vector_store as VS
        rng = np.random.default_rng(7)
        v = rng.normal(size=16)
        E = np.vstack([np.tile(v, (25, 1)), rng.normal(size=(40, 16))]).astype(np.float32)
        E /= np.linalg.norm(E, axis=1, keepdims=True)
        ids = [f"MZ-VA-{i:03d}::rule::01" for i in range(len(E))]
        metas = [{"rule_id": i.split("::")[0], "chunk_type": "rule", "part": 1, "n_parts": 1, "n_tokens": 5,
                  "is_supplementary": False, **{f"label_{l}": False for l in C.LABELS}} for i in ids]
        man = {"fingerprint": "fpT", "dim": 16, "kb_version": "1.2", "model": {"hf_id": "mock"}}
        idx = VS.ChromaIndex(os.path.join(self.local, "chroma", "ties"), "mozhi_ties", log=lambda *a: None)
        idx.build_or_reuse(ids, E, [f"d{i}" for i in range(len(E))], metas, man)
        ag = idx.verify(ids, E, [f"d{i}" for i in range(len(E))], metas, query_vecs=E[:5])["bruteforce_agreement"]
        self.assertEqual(ag["tie_aware_mean_overlap"], 1.0)
        idx.close()


if __name__ == "__main__":
    unittest.main()
