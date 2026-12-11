"""Phase 4 (RQ1, label quality) on ClimRetrieve and SciFact: label noise, failure attribution, cross-model 2x2.

Protocol: results/phase4_protocol.md. Summary:
  part "noise_attr"  (ranker = Phase 2 hybrid, each unit with its held-out fold's parameters, as in Phase 3)
      noise        document topic labels corrupted at p = 0 / 0.1 / 0.2 / 0.3 (+ 1.0 as a fully random anchor):
                   a p share of documents gets a random topic set of the same size; routing (query-node cosine)
                   is unchanged. Filters tax_leaf, tax_pillar (derived from the noisy leaves), km_flat.
                   20 seeds per p; per-unit values are averaged over seeds.
      attribution  every relevant document a matched filter removes is attributed to
                   routing     the same labels and budget keep it under oracle routing (nodes ordered by how
                               many of the unit's relevant documents they hold), so the query router chose wrong
                   label       oracle routing also loses it, and none of its nodes holds another relevant
                               document of the unit (it is labelled away from the rest of the evidence)
                   dispersion  oracle routing also loses it, but one of its nodes holds other relevant documents:
                               the evidence spans more nodes than the budget allows (multi-topic question)
  part "xmodel"      (rankers = dense model A and dense model B; no tuning, all units)
      2 rankers x {no filter, labels from A, labels from B}; filters tax_leaf, km_flat at 25% and 50%.
      Labels from model X = taxonomy (or k-means) memberships and query routing both computed with model X.
      Test: difference-in-differences (filtered - unfiltered when labeler != ranker) minus (when labeler ==
      ranker), averaged over the two rankers; the unfiltered term cancels.

  python src/phase4_labels.py --part noise_attr xmodel --dataset climretrieve/R climretrieve/G_annotated scifact
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np

from config import DATA, EMB_DIR, RESULTS, SEED

OUT = DATA / "cache" / "phase4"
DATASETS = ("climretrieve/R", "climretrieve/G_annotated", "scifact")
TARGETS = (0.10, 0.25, 0.50, 0.75)
NOISE_P = (0.0, 0.1, 0.2, 0.3, 1.0)
NOISE_SEEDS = 20
NOISE_FILTERS = ("tax_leaf", "tax_pillar", "km_flat")
ATTR_FILTERS = ("tax_leaf", "tax_pillar", "km_flat", "km_hier_leaf", "km_hier_top")
MODEL_A, MODEL_B = "bge-small", "e5-small"
XM_FILTERS = ("tax_leaf", "km_flat")
XM_TARGETS = (0.25, 0.50)
VIABILITY = (0.95, 0.98, 1.00)
CATS = ("routing", "label", "dispersion")


# --------------------------------------------------------------------------- taxonomy for any model
def taxonomy_spec(name: str) -> dict:
    """Node ids, texts and the leaf -> top mapping of the dataset's taxonomy (model-independent)."""
    if name.startswith("climretrieve"):
        from taxonomy import build_taxonomy
        t = build_taxonomy()
        return {"key": "climretrieve_taxonomy", "node_ids": t.node_ids, "leaf_ids": t.leaf_ids,
                "pillar_ids": t.pillar_ids, "leaf_to_pillar": t.leaf_to_pillar, "node_texts": list(t.node_texts),
                "source": "ESG taxonomy (src/taxonomy.py)"}
    if name == "scifact":
        spec = json.loads((RESULTS / "scifact_taxonomy.json").read_text(encoding="utf-8"))
        pillar_ids = [p["id"] for p in spec["pillars"]]
        leaf_ids = [x["id"] for x in spec["leaves"]]
        return {"key": "scifact_taxonomy", "node_ids": ["root"] + pillar_ids + leaf_ids, "leaf_ids": leaf_ids,
                "pillar_ids": pillar_ids, "leaf_to_pillar": {x["id"]: x["pillar"] for x in spec["leaves"]},
                "node_texts": [spec["root"]["description"]] + [p["description"] for p in spec["pillars"]]
                + [x["description"] for x in spec["leaves"]], "source": "results/scifact_taxonomy.json"}
    raise ValueError(name)


