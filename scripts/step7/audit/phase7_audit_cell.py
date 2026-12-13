# §23b  MOZHI Phase 7 completion audit - READ-ONLY.  Paste this whole file into ONE new cell after §23, run it,
# then call   AUDIT = phase7_audit(CTX, STORE)
#
# What it does NOT do: no embedding, no model load, no classifier run, no retrieval re-evaluation, no change to any
# stage, annotation, configuration or Drive file. It only reads the in-memory state of this kernel, the local stage
# folders and the Drive manifests/files, recomputes summaries from the SAVED per-query rows, and compares.
# What it adds: an audit record (JSON + paired-comparison CSV) under MyDrive/MOZHI/rag/audit/ (new files only;
# pass upload=False to keep them on the runtime only).
import collections
import csv
import json
import math
import os
import tempfile
import time

import numpy as np
from mozhi_rag import chunking as CH
from mozhi_rag import config as C
from mozhi_rag import eval_queries as EQ
from mozhi_rag import evaluation as EV
from mozhi_rag import pipeline as P
from mozhi_rag import report as RP

PHASE7_EXPECTED = {
    "version": "7.0.1", "kb_entries": 103, "kb_eligible": 100, "kb_fp": "77b138f9d1465328",
    "chunks": {"e5_fields_v1": (208, 510, "e7a987d31b69a8d4"), "minilm128_v1": (875, 126, "f7ec9128c34bcd00")},
    "n_draft": 236, "n_dev": 67, "n_final": 160, "review": {"approved": 178, "corrected": 49, "rejected": 9},
    "review_csv_sha256": "27ad5f795469958da9356939b788e1bb2be6ce9b258fb7f68f4659e9dedcc659",
    "final_config_fp": "9e6290a4d74595ba", "selected": "e5_base", "mode": "label_boosted", "k": 10,
    "ef_search": 1024, "model_dims": True,
}
CSV_TOL = 1e-4   # report.write_csv stores per-query floats with 4 decimals: summaries recomputed from CSV differ <= 5e-5


