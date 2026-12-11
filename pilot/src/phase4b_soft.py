"""Phase 4B (RQ1): do topics help as a SOFT signal (a score bonus) instead of a hard filter?

Protocol: results/phase4b_protocol.md. Variants are the soft filters of the hybrid-filters kit (branch
hybrid-filters-kit), applied to every dataset with the Phase 2 ranker as the base:

  primary (base = Phase 2 hybrid, each fold's own BM25 and fusion parameters; Holm over the 3 per dataset)
    hyb_topic_desc  hybrid + a * z( PROF_desc[c] . softmax(q . leaves / T) )     kit: hybrid_lex_topic
                    leaves = described topics (taxonomy leaves; CQADupStack: forum descriptions)
    hyb_topic_km    same with k-means centroids as the topic vectors
    hyb_centroid    hybrid + a * z( c . centroid(top-m of the hybrid ranking) )  topic-free control
                    grids include a = 0, so tuning can fall back to plain hybrid
  secondary (base = dense cosine; kit replication, kit grids; Holm over the 2 per dataset)
    dense_soft_route  cos + alpha * PROF_desc[c] . softmax(q . leaves / T) / 10  kit: soft_route
    dense_centroid    cos + alpha * c . centroid(top-m cosine) / 10              kit: centroid_soft
PROF[c, l] = cosine(chunk, topic l) z-scored per topic over the whole corpus (kit definition).
Tuning: 2-fold swap cross-fit (Phase 2 folds); each fold ranks every unit with its own parameters; a variant's
setting is chosen on the tune units (ties -> first in grid order, i.e. a = 0 first) and scored on the test units.

  python src/phase4b_soft.py [--dataset ...] [--smoke] [--force]
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np

from config import DATA, SEED

OUT = DATA / "cache" / "phase4b"
DATASETS = ("climretrieve/R", "climretrieve/G_annotated", "scifact", "cqadupstack")
A_GRID = (0.0, 0.1, 0.2, 0.3, 0.5)
T_GRID = (0.02, 0.05, 0.1)
M_GRID = (5, 10, 20)
KIT_T = (0.01, 0.02, 0.05, 0.1, 0.2, 1.0)
KIT_ALPHA_SR = (0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 1.6)
KIT_ALPHA_C = (0.1, 0.2, 0.3, 0.5, 0.8)
PRIMARY_VARIANTS = ("hyb_topic_desc", "hyb_topic_km", "hyb_centroid")
SECONDARY_VARIANTS = ("dense_soft_route", "dense_centroid")
KM_SAMPLE = 50_000
CHUNK = 20_000
BATCH = 64
DEPTH = 100


def grids() -> dict:
    g = {
        "hyb_topic_desc": [{"a": a, "T": t} for a in A_GRID for t in T_GRID],
        "hyb_topic_km": [{"a": a, "T": t} for a in A_GRID for t in T_GRID],
        "hyb_centroid": [{"a": a, "m": m} for a in A_GRID for m in M_GRID],
        "dense_soft_route": [{"T": t, "alpha": al} for t in KIT_T for al in KIT_ALPHA_SR],
        "dense_centroid": [{"m": m, "alpha": al} for m in M_GRID for al in KIT_ALPHA_C],
    }
    return g


def softmax(x: np.ndarray, t: float) -> np.ndarray:
    z = (x - x.max()) / t
    e = np.exp(z)
    return e / e.sum()


def profile(D, L: np.ndarray) -> np.ndarray:
    """PROF[c, l] = cosine(chunk c, topic l), z-scored per topic over the whole corpus (float32)."""
    L = np.asarray(L, dtype=np.float32)
    S = np.empty((D.shape[0], L.shape[0]), dtype=np.float32)
    for s in range(0, D.shape[0], CHUNK):
        S[s:s + CHUNK] = np.asarray(D[s:s + CHUNK], dtype=np.float32) @ L.T
    mu, sd = S.mean(0, dtype=np.float64), S.std(0, dtype=np.float64)
    return ((S - mu) / (sd + 1e-9)).astype(np.float32)


def _topics(name: str, D) -> dict:
    """Topic vectors: described topics and k-means centroids (same k)."""
    if name == "cqadupstack":
        from embed_cache import get_or_embed
        from phase4_cqa import forum_descriptions
        from sklearn.cluster import KMeans
        desc = np.asarray(get_or_embed("cqadupstack_forums", "bge-small", "docs", forum_descriptions()))
        k = desc.shape[0]
        rng = np.random.default_rng(SEED)
        idx = np.sort(rng.choice(D.shape[0], size=min(KM_SAMPLE, D.shape[0]), replace=False))
        km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(np.asarray(D[idx], dtype=np.float32))
        cen = km.cluster_centers_ / np.linalg.norm(km.cluster_centers_, axis=1, keepdims=True)
        return {"desc": desc, "km": cen, "source_desc": "forum descriptions (Phase 4)",
                "source_km": f"k-means k={k} on a {idx.size}-document sample (seed 42)"}
    from phase4_labels import MODEL_A, model_topics
    T = model_topics(name, MODEL_A, np.asarray(D, dtype=np.float64))
    return {"desc": T["structures"]["tax_leaf"][1], "km": T["structures"]["km_flat"][1],
            "source_desc": T["info"]["source"] + " leaves", "source_km": "flat k-means (Phase 3 rule)"}


def _top(cand: np.ndarray, score: np.ndarray, k: int = DEPTH) -> np.ndarray:
    """Phase 2's own top-k (ties by doc index), so a = 0 reproduces the Phase 2 rankings exactly."""
    import phase2_baselines as p2
    return p2._topk(cand, score, k)


