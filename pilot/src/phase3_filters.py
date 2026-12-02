"""Phase 3 (RQ1): topic filters at matched selectivity, on top of the best unfiltered ranker (hybrid).

Protocol: results/phase3_protocol.md. Summary:
  ranking    each unit is ranked ONCE by Phase 2's hybrid (its fold's tuned k1, b, w) over its whole universe;
             a filter keeps a subset of that list and never re-ranks it, so every change comes from removal.
  filters    tax_leaf / tax_pillar      taxonomy (ESG for ClimRetrieve, LLM-proposed for SciFact)
             km_flat                    flat k-means with as many clusters as taxonomy leaves
             km_hier_leaf / km_hier_top hierarchical k-means (3 top clusters -> as many leaves as the taxonomy)
             Doc membership: cosine >= tau plus forced top-1 (existing rule). Taxonomy tau = p50 of choose_taus;
             k-means tau calibrated so mean memberships per doc equal the taxonomy's.
  matching   targets 10/25/50/75% of the universe: rank nodes by query-node cosine, add nodes until the kept
             share first reaches the target; achieved selectivity recorded.
  references random  (uniform, same kept count as the method, 100 seeds)
             oracle  (all gold + random fill to the same kept count, 100 seeds)
  legacy     tax_tuned_leaf / tax_tuned_pillar: top-lambda routing with tuned (tau, lambda), as filter v2's B_leaf.

  python src/phase3_filters.py --dataset climretrieve/R climretrieve/G_annotated climretrieve/G_full scifact
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass

import numpy as np

from config import DATA, RESULTS, SEED

OUT = DATA / "cache" / "phase3"
TARGETS = (0.10, 0.25, 0.50, 0.75)
N_SEEDS = 100
MATCHED = ("tax_leaf", "tax_pillar", "km_flat", "km_hier_leaf", "km_hier_top")
TUNED = ("tax_tuned_leaf", "tax_tuned_pillar")
METRICS = ("cr50", "r10", "r50", "ndcg10", "mrr10")
DATASETS = ("climretrieve/R", "climretrieve/G_annotated", "climretrieve/G_full", "scifact")
VIABILITY = (0.95, 0.98, 1.00)
N_BOOT = 2000


# --------------------------------------------------------------------------- topic structures
@dataclass
class Topics:
    """Doc-node membership plus node embeddings for routing."""
    name: str
    leaf_mem: np.ndarray          # (n_docs, n_leaves) bool
    top_mem: np.ndarray           # (n_docs, n_top) bool
    leaf_vec: np.ndarray          # (n_leaves, d) for query routing
    top_vec: np.ndarray           # (n_top, d)
    info: dict


def _assign(sim: np.ndarray, tau: float) -> np.ndarray:
    from taxonomy import assign_leaves
    return assign_leaves(sim, tau)


def _top_from_leaf(leaf_mem: np.ndarray, leaf_parent: np.ndarray, n_top: int) -> np.ndarray:
    top = np.zeros((leaf_mem.shape[0], n_top), dtype=bool)
    for j, p in enumerate(leaf_parent):
        top[:, p] |= leaf_mem[:, j]
    return top


def taxonomy_topics(name: str, ds, doc_emb: np.ndarray) -> tuple[Topics, dict]:
    """Taxonomy memberships with the existing rule; returns topics at tau=p50 and the 3-tau family."""
    from taxonomy import choose_taus
    tax, node_emb = _load_taxonomy(name)
    idx = {nid: i for i, nid in enumerate(tax["node_ids"])}
    leaf_vec = node_emb[[idx[i] for i in tax["leaf_ids"]]].astype(np.float64)
    top_vec = node_emb[[idx[i] for i in tax["pillar_ids"]]].astype(np.float64)
    leaf_parent = np.array([tax["pillar_ids"].index(tax["leaf_to_pillar"][lid]) for lid in tax["leaf_ids"]])
    sim = np.asarray(doc_emb, dtype=np.float64) @ leaf_vec.T
    # as in run_followup.py: tau from the float32 product, memberships from the float64 product
    taus, tau_dist = choose_taus(np.asarray(doc_emb, dtype=np.float32) @ node_emb[
        [idx[i] for i in tax["leaf_ids"]]].astype(np.float32).T)
    family = {}
    for t in taus:
        lm = _assign(sim, t)
        family[t] = (lm, _top_from_leaf(lm, leaf_parent, len(tax["pillar_ids"])))
    lm, tm = family[taus[1]]
    info = {"source": tax["source"], "n_leaves": len(tax["leaf_ids"]), "n_top": len(tax["pillar_ids"]),
            "taus": taus, "tau_used": taus[1], "mean_leaves_per_doc": float(lm.sum(1).mean()),
            "docs_per_leaf": lm.sum(0).astype(int).tolist(), "leaf_ids": tax["leaf_ids"]}
    return Topics("tax", lm, tm, leaf_vec, top_vec, info), {
        "taus": taus, "family": family, "leaf_vec": leaf_vec, "top_vec": top_vec}


def _load_taxonomy(name: str) -> tuple[dict, np.ndarray]:
    if name.startswith("climretrieve"):
        from config import EMB_DIR
        from taxonomy import build_taxonomy
        t = build_taxonomy()
        node_emb = np.load(EMB_DIR / "node_embeddings.npy")
        assert node_emb.shape[0] == len(t.node_ids), "ESG node embeddings do not match the taxonomy"
        return ({"node_ids": t.node_ids, "leaf_ids": t.leaf_ids, "pillar_ids": t.pillar_ids,
                 "leaf_to_pillar": t.leaf_to_pillar, "source": "ESG taxonomy (src/taxonomy.py)"}, node_emb)
    if name == "scifact":
        from embed_cache import get_or_embed
        spec = json.loads((RESULTS / "scifact_taxonomy.json").read_text(encoding="utf-8"))
        pillar_ids = [p["id"] for p in spec["pillars"]]
        leaf_ids = [x["id"] for x in spec["leaves"]]
        node_ids = ["root"] + pillar_ids + leaf_ids
        texts = [spec["root"]["description"]] + [p["description"] for p in spec["pillars"]] + \
                [x["description"] for x in spec["leaves"]]
        node_emb = np.asarray(get_or_embed("scifact_taxonomy", "bge-small", "docs", texts))  # no prefix (as ESG)
        return ({"node_ids": node_ids, "leaf_ids": leaf_ids, "pillar_ids": pillar_ids,
                 "leaf_to_pillar": {x["id"]: x["pillar"] for x in spec["leaves"]},
                 "source": "results/scifact_taxonomy.json"}, node_emb)
    raise ValueError(name)


def _calibrated_membership(sim: np.ndarray, target_mean: float) -> tuple[np.ndarray, float]:
    """tau such that mean memberships per doc (cosine >= tau plus forced top-1) is closest to target_mean."""
    lo, hi = float(sim.min()) - 1e-6, float(sim.max()) + 1e-6
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if _assign(sim, mid).sum(1).mean() > target_mean:
            lo = mid
        else:
            hi = mid
    cands = [(abs(_assign(sim, t).sum(1).mean() - target_mean), t) for t in (lo, hi)]
    tau = min(cands)[1]
    return _assign(sim, tau), tau


def _kmeans(x: np.ndarray, k: int, seed: int = SEED) -> np.ndarray:
    from sklearn.cluster import KMeans
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(x)
    c = km.cluster_centers_
    return c / np.linalg.norm(c, axis=1, keepdims=True)


def kmeans_topics(doc_emb: np.ndarray, n_leaves: int, n_top: int, target_mean: float) -> tuple[Topics, Topics]:
    x = np.asarray(doc_emb, dtype=np.float64)
    # flat
    cf = _kmeans(x, n_leaves)
    lm_f, tau_f = _calibrated_membership(x @ cf.T, target_mean)
    flat = Topics("km_flat", lm_f, np.zeros((x.shape[0], 0), bool), cf, np.zeros((0, x.shape[1])),
                  {"k": n_leaves, "tau": tau_f, "mean_leaves_per_doc": float(lm_f.sum(1).mean()),
                   "docs_per_leaf": lm_f.sum(0).astype(int).tolist()})
    # hierarchical: top clusters, then sub-clusters with sizes proportional to the top clusters
    ct = _kmeans(x, n_top)
    top_assign = np.argmax(x @ ct.T, axis=1)
    sizes = np.bincount(top_assign, minlength=n_top).astype(float)
    alloc = np.maximum(2, np.floor(sizes / sizes.sum() * n_leaves).astype(int))
    while alloc.sum() > n_leaves:
        alloc[np.argmax(alloc)] -= 1
    while alloc.sum() < n_leaves:
        alloc[np.argmax(sizes / alloc)] += 1
    leaf_c, parent = [], []
    for t in range(n_top):
        members = x[top_assign == t]
        k_t = int(min(alloc[t], max(1, members.shape[0])))
        leaf_c.append(_kmeans(members, k_t))
        parent += [t] * k_t
    ch = np.vstack(leaf_c)
    parent = np.array(parent)
    lm_h, tau_h = _calibrated_membership(x @ ch.T, target_mean)
    tm_h = _top_from_leaf(lm_h, parent, n_top)
    hier = Topics("km_hier", lm_h, tm_h, ch, ct,
                  {"k_top": n_top, "k_leaves": int(ch.shape[0]), "leaves_per_top": alloc.tolist(), "tau": tau_h,
                   "mean_leaves_per_doc": float(lm_h.sum(1).mean()),
                   "docs_per_leaf": lm_h.sum(0).astype(int).tolist()})
    return flat, hier


# --------------------------------------------------------------------------- matched-selectivity filter
def matched_keep(mem_uni: np.ndarray, node_score: np.ndarray, target: float) -> tuple[np.ndarray, int]:
    """Add nodes in order of query score until the kept share of the universe first reaches `target`.

    mem_uni: (n_universe, n_nodes) membership restricted to the universe. Returns (keep mask, n_nodes used).
    """
    n = mem_uni.shape[0]
    need = int(np.ceil(target * n - 1e-9))
    keep = np.zeros(n, dtype=bool)
    order = np.lexsort((np.arange(node_score.size), -node_score))
    used = 0
    for j in order:
        keep |= mem_uni[:, j]
        used += 1
        if keep.sum() >= need:
            break
    return keep, used


# --------------------------------------------------------------------------- vectorized evaluation
class RankedUnit:
    """A unit's full hybrid ranking over its universe, and gold / gains aligned to that ranking."""

    def __init__(self, order: np.ndarray, gold: np.ndarray, gains: dict, uni_pos: np.ndarray) -> None:
        self.order = order                                   # doc positions, best first (length N)
        self.n = order.size
        self.gold_rank = np.isin(order, gold)                # (N,) bool in rank order
        self.n_gold = int(gold.size)
        self.gain_rank = np.array([gains.get(int(d), 0.0) for d in order])
        ideal = np.sort(np.fromiter(gains.values(), float))[::-1][:10]
        self.idcg = float((ideal / np.log2(np.arange(2, ideal.size + 2))).sum())
        by_doc = np.argsort(order, kind="stable")          # by_doc[k] = rank of the k-th smallest doc position
        self.rank_of_uni = by_doc[np.searchsorted(order[by_doc], uni_pos)]  # rank of each universe doc

    def to_rank(self, mask_uni: np.ndarray) -> np.ndarray:
        """Universe-order mask(s) -> rank-order mask(s)."""
        out = np.zeros(mask_uni.shape, dtype=bool)
        out[..., self.rank_of_uni] = mask_uni
        return out

    def evaluate(self, K: np.ndarray) -> dict[str, np.ndarray]:
        """Metrics for rank-order keep masks K (S, N) (or (N,)). Filtered list = kept docs in rank order."""
        K = np.atleast_2d(K)
        c = np.cumsum(K, axis=1)
        g = self.gold_rank[None, :]
        t50 = K & (c <= 50)
        t10 = K & (c <= 10)
        h50 = (t50 & g).sum(1)
        h10 = (t10 & g).sum(1)
        with np.errstate(divide="ignore"):
            disc = np.where(t10, 1.0 / np.log2(c + 1.0), 0.0)
        dcg = (disc * self.gain_rank[None, :]).sum(1)
        first = np.where(t10 & g, c, 10 ** 9).min(1)
        kept_gold = (K & g).sum(1)
        harmful = (~K & g & (np.arange(self.n)[None, :] < 50)).sum(1)  # gold the unfiltered list had in top 50
        return {
            "cr50": h50 / min(50, self.n_gold), "r10": h10 / self.n_gold, "r50": h50 / self.n_gold,
            "ndcg10": dcg / self.idcg if self.idcg > 0 else np.zeros(K.shape[0]),
            "mrr10": np.where(first < 10 ** 9, 1.0 / first, 0.0),
            "selectivity": K.sum(1) / self.n, "gold_retention": kept_gold / self.n_gold,
            "harmful_miss": harmful / self.n_gold,
        }