def node_embeddings(name: str, model: str, spec: dict) -> np.ndarray:
    """Node embeddings embedded like documents. ClimRetrieve + bge-small uses the stored array (as Phase 3)."""
    if name.startswith("climretrieve") and model == "bge-small":
        e = np.load(EMB_DIR / "node_embeddings.npy")
        assert e.shape[0] == len(spec["node_ids"]), "ESG node embeddings do not match the taxonomy"
        return e
    from embed_cache import get_or_embed
    return np.asarray(get_or_embed(spec["key"], model, "docs", spec["node_texts"]))


def model_topics(name: str, model: str, D: np.ndarray) -> dict:
    """Taxonomy (tau = p50 of choose_taus, Phase 3 rule) and k-means structures for one embedding model."""
    import phase3_filters as p3
    from taxonomy import choose_taus
    spec = taxonomy_spec(name)
    node = node_embeddings(name, model, spec)
    idx = {nid: i for i, nid in enumerate(spec["node_ids"])}
    li = [idx[i] for i in spec["leaf_ids"]]
    leaf_vec = node[li].astype(np.float64)
    top_vec = node[[idx[i] for i in spec["pillar_ids"]]].astype(np.float64)
    parent = np.array([spec["pillar_ids"].index(spec["leaf_to_pillar"][lid]) for lid in spec["leaf_ids"]])
    taus, _ = choose_taus(np.asarray(D, dtype=np.float32) @ node[li].astype(np.float32).T)
    leaf_mem = p3._assign(np.asarray(D, dtype=np.float64) @ leaf_vec.T, taus[1])
    top_mem = p3._top_from_leaf(leaf_mem, parent, len(spec["pillar_ids"]))
    mean = float(leaf_mem.sum(1).mean())
    km_flat, km_hier = p3.kmeans_topics(D, len(spec["leaf_ids"]), len(spec["pillar_ids"]), mean)
    return {
        "structures": {
            "tax_leaf": (leaf_mem, leaf_vec), "tax_pillar": (top_mem, top_vec),
            "km_flat": (km_flat.leaf_mem, km_flat.leaf_vec),
            "km_hier_leaf": (km_hier.leaf_mem, km_hier.leaf_vec), "km_hier_top": (km_hier.top_mem, km_hier.top_vec)},
        "parents": {"tax_leaf": parent},
        "top_vec": top_vec,
        "info": {"model": model, "tau": taus[1], "taus": taus, "mean_leaves_per_doc": mean,
                 "km_flat_mean": km_flat.info["mean_leaves_per_doc"], "n_leaves": len(spec["leaf_ids"]),
                 "n_top": len(spec["pillar_ids"]), "source": spec["source"]},
    }