def _z(x: np.ndarray) -> np.ndarray:
    import phase2_baselines as p2
    return p2._z(x)


def unit_scores(u, cand, d, b, w, D, qv, prof, topic_vecs, G, pm, metrics_fn):
    """Primary-metric value of every configuration of every variant for one unit."""
    out = {}
    Dc = np.asarray(D[cand], dtype=np.float32)
    zd, zb = _z(d), _z(b)
    hyb = zd + w * zb
    out["_hybrid"] = metrics_fn(_top(cand, hyb), u)
    out["_dense"] = metrics_fn(_top(cand, d), u)
    # topic bonuses (precomputed per T)
    bonus = {}
    for key in ("desc", "km"):
        sims = topic_vecs[key] @ qv
        P = prof[key][cand]
        for t in set(T_GRID) | set(KIT_T if key == "desc" else ()):
            bonus[(key, t)] = P @ softmax(sims, t)
    # centroid bonuses from the hybrid top-m and the cosine top-m
    hyb_order = np.lexsort((cand, -hyb))
    cos_order = np.lexsort((cand, -d))
    cen_h, cen_c = {}, {}
    for m in M_GRID:
        for order, store in ((hyb_order, cen_h), (cos_order, cen_c)):
            c = Dc[order[:m]].mean(0)
            c /= np.linalg.norm(c) + 1e-12
            store[m] = Dc @ c
    for v, grid in G.items():
        vals = []
        for p in grid:
            if v in ("hyb_topic_desc", "hyb_topic_km"):
                key = "desc" if v == "hyb_topic_desc" else "km"
                s = hyb if p["a"] == 0 else hyb + p["a"] * _z(bonus[(key, p["T"])])
            elif v == "hyb_centroid":
                s = hyb if p["a"] == 0 else hyb + p["a"] * _z(cen_h[p["m"]])
            elif v == "dense_soft_route":
                s = d + p["alpha"] * bonus[("desc", p["T"])] / 10.0
            else:
                s = d + p["alpha"] * cen_c[p["m"]] / 10.0
            vals.append(metrics_fn(_top(cand, s), u))
        out[v] = vals
    return out


