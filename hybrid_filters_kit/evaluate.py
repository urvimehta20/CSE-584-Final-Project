"""Run all filters on YOUR dataset with cross-fitted tuning and a question-cluster bootstrap.

Usage:
    python evaluate.py --data path/to/my_dataset                     # everything, defaults
    python evaluate.py --data my_dataset --variants A hybrid_lex     # only some filters
    python evaluate.py --data my_dataset --metric ndcg@10 --folds 5  # other metric / folds

See README.md for the input format.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import filters as F


# ============================================================================ metrics
def capped_recall(gold, ranked, k):
    return float(np.intersect1d(gold, ranked[:k]).size / min(k, gold.size))


def recall(gold, ranked, k):
    return float(np.intersect1d(gold, ranked[:k]).size / gold.size)


def ndcg(gold, ranked, k):
    g = set(gold.tolist())
    dcg = sum(1.0 / np.log2(i + 2) for i, c in enumerate(ranked[:k]) if c in g)
    idcg = sum(1.0 / np.log2(i + 2) for i in range(min(k, len(g))))
    return float(dcg / idcg)


def mrr(gold, ranked, k=None):
    g = set(gold.tolist())
    for i, c in enumerate(ranked):
        if c in g:
            return 1.0 / (i + 1)
    return 0.0


def metric_fn(name):
    if name == "mrr":
        return lambda g, r: mrr(g, r)
    base, k = name.split("@")
    k = int(k)
    return {"capped_recall": lambda g, r: capped_recall(g, r, k),
            "recall": lambda g, r: recall(g, r, k),
            "ndcg": lambda g, r: ndcg(g, r, k)}[base]


REPORT_METRICS = ["capped_recall@20", "capped_recall@50", "capped_recall@100", "recall@50", "ndcg@10", "mrr"]


# ============================================================================ bootstrap (question clusters)
def cluster_bootstrap_mean(questions, values, n_boot, seed, average):
    values = np.asarray(values, float)
    questions = np.asarray(questions)
    ok = np.isfinite(values)
    values, questions = values[ok], questions[ok]
    uniq, inv = np.unique(questions, return_inverse=True)
    groups = [values[inv == i] for i in range(len(uniq))]
    point = float(np.mean([g.mean() for g in groups])) if average == "question" else float(values.mean())
    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, len(groups), len(groups))
        boots[b] = (np.mean([groups[i].mean() for i in idx]) if average == "question"
                    else np.concatenate([groups[i] for i in idx]).mean())
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"mean": point, "ci95_low": float(lo), "ci95_high": float(hi)}


def paired_diff(questions, a, b, n_boot, seed, average):
    out = cluster_bootstrap_mean(questions, np.asarray(b, float) - np.asarray(a, float), n_boot, seed, average)
    out["significant_improvement"] = bool(out["ci95_low"] > 0)
    return out


# ============================================================================ data loading
def load_dataset(d: Path, model_name, query_prefix, gold_threshold):
    chunks = pd.read_csv(d / "chunks.csv", dtype={"chunk_id": str, "doc_id": str})
    queries = pd.read_csv(d / "queries.csv", dtype={"query_id": str, "doc_id": str})
    qrels = pd.read_csv(d / "qrels.csv", dtype={"query_id": str, "chunk_id": str})
    topics = json.loads((d / "topics.json").read_text())
    leaves = topics["leaves"]
    parents = topics.get("parents") or []
    leaf_text = [f"{x['name']}. {x['description']}" if x.get("name") else x["description"] for x in leaves]
    has_tree = bool(parents) and all(x.get("parent") for x in leaves)
    par_ids = [p["id"] for p in parents]
    leaf_parent = [par_ids.index(x["parent"]) for x in leaves] if has_tree else None

    emb_dir = d / "embeddings"
    questions = sorted(queries["question"].unique())
    need = {"chunk_embeddings.npy", "question_embeddings.npy", "leaf_embeddings.npy"}
    if not all((emb_dir / f).exists() for f in need) or (has_tree and not (emb_dir / "parent_embeddings.npy").exists()):
        if not model_name:
            sys.exit(f"Embeddings missing in {emb_dir} and no --model given. See README section 3.")
        from sentence_transformers import SentenceTransformer
        print(f"Computing embeddings with {model_name} ...")
        m = SentenceTransformer(model_name)
        enc = lambda t: m.encode(t, batch_size=32, convert_to_numpy=True, normalize_embeddings=True,
                                 show_progress_bar=len(t) > 500).astype(np.float32)
        emb_dir.mkdir(exist_ok=True)
        np.save(emb_dir / "chunk_embeddings.npy", enc(chunks["text"].astype(str).tolist()))
        np.save(emb_dir / "question_embeddings.npy", enc([query_prefix + q for q in questions]))
        (emb_dir / "question_texts.json").write_text(json.dumps(questions))
        # topic descriptions are documents, so no query prefix
        np.save(emb_dir / "leaf_embeddings.npy", enc([x["description"] for x in leaves]))
        if has_tree:
            np.save(emb_dir / "parent_embeddings.npy", enc([p["description"] for p in parents]))
    chunk_emb = np.load(emb_dir / "chunk_embeddings.npy")
    q_emb = np.load(emb_dir / "question_embeddings.npy")
    q_texts = json.loads((emb_dir / "question_texts.json").read_text())
    assert chunk_emb.shape[0] == len(chunks), "chunk_embeddings.npy rows must match chunks.csv rows"
    qrow = {q: i for i, q in enumerate(q_texts)}
    missing = [q for q in questions if q not in qrow]
    assert not missing, f"{len(missing)} questions have no embedding (e.g. {missing[0]!r}); delete embeddings/ and re-run"

    ctx = F.FilterContext(
        chunk_emb, chunks["text"].astype(str).tolist(),
        np.load(emb_dir / "leaf_embeddings.npy"), leaf_text,
        leaf_parent, np.load(emb_dir / "parent_embeddings.npy") if has_tree else None)

    pos = {c: i for i, c in enumerate(chunks["chunk_id"])}
    rel = qrels.loc[qrels["relevance"] >= gold_threshold]
    gold_q = {qid: [] for qid in queries["query_id"]}
    for qid, cid in zip(rel["query_id"], rel["chunk_id"]):
        if cid in pos and qid in gold_q:
            gold_q[qid].append(pos[cid])
    is_extra = queries.get("set", pd.Series([""] * len(queries))).fillna("").str.lower().eq("extra").to_numpy()
    has_doc = "doc_id" in queries.columns and queries["doc_id"].notna().all()

    def qobj(question):
        return {"emb": q_emb[qrow[question]].astype(np.float64), "text": question}

    units = {"global": []}
    allc = np.arange(len(chunks))
    for question, grp in queries.groupby("question", sort=True):
        g = np.array(sorted({c for qid in grp["query_id"] for c in gold_q[qid]}), dtype=int)
        if g.size:
            units["global"].append({"unit_id": question, "question": question, "query": qobj(question),
                                    "universe": allc, "gold": g, "extra": bool(is_extra[grp.index[0]])})
    if has_doc:
        units["per_doc"] = []
        doc_idx = {d_: np.array([pos[c] for c in g["chunk_id"]], dtype=int)
                   for d_, g in chunks.groupby("doc_id", sort=False)}
        for i, row in queries.iterrows():
            g = np.array(gold_q[row["query_id"]], dtype=int)
            if g.size and row["doc_id"] in doc_idx:
                units["per_doc"].append({"unit_id": row["query_id"], "question": row["question"],
                                         "query": qobj(row["question"]), "universe": doc_idx[row["doc_id"]],
                                         "gold": g, "extra": bool(is_extra[i])})
    return ctx, units


# ============================================================================ cross-fit evaluation
def make_folds(questions, k, seed):
    qs = sorted(set(questions))
    rng = np.random.default_rng(seed)
    rng.shuffle(qs)
    parts = np.array_split(np.array(qs, dtype=object), k)
    # fold i tests part (i+1) % k; with k=2, fold 0 tunes on the first half and tests the second
    return [{"fold": i, "test": set(parts[(i + 1) % k]), "tune": set(qs) - set(parts[(i + 1) % k])} for i in range(k)]


def score(fn, params, units, ctx, mfn):
    rows = []
    for u in units:
        ranked, ncand = fn(ctx, u["query"], u["universe"], params)
        r = {"unit_id": u["unit_id"], "question": u["question"], "primary": mfn(u["gold"], ranked),
             "miss_rate": float(1 - np.intersect1d(u["gold"], ranked).size / u["gold"].size),
             "selectivity": ncand / u["universe"].size}
        for m in REPORT_METRICS:
            r[m] = metric_fn(m)(u["gold"], ranked)
        rows.append(r)
    return rows


def tune(fn, grid, units, ctx, mfn):
    best = None
    for p in grid:
        m = float(np.mean([r["primary"] for r in score(fn, p, units, ctx, mfn)]))
        if best is None or round(m, 10) > round(best[1], 10):
            best = (p, m)
    return best


def run_setting(name, units, ctx, args, mfn):
    avg = "unit" if name == "per_doc" else "question"
    G = F.grids(ctx)
    if args.variants:
        G = {k: v for k, v in G.items() if k in set(args.variants) | {"A"}}
    core = [u for u in units if not u["extra"]]
    extra = [u for u in units if u["extra"]]
    folds = make_folds([u["question"] for u in core], args.folds, args.seed)
    names = list(G) + ["AUTO"]
    held, frozen, extra_rows = {n: [] for n in names}, {n: [] for n in names}, {n: [] for n in names}
    for f in folds:
        tu = [u for u in core if u["question"] in f["tune"]]
        te = [u for u in core if u["question"] in f["test"]]
        for vname, (fn, grid) in G.items():
            t0 = time.time()
            if grid == "LEARNED":
                grid = [{"weights": F.fit_learned(ctx, tu, C).tolist(), "C": C} for C in (0.01, 0.1, 1.0)]
            p, tscore = tune(fn, grid, tu, ctx, mfn)
            frozen[vname].append({"fold": f["fold"], "params": p, "tune_score": tscore})
            held[vname] += score(fn, p, te, ctx, mfn)
            if f["fold"] == 0 and extra:
                extra_rows[vname] = score(fn, p, extra, ctx, mfn)
            print(f"  [{name}] fold {f['fold']} {vname:18s} tuned in {time.time() - t0:5.1f}s", file=sys.stderr)
        cands = [n for n in G if n != "A"]
        pick = max(cands, key=lambda n: frozen[n][-1]["tune_score"])
        frozen["AUTO"].append({"fold": f["fold"], "picked": pick, "params": frozen[pick][-1]["params"]})
        held["AUTO"] += score(G[pick][0], frozen[pick][-1]["params"], te, ctx, mfn)
        if f["fold"] == 0 and extra:
            extra_rows["AUTO"] = score(G[pick][0], frozen[pick][-1]["params"], extra, ctx, mfn)

    base = sorted(held["A"], key=lambda r: r["unit_id"])
    res = {}
    for n in names:
        rows = sorted(held[n], key=lambda r: r["unit_id"])
        qs = [r["question"] for r in rows]
        blk = {"frozen_params": frozen[n]}
        for m in ["primary", "miss_rate", "selectivity"] + REPORT_METRICS:
            blk[m] = cluster_bootstrap_mean(qs, [r[m] for r in rows], args.boot, args.seed, avg)
        blk["diff_vs_A"] = paired_diff(qs, [r["primary"] for r in base], [r["primary"] for r in rows],
                                       args.boot, args.seed, avg)
        per_q = {}
        for q in sorted(set(qs)):
            a = np.mean([r["primary"] for r in base if r["question"] == q])
            b = np.mean([r["primary"] for r in rows if r["question"] == q])
            per_q[q] = (a, b)
        blk["questions_better_same_worse"] = [sum(b > a + 1e-9 for a, b in per_q.values()),
                                              sum(abs(b - a) <= 1e-9 for a, b in per_q.values()),
                                              sum(b < a - 1e-9 for a, b in per_q.values())]
        if extra:
            ex = sorted(extra_rows[n], key=lambda r: r["unit_id"])
            exa = sorted(extra_rows["A"], key=lambda r: r["unit_id"])
            blk["extra_diff_vs_A"] = paired_diff([r["question"] for r in ex], [r["primary"] for r in exa],
                                                 [r["primary"] for r in ex], args.boot, args.seed, avg)
        res[n] = blk
        for r in rows:
            r.update({"setting": name, "filter": n})
    # robustness: hybrid_lex weight sweep on all core units (descriptive, not held-out)
    sweep = []
    for w in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5):
        rows = score(F.v_hybrid_lex, {"w": w}, core, ctx, mfn)
        sweep.append({"w": w, "primary": float(np.mean([r["primary"] for r in rows]))})
    return res, held, sweep


# ============================================================================ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, type=Path, help="dataset folder (see README)")
    ap.add_argument("--out", type=Path, default=None, help="output folder (default: <data>/results)")
    ap.add_argument("--model", default="BAAI/bge-small-en-v1.5", help="sentence-transformers model if embeddings are missing")
    ap.add_argument("--query-prefix", default="Represent this sentence for searching relevant passages: ",
                    help="prefix added to questions before embedding (BGE instruction); use '' for other models")
    ap.add_argument("--gold-threshold", type=float, default=2.0, help="relevance >= this counts as correct")
    ap.add_argument("--metric", default="capped_recall@50", help="primary metric used for tuning and the CI test "
                    "(capped_recall@K, recall@K, ndcg@K, mrr)")
    ap.add_argument("--folds", type=int, default=2, help="number of question folds for cross-fitting")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--boot", type=int, default=2000, help="bootstrap resamples")
    ap.add_argument("--variants", nargs="*", default=None, help="only run these filters (A is always included)")
    args = ap.parse_args()
    out = args.out or (args.data / "results")
    out.mkdir(parents=True, exist_ok=True)

    ctx, units = load_dataset(args.data, args.model, args.query_prefix, args.gold_threshold)
    mfn = metric_fn(args.metric)
    allres, sweeps, per_unit = {}, {}, []
    for name, us in units.items():
        n_core = len([u for u in us if not u["extra"]])
        print(f"Setting {name}: {n_core} core units, {len(us) - n_core} extra units", file=sys.stderr)
        res, held, sweep = run_setting(name, us, ctx, args, mfn)
        allres[name], sweeps[name] = res, sweep
        for rows in held.values():
            per_unit += rows

    (out / "results.json").write_text(json.dumps({"args": {k: str(v) for k, v in vars(args).items()},
                                                  "topic_taus": ctx.TAUS, "results": allres,
                                                  "hybrid_lex_weight_sweep": sweeps}, indent=1, default=float))
    with open(out / "per_unit.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_unit[0].keys()))
        w.writeheader()
        w.writerows(per_unit)

    f3 = lambda d: f"{d['mean']:.3f} [{d['ci95_low']:.3f}, {d['ci95_high']:.3f}]"
    lines = [f"# Filter results ({args.metric}, {args.folds}-fold cross-fit, held-out)", ""]
    for name, res in allres.items():
        has_extra = any("extra_diff_vs_A" in b for b in res.values())
        lines += [f"## Setting: {name}", "",
                  f"| filter | {args.metric} | change vs A [95% CI] | significant | better/same/worse questions | "
                  f"correct chunks deleted | chunks kept |" + (" extra-set change |" if has_extra else ""),
                  "|---|---|---|---|---|---|---|" + ("---|" if has_extra else "")]
        for n, b in res.items():
            d = b["diff_vs_A"]
            row = (f"| {n} | {f3(b['primary'])} | {d['mean']:+.3f} [{d['ci95_low']:+.3f}, {d['ci95_high']:+.3f}] | "
                   f"{'YES' if d['significant_improvement'] else 'no'} | {'/'.join(map(str, b['questions_better_same_worse']))} | "
                   f"{b['miss_rate']['mean']:.1%} | {b['selectivity']['mean']:.0%} |")
            if has_extra:
                e = b["extra_diff_vs_A"]
                row += f" {e['mean']:+.3f} [{e['ci95_low']:+.3f}, {e['ci95_high']:+.3f}] |"
            lines.append(row)
        lines += ["", "Frozen parameters per fold: " + "; ".join(
            f"{n}: {[x.get('picked') or {k: v for k, v in x['params'].items() if k != 'weights'} for x in b['frozen_params']]}"
            for n, b in res.items() if n in ("hybrid_lex", "AUTO")), "",
                  "hybrid_lex weight sweep (all core units, descriptive): " +
                  ", ".join(f"w={s['w']}: {s['primary']:.3f}" for s in sweeps[name]), ""]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nWrote {out/'summary.md'}, {out/'results.json'}, {out/'per_unit.csv'}")


if __name__ == "__main__":
    main()