# --------------------------------------------------------------------------- label noise
def corrupt(mem: np.ndarray, p: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """A p share of rows (documents) gets a uniformly random set of nodes of the same size.

    Returns (noisy membership, indices of corrupted rows). p = 1 corrupts every row.
    """
    out = mem.copy()
    n, k = mem.shape
    m = int(round(p * n))
    rows = np.sort(rng.choice(n, size=m, replace=False)) if m else np.zeros(0, dtype=int)
    sizes = mem[rows].sum(1)
    keys = rng.random((rows.size, k))
    out[rows] = False
    if rows.size:
        rank = np.argsort(np.argsort(keys, axis=1), axis=1)       # random rank of each node per row
        out[rows] = rank < sizes[:, None]
    return out, rows


# --------------------------------------------------------------------------- failure attribution
def oracle_scores(mem_gold: np.ndarray, qscore: np.ndarray) -> np.ndarray:
    """Node order for oracle routing: most relevant documents first, ties by query-node cosine."""
    cnt = mem_gold.sum(0).astype(np.float64)
    return cnt + (np.clip(qscore, -1.0, 1.0) + 1.0) / 2.0001   # cosine part stays below 1


def attribute(mem_gold: np.ndarray, kept: np.ndarray, kept_oracle: np.ndarray) -> np.ndarray:
    """Category per relevant document: -1 kept, 0 routing, 1 label, 2 dispersion (see module docstring)."""
    share = (mem_gold.astype(np.int32) @ mem_gold.T.astype(np.int32)) > 0
    np.fill_diagonal(share, False)
    has_partner = share.any(1)
    cat = np.full(kept.size, -1, dtype=np.int8)
    lost = ~kept
    cat[lost & kept_oracle] = 0
    cat[lost & ~kept_oracle & ~has_partner] = 1
    cat[lost & ~kept_oracle & has_partner] = 2
    return cat


def _attr_shares(cat: np.ndarray, harmful_mask: np.ndarray) -> dict:
    """Shares of the unit's in-universe relevant documents lost in each category (all, and harmful only)."""
    n = max(1, cat.size)
    out = {"lost": float((cat >= 0).sum() / n)}
    for j, c in enumerate(CATS):
        out[c] = float((cat == j).sum() / n)
    nh = int(harmful_mask.sum())
    out["n_harmful_base"] = nh
    for j, c in enumerate(CATS):
        out["harmful_" + c] = float(((cat == j) & harmful_mask).sum() / nh) if nh else float("nan")
    out["harmful_lost"] = float(((cat >= 0) & harmful_mask).sum() / nh) if nh else float("nan")
    return out


# --------------------------------------------------------------------------- shared context
def heldout_context(name: str, smoke, log) -> dict:
    """Dataset, bge embeddings, units, folds and each unit's hybrid ranking with its held-out fold's parameters."""
    import phase2_baselines as p2
    import phase3_filters as p3
    from bm25_index import build_or_load
    from data_beir import load
    from embed_cache import embed_dataset
    ds = load(name, smoke)
    emb = embed_dataset(ds, MODEL_A, allow_compute=False)
    index = build_or_load(ds.name, ds.doc_texts, verbose=False)
    units, folds = p2.build_units(ds, name)
    p2path = p2.OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + ".json")
    if not p2path.exists():
        raise FileNotFoundError(f"Phase 2 result {p2path.name} not found: run Phase 2 first")
    p2res = json.loads(p2path.read_text(encoding="utf-8"))
    params = {f["fold_id"]: f["chosen"] for f in p2res["folds"]}
    sc = p2.Scorer(ds, emb, index, pooled=False, pool=0, log=log)
    ranked: list = [None] * len(units)
    for f in folds:
        c = params[f["fold_id"]]
        for i in f["test"]:
            u = units[i]
            full = index.score_postings(index.postings(index.query_terms(ds.query_texts[u.qpos])),
                                        c["bm25"]["k1"], c["bm25"]["b"])
            cand, d, b, _, _ = p2._fusion_inputs(sc, u, full)
            score = p2._z(d) + c["hybrid_w"] * p2._z(b)
            ranked[i] = p3.RankedUnit(cand[np.lexsort((cand, -score))], u.gold, u.gains, cand)
    cand_of = [u.universe if u.excluded is None else u.universe[u.universe != u.excluded] for u in units]
    return {"ds": ds, "emb": emb, "units": units, "folds": folds, "ranked": ranked, "cand_of": cand_of,
            "p2res": p2res, "params": params, "primary": p2.PRIMARY[name]}


def _summ(groups, vals: dict, base: np.ndarray, pm: str) -> dict:
    import phase3_filters as p3
    row = {k: float(np.nanmean(v)) for k, v in vals.items()}
    st = p3.boot_ratio(groups, vals[pm], base)
    row["vs_unfiltered"] = st
    row["viable"] = {str(v): bool(st["ratio"] >= v) for v in VIABILITY}
    return row