def evaluate(name: str, smoke=None, log=print) -> dict:
    import phase2_baselines as p2
    from bm25_index import build_or_load
    from data_beir import load
    from embed_cache import embed_dataset
    t0 = time.time()
    ds = load(name, smoke)
    emb = embed_dataset(ds, "bge-small", allow_compute=False)
    D, Q = emb["docs"], np.asarray(emb["queries"], dtype=np.float32)
    index = build_or_load(ds.name, ds.doc_texts, verbose=False)
    units, folds = p2.build_units(ds, name)
    p2path = p2.OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + ".json")
    if not p2path.exists():
        raise FileNotFoundError(f"Phase 2 result {p2path.name} not found: run Phase 2 first")
    p2res = json.loads(p2path.read_text(encoding="utf-8"))
    params = {f["fold_id"]: f["chosen"] for f in p2res["folds"]}
    pooled, pool = bool(p2res["pooled"]), int(p2res["pool"] or 0)
    pm = p2.PRIMARY[name]
    topics = _topics(name, D)
    prof = {k: profile(D, topics[k]) for k in ("desc", "km")}
    log(f"  {len(units)} units, {len(ds.doc_ids)} docs, pooled={pooled}; topics: {topics['desc'].shape[0]} described, "
        f"{topics['km'].shape[0]} k-means ({time.time() - t0:.0f}s)")
    G = grids()

    def mfn(ranked, u):
        return p2.metrics(ranked, u)[pm]

    n_u = len(units)
    per_fold = {}
    for f in folds:
        fid, c = f["fold_id"], params[f["fold_id"]]
        sc = p2.Scorer(ds, emb, index, pooled, pool, log)
        vals = {v: np.zeros((len(G[v]), n_u)) for v in G}
        vals["_hybrid"], vals["_dense"] = np.zeros(n_u), np.zeros(n_u)
        t1 = time.time()
        for b0 in range(0, n_u, BATCH):
            batch = list(range(b0, min(n_u, b0 + BATCH)))
            if pooled:
                block = Q[[units[i].qpos for i in batch]] @ np.asarray(D).T
                for row, i in zip(block, batch):
                    u = units[i]
                    allc = np.arange(row.size)
                    if u.excluded is not None:
                        allc = allc[allc != u.excluded]
                        row = row[allc]
                    sc.dense_top[u.qpos] = (p2._topk(allc, row, pool).astype(np.int64), np.empty(0, np.float32))
                del block
            for i in batch:
                u = units[i]
                full = index.score_postings(index.postings(index.query_terms(ds.query_texts[u.qpos])),
                                            c["bm25"]["k1"], c["bm25"]["b"])
                cand, d, bsc, _, _ = p2._fusion_inputs(sc, u, full)
                sc.dense_top.pop(u.qpos, None)
                r = unit_scores(u, cand, d, bsc, c["hybrid_w"], D, Q[u.qpos].astype(np.float32), prof, topics, G,
                                pm, mfn)
                vals["_hybrid"][i], vals["_dense"][i] = r["_hybrid"], r["_dense"]
                for v in G:
                    vals[v][:, i] = r[v]
            if pooled and (b0 // BATCH) % 40 == 0:
                log(f"    fold {fid}: {min(n_u, b0 + BATCH)}/{n_u} units ({time.time() - t1:.0f}s)")
        per_fold[fid] = vals
        log(f"  fold {fid} ranked ({time.time() - t0:.0f}s)")

    # nested selection and held-out values
    unit_fold = {i: f["fold_id"] for f in folds for i in f["test"]}
    groups = [u.group for u in units]
    held = {"_hybrid": np.array([per_fold[unit_fold[i]]["_hybrid"][i] for i in range(n_u)]),
            "_dense": np.array([per_fold[unit_fold[i]]["_dense"][i] for i in range(n_u)])}
    chosen = {}
    for v in G:
        chosen[v] = {}
        h = np.zeros(n_u)
        for f in folds:
            tune = np.array(f["tune"])
            means = per_fold[f["fold_id"]][v][:, tune].mean(1)
            k = int(np.flatnonzero(np.round(means, 10) == np.round(means.max(), 10))[0])
            chosen[v][str(f["fold_id"])] = {"index": k, "params": G[v][k], "tune_mean": float(means[k])}
            for i in f["test"]:
                h[i] = per_fold[f["fold_id"]][v][k, i]
        held[v] = h
    variants = {}
    tests = {"primary": [], "secondary": []}
    for v in G:
        base = "_hybrid" if v in PRIMARY_VARIANTS else "_dense"
        r = p2.boot_diff(groups, held[v] - held[base])
        # best setting in hindsight (all units, held-out fold rankings): descriptive upper bound only
        allv = np.stack([np.array([per_fold[unit_fold[i]][v][k, i] for i in range(n_u)]) for k in range(len(G[v]))])
        kb = int(np.argmax(allv.mean(1)))
        better = int((held[v] > held[base] + 1e-12).sum())
        worse = int((held[v] < held[base] - 1e-12).sum())
        variants[v] = {"base": base.strip("_"), "heldout": float(held[v].mean()), "base_heldout": float(held[base].mean()),
                       "diff": r, "chosen": chosen[v], "units_better": better, "units_worse": worse,
                       "units_same": n_u - better - worse,
                       "fell_back_to_base": [bool(chosen[v][s]["params"].get("a", 1) == 0) for s in chosen[v]],
                       "hindsight_best": {"params": G[v][kb], "mean": float(allv[kb].mean())},
                       "grid_size": len(G[v])}
        tests["primary" if v in PRIMARY_VARIANTS else "secondary"].append((v, r["p_boot"]))
    for fam in tests:
        for (v, _), q in zip(tests[fam], p2.holm([x[1] for x in tests[fam]])):
            variants[v]["diff"]["p_holm"] = q
    np.savez_compressed(OUT / f"{name.replace('/', '__')}{'_smoke' if smoke else ''}_units.npz",
                        **{k: v for k, v in held.items()})
    return {
        "dataset": name, "smoke": smoke, "primary": pm, "n_units": n_u, "n_groups": len(set(groups)),
        "n_docs": len(ds.doc_ids), "pooled": pooled, "pool": pool,
        "topics": {"desc": topics["source_desc"], "km": topics["source_km"], "k": int(topics["desc"].shape[0])},
        "hybrid_heldout": float(held["_hybrid"].mean()), "dense_heldout": float(held["_dense"].mean()),
        "phase2_heldout": {"hybrid": p2res["heldout"]["hybrid"][pm], "dense": p2res["heldout"]["dense"][pm]},
        "variants": variants, "seconds": round(time.time() - t0, 1),
    }


def run(names, smoke, force, log=print):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = OUT / f"{name.replace('/', '__')}{'_smoke' if smoke else ''}.json"
        if path.exists() and not force:
            log(f"== {name}: cached result {path.name} (use --force to recompute)")
            continue
        log(f"== {name} [soft topic signals]")
        r = evaluate(name, smoke, log)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(r, indent=2), encoding="utf-8")
        tmp.replace(path)
        log(f"  hybrid {r['hybrid_heldout']:.4f}; saved {path.name} ({r['seconds']}s)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", default=list(DATASETS))
    ap.add_argument("--smoke", type=int, nargs="?", const=1000, default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(a.dataset, a.smoke, a.force)


if __name__ == "__main__":
    main(sys.argv[1:])