def reference_masks(ru: RankedUnit, n_keep: int, rng: np.random.Generator, oracle: bool) -> np.ndarray:
    """(N_SEEDS, N) rank-order masks keeping n_keep docs: uniform random, or all gold + random fill."""
    keys = rng.random((N_SEEDS, ru.n))
    if oracle:
        keys[:, ru.gold_rank] = -1.0  # gold first
    n_keep = int(min(max(n_keep, ru.n_gold if oracle else 1), ru.n))
    sel = np.argpartition(keys, n_keep - 1, axis=1)[:, :n_keep]
    K = np.zeros((N_SEEDS, ru.n), dtype=bool)
    np.put_along_axis(K, sel, True, axis=1)
    return K


def _best(vals) -> int:
    """Index of the highest mean (rounded to 10 decimals); ties go to the first, as fv2.tune."""
    r = [round(float(v), 10) for v in vals]
    return int(r.index(max(r)))


# --------------------------------------------------------------------------- statistics
def boot_ratio(groups, a, b, n_boot=N_BOOT, seed=SEED) -> dict:
    """Paired cluster bootstrap of mean(a) / mean(b) (filtered / unfiltered) and mean(a - b)."""
    a, b, groups = np.asarray(a, float), np.asarray(b, float), np.asarray(groups)
    labels, inv = np.unique(groups, return_inverse=True)
    sa = np.bincount(inv, weights=a, minlength=labels.size)
    sb = np.bincount(inv, weights=b, minlength=labels.size)
    cnt = np.bincount(inv, minlength=labels.size).astype(float)
    rng = np.random.default_rng(seed)
    ratios, diffs = np.empty(n_boot), np.empty(n_boot)
    for s in range(0, n_boot, 100):
        e = min(n_boot, s + 100)
        idx = rng.integers(0, labels.size, size=(e - s, labels.size))
        A, B, C = sa[idx].sum(1), sb[idx].sum(1), cnt[idx].sum(1)
        ratios[s:e] = A / np.where(B > 0, B, np.nan)
        diffs[s:e] = (A - B) / C
    lo, hi = np.nanpercentile(ratios, [2.5, 97.5])
    dlo, dhi = np.percentile(diffs, [2.5, 97.5])
    p = float(min(1.0, 2 * min((diffs <= 0).mean(), (diffs >= 0).mean())))
    mb = b.mean()
    return {"ratio": float(a.mean() / mb) if mb > 0 else float("nan"), "ratio_ci95": [float(lo), float(hi)],
            "mean_diff": float((a - b).mean()), "diff_ci95": [float(dlo), float(dhi)], "p_boot": p}