# --------------------------------------------------------------------------- part: noise + attribution
def evaluate_noise_attr(name: str, smoke=None, log=print) -> dict:
    import phase2_baselines as p2
    import phase3_filters as p3
    t0 = time.time()
    ctx = heldout_context(name, smoke, log)
    units, ranked, cand_of, pm = ctx["units"], ctx["ranked"], ctx["cand_of"], ctx["primary"]
    Q = np.asarray(ctx["emb"]["queries"], dtype=np.float64)
    D = np.asarray(ctx["emb"]["docs"], dtype=np.float64)
    topics = model_topics(name, MODEL_A, D)
    S = topics["structures"]
    groups = [u.group for u in units]
    n_u = len(units)
    keys = ("cr50", "r10", "r50", "ndcg10", "mrr10", "selectivity", "gold_retention", "harmful_miss")

    unf = {k: np.zeros(n_u) for k in keys}
    for i, ru in enumerate(ranked):
        r = ru.evaluate(np.ones(ru.n, dtype=bool))
        for k in keys:
            unf[k][i] = r[k][0]
    log(f"  unfiltered hybrid (held-out) {pm} {unf[pm].mean():.4f}")

    # ---- noise
    noise = {}
    leaf_mem, leaf_vec = S["tax_leaf"]
    top_vec = topics["top_vec"]
    parent = topics["parents"]["tax_leaf"]
    km_mem, km_vec = S["km_flat"]
    n_top = top_vec.shape[0]
    qs = {"tax_leaf": [leaf_vec @ Q[u.qpos] for u in units], "tax_pillar": [top_vec @ Q[u.qpos] for u in units],
          "km_flat": [km_vec @ Q[u.qpos] for u in units]}
    for p in NOISE_P:
        seeds = 1 if p == 0 else NOISE_SEEDS
        acc = {(f, t): {k: np.zeros(n_u) for k in keys} for f in NOISE_FILTERS for t in TARGETS}
        changed = []
        for s in range(seeds):
            rng = np.random.default_rng([SEED, int(round(p * 1000)), s])
            lm, rows = corrupt(leaf_mem, p, rng)
            changed.append(float((lm[rows] != leaf_mem[rows]).any(1).mean()) if rows.size else 0.0)
            mems = {"tax_leaf": lm, "tax_pillar": p3._top_from_leaf(lm, parent, n_top),
                    "km_flat": corrupt(km_mem, p, np.random.default_rng([SEED, int(round(p * 1000)), s, 7]))[0]}
            for f in NOISE_FILTERS:
                for i, (u, ru) in enumerate(zip(units, ranked)):
                    mu = mems[f][cand_of[i]]
                    Ks = []
                    for t in TARGETS:
                        keep, _ = p3.matched_keep(mu, qs[f][i], t)
                        Ks.append(ru.to_rank(keep))
                    r = ru.evaluate(np.stack(Ks))
                    for ti, t in enumerate(TARGETS):
                        for k in keys:
                            acc[(f, t)][k][i] += r[k][ti] / seeds
        for (f, t), vals in acc.items():
            row = _summ(groups, vals, unf[pm], pm)
            row["seeds"] = seeds
            row["rows_whose_labels_changed"] = float(np.mean(changed))
            noise.setdefault(f, {}).setdefault(str(t), {})[str(p)] = row
            noise[f][str(t)][str(p)]["_per_unit"] = vals[pm]
        log(f"    noise p={p}: done ({time.time() - t0:.0f}s)")
    # drop vs clean (p = 0), paired; Holm over all p > 0 tests in this dataset (p = 1 is an anchor, not tested)
    tests = []
    for f in NOISE_FILTERS:
        for t in TARGETS:
            clean = noise[f][str(t)]["0.0"]["_per_unit"]
            for p in NOISE_P:
                if 0 < p < 1:
                    r = p2.boot_diff(groups, noise[f][str(t)][str(p)]["_per_unit"] - clean)
                    noise[f][str(t)][str(p)]["vs_clean"] = r
                    tests.append((f, str(t), str(p), r["p_boot"]))
    for (f, t, p, _), q in zip(tests, p2.holm([x[3] for x in tests])):
        noise[f][t][p]["vs_clean"]["p_holm"] = q
    # random reference at the clean filter's kept count (for the p = 1 anchor)
    for f in NOISE_FILTERS:
        for t in TARGETS:
            vals = []
            for i, (u, ru) in enumerate(zip(units, ranked)):
                keep, _ = p3.matched_keep(S[f][0][cand_of[i]], qs[f][i], t)
                rng = np.random.default_rng([SEED, i, int(keep.sum())])
                vals.append(float(ru.evaluate(p3.reference_masks(ru, int(keep.sum()), rng, False))[pm].mean()))
            noise[f][str(t)]["random_same_size_as_clean"] = float(np.mean(vals))
    for f in noise:
        for t in noise[f]:
            for p in list(noise[f][t]):
                if isinstance(noise[f][t][p], dict):
                    noise[f][t][p].pop("_per_unit", None)

    # ---- attribution (clean labels, every matched filter and target)
    attr = {}
    for f in ATTR_FILTERS:
        mem, vec = S[f]
        for t in TARGETS:
            rows, sel_or = [], []
            for i, (u, ru) in enumerate(zip(units, ranked)):
                cand = cand_of[i]
                mu = mem[cand]
                q = vec @ Q[u.qpos]
                gpos = np.nonzero(np.isin(cand, u.gold))[0]           # relevant docs inside the universe
                keep, _ = p3.matched_keep(mu, q, t)
                keep_or, _ = p3.matched_keep(mu, oracle_scores(mu[gpos], q), t)
                cat = attribute(mu[gpos], keep[gpos], keep_or[gpos])
                rank_of = ru.rank_of_uni[gpos]                       # unfiltered rank of each relevant doc
                rows.append(_attr_shares(cat, rank_of < 50))
                sel_or.append(keep_or.mean())
            agg = {k: float(np.nanmean([r[k] for r in rows])) for k in rows[0] if k != "n_harmful_base"}
            agg["oracle_routing_selectivity"] = float(np.mean(sel_or))
            agg["units_with_harmful_base"] = int(sum(r["n_harmful_base"] > 0 for r in rows))
            attr.setdefault(f, {})[str(t)] = agg
    log(f"    attribution done ({time.time() - t0:.0f}s)")

    return {
        "dataset": name, "part": "noise_attr", "primary": pm, "smoke": smoke, "n_units": n_u,
        "n_groups": len(set(groups)), "n_docs": len(ctx["ds"].doc_ids),
        "ranker": "hybrid, each unit with its held-out fold's Phase 2 parameters",
        "unfiltered": {k: float(unf[k].mean()) for k in ("cr50", "r10", "r50", "ndcg10", "mrr10")},
        "phase2_hybrid_heldout": ctx["p2res"]["heldout"]["hybrid"], "topics": topics["info"],
        "noise_p": list(NOISE_P), "noise_seeds": NOISE_SEEDS, "targets": list(TARGETS),
        "noise": noise, "attribution": attr, "seconds": round(time.time() - t0, 1),
    }