def phase7_audit(ctx, store, upload=True, expected=None, verbose=True):
    E = dict(PHASE7_EXPECTED, **(expected or {}))
    st, checks, info = ctx.state, [], {}

    def chk(sec, name, ok, detail="", warn=False):
        status = "PASS" if ok else ("WARN" if warn else "FAIL")
        checks.append({"section": sec, "check": name, "status": status, "detail": str(detail)[:600]})

    def close(a, b, tol=1e-9):
        try:
            return (math.isnan(a) and math.isnan(b)) or abs(float(a) - float(b)) <= tol
        except (TypeError, ValueError):
            return a == b

    def guard(sec, fn):
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - an audit records failures instead of stopping
            chk(sec, "section ran", False, f"{type(e).__name__}: {e}")

    def rows_csv(path):
        with open(path, encoding="utf-8-sig") as f:
            return P._rows_float(list(csv.DictReader(f)))

    # ----------------------------------------------------------------- A. environment + stage integrity (Drive)
    def a():
        import chromadb
        import mozhi_rag
        chk("A env", "mozhi_rag version", mozhi_rag.__version__ == E["version"], mozhi_rag.__version__)
        info["versions"] = {"mozhi_rag": mozhi_rag.__version__, "chromadb": chromadb.__version__}
        mans = {}
        for e in store.listdir(C.DRIVE["manifests"]):
            stage = e.name[:-5] if e.name.endswith(".json") else e.name
            mans[stage] = ctx.stages.remote_manifest(stage)
        info["stages"] = {s: {"created": m.get("created_utc"), "files": len(m.get("files", {})),
                              "code_version": m.get("code_version")} for s, m in sorted(mans.items())}
        keys = list(C.MODEL_ORDER)
        need = ([f"chunks_{c}" for c in sorted({C.MODELS[k].chunking for k in keys})] +
                [f"{p}_{k}" for k in keys for p in ("embed", "qemb", "chroma", "dev_eval")] +
                ["classifier_preds", "final_config", "final_eval", "reports"])
        miss = [s for s in need if s not in mans]
        chk("A stages", "all required stages published", not miss, f"missing {miss}" if miss else f"{len(mans)} stages")
        bad = {}
        for s, m in mans.items():
            ok, why = ctx.stages.check(s, m.get("fingerprint", ""))
            if not ok:
                bad[s] = why
        chk("A stages", "every stage manifest verifies on Drive (size + MD5)", not bad, bad or f"{len(mans)} verified")
        info["_mans"] = mans
    guard("A", a)
    mans = info.pop("_mans", {})

    # ----------------------------------------------------------------- B. KB, chunks, metadata
    def b():
        kb = st["kb"]
        chk("B KB", "entries / eligible", len(kb.entries) == E["kb_entries"] and len(kb.eligible()) == E["kb_eligible"],
            f"{len(kb.entries)} / {len(kb.eligible())}")
        chk("B KB", "KB fingerprint", kb.fingerprint() == E["kb_fp"], kb.fingerprint())
        for cfg, chunks in st["chunks"].items():
            n, mx, fp = E["chunks"][cfg]
            toks = [c.n_tokens for c in chunks]
            chk("B chunks", f"{cfg}: count / max tokens / fingerprint",
                len(chunks) == n and max(toks) <= mx and CH.chunks_fingerprint(chunks) == fp,
                f"{len(chunks)} chunks, max {max(toks)} (limit {mx}), fp {CH.chunks_fingerprint(chunks)}")
            ids = [c.chunk_id for c in chunks]
            chk("B chunks", f"{cfg}: unique IDs and texts",
                len(set(ids)) == len(ids) and len({c.text_sha256 for c in chunks}) == len(chunks))
            elig = {e.rule_id for e in kb.eligible()}
            chk("B chunks", f"{cfg}: only eligible rules, all eligible rules covered",
                {c.rule_id for c in chunks} == elig, f"{len({c.rule_id for c in chunks})} rules")
        for key in C.MODEL_ORDER:
            ids, docs, metas = P._chroma_inputs(ctx, key)
            bad = []
            for i, m in zip(ids, metas):
                for f_, typ in CH.METADATA_TYPES.items():
                    if f_ in m and type(m[f_]) is not typ:  # noqa: E721
                        bad.append(f"{i}:{f_}")
                labs = set(kb.entries[m["rule_id"]].labels)
                for l in C.LABELS:
                    if m.get(f"label_{l}") is not (l in labs):
                        bad.append(f"{i}:label_{l}")
            chk("B metadata", f"{key}: metadata types and 8 Boolean label flags match the KB", not bad, bad[:5])
    guard("B", b)

    # ----------------------------------------------------------------- C. embeddings
    def c():
        draft_ids = [q["query_id"] for q in st["draft_queries"]]
        for key in C.MODEL_ORDER:
            d, spec = st["emb"][key], C.MODELS[key]
            Em, Q = np.asarray(d["E"]), np.asarray(d["Q"])
            n = len(st["chunks"][spec.chunking])
            nE, nQ = np.linalg.norm(Em, axis=1), np.linalg.norm(Q, axis=1)
            dup = len(Em) - len({r.tobytes() for r in np.round(Em, 6)})
            dim = spec.dim if E["model_dims"] else d["man"]["dim"]
            ok = (Em.shape == (n, dim) and Q.shape == (len(draft_ids), dim) and np.isfinite(Em).all() and
                  np.isfinite(Q).all() and abs(nE - 1).max() < 1e-3 and abs(nQ - 1).max() < 1e-3 and
                  list(d["qids"]) == draft_ids and [x["chunk_id"] for x in d["chunks"]] ==
                  [x.chunk_id for x in st["chunks"][spec.chunking]])
            chk("C embeddings", f"{key}: shapes, finite, L2-normalised, chunk/query order", ok,
                f"E {Em.shape}, Q {Q.shape}, norm range [{nE.min():.4f}, {nE.max():.4f}], duplicate vectors {dup}")
            rep = ctx.p("reports", f"embedding_{key}.json")
            chk("C embeddings", f"{key}: embedding report present", os.path.exists(rep))
    guard("C", c)

    # ----------------------------------------------------------------- D. ChromaDB
    def d_():
        for key in C.MODEL_ORDER:
            p = ctx.p("reports", f"chroma_{key}.json")
            r = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
            ag = r.get("bruteforce_agreement", {})
            n = r.get("expected")
            chk("D chroma", f"{key}: §12 report (count, self-retrieval, HNSW vs exact, ef_search)",
                r.get("result") == "pass" and r.get("self_retrieval_top1") == f"{n}/{n}" and
                (ag.get("mean_overlap", 0) >= 0.99 or ag.get("tie_aware_mean_overlap", 0) >= 1 - 1e-12) and
                (r.get("hnsw") or {}).get("ef_search") == E["ef_search"],
                {k: r.get(k) for k in ("count", "self_retrieval_top1", "hnsw")} | {"agreement": {
                    k: ag.get(k) for k in ("mean_overlap", "min_overlap", "tie_aware_mean_overlap", "queries_differing")}})
            dd = st["emb"][key]
            idx = P.open_index(ctx, key)
            try:
                live = idx.agreement(np.asarray(dd["Q"]), [x["chunk_id"] for x in dd["chunks"]], np.asarray(dd["E"]), k=10)
                cnt = idx.collection().count()
            finally:
                idx.close()
            chk("D chroma", f"{key}: live collection count and agreement now",
                cnt == len(dd["chunks"]) and (live["mean_overlap"] >= 0.99 or live["tie_aware_mean_overlap"] >= 1 - 1e-12),
                f"count {cnt}, mean {live['mean_overlap']}, tie-aware {live['tie_aware_mean_overlap']}, ef {live['ef_search']}")
    guard("D", d_)

    # ----------------------------------------------------------------- E. frozen evaluation set
    def e():
        rel = C.DRIVE["rag_eval"]
        tmp = tempfile.mkdtemp(prefix="audit_frozen_", dir=ctx.p("tmp"))
        for n in P.FROZEN_FILES + ["annotation_review.csv", "queries_all_draft.jsonl"]:
            store.download(f"{rel}/{n}", os.path.join(tmp, n))
        dev, fin, ck = EQ.load_frozen(tmp)                            # verifies the frozen checksums
        chk("E frozen", "frozen files verify against checksums.json", True, ck["fingerprint"])
        chk("E frozen", "kernel uses the same frozen set", st["frozen"]["fingerprint"] == ck["fingerprint"])
        chk("E frozen", "dev / final counts", len(dev) == E["n_dev"] and len(fin) == E["n_final"], f"{len(dev)} / {len(fin)}")
        chk("E frozen", "review counts", {k: ck["review"].get(k, 0) for k in E["review"]} == E["review"] and
            not ck["review"].get("pending"), ck["review"])
        sha = C.sha256_file(os.path.join(tmp, "annotation_review.csv"))
        chk("E frozen", "Drive annotation_review.csv is the reviewed file", sha == E["review_csv_sha256"], sha[:16])
        did, fid = {q["query_id"] for q in dev}, {q["query_id"] for q in fin}
        dg, fg = {q["group_id"] for q in dev}, {q["group_id"] for q in fin}
        chk("E split", "no query or group in both splits", not (did & fid) and not (dg & fg),
            f"{len(dg)} dev groups, {len(fg)} final groups")
        draft = EQ.read_jsonl(os.path.join(tmp, "queries_all_draft.jsonl"))
        chk("E split", "splits unchanged from the draft", all(q["split"] == {x["query_id"]: x["split"] for x in draft}
                                                              [q["query_id"]] for q in dev + fin))
        re_, _ = EQ.apply_review(draft, os.path.join(tmp, "annotation_review.csv"),
                                 {x.rule_id for x in st["kb"].eligible()})
        R = {q["query_id"]: q for q in re_}
        diff = [q["query_id"] for q in dev + fin if q["query_id"] not in R or
                R[q["query_id"]]["relevance"] != q["relevance"] or
                R[q["query_id"]].get("expected_labels") != q.get("expected_labels")]
        chk("E frozen", "frozen relevance/labels == review CSV applied to the draft", not diff and len(R) == len(dev) + len(fin),
            diff[:5])
        info["final_types"] = dict(collections.Counter(q["query_type"] for q in fin))
        info["_ids"] = (did, fid, fin)
    guard("E", e)
    did, fid, fin = info.pop("_ids", (set(), set(), []))

    # ----------------------------------------------------------------- F. classifier predictions
    def f():
        preds, draft_ids = st["preds"], {q["query_id"] for q in st["draft_queries"]}
        chk("F classifier", "one cached prediction per query", set(preds) == draft_ids, len(preds))
        thr = {json.dumps(p["thresholds"], sort_keys=True) for p in preds.values()}
        exp_p = ctx.p("models", "classifier_export_v2", "mozhi_classifier.json")
        ok = len(thr) == 1
        if os.path.exists(exp_p):
            meta = json.load(open(exp_p, encoding="utf-8"))
            ok = ok and json.loads(next(iter(thr))) == {l: float(meta["thresholds"][l]) for l in C.LABELS}
        chk("F classifier", "thresholds identical to the Phase 6 export (unchanged)", ok, next(iter(thr))[:200])
        ef = [preds[q["query_id"]] for q in fin if q["query_type"] == "error_free"]
        info["final_error_free_flagged_by_classifier"] = sum(bool(p["predicted_labels"]) for p in ef)
    guard("F", f)

    # ----------------------------------------------------------------- G. development tuning + selection
    def g():
        dr = st["dev_results"]
        for key in C.MODEL_ORDER:
            ldir = ctx.p("eval", "dev", key)
            rows = rows_csv(os.path.join(ldir, "dev_rows.csv"))
            ids = {r["query_id"] for r in rows}
            chk("G dev", f"{key}: dev rows use dev queries only", ids == did and not (ids & fid), f"{len(ids)} queries")
            for mode, grid in (("label_boosted", C.TUNING_GRID), ("semantic", P.SEMANTIC_GRID),
                               ("label_filtered", P.FILTERED_GRID)):
                t = list(csv.DictReader(open(os.path.join(ldir, f"tuning_{mode}.csv"), encoding="utf-8-sig")))
                size = len(list(EV.grid_configs(C.RetrievalConfig(mode=mode), grid)))

                def same(a_, b_):
                    try:
                        return abs(float(a_) - float(b_)) < 1e-9
                    except (TypeError, ValueError):
                        return str(a_) == str(b_)
                best = max(float(x[C.PRIMARY_METRIC]) for x in t)
                chosen = [float(x[C.PRIMARY_METRIC]) for x in t
                          if all(same(dr[key]["best_configs"][mode].get(k_), x.get(k_)) for k_ in grid)]
                chk("G dev", f"{key}/{mode}: full (de-duplicated) grid evaluated; chosen config has the best dev score",
                    len(t) == size and len(chosen) == 1 and abs(chosen[0] - best) <= CSV_TOL,
                    f"{len(t)}/{size} configs, best {best:.4f}, chosen {chosen}")
            summ = EV.summarize(rows, by=["mode"], n_boot=1000)
            S = {(r["mode"], r["metric"]): r for r in dr[key]["summary_by_mode"]}
            bad = [k_ for k_ in ((r["mode"], r["metric"]) for r in summ)
                   if not (close(S[k_]["mean"], [r for r in summ if (r["mode"], r["metric"]) == k_][0]["mean"], CSV_TOL))]
            chk("G dev", f"{key}: dev_summary.json == recomputed from dev_rows.csv", not bad, bad[:3])
            byk = {int(k_): v for k_, v in dr[key]["hit_lenient_by_k"].items()}
            chk("G dev", f"{key}: K rule reproduces K", EV.select_k(byk) == dr[key]["k_selected"],
                f"Hit@K {byk} -> K {dr[key]['k_selected']}")
            info.setdefault("dev", {})[key] = {"k": dr[key]["k_selected"], "chroma_eq_exact": dr[key]["chroma_vs_exact_identical_top10"],
                                               "best_label_boosted": dr[key]["best_configs"]["label_boosted"]}
        ms = st["model_selection"]
        dev_scores = {k_: [r for r in dr[k_]["summary_by_mode"] if r["mode"] == "label_boosted" and
                           r["metric"] == C.PRIMARY_METRIC][0]["mean"] for k_ in C.MODEL_ORDER}
        sel = EV.select_model(dev_scores, {k_: P.resources(ctx, k_) for k_ in C.MODEL_ORDER})
        chk("G selection", "selection rule reproduces the selected model", sel["selected"] == ms["selection"]["selected"]
            == E["selected"], sel)
        info["model_selection"] = {"dev_" + C.PRIMARY_METRIC: dev_scores, "candidates": sel["candidates"],
                                   "selected": sel["selected"], "paired_dev": ms.get("paired_dev")}
        info["strategy_dev"] = {k_: st.get("strategy", {}).get(k_) for k_ in ("overall_dev", "oracle_wording", "paired_dev")}
    guard("G", g)

    # ----------------------------------------------------------------- H. frozen configuration
    def h():
        cfg = st["final_config"]
        drive_cfg = store.read_json(f"{C.DRIVE['eval']}/final_config.json")
        chk("H config", "Drive final_config.json == kernel", drive_cfg == cfg)
        body = {k_: v for k_, v in cfg.items() if k_ not in ("fingerprint", "frozen_utc")}
        chk("H config", "fingerprint recomputes and matches the expected value",
            C.fingerprint(body)[:16] == cfg["fingerprint"] == E["final_config_fp"], cfg["fingerprint"])
        sel, dr = cfg["selected_model"], st["dev_results"]
        chk("H config", "selected model / mode / K", sel == E["selected"] and cfg["production_mode"] == E["mode"] and
            cfg["production_config"]["k"] == E["k"], f"{sel} {cfg['production_mode']} {cfg['production_config']}")
        chk("H config", "production config == dev-tuned label_boosted config + dev K",
            cfg["production_config"] == dr[sel]["best_configs"]["label_boosted"] | {"k": dr[sel]["k_selected"]})
        chk("H config", "per-model configs == dev-tuned configs",
            all(cfg["per_model_configs"][k_] == {m: dr[k_]["best_configs"][m] for m in C.MODES} | {"k": dr[k_]["k_selected"]}
                for k_ in dr))
        fps = cfg["fingerprints"]
        chk("H config", "config pins the frozen set, predictions and dev stages",
            fps["eval_set"] == st["frozen"]["fingerprint"] and
            fps["classifier_predictions"] == st["preds_meta"]["fingerprint"] and
            all(fps[f"dev_{k_}"] == mans.get(f"dev_eval_{k_}", {}).get("fingerprint") for k_ in dr))
        t = {s: mans.get(s, {}).get("created_utc", "") for s in ["final_config", "final_eval"] + [f"dev_eval_{k_}" for k_ in dr]}
        order = max(t[f"dev_eval_{k_}"] for k_ in dr) <= t["final_config"] <= t["final_eval"] and \
            cfg.get("frozen_utc", "") <= t["final_eval"]
        chk("H config", "time order: dev tuning <= config frozen <= final evaluation", order, t)
        info["final_config"] = {k_: cfg[k_] for k_ in ("selected_model", "hf_id", "revision", "chunking", "collection",
                                                       "production_mode", "production_config", "fingerprint", "frozen_utc")}
    guard("H", h)

    # ----------------------------------------------------------------- I. final evaluation (from saved rows)
    def i():
        cfg, fr, sel = st["final_config"], st["final_results"], st["final_config"]["selected_model"]
        ldir = ctx.p("eval", "final")
        rows = rows_csv(os.path.join(ldir, "final_rows.csv"))
        models = list(cfg["per_model_configs"])
        exp_rows = len(models) * len(C.MODES) * len(fin) + len(fin)
        chk("I final", "row count (models x modes x final + production)", len(rows) == exp_rows, f"{len(rows)} / {exp_rows}")
        groups = collections.defaultdict(set)
        for r in rows:
            groups[(r["model"], r["mode"], r["backend"])].add(r["query_id"])
        chk("I final", "every (model, mode, backend) covers exactly the final queries",
            all(v == fid for v in groups.values()) and all(r["split"] == "final" for r in rows), len(groups))
        n_scored = sum(q["query_type"] != "error_free" and bool(q.get("relevance")) for q in fin)
        sc = {k_: sum(1 for r in rows if (r["model"], r["mode"], r["backend"]) == k_ and r["scored"]) for k_ in groups}
        chk("I final", "scored queries per run", set(sc.values()) == {n_scored}, f"{n_scored} scored, "
            f"{len(fin) - n_scored} error-free (not scored)")
        exact = [r for r in rows if r["backend"] == "exact"]
        for name, got, ref in (
                ("summary_by_model_mode", EV.summarize(exact, by=["model", "mode"]), fr["summary_by_model_mode"]),
                ("summary_by_mode_type_selected", EV.summarize([r for r in exact if r["model"] == sel], by=["mode", "query_type"],
                                                               metrics=[C.PRIMARY_METRIC, "hit_lenient@5", "ndcg@5"]),
                 fr["summary_by_mode_type_selected"]),
                ("production_chroma", EV.summarize([r for r in rows if r["backend"] == "chroma"]), fr["production_chroma"])):
            kf = lambda r: tuple(sorted((k_, str(v)) for k_, v in r.items()                       # noqa: E731
                                        if k_ not in ("mean", "ci_low", "ci_high", "n", "groups")))
            G_, R_ = {kf(r): r for r in got}, {kf(r): r for r in ref}
            ok = set(G_) == set(R_) and all(all(close(G_[k_][x], R_[k_][x], CSV_TOL) for x in ("mean", "ci_low", "ci_high"))
                                            and G_[k_]["n"] == R_[k_]["n"] and G_[k_]["groups"] == R_[k_]["groups"]
                                            for k_ in R_)
            chk("I final", f"final_summary.json {name} == recomputed from final_rows.csv (incl. bootstrap CIs)", ok)
        pe = {r["query_id"]: r["top10"] for r in rows if r["model"] == sel and r["mode"] == "label_boosted" and r["backend"] == "exact"}
        pc = {r["query_id"]: r["top10"] for r in rows if r["backend"] == "chroma"}
        same = sum(pe[q] == pc[q] for q in pe)
        chk("I final", "production ChromaDB top-10 == exact top-10 (selected model)", same == len(pe), f"{same}/{len(pe)}",
            warn=same >= 0.95 * len(pe))
        ev = EQ.read_jsonl(os.path.join(ldir, "final_evidence.jsonl"))
        okev = (len(ev) == len(fin) and {x["query_id"] for x in ev} == fid and
                all(x["schema"] == "mozhi.rag.evidence/1" and x["config_fingerprint"] == cfg["fingerprint"] and
                    x["model"] == sel and x["mode"] == "label_boosted" and x["k"] == cfg["production_config"]["k"] and
                    len(x["rules"]) <= x["k"] and "output_template" in x for x in ev))
        chk("I final", "evidence JSONL: one package per final query, schema, config fingerprint, K", okev, len(ev))
        prim = {(r["model"], r["mode"]): r for r in fr["summary_by_model_mode"] if r["metric"] == C.PRIMARY_METRIC}
        info["final_primary"] = {f"{m}/{mo}": [round(v["mean"], 4), round(v["ci_low"], 4), round(v["ci_high"], 4), v["n"],
                                               v["groups"]] for (m, mo), v in prim.items()}
        info["final_production_chroma"] = {r["metric"]: round(r["mean"], 4) for r in fr["production_chroma"]}
        info["final_error_free"] = {k_: v for k_, v in fr["error_free"].items() if k_.startswith(sel)}
        info["final_latency_ms"] = fr.get("retrieval_latency_production")
        # paired comparisons pre-specified in the plan (C8), computed from the saved rows (no re-evaluation)
        by = collections.defaultdict(list)
        for r in exact:
            by[(r["model"], r["mode"])].append(r)
        comps = [(f"{sel} vs {m} (label_boosted)", (m, "label_boosted"), (sel, "label_boosted")) for m in models if m != sel]
        comps += [("label_boosted vs semantic", (sel, "semantic"), (sel, "label_boosted")),
                  ("label_filtered vs semantic", (sel, "semantic"), (sel, "label_filtered")),
                  ("label_boosted vs label_filtered", (sel, "label_filtered"), (sel, "label_boosted")),
                  ("oracle_boosted vs label_boosted", (sel, "label_boosted"), (sel, "oracle_boosted"))]
        out = []
        for metric in (C.PRIMARY_METRIC, "hit_lenient@5", "ndcg@5"):
            for name, a_, b_ in comps:
                pc_ = EV.paired_compare(by[a_], by[b_], metric)
                out.append({"comparison": name, "metric": metric, "diff_mean": pc_.get("diff_mean"),
                            "ci_low": (pc_.get("ci") or [None, None])[0], "ci_high": (pc_.get("ci") or [None, None])[1],
                            "p_value": pc_.get("p_value"), "n": pc_.get("n"), "groups": pc_.get("groups")})
        prim_ = sorted([o for o in out if o["metric"] == C.PRIMARY_METRIC], key=lambda o: o["p_value"])
        m_ = len(prim_)
        run_max = 0.0
        for j, o in enumerate(prim_):                                   # Holm step-down over the primary metric
            run_max = max(run_max, min(1.0, (m_ - j) * o["p_value"]))
            o["p_holm"] = run_max
        info["final_paired"] = out
    guard("I", i)

    # ----------------------------------------------------------------- J. reports, tables, figures on Drive
    def j():
        man = mans.get("reports", {})
        files = man.get("files", {})
        local = {}
        for dp, _, fs in os.walk(ctx.p("reports")):
            for f_ in fs:
                lp = os.path.join(dp, f_)
                local[f"{C.DRIVE['reports']}/{os.path.relpath(lp, ctx.p('reports')).replace(os.sep, '/')}"] = lp
        extra = sorted(set(local) - set(files))
        missing = sorted(set(files) - set(local))
        same = [r for r in files if r in local and C.sha256_file(local[r]) == files[r]["sha256"]]
        chk("J reports", "reports on Drive == local report files (SHA-256)", len(same) == len(files) and not missing,
            f"{len(files)} on Drive; {len(same)} identical; local-only {extra}; missing locally {missing}",
            warn=not missing and len(same) == len(files))
        info["report_files"] = sorted(r.split("/", 2)[-1] for r in files)
        fr = st["final_results"]
        piv = RP.pivot_summary([r | {"key": f"{r['model']}/{r['mode']}"} for r in fr["summary_by_model_mode"]], "key",
                               [C.PRIMARY_METRIC, "hit_lenient@1", "hit_lenient@5", "ndcg@5", "catrel@5"])
        tab = list(csv.DictReader(open(ctx.p("reports", "table_final_by_model_mode.csv"), encoding="utf-8-sig")))
        ok = len(tab) == len(piv) and all(all(close(float(t[k_]), p[k_], CSV_TOL) for k_ in p if k_ != "key")
                                         for t, p in zip(tab, piv))
        chk("J reports", "table_final_by_model_mode.csv == final_summary.json", ok)
        figs = [f_ for f_ in os.listdir(ctx.p("reports", "figures"))]
        stems = collections.defaultdict(set)
        for f_ in figs:
            s_, ext = os.path.splitext(f_)
            if os.path.getsize(ctx.p("reports", "figures", f_)) > 0:
                stems[s_].add(ext)
        need = ["fig7_model_comparison_dev", "fig7_efficiency", "fig7_strategy_by_type_dev", "fig7_hit_at_k_dev",
                "fig7_chunk_tokens", "fig7_strategy_by_type_final"]
        chk("J figures", "expected figures present as PDF + PNG", all({".pdf", ".png"} <= stems.get(n, set()) for n in need),
            {n: sorted(stems.get(n, [])) for n in need})
    guard("J", j)

    # ----------------------------------------------------------------- summary, save, upload
    counts = collections.Counter(c_["status"] for c_ in checks)
    rec = {"audit": "MOZHI Phase 7 completion audit", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "session": ctx.session, "counts": dict(counts), "checks": checks, "info": info}
    adir = ctx.p("audit")
    os.makedirs(adir, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    jp = os.path.join(adir, f"phase7_audit_{stamp}.json")
    with open(jp, "w", encoding="utf-8") as f_:
        json.dump(rec, f_, ensure_ascii=False, indent=1, default=str)
    cp = os.path.join(adir, f"final_paired_comparisons_{stamp}.csv")
    if info.get("final_paired"):
        RP.write_csv(info["final_paired"], cp)
    if upload:
        for lp in (jp, cp):
            if os.path.exists(lp):
                store.upload(lp, f"{C.DRIVE['rag']}/audit/{os.path.basename(lp)}", skip_if_same=False)
    if verbose:
        print(f"PHASE 7 AUDIT: {dict(counts)}   (record: {jp}{' + Drive rag/audit/' if upload else ''})")
        for c_ in checks:
            if c_["status"] != "PASS" or verbose == "all":
                print(f"  [{c_['status']}] {c_['section']} | {c_['check']} | {c_['detail']}")
        print(f"  {counts.get('PASS', 0)} checks passed")
        print(json.dumps({k_: info.get(k_) for k_ in ("final_config", "model_selection", "final_primary",
                                                       "final_production_chroma", "final_error_free", "final_types")},
                         ensure_ascii=False, indent=1, default=str))
        for o in info.get("final_paired", []):
            if o["metric"] == C.PRIMARY_METRIC:
                print(f"  {o['comparison']:38s} {o['diff_mean']:+.4f} [{o['ci_low']:+.4f}, {o['ci_high']:+.4f}] "
                      f"p={o['p_value']:.4f} Holm={o['p_holm']:.4f} (n={o['n']}, groups={o['groups']})")
    return rec
