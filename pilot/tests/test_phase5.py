"""Phase 5 tests. Run from pilot/:  python -m pytest -q tests/test_phase5.py"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

faiss = pytest.importorskip("faiss")

import bm25_index as bi  # noqa: E402
import data_beir as db  # noqa: E402
import embed_cache as ec  # noqa: E402
import phase2_baselines as p2  # noqa: E402
import phase5_ann as p5  # noqa: E402
import phase5_data as pd5  # noqa: E402
import phase5_report as rep  # noqa: E402

_n = lambda x: (x / np.linalg.norm(x, axis=1, keepdims=True)).astype(np.float32)  # noqa: E731


def test_vecs_round_trip(tmp_path):
    x = np.random.default_rng(0).normal(size=(7, 5)).astype(np.float32)
    pd5.write_fvecs(tmp_path / "a.fvecs", x)
    assert np.array_equal(pd5.read_fvecs(tmp_path / "a.fvecs"), x)
    g = np.arange(12, dtype=np.int32).reshape(3, 4)
    pd5.write_ivecs(tmp_path / "g.ivecs", g)
    assert np.array_equal(pd5.read_ivecs(tmp_path / "g.ivecs"), g)
    np.array([2, 5, 6, 3, 1, 2, 3], dtype=np.int32).tofile(tmp_path / "r.ivecs")     # ragged rows
    assert pd5.read_ivecs(tmp_path / "r.ivecs").tolist() == [[5, 6, -1], [1, 2, 3]]


def test_exact_topk_matches_brute_force():
    rng = np.random.default_rng(1)
    X, Q = _n(rng.normal(size=(5000, 16))), _n(rng.normal(size=(30, 16)))
    ids, _ = p5.exact_topk(X, Q, 10, chunk=777)
    ref = np.argsort(-(Q @ X.T), 1, kind="stable")[:, :10]
    assert (ids == ref).mean() > 0.999


def test_nlist_rule():
    assert p5.nlist_for(100_000) == 1024 and p5.nlist_for(457_199) == 2048


def test_spread_is_a_set_cover():
    topics = {0: [0], 1: [0, 1], 2: [1], 3: [1], 4: [2]}
    assert p5.spread(np.array([0, 1, 2, 3]), lambda d: np.array(topics[d])) == 2
    assert p5.spread(np.array([0, 1, 2, 3, 4]), lambda d: np.array(topics[d])) == 3


def test_routed_exact_with_all_topics_equals_exact():
    rng = np.random.default_rng(2)
    X = _n(rng.normal(size=(2000, 16)))
    lab = [np.array(sorted({i % 5, (i * 3 + 1) % 5})) for i in range(2000)]   # multi-label
    indptr = np.concatenate([[0], np.cumsum([len(x) for x in lab])]).astype(np.int64)
    r = p5.Routed("flat", 16, 5, indptr, np.concatenate(lab).astype(np.int32))
    ids = np.arange(2000)
    r.add(X, ids[:1500])
    r.add(X, ids[1500:])
    r.set((5, 0))
    ref, _ = p5.exact_topk(X, X[:20], 10)
    for i in range(20):
        got, share = r.search(X[i])
        assert len(set(got) & set(ref[i])) == 10 and len(set(got)) == 10
    assert r.n_docs == 2000 and sum(g.size for g in r.gids) == sum(len(x) for x in lab)
    for t in range(5):                                                  # each doc stored in exactly its topics
        assert sorted(r.gids[t].tolist()) == [i for i in range(2000) if t in lab[i]]


def _fake_arxiv(root):
    raw = root / "small" / "raw"
    raw.mkdir(parents=True)
    rng = np.random.default_rng(0)
    n, d, nq, kt = 2000, 32, 300, 5
    lab = rng.integers(0, kt, n)
    X = _n(rng.normal(size=(kt, d))[lab] * 2 + rng.normal(size=(n, d)))
    Q = _n(X[rng.integers(0, n, nq)] + 0.5 * rng.normal(size=(nq, d)))
    pd5.write_fvecs(raw / "database_vectors.fvecs", X * 1.01)
    pd5.write_fvecs(raw / "query_vectors.fvecs", Q)
    pd5.write_ivecs(raw / "ground_truth.ivecs", np.argsort(-(Q @ X.T), 1)[:, :100])
    with open(raw / "database_attributes.jsonl", "w", encoding="utf-8") as f:
        for i in range(n):
            cats = [f"c{lab[i]}"] + ([f"c{(lab[i] + 1) % kt}"] if i % 5 == 0 else [])
            f.write(json.dumps({"main_categories": cats, "authors": ["a"]}) + "\n")


def test_end_to_end_with_fake_corpora(tmp_path, monkeypatch):
<<<<<<< HEAD
    from fakes import fake_cqa
    _fake_arxiv(tmp_path / "arxiv")
    fake_cqa(tmp_path)
=======
    from test_phase4 import _fake_cqa
    _fake_arxiv(tmp_path / "arxiv")
    _fake_cqa(tmp_path)
>>>>>>> origin/baseline-eval
    monkeypatch.setattr(pd5, "ARX", tmp_path / "arxiv")
    for mod in (p5, rep):
        monkeypatch.setattr(mod, "OUT", tmp_path / "p5")
    monkeypatch.setattr(rep, "RESULTS", tmp_path / "results")
    (tmp_path / "results").mkdir()
    monkeypatch.setattr(db, "BEIR_RAW", tmp_path)
    monkeypatch.setattr(bi, "CACHE", tmp_path / "bm25")
    monkeypatch.setattr(p2, "OUT", tmp_path / "p2")
    monkeypatch.setattr(p2, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(p5, "N_Q_SMOKE", 200)
    monkeypatch.setattr(p5, "N_Q", 200)
    monkeypatch.setitem(rep.CORPORA, True, ("arxiv-small", "cqadupstack"))

    def fake_embed(ds, model="bge-small", batch=64, allow_compute=True):
        r = np.random.default_rng(0)
        forum = ds.doc_meta["forum"].astype(str).to_numpy()
        fvec = {f: r.normal(size=16) for f in db.CQA_FORUMS}
        D = np.stack([fvec[f] for f in forum]) + 1.2 * r.normal(size=(len(ds.doc_ids), 16))
        Q = np.stack([D[ds.gold_idx(q)[0]] + 1.5 * r.normal(size=16) for q in ds.query_ids])
        return {"docs": _n(D), "queries": _n(Q)}

    monkeypatch.setattr(ec, "embed_dataset", fake_embed)
    p2.run(["cqadupstack"], None, True, log=lambda *a: None)
    p5.run(["arxiv"], 1000, True, log=lambda *a: None)
    p5.run(["cqadupstack"], None, True, log=lambda *a: None)
    info = json.loads((tmp_path / "arxiv" / "small" / "info.json").read_text())
    assert info["n_docs"] == 2000 and info["n_main_categories"] == 5 and abs(info["docs_norm"]["norm_max"] - 1.01) < 1e-3
    assert rep.main(["--smoke"]) == 0
    res = json.loads((tmp_path / "results" / "phase5_results_smoke.json").read_text())
    for cname in ("arxiv-small", "cqadupstack"):
        fams = res["corpora"][cname]["families"]
        assert fams["flat"]["configs"][0]["mixed"]["retention"] == 1.0
        assert fams["routed_flat_human"]["update"]["cpu_s"] >= 0
    assert "ndcg10" in res["corpora"]["cqadupstack"]["families"]["hnsw"]["configs"][0]["mixed"]
    assert (tmp_path / "results" / "figures" / "phase5_pareto_smoke.png").exists()


def test_cost_regimes_both_ways():
    assert rep.regime(10.0, 0.5) == {"kind": "after", "q": 20.0}       # dearer build, faster queries
    assert rep.regime(-10.0, 0.5)["kind"] == "always"
    assert rep.regime(-1917.0, -0.001098)["kind"] == "below"           # cheaper build, slower queries
    assert abs(rep.regime(-1917.0, -0.001098)["q"] - 1917.0 / 0.001098) < 1e-6
    assert rep.regime(5.0, -0.1)["kind"] == "never"
    assert rep._fmt_regime({"kind": "below", "q": 1745901.6}) == "below 1,745,902 queries"