# --------------------------------------------------------------------------- part: cross-model 2x2
def evaluate_xmodel(name: str, smoke=None, log=print) -> dict:
    import phase2_baselines as p2
    import phase3_filters as p3
    from data_beir import load
    from embed_cache import embed_dataset
    t0 = time.time()
    ds = load(name, smoke)
    units, _ = p2.build_units(ds, name)
    groups = [u.group for u in units]
    n_u = len(units)
    pm = p2.PRIMARY[name]
    E, T = {}, {}
    for m, allow in ((MODEL_A, False), (MODEL_B, True)):
        e = embed_dataset(ds, m, allow_compute=allow)
        E[m] = (np.asarray(e["docs"], dtype=np.float64), np.asarray(e["queries"], dtype=np.float64))
        T[m] = model_topics(name, m, E[m][0])
        log(f"  {m}: tau {T[m]['info']['tau']:.4f}, {T[m]['info']['mean_leaves_per_doc']:.2f} leaves/doc")
    cand_of = [u.universe if u.excluded is None else u.universe[u.universe != u.excluded] for u in units]
    ranked = {}
    for m in (MODEL_A, MODEL_B):
        D, Q = E[m]
        rl = []
        for u, cand in zip(units, cand_of):
            s = D[cand] @ Q[u.qpos]
            rl.append(p3.RankedUnit(cand[np.lexsort((cand, -s))], u.gold, u.gains, cand))
        ranked[m] = rl
    keys = ("cr50", "r10", "r50", "ndcg10", "mrr10", "selectivity", "gold_retention")
    cells = {}
    for r in (MODEL_A, MODEL_B):
        vals = {k: np.zeros(n_u) for k in keys}
        for i, ru in enumerate(ranked[r]):
            res = ru.evaluate(np.ones(ru.n, dtype=bool))
            for k in keys:
                vals[k][i] = res[k][0]
        cells[(r, "none", "-", 1.0)] = vals
    for lab in (MODEL_A, MODEL_B):
        Ql = E[lab][1]
        for f in XM_FILTERS:
            mem, vec = T[lab]["structures"][f]
            for t in XM_TARGETS:
                keeps = [p3.matched_keep(mem[cand_of[i]], vec @ Ql[u.qpos], t)[0] for i, u in enumerate(units)]
                for r in (MODEL_A, MODEL_B):
                    vals = {k: np.zeros(n_u) for k in keys}
                    for i, ru in enumerate(ranked[r]):
                        res = ru.evaluate(ru.to_rank(keeps[i]))
                        for k in keys:
                            vals[k][i] = res[k][0]
                    cells[(r, lab, f, t)] = vals
    table = []
    for (r, lab, f, t), vals in cells.items():
        row = {"ranker": r, "labels": lab, "filter": f, "target": t,
               **{k: float(v.mean()) for k, v in vals.items()}}
        if lab != "none":
            st = p3.boot_ratio(groups, vals[pm], cells[(r, "none", "-", 1.0)][pm])
            row["vs_unfiltered"] = st
            row["viable"] = {str(v): bool(st["ratio"] >= v) for v in VIABILITY}
        table.append(row)
    did, tests = [], []
    for f in XM_FILTERS:
        for t in XM_TARGETS:
            A, B = MODEL_A, MODEL_B
            cross = 0.5 * ((cells[(A, B, f, t)][pm] - cells[(A, A, f, t)][pm])
                           + (cells[(B, A, f, t)][pm] - cells[(B, B, f, t)][pm]))
            r = p2.boot_diff(groups, cross)
            per_ranker = {A: float((cells[(A, B, f, t)][pm] - cells[(A, A, f, t)][pm]).mean()),
                          B: float((cells[(B, A, f, t)][pm] - cells[(B, B, f, t)][pm]).mean())}
            did.append({"filter": f, "target": t, **r, "cross_minus_same_by_ranker": per_ranker})
            tests.append(r["p_boot"])
    for d, q in zip(did, p2.holm(tests)):
        d["p_holm"] = q
    # label agreement between the two models (per-document Jaccard of taxonomy leaf sets)
    la, lb = T[MODEL_A]["structures"]["tax_leaf"][0], T[MODEL_B]["structures"]["tax_leaf"][0]
    jac = (la & lb).sum(1) / np.maximum(1, (la | lb).sum(1))
    top1 = float((np.argmax(E[MODEL_A][0] @ T[MODEL_A]["structures"]["tax_leaf"][1].T, 1)
                  == np.argmax(E[MODEL_B][0] @ T[MODEL_B]["structures"]["tax_leaf"][1].T, 1)).mean())
    p2path = p2.OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + ".json")
    p2dense = json.loads(p2path.read_text(encoding="utf-8"))["heldout"]["dense"] if p2path.exists() else None
    return {
        "dataset": name, "part": "xmodel", "primary": pm, "smoke": smoke, "n_units": n_u,
        "n_groups": len(set(groups)), "models": {"A": MODEL_A, "B": MODEL_B},
        "topics": {MODEL_A: T[MODEL_A]["info"], MODEL_B: T[MODEL_B]["info"]},
        "cells": table, "did": did, "phase2_dense_heldout": p2dense,
        "label_agreement": {"tax_leaf_jaccard_mean": float(jac.mean()), "tax_top1_leaf_agreement": top1},
        "seconds": round(time.time() - t0, 1),
    }


# --------------------------------------------------------------------------- CLI
def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def run(parts, names, smoke, force, log=print):
    OUT.mkdir(parents=True, exist_ok=True)
    fns = {"noise_attr": evaluate_noise_attr, "xmodel": evaluate_xmodel}
    for part in parts:
        for name in names:
            path = OUT / f"{name.replace('/', '__')}__{part}{'_smoke' if smoke else ''}.json"
            if path.exists() and not force:
                log(f"== {name} [{part}]: cached result {path.name} (use --force to recompute)")
                continue
            log(f"== {name} [{part}]")
            r = fns[part](name, smoke, log)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(json.dumps(r, indent=2, default=_json_default), encoding="utf-8")
            tmp.replace(path)
            log(f"  saved {path.name} ({r['seconds']}s)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", nargs="+", default=["noise_attr", "xmodel"], choices=["noise_attr", "xmodel"])
    ap.add_argument("--dataset", nargs="+", default=list(DATASETS))
    ap.add_argument("--smoke", type=int, default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(a.part, a.dataset, a.smoke, a.force)


if __name__ == "__main__":
    main(sys.argv[1:])
