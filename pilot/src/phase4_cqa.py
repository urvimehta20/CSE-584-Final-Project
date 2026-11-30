"""Phase 4 (RQ1, label quality) on CQADupStack: human forum labels vs automatic labels, label noise, attribution.

Protocol: results/phase4_protocol.md. Summary:
  ranker     Phase 2 hybrid, each query with its held-out fold's parameters, pooled exactly as in Phase 2
             (union of the dense and BM25 top-1000). A filter keeps a subset of that ranking, never re-ranks it.
             Documents outside the pool count as ranked below it; queries whose kept pool has fewer than 10
             documents are reported ("short lists").
  labels     human      the forum a post belongs to (reference labels)
             auto_desc  forum whose description (results/cqadupstack_forum_descriptions.json) is most similar
             kmeans     flat k-means, k = 12, fitted on a 50,000-document sample (seed 42), assigned by cosine
  routing    centroid   topics ordered by cosine(query, mean embedding of the topic's documents); the realistic
                        router (for human labels this is the predicted forum)
             true       human labels only: the query's true forum first (oracle-like; relevant posts are always in
                        the query's forum), then the centroid order
  matching   targets 10/25/50/75% of the corpus: add topics in routing order until the kept share first reaches
             the target (a forum is kept or removed whole); achieved share recorded.
  noise      human labels with p = 0.1/0.2/0.3 of documents moved to a uniformly random other forum (3 seeds);
             centroids and topic sizes recomputed from the noisy labels; true and centroid routing; 10/25/50%.
  references random (each pooled document kept with the achieved share) and oracle (all relevant documents +
             random fill), 20 seeds, for the clean conditions.
  attribution as in phase4_labels.py (routing / label / dispersion), clean conditions.

  python src/phase4_cqa.py [--smoke N] [--force]
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np

from config import DATA, RESULTS, SEED

OUT = DATA / "cache" / "phase4"
TARGETS = (0.10, 0.25, 0.50, 0.75)
NOISE_P = (0.1, 0.2, 0.3)
NOISE_SEEDS = 3
NOISE_TARGETS = (0.10, 0.25, 0.50)
N_REF = 20
KM_SAMPLE = 50_000
CHUNK = 20_000
BATCH = 64
K = 12
CONDS = (("human", "true"), ("human", "centroid"), ("auto_desc", "centroid"), ("kmeans", "centroid"))
METRIC_KEYS = ("ndcg10", "r10", "mrr10", "r50", "cr50")
VIABILITY = (0.95, 0.98, 1.00)


# --------------------------------------------------------------------------- labels
def forum_descriptions() -> list[str]:
    from data_beir import CQA_FORUMS
    d = json.loads((RESULTS / "cqadupstack_forum_descriptions.json").read_text(encoding="utf-8"))
    return [d[f] for f in CQA_FORUMS]


def chunked_argmax(D, V: np.ndarray) -> np.ndarray:
    """argmax_j cos(D[i], V[j]) for a (possibly memory-mapped) D, in chunks."""
    V = np.asarray(V, dtype=np.float32)
    out = np.empty(D.shape[0], dtype=np.int16)
    for s in range(0, D.shape[0], CHUNK):
        out[s:s + CHUNK] = np.argmax(np.asarray(D[s:s + CHUNK], dtype=np.float32) @ V.T, axis=1)
    return out


def centroids(D, codes: np.ndarray, k: int = K) -> np.ndarray:
    """Normalized mean embedding per topic (zero vector for an empty topic), in chunks."""
    S = np.zeros((k, D.shape[1]), dtype=np.float64)
    for s in range(0, D.shape[0], CHUNK):
        x = np.asarray(D[s:s + CHUNK], dtype=np.float64)
        c = codes[s:s + CHUNK]
        for j in np.unique(c):
            S[j] += x[c == j].sum(0)
    n = np.linalg.norm(S, axis=1, keepdims=True)
    return np.divide(S, n, out=np.zeros_like(S), where=n > 0)


def kmeans_labels(D, k: int = K, seed: int = SEED) -> tuple[np.ndarray, dict]:
    from sklearn.cluster import KMeans
    n = D.shape[0]
    idx = np.sort(np.random.default_rng(seed).choice(n, size=min(KM_SAMPLE, n), replace=False))
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(np.asarray(D[idx], dtype=np.float32))
    c = km.cluster_centers_ / np.linalg.norm(km.cluster_centers_, axis=1, keepdims=True)
    return chunked_argmax(D, c), {"k": k, "sample": int(idx.size), "seed": seed}


def noisy_codes(codes: np.ndarray, p: float, rng: np.random.Generator, k: int = K) -> np.ndarray:
    """Move a p share of documents to a uniformly random OTHER topic."""
    out = codes.copy()
    m = int(round(p * codes.size))
    rows = rng.choice(codes.size, size=m, replace=False)
    out[rows] = (codes[rows] + rng.integers(1, k, size=m)) % k
    return out


def matched_topics(sizes: np.ndarray, score: np.ndarray, target: float, first: int | None = None):
    """Topics in routing order (score desc, ties by index; `first` forced to the front) until the kept share
    first reaches `target`. Returns (selected bool (k,), kept share, topics used)."""
    n = sizes.sum()
    need = int(np.ceil(target * n - 1e-9))
    order = list(np.lexsort((np.arange(score.size), -score)))
    if first is not None:
        order.remove(first)
        order.insert(0, first)
    sel = np.zeros(score.size, dtype=bool)
    kept = 0
    used = 0
    for j in order:
        sel[j] = True
        kept += sizes[j]
        used += 1
        if kept >= need:
            break
    return sel, kept / n, used


def _purity_nmi(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    from sklearn.metrics import normalized_mutual_info_score
    ct = np.zeros((int(a.max()) + 1, int(b.max()) + 1))
    np.add.at(ct, (a, b), 1)
    return float(ct.max(1).sum() / a.size), float(normalized_mutual_info_score(b, a))


# --------------------------------------------------------------------------- main evaluation
def evaluate(smoke: int | None = None, log=print) -> dict:
    import phase2_baselines as p2
    import phase3_filters as p3
    from bm25_index import build_or_load
    from data_beir import CQA_FORUMS, load
    from embed_cache import embed_dataset, get_or_embed
    from phase4_labels import CATS, attribute, oracle_scores

    t0 = time.time()
    name = "cqadupstack"
    ds = load(name, smoke)
    emb = embed_dataset(ds, "bge-small", allow_compute=False)
    D, Q = emb["docs"], np.asarray(emb["queries"], dtype=np.float32)
    index = build_or_load(ds.name, ds.doc_texts, verbose=False)
    units, folds = p2.build_units(ds, name)
    p2path = p2.OUT / (name + ("_smoke" if smoke else "") + ".json")
    if not p2path.exists():
        raise FileNotFoundError(f"Phase 2 result {p2path.name} not found: run Phase 2 first")
    p2res = json.loads(p2path.read_text(encoding="utf-8"))
    params = {f["fold_id"]: f["chosen"] for f in p2res["folds"]}
    pooled, pool = bool(p2res["pooled"]), int(p2res["pool"] or 0)
    unit_fold = {i: f["fold_id"] for f in folds for i in f["test"]}
    N, n_u = len(ds.doc_ids), len(units)
    log(f"  {N} docs, {n_u} queries, pooled={pooled} (pool {pool})")

    # ---- labels, centroids, sizes
    import pandas as pd
    human = pd.Categorical(ds.doc_meta["forum"].astype(str), categories=list(CQA_FORUMS)).codes.astype(np.int16)
    assert (human >= 0).all(), "unknown forum in doc_meta"
    qf = dict(zip(ds.query_meta["query_id"], ds.query_meta["forum"].astype(str)))
    qtrue = np.array([CQA_FORUMS.index(qf[u.uid]) for u in units])
    desc_emb = np.asarray(get_or_embed("cqadupstack_forums", "bge-small", "docs", forum_descriptions()))
    labels = {"human": human, "auto_desc": chunked_argmax(D, desc_emb)}
    labels["kmeans"], km_info = kmeans_labels(D)
    cents = {s: centroids(D, labels[s]) for s in labels}
    sizes = {s: np.bincount(labels[s], minlength=K) for s in labels}
    log(f"  labels ready ({time.time() - t0:.0f}s): auto_desc accuracy {(labels['auto_desc'] == human).mean():.3f}")
    noisy = []
    for p in NOISE_P:
        for s in range(NOISE_SEEDS):
            c = noisy_codes(human, p, np.random.default_rng([SEED, int(round(p * 1000)), s]))
            noisy.append((p, s, c, centroids(D, c), np.bincount(c, minlength=K)))
    log(f"  noisy labelings ready ({time.time() - t0:.0f}s)")
    pur, nmi = _purity_nmi(labels["kmeans"], human)
    qroute = (np.argmax(Q[[u.qpos for u in units]] @ cents["human"].T.astype(np.float32), 1) == qtrue)
    info = {
        "auto_desc_accuracy": float((labels["auto_desc"] == human).mean()),
        "auto_desc_per_forum_accuracy": {f: float((labels["auto_desc"][human == j] == j).mean())
                                         for j, f in enumerate(CQA_FORUMS) if (human == j).any()},
        "kmeans": {**km_info, "purity": pur, "nmi": nmi},
        "query_routing_accuracy_human_centroid": float(qroute.mean()),
        "forum_share": {f: float(sizes["human"][j] / N) for j, f in enumerate(CQA_FORUMS)},
        "sizes": {s: sizes[s].astype(int).tolist() for s in sizes},
    }

    # ---- per-unit evaluation (streaming)
    cond_names = [f"{s}|{r}" for s, r in CONDS]
    keys = METRIC_KEYS + ("selectivity", "gold_retention", "harmful_miss", "short")
    vals: dict = {}

    def slot(key):
        if key not in vals:
            vals[key] = {k: np.full(n_u, np.nan) for k in keys}
        return vals[key]

    attr: dict = {}

    def aslot(key):
        if key not in attr:
            attr[key] = {k: np.full(n_u, np.nan) for k in
                         ("lost",) + CATS + ("harmful_lost",) + tuple("harmful_" + c for c in CATS)}
        return attr[key]

    sc = p2.Scorer(ds, emb, index, pooled, pool, log)
    eye = np.eye(K, dtype=bool)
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
            c = params[unit_fold[i]]
            full = index.score_postings(index.postings(index.query_terms(ds.query_texts[u.qpos])),
                                        c["bm25"]["k1"], c["bm25"]["b"])
            cand, d, bsc, _, _ = p2._fusion_inputs(sc, u, full)
            order = cand[np.lexsort((cand, -(p2._z(d) + c["hybrid_w"] * p2._z(bsc))))]
            sc.dense_top.pop(u.qpos, None)
            ru = p3.RankedUnit(order, u.gold, u.gains, cand)
            gin = np.isin(u.gold, cand)
            grank = np.full(u.gold.size, 10 ** 9)
            grank[gin] = ru.rank_of_uni[np.searchsorted(cand, u.gold[gin])]
            harmful_mask = grank < 50
            qv = Q[u.qpos].astype(np.float64)

            def put(key, r, idx, share, gold_ret):
                sl = slot(key)
                for k in METRIC_KEYS + ("harmful_miss",):
                    sl[k][i] = r[k][idx]
                sl["selectivity"][i] = share
                sl["gold_retention"][i] = gold_ret

            r = ru.evaluate(np.ones(ru.n, dtype=bool))
            put(("unfiltered", 1.0), r, 0, 1.0, 1.0)
            slot(("unfiltered", 1.0))["short"][i] = float(ru.n < 10)
            ref_cache = {}
            for (src, routing), cname in zip(CONDS, cond_names):
                lab = labels[src]
                lab_rank = lab[order]
                g = lab[u.gold]
                qs = cents[src] @ qv
                first = int(qtrue[i]) if routing == "true" else None
                Ks, shares, sels = [], [], []
                for t in TARGETS:
                    sel, share, _ = matched_topics(sizes[src], qs, t, first)
                    Ks.append(sel[lab_rank])
                    shares.append(share)
                    sels.append(sel)
                Ks = np.stack(Ks)
                r = ru.evaluate(Ks)
                mem_gold = eye[g]
                osc = oracle_scores(mem_gold, qs)
                for ti, t in enumerate(TARGETS):
                    put((cname, t), r, ti, shares[ti], float(sels[ti][g].mean()))
                    slot((cname, t))["short"][i] = float(Ks[ti].sum() < 10)
                    sel_or, _, _ = matched_topics(sizes[src], osc, t)
                    cat = attribute(mem_gold, sels[ti][g], sel_or[g])
                    a = aslot((cname, t))
                    a["lost"][i] = (cat >= 0).mean()
                    for j, cn in enumerate(CATS):
                        a[cn][i] = (cat == j).mean()
                    nh = harmful_mask.sum()
                    a["harmful_lost"][i] = ((cat >= 0) & harmful_mask).sum() / nh if nh else np.nan
                    for j, cn in enumerate(CATS):
                        a["harmful_" + cn][i] = ((cat == j) & harmful_mask).sum() / nh if nh else np.nan
                    for oracle in (False, True):
                        rk = (round(shares[ti], 9), oracle)
                        if rk not in ref_cache:
                            rng = np.random.default_rng([SEED, i, int(round(shares[ti] * 1e6)), int(oracle)])
                            if oracle:
                                po = np.clip((shares[ti] * N - u.gold.size) / max(1, N - u.gold.size), 0, 1)
                                Kr = rng.random((N_REF, ru.n)) < po
                                Kr[:, ru.gold_rank] = True
                            else:
                                Kr = rng.random((N_REF, ru.n)) < shares[ti]
                            rr = ru.evaluate(Kr)
                            ref_cache[rk] = {k: float(rr[k].mean()) for k in METRIC_KEYS + ("harmful_miss",)}
                            ref_cache[rk]["short"] = float((Kr.sum(1) < 10).mean())
                        sl = slot((cname + ("@oracle" if oracle else "@random"), t))
                        for k, v in ref_cache[rk].items():
                            sl[k][i] = v
                        sl["selectivity"][i] = shares[ti]
                        sl["gold_retention"][i] = 1.0 if oracle else shares[ti]
            # noise (seed-averaged per unit)
            acc = {}
            for p, s, codes_n, cent_n, size_n in noisy:
                lab_rank = codes_n[order]
                g = codes_n[u.gold]
                qs = cent_n @ qv
                for routing in ("true", "centroid"):
                    first = int(qtrue[i]) if routing == "true" else None
                    Ks, shares, rets = [], [], []
                    for t in NOISE_TARGETS:
                        sel, share, _ = matched_topics(size_n, qs, t, first)
                        Ks.append(sel[lab_rank])
                        shares.append(share)
                        rets.append(float(sel[g].mean()))
                    r = ru.evaluate(np.stack(Ks))
                    for ti, t in enumerate(NOISE_TARGETS):
                        a = acc.setdefault((f"noise|{p}|{routing}", t), {k: 0.0 for k in keys})
                        for k in METRIC_KEYS + ("harmful_miss",):
                            a[k] += r[k][ti] / NOISE_SEEDS
                        a["selectivity"] += shares[ti] / NOISE_SEEDS
                        a["gold_retention"] += rets[ti] / NOISE_SEEDS
                        a["short"] += float(Ks[ti].sum() < 10) / NOISE_SEEDS
            for key, a in acc.items():
                sl = slot(key)
                for k, v in a.items():
                    sl[k][i] = v
        if (b0 // BATCH) % 20 == 0:
            log(f"    {min(n_u, b0 + BATCH)}/{n_u} queries ({time.time() - t1:.0f}s)")

    # ---- summaries
    groups = [u.group for u in units]
    pm = "ndcg10"
    base = vals[("unfiltered", 1.0)][pm]
    summary, tests = {}, []
    for (cname, t), v in vals.items():
        if cname == "unfiltered":
            continue
        row = {k: float(np.nanmean(x)) for k, x in v.items()}
        if "@" not in cname:
            st = p3.boot_ratio(groups, v[pm], base)
            row["vs_unfiltered"] = st
            row["viable"] = {str(x): bool(st["ratio"] >= x) for x in VIABILITY}
            tests.append((cname, str(t), st["p_boot"]))
        summary.setdefault(cname, {})[str(t)] = row
    for (cname, t, _), q in zip(tests, p2.holm([x[2] for x in tests])):
        summary[cname][t]["vs_unfiltered"]["p_holm"] = q
    contrasts = []
    for t in TARGETS:
        for a, b, what in (("human|true", "human|centroid", "routing cost (true vs predicted forum)"),
                           ("human|centroid", "auto_desc|centroid", "label cost (human vs description labels)"),
                           ("human|centroid", "kmeans|centroid", "label cost (human vs k-means labels)")):
            r = p2.boot_diff(groups, vals[(a, t)][pm] - vals[(b, t)][pm])
            contrasts.append({"target": t, "a": a, "b": b, "what": what, **r})
    for c, q in zip(contrasts, p2.holm([c["p_boot"] for c in contrasts])):
        c["p_holm"] = q
    ntests = []
    for p in NOISE_P:
        for routing in ("true", "centroid"):
            for t in NOISE_TARGETS:
                key = f"noise|{p}|{routing}"
                r = p2.boot_diff(groups, vals[(key, t)][pm] - vals[(f"human|{routing}", t)][pm])
                summary[key][str(t)]["vs_clean"] = r
                ntests.append((key, str(t), r["p_boot"]))
    for (key, t, _), q in zip(ntests, p2.holm([x[2] for x in ntests])):
        summary[key][t]["vs_clean"]["p_holm"] = q
    attribution = {f"{c}": {} for c in cond_names}
    for (cname, t), a in attr.items():
        attribution[cname][str(t)] = {k: float(np.nanmean(v)) for k, v in a.items()}
    np.savez_compressed(OUT / f"cqadupstack{'_smoke' if smoke else ''}_units.npz",
                        **{f"{c}|{t}|{k}": v for (c, t), d in vals.items() for k, v in d.items()})
    return {
        "dataset": name, "part": "cqa", "primary": pm, "smoke": smoke, "n_units": n_u, "n_docs": N,
        "pooled": pooled, "pool": pool, "ranker": "hybrid, each query with its held-out fold's Phase 2 parameters",
        "unfiltered": {k: float(np.nanmean(vals[("unfiltered", 1.0)][k])) for k in METRIC_KEYS},
        "phase2_hybrid_heldout": p2res["heldout"]["hybrid"], "labels": info,
        "targets": list(TARGETS), "noise_p": list(NOISE_P), "noise_seeds": NOISE_SEEDS,
        "noise_targets": list(NOISE_TARGETS), "summary": summary, "contrasts": contrasts,
        "attribution": attribution, "seconds": round(time.time() - t0, 1),
    }


def run(smoke, force, log=print):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"cqadupstack__cqa{'_smoke' if smoke else ''}.json"
    if path.exists() and not force:
        log(f"== cqadupstack: cached result {path.name} (use --force to recompute)")
        return
    log("== cqadupstack [human vs automatic labels, noise, attribution]")
    r = evaluate(smoke, log)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(r, indent=2), encoding="utf-8")
    tmp.replace(path)
    log(f"  unfiltered nDCG@10 {r['unfiltered']['ndcg10']:.4f} | saved {path.name} ({r['seconds']}s)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(a.smoke, a.force)


if __name__ == "__main__":
    main(sys.argv[1:])