def holm(p: list[float]) -> list[float]:
    from phase2_baselines import holm as h
    return h(p)


# --------------------------------------------------------------------------- main evaluation
def evaluate(name: str, smoke: int | None = None, log=print) -> dict:
    import phase2_baselines as p2
    from bm25_index import build_or_load
    from data_beir import load
    from embed_cache import embed_dataset

    t0 = time.time()
    ds = load(name, smoke)
    emb = embed_dataset(ds, "bge-small", allow_compute=False)
    D = np.asarray(emb["docs"], dtype=np.float64)
    Q = np.asarray(emb["queries"], dtype=np.float64)
    index = build_or_load(ds.name, ds.doc_texts, verbose=False)
    units, folds = p2.build_units(ds, name)
    p2path = p2.OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + ".json")
    if not p2path.exists():
        raise FileNotFoundError(f"Phase 2 result {p2path.name} not found: run Phase 2 first "
                                f"(python pilot/run_phase2.py{' --smoke' if smoke else ''})")
    p2res = json.loads(p2path.read_text(encoding="utf-8"))
    if p2res["best_unfiltered"] != "hybrid":
        log(f"  note: Phase 2 best ranker for {name} is {p2res['best_unfiltered']}; Phase 3 protocol uses hybrid")
    params = {f["fold_id"]: f["chosen"] for f in p2res["folds"]}
    primary = p2.PRIMARY[name]

    # ---- topics
    tax, tax_family = taxonomy_topics(name, ds, D)
    km_flat, km_hier = kmeans_topics(D, tax.info["n_leaves"], tax.info["n_top"], tax.info["mean_leaves_per_doc"])
    log(f"  topics: taxonomy {tax.info['n_leaves']} leaves (mean {tax.info['mean_leaves_per_doc']:.2f}/doc), "
        f"k-means flat {km_flat.info['mean_leaves_per_doc']:.2f}/doc, hier {km_hier.info['mean_leaves_per_doc']:.2f}/doc")
    structures = {"tax_leaf": (tax.leaf_mem, tax.leaf_vec), "tax_pillar": (tax.top_mem, tax.top_vec),
                  "km_flat": (km_flat.leaf_mem, km_flat.leaf_vec),
                  "km_hier_leaf": (km_hier.leaf_mem, km_hier.leaf_vec), "km_hier_top": (km_hier.top_mem, km_hier.top_vec)}

    # ---- hybrid rankings, one per fold: in fold f every unit is ranked with fold f's parameters (tuned on
    #      fold f's tune units). Held-out values use fold f on its test units; choices on fold f use only
    #      its tune units, so no test unit influences any choice.
    unit_fold = {i: f["fold_id"] for f in folds for i in f["test"]}
    sc = p2.Scorer(ds, emb, index, pooled=False, pool=0, log=log)
    ranked_by_fold: dict[int, list[RankedUnit]] = {}
    for f in folds:
        c = params[f["fold_id"]]
        rl = []
        for u in units:
            full = index.score_postings(index.postings(index.query_terms(ds.query_texts[u.qpos])),
                                        c["bm25"]["k1"], c["bm25"]["b"])
            cand, d, b, _, _ = p2._fusion_inputs(sc, u, full)
            score = p2._z(d) + c["hybrid_w"] * p2._z(b)
            rl.append(RankedUnit(cand[np.lexsort((cand, -score))], u.gold, u.gains, cand))
        ranked_by_fold[f["fold_id"]] = rl
    groups = [u.group for u in units]
    n_u = len(units)
    diag_keys = ("selectivity", "gold_retention", "harmful_miss")
    keys_all = METRICS + diag_keys
    cand_of = [u.universe if u.excluded is None else u.universe[u.universe != u.excluded] for u in units]

    def compute(fid: int) -> tuple[dict, dict]:
        """All per-unit values for every unit, with fold `fid`'s ranking."""
        ranked = ranked_by_fold[fid]
        cache: dict[tuple[int, int, bool], dict] = {}

        def refs(i: int, n_keep: int, oracle: bool) -> dict:
            key = (i, n_keep, oracle)
            if key not in cache:
                rng = np.random.default_rng([SEED, fid, i, n_keep, int(oracle)])
                r = ranked[i].evaluate(reference_masks(ranked[i], n_keep, rng, oracle))
                cache[key] = {k: float(v.mean()) for k, v in r.items()}
            return cache[key]

        out = {("unfiltered", 1.0): {k: np.zeros(n_u) for k in keys_all}}
        for i, ru in enumerate(ranked):
            r = ru.evaluate(np.ones(ru.n, dtype=bool))
            for k in keys_all:
                out[("unfiltered", 1.0)][k][i] = r[k][0]
        for meth, (mem, vec) in structures.items():
            for tgt in TARGETS:
                vals, rnd, orc = ({k: np.zeros(n_u) for k in keys_all} for _ in range(3))
                for i, (u, ru) in enumerate(zip(units, ranked)):
                    keep_uni, _ = matched_keep(mem[cand_of[i]], vec @ Q[u.qpos], tgt)
                    r = ru.evaluate(ru.to_rank(keep_uni))
                    n_keep = int(keep_uni.sum())
                    rr, ro = refs(i, n_keep, False), refs(i, n_keep, True)
                    for k in keys_all:
                        vals[k][i], rnd[k][i], orc[k][i] = r[k][0], rr[k], ro[k]
                out[(meth, tgt)], out[(meth + "@random", tgt)], out[(meth + "@oracle", tgt)] = vals, rnd, orc
        for tgt in TARGETS:
            vals = {k: np.zeros(n_u) for k in keys_all}
            for i, ru in enumerate(ranked):
                rr = refs(i, int(np.ceil(tgt * ru.n - 1e-9)), False)
                for k in keys_all:
                    vals[k][i] = rr[k]
            out[("random@target", tgt)] = vals
        # tuned top-lambda variants: values for every grid point (selection happens per fold below)
        grids = {}
        for meth, level, lams in (("tax_tuned_leaf", "leaf", (1, 2, 3)), ("tax_tuned_pillar", "top", (1, 2))):
            grid = [(t, lam) for t in tax_family["taus"] for lam in lams]
            vec = tax_family["leaf_vec"] if level == "leaf" else tax_family["top_vec"]
            gv = np.zeros((len(grid), n_u, len(keys_all)))
            for gi, (t, lam) in enumerate(grid):
                mem = tax_family["family"][t][0 if level == "leaf" else 1]
                for i, (u, ru) in enumerate(zip(units, ranked)):
                    sel = np.argsort(-(vec @ Q[u.qpos]), kind="stable")[:lam]
                    r = ru.evaluate(ru.to_rank(mem[cand_of[i]][:, sel].any(1)))
                    gv[gi, i] = [r[k][0] for k in keys_all]
            grids[meth] = (grid, gv)
        return out, {"grids": grids, "refs": refs}

    per_fold = {}
    for f in folds:
        per_fold[f["fold_id"]] = compute(f["fold_id"])
        log(f"    fold {f['fold_id']}: all filters done ({time.time() - t0:.0f}s)")

    # held-out values: unit i takes the value computed with the fold in which it is held out
    per_unit = {}
    for key in per_fold[folds[0]["fold_id"]][0]:
        per_unit[key] = {k: np.array([per_fold[unit_fold[i]][0][key][k][i] for i in range(n_u)]) for k in keys_all}
    unf = per_unit[("unfiltered", 1.0)]

    # tuned variants: (tau, lambda) chosen on each fold's tune units with that fold's ranking
    pmi = keys_all.index(primary)
    legacy = {}
    for meth in ("tax_tuned_leaf", "tax_tuned_pillar"):
        held = np.zeros((n_u, len(keys_all)))
        chosen = {}
        for f in folds:
            grid, gv = per_fold[f["fold_id"]][1]["grids"][meth]
            gi = _best([gv[g, f["tune"], pmi].mean() for g in range(len(grid))])
            held[f["test"]] = gv[gi, f["test"]]
            chosen[f["fold_id"]] = {"tau": grid[gi][0], "lambda": grid[gi][1]}
        vals = {k: held[:, j] for j, k in enumerate(keys_all)}
        per_unit[(meth, "tuned")] = vals
        rnd = {k: np.zeros(n_u) for k in keys_all}
        for i in range(n_u):
            fid = unit_fold[i]
            n_keep = int(round(vals["selectivity"][i] * ranked_by_fold[fid][i].n))
            rr = per_fold[fid][1]["refs"](i, n_keep, False)
            for k in keys_all:
                rnd[k][i] = rr[k]
        per_unit[(meth + "@random", "tuned")] = rnd
        legacy[meth] = chosen

    # ---- legacy reproduction check (ClimRetrieve R): B_leaf with DENSE ranking must give filter v2's -0.028
    legacy_check = None
    if name == "climretrieve/R":
        legacy_check = _legacy_bleaf_dense(units, folds, ds, D, Q, tax_family, primary)

    # ---- summaries
    pm = primary
    summary, comps_unf, comps_rnd = {}, [], []
    base = per_unit[("unfiltered", 1.0)][pm]
    for (meth, lev), vals in per_unit.items():
        if meth == "unfiltered":
            continue
        row = {k: float(np.mean(v)) for k, v in vals.items()}
        summary.setdefault(meth, {})[str(lev)] = row
        if "@" in meth:
            continue
        st = boot_ratio(groups, vals[pm], base)
        row.update({"vs_unfiltered": st,
                    "viable": {str(v): bool(st["ratio"] >= v) for v in VIABILITY}})
        comps_unf.append((meth, str(lev), st["p_boot"]))
        rk = (meth + "@random", lev)
        sr = boot_ratio(groups, vals[pm], per_unit[rk][pm])
        row["vs_random"] = sr
        comps_rnd.append((meth, str(lev), sr["p_boot"]))
    for fam, comps, key in ((comps_unf, comps_unf, "vs_unfiltered"), (comps_rnd, comps_rnd, "vs_random")):
        adj = holm([c[2] for c in comps])
        for (meth, lev, _), q in zip(comps, adj):
            summary[meth][lev][key]["p_holm"] = q

    # ---- primary contrast: best matched filter chosen on each tune fold, held out, vs unfiltered (same ranker)
    held = np.zeros(n_u)
    choice = {}
    for f in folds:
        fv = per_fold[f["fold_id"]][0]  # this fold's ranking; selection on its tune units only
        cands = [(m, t) for m in MATCHED for t in TARGETS]  # ties: first in (method, target) order
        best = cands[_best([fv[mt][pm][f["tune"]].mean() for mt in cands])]
        held[f["test"]] = fv[best][pm][f["test"]]
        choice[f["fold_id"]] = {"method": best[0], "target": best[1]}
    pc = boot_ratio(groups, held, base)
    pcol = {"selection": choice, "filtered": float(held.mean()), "unfiltered": float(base.mean()), **pc,
            "viable": {str(v): bool(pc["ratio"] >= v) for v in VIABILITY}}

    np.savez_compressed(OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + "_units.npz"),
                        **{f"{m}|{lev}|{k}": v for (m, lev), vals in per_unit.items() for k, v in vals.items()})
    return {
        "dataset": name, "primary": primary, "smoke": smoke, "n_units": n_u, "n_groups": len(set(groups)),
        "n_docs": len(ds.doc_ids), "ranker": "hybrid (Phase 2 per-fold parameters)", "phase2_params": params,
        "unfiltered": {m: float(unf[m].mean()) for m in METRICS},
        "phase2_hybrid_heldout": p2res["heldout"]["hybrid"], "phase2_pooled": bool(p2res["pooled"]),
        "topics": {"taxonomy": tax.info, "km_flat": km_flat.info, "km_hier": km_hier.info},
        "targets": list(TARGETS), "n_seeds": N_SEEDS, "summary": summary, "tuned_choices": legacy,
        "primary_contrast": pcol, "legacy_check": legacy_check, "seconds": round(time.time() - t0, 1),
    }


