"""Phase 3 tests. Run from pilot/:  python -m pytest -q tests/test_phase3.py"""
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import bm25_index as bi  # noqa: E402
import data_beir as db  # noqa: E402
import embed_cache as ec  # noqa: E402
import phase2_baselines as p2  # noqa: E402
import phase3_filters as p3  # noqa: E402


def test_to_rank_and_retention_match_set_computation():
    rng = np.random.default_rng(0)
    for _ in range(200):
        n = int(rng.integers(5, 300))
        cand = np.sort(rng.choice(10_000, n, replace=False))
        order = cand[rng.permutation(n)]
        gold = rng.choice(cand, size=int(rng.integers(1, min(n, 15) + 1)), replace=False)
        ru = p3.RankedUnit(order, gold, {int(g): 1.0 for g in gold}, cand)
        m = rng.random(n) < 0.4
        K = ru.to_rank(m)
        kept = set(cand[m].tolist())
        assert order[K].tolist() == [d for d in order.tolist() if d in kept]
        assert abs(ru.evaluate(K)["gold_retention"][0] - np.isin(gold, cand[m]).mean()) < 1e-12


def test_unfiltered_mask_reproduces_plain_metrics():
    rng = np.random.default_rng(1)
    cand = np.arange(500)
    order = cand[rng.permutation(500)]
    gold = rng.choice(cand, 7, replace=False)
    gains = {int(g): float(rng.integers(1, 4)) for g in gold}
    ru = p3.RankedUnit(order, gold, gains, cand)
    u = p2.Unit(uid="q", qpos=0, universe=cand, gold=np.sort(gold), gains=gains, group="q", excluded=None)
    ref = p2.metrics(order[:100], u)
    got = ru.evaluate(np.ones(500, dtype=bool))
    for m in p3.METRICS:
        assert abs(ref[m] - got[m][0]) < 1e-12, m


def test_matched_keep_reaches_target_with_fewest_nodes():
    mem = np.zeros((100, 4), dtype=bool)
    mem[:10, 0] = True
    mem[10:40, 1] = True
    mem[40:100, 2] = True
    mem[:, 3] = False
    keep, used = p3.matched_keep(mem, np.array([0.9, 0.8, 0.1, 0.0]), 0.25)
    assert used == 2 and keep.sum() == 40          # 10% after node 0, 40% after node 1 >= 25%
    keep, used = p3.matched_keep(mem, np.array([0.9, 0.8, 0.1, 0.0]), 0.05)
    assert used == 1 and keep.sum() == 10


def test_kmeans_membership_calibrated_to_taxonomy_mean():
    x = np.random.default_rng(2).normal(size=(600, 16))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    flat, hier = p3.kmeans_topics(x, n_leaves=8, n_top=3, target_mean=2.4)
    assert abs(flat.info["mean_leaves_per_doc"] - 2.4) < 0.05
    assert abs(hier.info["mean_leaves_per_doc"] - 2.4) < 0.05
    assert hier.info["k_leaves"] == 8 and hier.top_mem.shape[1] == 3
    assert flat.leaf_mem.any(1).all() and hier.leaf_mem.any(1).all()   # forced top-1


def test_references_keep_requested_count_and_oracle_keeps_gold():
    rng = np.random.default_rng(3)
    cand = np.arange(200)
    gold = np.array([5, 50, 150])
    ru = p3.RankedUnit(cand.copy(), gold, {5: 1.0, 50: 1.0, 150: 1.0}, cand)
    K = p3.reference_masks(ru, 40, rng, oracle=False)
    assert (K.sum(1) == 40).all()
    K = p3.reference_masks(ru, 40, rng, oracle=True)
    assert (K.sum(1) == 40).all() and K[:, ru.gold_rank].all()


def test_climretrieve_r_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(p2, "OUT", tmp_path / "p2")
    monkeypatch.setattr(p2, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(p3, "OUT", tmp_path / "p3")
    p2.run(["climretrieve/R"], None, True, log=lambda *a: None)
    (tmp_path / "p3").mkdir()
    r = p3.evaluate("climretrieve/R", None, log=lambda *a: None)
    assert abs(r["unfiltered"]["cr50"] - r["phase2_hybrid_heldout"]["cr50"]) < 1e-12
    assert abs(r["legacy_check"]["b_leaf_minus_dense"] - (-0.028)) <= 0.0015
    for meth in p3.MATCHED:
        for lev, row in r["summary"][meth].items():
            orc = r["summary"][meth + "@oracle"][lev]
            assert orc["cr50"] >= r["unfiltered"]["cr50"] - 1e-9   # removing only non-gold cannot hurt
            assert row["selectivity"] >= float(lev) - 1e-9          # target always reached


def test_scifact_path_with_fake_data(tmp_path, monkeypatch):
    rng = np.random.default_rng(4)
    vocab = [f"w{i}" for i in range(800)]
    docs = [{"_id": str(i), "title": "", "text": " ".join(rng.choice(vocab, 25))} for i in range(400)]
    qs = [{"_id": f"q{i}", "text": " ".join(docs[i * 3]["text"].split()[:5])} for i in range(60)]
    with zipfile.ZipFile(tmp_path / "scifact.zip", "w") as z:
        z.writestr("scifact/corpus.jsonl", "\n".join(json.dumps(d) for d in docs))
        z.writestr("scifact/queries.jsonl", "\n".join(json.dumps(q) for q in qs))
        z.writestr("scifact/qrels/test.tsv", "query-id\tcorpus-id\tscore\n"
                   + "".join(f"q{i}\t{i * 3}\t1\n" for i in range(60)))
    monkeypatch.setattr(db, "BEIR_RAW", tmp_path)
    monkeypatch.setattr(bi, "CACHE", tmp_path / "bm25")
    monkeypatch.setattr(p2, "OUT", tmp_path / "p2")
    monkeypatch.setattr(p2, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(p3, "OUT", tmp_path / "p3")
    (tmp_path / "p3").mkdir()

    def fake_embed(ds, model="bge-small", batch=64, allow_compute=True):
        r = np.random.default_rng(0)
        D = r.normal(size=(len(ds.doc_ids), 16)).astype(np.float32)
        Q = np.stack([D[ds.gold_idx(q)[0]] + r.normal(size=16) for q in ds.query_ids]).astype(np.float32)
        n = lambda x: x / np.linalg.norm(x, axis=1, keepdims=True)  # noqa: E731
        return {"docs": n(D), "queries": n(Q)}

    def fake_nodes(dataset, model, kind, texts, batch=64, allow_compute=True):
        v = np.random.default_rng(len(texts)).normal(size=(len(texts), 16)).astype(np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    monkeypatch.setattr(ec, "embed_dataset", fake_embed)
    monkeypatch.setattr(ec, "get_or_embed", fake_nodes)
    p2.run(["scifact"], None, True, log=lambda *a: None)
    r = p3.evaluate("scifact", None, log=lambda *a: None)
    assert r["topics"]["taxonomy"]["n_leaves"] == 14 and r["topics"]["taxonomy"]["n_top"] == 3
    assert abs(r["unfiltered"]["ndcg10"] - r["phase2_hybrid_heldout"]["ndcg10"]) < 1e-12
    assert r["primary_contrast"]["selection"]
