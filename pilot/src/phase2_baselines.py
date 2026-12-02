"""Phase 2: strong unfiltered baselines on every dataset (protocol: results/phase2_protocol.md).

Methods (all unfiltered; equal tuning budget of 9 grid points each, chosen on the tune fold):
  dense    exact cosine with cached bge-small embeddings (no parameters)
  bm25     BM25, (k1, b) in {0.9, 1.2, 1.5} x {0.4, 0.75, 1.0}
  hybrid   z(dense) + w * z(bm25), w in 9 values; uses the fold's tuned BM25
  rrf      reciprocal rank fusion 1/(k + r_dense) + 1/(k + r_bm25), k in 9 values; uses the fold's tuned BM25
References (untuned): bm25_default (k1=0.9, b=0.4), rrf_default (k=60 on bm25_default).

Protocol: 2-fold swap cross-fit (ClimRetrieve: the existing seed-42 question folds; others: seed-42 random
query halves). Held-out results pooled. Paired cluster bootstrap (2,000) on the primary measure; Holm
correction within each dataset. Large corpora (> POOL_THRESHOLD docs) fuse over the union of each method's
top-1000 (scores exact on that pool); smaller ones fuse over the whole universe.

  python src/phase2_baselines.py --dataset climretrieve/R climretrieve/G_annotated climretrieve/G_full scifact cqadupstack
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from config import DATA, SEED

OUT = DATA / "cache" / "phase2"
RUNS = DATA / "cache" / "runs"

BM25_GRID = [(k1, b) for k1 in (0.9, 1.2, 1.5) for b in (0.4, 0.75, 1.0)]
HYBRID_GRID = [0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0]
RRF_GRID = [1, 5, 10, 20, 40, 60, 80, 100, 200]
BM25_DEFAULT = (0.9, 0.4)
RRF_DEFAULT = 60
DEPTH = 100
POOL = 1000
POOL_THRESHOLD = 20_000
N_BOOT = 2000
METRICS = ("cr50", "r10", "r50", "ndcg10", "mrr10")
METHODS = ("dense", "bm25", "hybrid", "rrf")
REFERENCES = ("bm25_default", "rrf_default")
SIMPLICITY = {"dense": 0, "bm25": 1, "rrf": 2, "hybrid": 3}

PRIMARY = {"climretrieve/R": "cr50", "climretrieve/G_annotated": "cr50", "climretrieve/G_full": "cr50",
           "scifact": "ndcg10", "cqadupstack": "ndcg10"}


# --------------------------------------------------------------------------- units
@dataclass
class Unit:
    uid: str
    qpos: int
    universe: np.ndarray
    gold: np.ndarray
    gains: dict
    group: str
    excluded: int | None


def build_units(ds, name: str) -> tuple[list[Unit], list[dict]]:
    """Evaluation units and the two cross-fit folds (lists of unit indices)."""
    if name.startswith("climretrieve"):
        from followup_common import core_folds
        from data_beir import _clim_frames
        _, queries, _ = _clim_frames()
        cf = core_folds(queries)
        qm = ds.query_meta.set_index("query_id")
        qids = [q for q in ds.eligible_queries() if qm.at[q, "set_type"] == "core"]
        units = [_unit(ds, q) for q in qids]
        folds = []
        for f in cf["folds"]:
            tune_q, test_q = set(f["tune"]), set(f["test"])
            folds.append({"fold_id": f["fold_id"],
                          "tune": [i for i, u in enumerate(units) if u.group in tune_q],
                          "test": [i for i, u in enumerate(units) if u.group in test_q]})
        return units, folds
    qids = ds.eligible_queries()
    units = [_unit(ds, q) for q in qids]
    perm = np.random.default_rng(SEED).permutation(len(units))
    half = len(units) // 2
    a, b = sorted(perm[:half].tolist()), sorted(perm[half:].tolist())
    return units, [{"fold_id": 0, "tune": a, "test": b}, {"fold_id": 1, "tune": b, "test": a}]


def _unit(ds, q: str) -> Unit:
    gains = {ds.doc_pos[d]: float(r) for d, r in ds.qrels.get(q, {}).items() if r > 0 and d in ds.doc_pos}
    return Unit(uid=q, qpos=ds.query_pos[q], universe=ds.universe(q), gold=ds.gold_idx(q), gains=gains,
                group=ds.groups[q], excluded=ds.excluded_idx(q))


# --------------------------------------------------------------------------- metrics
def metrics(ranked: np.ndarray, u: Unit) -> dict[str, float]:
    gold = u.gold
    top10 = ranked[:10]
    hits50 = np.isin(ranked[:50], gold).sum()
    out = {
        "cr50": float(hits50 / min(50, gold.size)),
        "r10": float(np.isin(top10, gold).sum() / gold.size),
        "r50": float(hits50 / gold.size),
    }
    g = np.array([u.gains.get(int(d), 0.0) for d in top10])
    disc = 1.0 / np.log2(np.arange(2, 12))
    ideal = np.sort(np.fromiter(u.gains.values(), float))[::-1][:10]
    idcg = float((ideal * disc[: ideal.size]).sum())
    out["ndcg10"] = float((g * disc[: g.size]).sum() / idcg) if idcg > 0 else 0.0
    hit = np.nonzero(np.isin(top10, gold))[0]
    out["mrr10"] = float(1.0 / (hit[0] + 1)) if hit.size else 0.0
    return out


def _topk(cand: np.ndarray, score: np.ndarray, k: int) -> np.ndarray:
    """Top-k candidates by score (descending); ties broken by doc index, the same way for any corpus size."""
    if cand.size > 4 * k:
        kth = np.partition(score, cand.size - k)[cand.size - k]  # k-th largest value
        above = np.nonzero(score > kth)[0]
        ties = np.nonzero(score == kth)[0]
        if ties.size > k - above.size:  # keep the tied candidates with the lowest doc index
            ties = ties[np.argsort(cand[ties], kind="stable")[: k - above.size]]
        part = np.concatenate([above, ties])
        order = part[np.lexsort((cand[part], -score[part]))]
    else:
        order = np.lexsort((cand, -score))[:k]
    return cand[order]


def _bm25_top(cand: np.ndarray, score: np.ndarray, k: int) -> np.ndarray:
    """BM25 ranking: only documents that contain at least one query term (score > 0), as in Lucene."""
    pos = score > 0
    return _topk(cand[pos], score[pos], k)


def _z(x: np.ndarray) -> np.ndarray:
    return (x - x.mean()) / (x.std() + 1e-9)


def _ranks(score: np.ndarray, cand: np.ndarray) -> np.ndarray:
    """1-based rank of each candidate under `score` (ties broken by doc index)."""
    order = np.lexsort((cand, -score))
    r = np.empty(score.size, dtype=np.float64)
    r[order] = np.arange(1, score.size + 1)
    return r


# --------------------------------------------------------------------------- scoring helpers
class Scorer:
    def __init__(self, ds, emb, index, pooled: bool, pool: int, log) -> None:
        self.ds, self.emb, self.index, self.pooled, self.pool, self.log = ds, emb, index, pooled, pool, log
        self.D = emb["docs"]
        self.Q = emb["queries"]
        self.dense_top: dict[int, tuple[np.ndarray, np.ndarray]] = {}

    def precompute_dense_top(self, units: list[Unit]) -> None:
        """Pooled corpora: top-`pool` dense docs per unit (batched exact search)."""
        t0 = time.time()
        for s in range(0, len(units), 64):
            batch = units[s:s + 64]
            block = np.asarray(self.Q[[u.qpos for u in batch]]) @ np.asarray(self.D).T
            for row, u in zip(block, batch):
                allc = np.arange(row.size)
                if u.excluded is not None:
                    allc = allc[allc != u.excluded]
                    row = row[allc]
                top = _topk(allc, row, self.pool)
                self.dense_top[u.qpos] = (top.astype(np.int64), np.empty(0, np.float32))
            if (s // 64) % 20 == 0:
                self.log(f"    dense top-{self.pool}: {min(s + 64, len(units))}/{len(units)} "
                         f"({time.time() - t0:.0f}s)")

    def candidates(self, u: Unit) -> np.ndarray:
        uni = u.universe
        if u.excluded is not None:
            uni = uni[uni != u.excluded]
        return uni

    def dense_scores(self, u: Unit, cand: np.ndarray) -> np.ndarray:
        return np.asarray(self.D[cand]) @ np.asarray(self.Q[u.qpos])

    def dense_rank(self, u: Unit) -> np.ndarray:
        if self.pooled:
            return self.dense_top[u.qpos][0][:DEPTH]
        cand = self.candidates(u)
        return _topk(cand, self.dense_scores(u, cand), DEPTH)


# --------------------------------------------------------------------------- bootstrap
def boot_diff(groups: list[str], diff: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Paired cluster bootstrap of the mean difference (unit-level mean, clusters resampled)."""
    diff = np.asarray(diff, float)
    ok = np.isfinite(diff)
    diff, groups = diff[ok], np.asarray(groups)[ok]
    labels, inv = np.unique(groups, return_inverse=True)
    sums = np.bincount(inv, weights=diff, minlength=labels.size)
    cnts = np.bincount(inv, minlength=labels.size).astype(float)
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot)
    for s in range(0, n_boot, 100):
        e = min(n_boot, s + 100)
        idx = rng.integers(0, labels.size, size=(e - s, labels.size))
        means[s:e] = sums[idx].sum(1) / cnts[idx].sum(1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    p = float(min(1.0, 2 * min((means <= 0).mean(), (means >= 0).mean())))
    return {"mean_diff": float(diff.mean()), "ci95_low": float(lo), "ci95_high": float(hi), "p_boot": p,
            "n_units": int(diff.size), "n_clusters": int(labels.size)}


def holm(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj.tolist()


# --------------------------------------------------------------------------- main evaluation
def evaluate(name: str, smoke: int | None = None, log=print) -> dict:
    from data_beir import load
    from embed_cache import embed_dataset
    from bm25_index import build_or_load

    t_start = time.time()
    ds = load(name, smoke)
    emb = embed_dataset(ds, "bge-small", allow_compute=False)
    index = build_or_load(ds.name, ds.doc_texts)
    units, folds = build_units(ds, name)
    pool, threshold = (100, 500) if smoke else (POOL, POOL_THRESHOLD)
    pooled = len(ds.doc_ids) > threshold and ds.universe_ids is None
    primary = PRIMARY[name]
    sc = Scorer(ds, emb, index, pooled, pool, log)
    log(f"  {ds.name}: {len(units)} units, {len(ds.doc_ids)} docs, pooled={pooled}, primary={primary}")
    if pooled:
        sc.precompute_dense_top(units)

    texts = ds.query_texts
    n_u, n_m = len(units), len(METRICS)
    mi = {m: i for i, m in enumerate(METRICS)}

    # ---- pass 1: dense + BM25 grid (metrics only)
    dense_m = np.zeros((n_u, n_m))
    bm25_m = np.zeros((n_u, len(BM25_GRID), n_m))
    t0 = time.time()
    for i, u in enumerate(units):
        dense_m[i] = [metrics(sc.dense_rank(u), u)[m] for m in METRICS]
        posts = index.postings(index.query_terms(texts[u.qpos]))
        cand = sc.candidates(u)
        for j, (k1, b) in enumerate(BM25_GRID):
            full = index.score_postings(posts, k1, b)
            r = _bm25_top(cand, full[cand], DEPTH)
            bm25_m[i, j] = [metrics(r, u)[m] for m in METRICS]
        if n_u > 2000 and i % 1000 == 0:
            log(f"    pass 1 (dense + BM25 grid): {i}/{n_u} ({time.time() - t0:.0f}s)")

    p = mi[primary]
    chosen_bm25 = []
    for f in folds:
        tune = f["tune"]
        j = int(np.argmax([bm25_m[tune, j, p].mean() for j in range(len(BM25_GRID))]))
        chosen_bm25.append(j)
    cfg_list = sorted(set(chosen_bm25) | {BM25_GRID.index(BM25_DEFAULT)})

    # ---- pass 2: fusion grids for each needed BM25 config
    hyb_m = {c: np.zeros((n_u, len(HYBRID_GRID), n_m)) for c in cfg_list}
    rrf_m = {c: np.zeros((n_u, len(RRF_GRID), n_m)) for c in cfg_list}
    t0 = time.time()
    for i, u in enumerate(units):
        posts = index.postings(index.query_terms(texts[u.qpos]))
        for c in cfg_list:
            full = index.score_postings(posts, *BM25_GRID[c])
            cand, ds_, bs_, rd, rb = _fusion_inputs(sc, u, full)
            zd, zb = _z(ds_), _z(bs_)
            for j, w in enumerate(HYBRID_GRID):
                hyb_m[c][i, j] = [metrics(_topk(cand, zd + w * zb, DEPTH), u)[m] for m in METRICS]
            for j, k in enumerate(RRF_GRID):
                fused = 1.0 / (k + rd) + 1.0 / (k + rb)
                rrf_m[c][i, j] = [metrics(_topk(cand, fused, DEPTH), u)[m] for m in METRICS]
        if n_u > 2000 and i % 1000 == 0:
            log(f"    pass 2 (fusion grids): {i}/{n_u} ({time.time() - t0:.0f}s)")

    # ---- selection per fold (tune units only) and pooled held-out results
    fold_info, held = [], {m: np.full((n_u, n_m), np.nan) for m in METHODS + REFERENCES}
    dflt = BM25_GRID.index(BM25_DEFAULT)
    k_dflt = RRF_GRID.index(RRF_DEFAULT)
    for f, jb in zip(folds, chosen_bm25):
        tune, test = f["tune"], f["test"]
        jh = int(np.argmax([hyb_m[jb][tune, j, p].mean() for j in range(len(HYBRID_GRID))]))
        jr = int(np.argmax([rrf_m[jb][tune, j, p].mean() for j in range(len(RRF_GRID))]))
        held["dense"][test] = dense_m[test]
        held["bm25"][test] = bm25_m[test, jb]
        held["hybrid"][test] = hyb_m[jb][test, jh]
        held["rrf"][test] = rrf_m[jb][test, jr]
        held["bm25_default"][test] = bm25_m[test, dflt]
        held["rrf_default"][test] = rrf_m[dflt][test, k_dflt]
        fold_info.append({
            "fold_id": f["fold_id"], "n_tune": len(tune), "n_test": len(test),
            "chosen": {"bm25": {"k1": BM25_GRID[jb][0], "b": BM25_GRID[jb][1]},
                       "hybrid_w": HYBRID_GRID[jh], "rrf_k": RRF_GRID[jr]},
            "tune_primary": {
                "bm25": [float(bm25_m[tune, j, p].mean()) for j in range(len(BM25_GRID))],
                "hybrid": [float(hyb_m[jb][tune, j, p].mean()) for j in range(len(HYBRID_GRID))],
                "rrf": [float(rrf_m[jb][tune, j, p].mean()) for j in range(len(RRF_GRID))],
            },
        })
        f["_choice"] = (jb, jh, jr)

    groups = [u.group for u in units]
    heldout = {m: {met: float(np.nanmean(held[m][:, mi[met]])) for met in METRICS} for m in held}
    # best unfiltered ranker: highest held-out primary; |diff| < 0.001 -> simpler method
    best = sorted(METHODS, key=lambda m: (-round(heldout[m][primary], 3), SIMPLICITY[m]))[0]
    comps, seen = [], set()
    pairs = [("dense", m) for m in METHODS if m != "dense"] + [(m, best) for m in METHODS if m != best]
    for a, b in pairs:
        if frozenset((a, b)) in seen:
            continue
        seen.add(frozenset((a, b)))
        r = boot_diff(groups, held[b][:, p] - held[a][:, p])
        comps.append({"a": a, "b": b, **r})
    adj = holm([c["p_boot"] for c in comps])
    for c, q in zip(comps, adj):
        c["p_holm"] = q

    # ---- pass 3: save held-out rankings (top-100) for Phase 3 + consistency check
    runs = _save_runs(name, smoke, sc, units, folds, texts, index)
    for m in METHODS:
        ok = np.allclose(runs["check"][m], held[m][:, p], atol=1e-9)
        runs["check_ok"][m] = bool(ok)

    result = {
        "dataset": name, "primary": primary, "smoke": smoke, "n_units": n_u,
        "n_groups": len(set(groups)), "n_docs": len(ds.doc_ids), "pooled": pooled, "pool": pool if pooled else None,
        "grids": {"bm25": BM25_GRID, "hybrid_w": HYBRID_GRID, "rrf_k": RRF_GRID},
        "defaults": {"bm25": BM25_DEFAULT, "rrf_k": RRF_DEFAULT},
        "bm25_index": index.meta, "folds": fold_info, "heldout": heldout,
        "best_unfiltered": best, "comparisons": comps,
        "runs_dir": str(runs["dir"]), "runs_consistent": runs["check_ok"],
        "seconds": round(time.time() - t_start, 1),
    }
    for f in folds:
        f.pop("_choice", None)
    return result


def _fusion_inputs(sc: Scorer, u: Unit, full_bm25: np.ndarray):
    """Candidates, exact dense and BM25 scores on them, and 1-based ranks in each method's own list.

    Documents with BM25 score 0 (no query term) are not in BM25's list: RRF rank = inf (contribution 0).
    """
    if not sc.pooled:
        cand = sc.candidates(u)
        d = sc.dense_scores(u, cand)
        b = full_bm25[cand].astype(np.float64)
        rb = _ranks(b, cand)
        rb[b <= 0] = np.inf
        return cand, d, b, _ranks(d, cand), rb
    dtop, _ = sc.dense_top[u.qpos]
    allc = sc.candidates(u)
    btop = _bm25_top(allc, full_bm25[allc], sc.pool)
    cand = np.union1d(dtop, btop)
    d = sc.dense_scores(u, cand)
    b = full_bm25[cand].astype(np.float64)
    rd = np.full(cand.size, np.inf)
    rb = np.full(cand.size, np.inf)
    rd[np.searchsorted(cand, dtop)] = np.arange(1, dtop.size + 1)
    rb[np.searchsorted(cand, btop)] = np.arange(1, btop.size + 1)
    return cand, d, b, rd, rb


def _save_runs(name, smoke, sc, units, folds, texts, index) -> dict:
    """Held-out top-100 rankings per method (doc positions), saved for Phase 3."""
    out_dir = RUNS / (name.replace("/", "__") + ("_smoke" if smoke else ""))
    out_dir.mkdir(parents=True, exist_ok=True)
    n_u = len(units)
    ranks = {m: np.full((n_u, DEPTH), -1, dtype=np.int64) for m in METHODS}
    check = {m: np.full(n_u, np.nan) for m in METHODS}
    primary = PRIMARY[name]
    for f in folds:
        jb, jh, jr = f["_choice"]
        k1, b = BM25_GRID[jb]
        for i in f["test"]:
            u = units[i]
            posts = index.postings(index.query_terms(texts[u.qpos]))
            full = index.score_postings(posts, k1, b)
            cand = sc.candidates(u)
            r = {"dense": sc.dense_rank(u), "bm25": _bm25_top(cand, full[cand], DEPTH)}
            c2, d, bb, rd, rb = _fusion_inputs(sc, u, full)
            r["hybrid"] = _topk(c2, _z(d) + HYBRID_GRID[jh] * _z(bb), DEPTH)
            r["rrf"] = _topk(c2, 1.0 / (RRF_GRID[jr] + rd) + 1.0 / (RRF_GRID[jr] + rb), DEPTH)
            for m in METHODS:
                ranks[m][i, : r[m].size] = r[m]
                check[m][i] = metrics(r[m], u)[primary]
    for m in METHODS:
        np.save(out_dir / f"{m}.npy", ranks[m])
    (out_dir / "units.json").write_text(json.dumps({
        "unit_ids": [u.uid for u in units], "groups": [u.group for u in units],
        "folds": [{"fold_id": f["fold_id"], "tune": f["tune"], "test": f["test"],
                   "bm25": BM25_GRID[f["_choice"][0]], "hybrid_w": HYBRID_GRID[f["_choice"][1]],
                   "rrf_k": RRF_GRID[f["_choice"][2]]} for f in folds],
        "note": "rows follow unit_ids; values are corpus positions (data_beir doc order); -1 = no document "
                "(universe or BM25 match list shorter than 100)"}), encoding="utf-8")
    return {"dir": out_dir, "check": check, "check_ok": {}}


# --------------------------------------------------------------------------- legacy + BEIR sanity
def legacy_climretrieve() -> dict | None:
    """Optional continuity rows. The 15-filter survey is not in this tree."""
    try:
        import fv2  # noqa: F401
    except ImportError:
        return None
    from followup_common import core_folds

    def v_bm25(q, uni, p):
        return fv2._rank(uni, fv2.bm25(fv2._qtext(q), uni) + 1e-6 * (fv2.EMB[uni] @ q)), uni.size

    def v_rrf(q, uni, p):
        s = fv2.EMB[uni] @ q
        lx = fv2.bm25(fv2._qtext(q), uni)
        rs = np.empty(uni.size)
        rs[np.argsort(-s, kind="stable")] = np.arange(uni.size)
        rl = np.empty(uni.size)
        rl[np.argsort(-lx, kind="stable")] = np.arange(uni.size)
        return fv2._rank(uni, 1 / (p["k"] + rs) + 1 / (p["k"] + rl)), uni.size

    variants = [("dense", fv2.v_A, [{}]), ("bm25_fv2", v_bm25, [{}]),
                ("rrf_fv2", v_rrf, [{"k": k} for k in (10, 30, 60, 100)]),
                ("hybrid_lex_fv2", fv2.v_hybrid, [{"w": w} for w in (0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0)])]
    folds = core_folds(fv2.D["queries"])["folds"]
    out = {}
    for setting, uf in (("R", fv2._units_r), ("G_full", fv2._units_g)):
        res = {}
        for name, fn, grid in variants:
            rows = []
            for f in folds:
                prm, _ = fv2.tune(fn, grid, uf(fv2.D, f["tune"]))
                rows += fv2.score_units(fn, prm, uf(fv2.D, f["test"]))
            if setting == "G_full":
                by_q: dict[str, list[float]] = {}
                for r in rows:
                    by_q.setdefault(r["question"], []).append(r["cr50"])
                res[name] = float(np.mean([np.mean(v) for v in by_q.values()]))
            else:
                res[name] = float(np.mean([r["cr50"] for r in rows]))
        out[setting] = res
    return out


REFERENCE_NUMBERS = {  # published nDCG@10 (see phase2_protocol.md for sources)
    "scifact": {"bm25": (0.665, "BEIR paper (Thakur et al., 2021)"),
                "dense": (0.713, "bge-small-en-v1.5 model card (MTEB SciFact)")},
    "cqadupstack": {"bm25": (0.299, "BEIR paper, CQADupStack average (not re-verified here)"),
                    "dense": (0.391, "bge-small-en-v1.5 model card, mean of 12 MTEB CQADupStack forums")},
}


def beir_sanity(name: str, smoke: int | None = None) -> dict:
    """Untuned dense and BM25 (k1=0.9, b=0.4) nDCG@10 in BEIR's own setting, vs published numbers.

    SciFact: all test queries, whole corpus. CQADupStack: each forum searched separately (BEIR evaluates the
    12 forums as separate corpora), averaged over forums; BM25 statistics come from the merged index.
    """
    from data_beir import load, CQA_FORUMS
    from embed_cache import embed_dataset
    from bm25_index import build_or_load
    ds = load(name, smoke)
    emb = embed_dataset(ds, "bge-small", allow_compute=False)
    index = build_or_load(ds.name, ds.doc_texts, verbose=False)
    D, Q = emb["docs"], emb["queries"]
    units = [_unit(ds, q) for q in ds.eligible_queries()]
    # search blocks: CQADupStack forums are contiguous in doc order, so each forum is a slice (no copies)
    if name == "cqadupstack":
        forum = ds.doc_meta["forum"].astype(str).to_numpy()
        qforum = dict(zip(ds.query_meta["query_id"], ds.query_meta["forum"].astype(str)))
        blocks = {}
        for f in CQA_FORUMS:
            pos = np.nonzero(forum == f)[0]
            if pos.size:
                assert pos[-1] - pos[0] + 1 == pos.size, "forum docs must be contiguous"
                blocks[f] = (int(pos[0]), int(pos[-1]) + 1)
        unit_block = [blocks[qforum[u.uid]] for u in units]
    else:
        unit_block = [(0, len(ds.doc_ids))] * len(units)
    out = {"dense": [], "bm25": []}
    per_forum: dict[str, dict[str, list[float]]] = {}
    by_block: dict[tuple[int, int], list[int]] = {}
    for i, blk in enumerate(unit_block):
        by_block.setdefault(blk, []).append(i)
    for (s, e), idxs in by_block.items():
        cand = np.arange(s, e)
        Dblk = np.asarray(D[s:e])
        for c0 in range(0, len(idxs), 64):
            batch = idxs[c0:c0 + 64]
            scores = np.asarray(Q[[units[i].qpos for i in batch]]) @ Dblk.T
            for row, i in zip(scores, batch):
                u = units[i]
                if u.excluded is not None and s <= u.excluded < e:
                    row[u.excluded - s] = -np.inf
                d = _topk(cand, row, DEPTH)
                full = index.score(ds.query_texts[u.qpos], *BM25_DEFAULT)[s:e]
                if u.excluded is not None and s <= u.excluded < e:
                    full[u.excluded - s] = -np.inf
                b = _bm25_top(cand, full, DEPTH)
                for m, r in (("dense", d), ("bm25", b)):
                    v = metrics(r, u)["ndcg10"]
                    out[m].append(v)
                    if name == "cqadupstack":
                        per_forum.setdefault(qforum[u.uid], {"dense": [], "bm25": []})[m].append(v)
        del Dblk
    res = {"setting": "per-forum (BEIR)" if name == "cqadupstack" else "whole corpus (BEIR)", "methods": {}}
    for m in ("dense", "bm25"):
        if name == "cqadupstack":
            ours = float(np.mean([np.mean(v[m]) for v in per_forum.values()]))
        else:
            ours = float(np.mean(out[m]))
        ref, src = REFERENCE_NUMBERS[name][m]
        res["methods"][m] = {"ours_ndcg10": ours, "published_ndcg10": ref, "source": src,
                             "diff": ours - ref}
    if name == "cqadupstack":
        res["per_forum"] = {f: {m: float(np.mean(v[m])) for m in v} for f, v in per_forum.items()}
    return res


# --------------------------------------------------------------------------- CLI
def run(names: list[str], smoke: int | None, force: bool, log=print) -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in names:
        path = OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + ".json")
        if path.exists() and not force:
            log(f"== {name}: cached result {path.name} (use --force to recompute)")
            paths.append(path)
            continue
        log(f"== {name}")
        res = evaluate(name, smoke, log)
        if name in ("scifact", "cqadupstack"):
            log("  BEIR sanity check (untuned dense / BM25 in BEIR's setting)")
            res["beir_sanity"] = beir_sanity(name, smoke)
        if name in ("climretrieve/R", "climretrieve/G_full"):
            if "_legacy" not in globals():
                log("  legacy filter-v2 harness rows (optional continuity)")
                globals()["_legacy"] = legacy_climretrieve()
            legacy = globals()["_legacy"]
            if legacy is not None:
                res["legacy_fv2"] = legacy[name.split("/")[1]]
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(res, indent=2), encoding="utf-8")
        tmp.replace(path)
        h = res["heldout"]
        log(f"  held-out {res['primary']}: " + ", ".join(f"{m} {h[m][res['primary']]:.3f}" for m in METHODS)
            + f" | best: {res['best_unfiltered']} | {res['seconds']}s")
        paths.append(path)
    return paths


ALL = ("climretrieve/R", "climretrieve/G_annotated", "climretrieve/G_full", "scifact", "cqadupstack")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", default=list(ALL))
    ap.add_argument("--smoke", type=int, default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(a.dataset, a.smoke, a.force)


if __name__ == "__main__":
    main(sys.argv[1:])