def _legacy_bleaf_dense(units, folds, ds, D, Q, tax_family, primary) -> dict:
    """Filter v2's B_leaf (top-lambda leaves, tuned tau and lambda, ranked by dense) minus dense, setting R."""
    from followup_common import capped_recall
    grid = [(t, lam) for t in tax_family["taus"] for lam in (1, 2, 3)]
    vals = np.zeros((len(grid), len(units)))
    dense = np.zeros(len(units))
    for i, u in enumerate(units):
        uni = u.universe
        s = D[uni] @ Q[u.qpos]
        dense[i] = capped_recall(u.gold, uni[np.argsort(-s, kind="stable")], 50)
        for g, (t, lam) in enumerate(grid):
            sel = np.argsort(-(tax_family["leaf_vec"] @ Q[u.qpos]))[:lam]
            keep = uni[tax_family["family"][t][0][uni][:, sel].any(1)]
            vals[g, i] = capped_recall(u.gold, keep[np.argsort(-(D[keep] @ Q[u.qpos]), kind="stable")], 50)
    held = np.zeros(len(units))
    for f in folds:
        g = _best([vals[k, f["tune"]].mean() for k in range(len(grid))])
        held[f["test"]] = vals[g, f["test"]]
    return {"b_leaf_minus_dense": float((held - dense).mean()), "expected": -0.028}


# --------------------------------------------------------------------------- CLI
def run(names, smoke, force, log=print):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + ".json")
        if path.exists() and not force:
            log(f"== {name}: cached result {path.name} (use --force to recompute)")
            continue
        log(f"== {name}")
        r = evaluate(name, smoke, log)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(r, indent=2), encoding="utf-8")
        tmp.replace(path)
        pc = r["primary_contrast"]
        log(f"  unfiltered {r['primary']} {r['unfiltered'][r['primary']]:.3f} | best filter (nested) "
            f"{pc['filtered']:.3f} (ratio {pc['ratio']:.3f}) | {r['seconds']}s")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", default=list(DATASETS))
    ap.add_argument("--smoke", type=int, default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(a.dataset, a.smoke, a.force)


if __name__ == "__main__":
    main(sys.argv[1:])
