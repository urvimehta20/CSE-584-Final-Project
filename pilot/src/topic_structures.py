"""Topic memberships and held-out hybrid rankings shared by Phase 3 filters and Phase 5B.

This is the small subset of the old Phase 4 labeler that later experiments still call.
It does not run label-noise, CQADupStack forum, or e5-small 2x2 experiments.
"""
from __future__ import annotations

import json

import numpy as np

from config import EMB_DIR, RESULTS

MODEL_A = "bge-small"


def taxonomy_spec(name: str) -> dict:
    """Node ids, texts and the leaf -> top mapping of the dataset's taxonomy."""
    if name.startswith("climretrieve"):
        from taxonomy import build_taxonomy
        t = build_taxonomy()
        return {
            "key": "climretrieve_taxonomy",
            "node_ids": t.node_ids,
            "leaf_ids": t.leaf_ids,
            "pillar_ids": t.pillar_ids,
            "leaf_to_pillar": t.leaf_to_pillar,
            "node_texts": list(t.node_texts),
            "source": "ESG taxonomy (src/taxonomy.py)",
        }
    if name == "scifact":
        spec = json.loads((RESULTS / "scifact_taxonomy.json").read_text(encoding="utf-8"))
        pillar_ids = [p["id"] for p in spec["pillars"]]
        leaf_ids = [x["id"] for x in spec["leaves"]]
        return {
            "key": "scifact_taxonomy",
            "node_ids": ["root"] + pillar_ids + leaf_ids,
            "leaf_ids": leaf_ids,
            "pillar_ids": pillar_ids,
            "leaf_to_pillar": {x["id"]: x["pillar"] for x in spec["leaves"]},
            "node_texts": [spec["root"]["description"]]
            + [p["description"] for p in spec["pillars"]]
            + [x["description"] for x in spec["leaves"]],
            "source": "results/scifact_taxonomy.json",
        }
    raise ValueError(name)


def node_embeddings(name: str, model: str, spec: dict) -> np.ndarray:
    """Node embeddings embedded like documents."""
    if name.startswith("climretrieve") and model == "bge-small":
        e = np.load(EMB_DIR / "node_embeddings.npy")
        assert e.shape[0] == len(spec["node_ids"]), "ESG node embeddings do not match the taxonomy"
        return e
    from embed_cache import get_or_embed
    return np.asarray(get_or_embed(spec["key"], model, "docs", spec["node_texts"]))


def model_topics(name: str, model: str, D: np.ndarray) -> dict:
    """Taxonomy (tau = p50 of choose_taus) and k-means structures for one embedding model."""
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
            "tax_leaf": (leaf_mem, leaf_vec),
            "tax_pillar": (top_mem, top_vec),
            "km_flat": (km_flat.leaf_mem, km_flat.leaf_vec),
            "km_hier_leaf": (km_hier.leaf_mem, km_hier.leaf_vec),
            "km_hier_top": (km_hier.top_mem, km_hier.top_vec),
        },
        "parents": {"tax_leaf": parent},
        "top_vec": top_vec,
        "info": {
            "model": model,
            "tau": taus[1],
            "taus": taus,
            "mean_leaves_per_doc": mean,
            "km_flat_mean": km_flat.info["mean_leaves_per_doc"],
            "n_leaves": len(spec["leaf_ids"]),
            "n_top": len(spec["pillar_ids"]),
            "source": spec["source"],
        },
    }


def heldout_context(name: str, smoke, log) -> dict:
    """Dataset, embeddings, units, and each unit's hybrid ranking with its held-out fold's parameters."""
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
            full = index.score_postings(
                index.postings(index.query_terms(ds.query_texts[u.qpos])),
                c["bm25"]["k1"],
                c["bm25"]["b"],
            )
            cand, d, b, _, _ = p2._fusion_inputs(sc, u, full)
            score = p2._z(d) + c["hybrid_w"] * p2._z(b)
            ranked[i] = p3.RankedUnit(cand[np.lexsort((cand, -score))], u.gold, u.gains, cand)
    cand_of = [u.universe if u.excluded is None else u.universe[u.universe != u.excluded] for u in units]
    return {
        "ds": ds,
        "emb": emb,
        "units": units,
        "folds": folds,
        "ranked": ranked,
        "cand_of": cand_of,
        "p2res": p2res,
        "params": params,
        "primary": p2.PRIMARY[name],
    }
