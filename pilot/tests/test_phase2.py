"""Phase 2 tests. Run from pilot/:  python -m pytest -q tests/test_phase2.py"""
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import bm25_index as bi  # noqa: E402
import data_beir as db  # noqa: E402
import embed_cache as ec  # noqa: E402
import phase2_baselines as p2  # noqa: E402


def test_bm25_matches_direct_formula():
    from sklearn.feature_extraction.text import CountVectorizer
    ds = db.load("climretrieve/R")
    idx = bi.build_or_load(ds.name, ds.doc_texts, verbose=False)
    an = bi.Analyzer()
    cv = CountVectorizer(analyzer=an)  # independent reference vocabulary and counts
    X = cv.fit_transform(ds.doc_texts).tocsc().astype(float)
    assert X.shape[1] == idx.meta["vocab_size"]
    n, dl, df = X.shape[0], np.asarray(X.sum(1)).ravel(), np.diff(X.indptr)
    k1, b = 1.1, 0.6
    for qi in (0, 5, 20):
        q = ds.query_texts[qi]
        qt = {cv.vocabulary_[t] for t in an(q) if t in cv.vocabulary_}
        fast = idx.score(q, k1, b)
        for d in np.random.default_rng(qi).choice(n, 25, replace=False):
            row = X[d].toarray().ravel()
            ref = sum(math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)) * row[t] * (k1 + 1)
                      / (row[t] + k1 * (1 - b + b * dl[d] / dl.mean())) for t in qt if row[t] > 0)
            assert abs(ref - fast[d]) < 1e-3 * max(1.0, ref)
        assert (fast > 0).sum() == len({i for t in qt for i in X[:, t].nonzero()[0]})


def test_climretrieve_dense_regression_and_runs():
    r = p2.evaluate("climretrieve/R", None, log=lambda *a: None)
    assert abs(r["heldout"]["dense"]["cr50"] - 0.790) <= 0.0015
    assert all(r["runs_consistent"].values())


def _fake_beir(tmp: Path):
    rng = np.random.default_rng(1)
    vocab = [f"w{i}" for i in range(2000)]
    folders = {}
    for f in db.CQA_FORUMS:
        docs = [{"_id": str(i), "title": "t", "text": " ".join(rng.choice(vocab, 30))} for i in range(150)]
        qs = [{"_id": f"x{i}", "text": " ".join(docs[i * 5]["text"].split()[:5])} for i in range(10)]
        folders[f] = (docs, qs, [(f"x{i}", str(i * 5), 1) for i in range(10)])
    with zipfile.ZipFile(tmp / "cqadupstack.zip", "w") as z:
        for sub, (docs, qs, qrels) in folders.items():
            base = f"cqadupstack/{sub}/"
            z.writestr(base + "corpus.jsonl", "\n".join(json.dumps(d) for d in docs))
            z.writestr(base + "queries.jsonl", "\n".join(json.dumps(q) for q in qs))
            z.writestr(base + "qrels/test.tsv", "query-id\tcorpus-id\tscore\n"
                       + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in qrels))


def test_pooled_equals_full_when_pool_covers_corpus(tmp_path, monkeypatch):
    _fake_beir(tmp_path)
    monkeypatch.setattr(db, "BEIR_RAW", tmp_path)
    monkeypatch.setattr(bi, "CACHE", tmp_path / "bm25")
    monkeypatch.setattr(p2, "RUNS", tmp_path / "runs")

    def fake_embed(ds, model="bge-small", batch=64, allow_compute=True):
        r = np.random.default_rng(0)
        D = r.normal(size=(len(ds.doc_ids), 16)).astype(np.float32)
        Q = np.stack([D[ds.gold_idx(q)[0]] + 1.5 * r.normal(size=16) for q in ds.query_ids]).astype(np.float32)
        n = lambda x: x / np.linalg.norm(x, axis=1, keepdims=True)  # noqa: E731
        return {"docs": n(D), "queries": n(Q)}

    monkeypatch.setattr(ec, "embed_dataset", fake_embed)
    monkeypatch.setattr(p2, "POOL_THRESHOLD", 10 ** 9)
    full = p2.evaluate("cqadupstack", None, log=lambda *a: None)
    monkeypatch.setattr(p2, "POOL_THRESHOLD", 100)
    monkeypatch.setattr(p2, "POOL", 1799)
    pooled = p2.evaluate("cqadupstack", None, log=lambda *a: None)
    assert pooled["pooled"] and not full["pooled"]
    for m in p2.METHODS:
        assert abs(full["heldout"][m]["ndcg10"] - pooled["heldout"][m]["ndcg10"]) < 1e-9, m
    assert all(pooled["runs_consistent"].values())


def test_holm_and_bootstrap():
    assert p2.holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
    r = p2.boot_diff(["a", "a", "b", "c"], np.array([0.1, 0.1, 0.2, 0.3]), n_boot=500)
    assert r["ci95_low"] <= r["mean_diff"] <= r["ci95_high"] and r["n_clusters"] == 3


def test_topk_matches_full_sort_with_ties():
    rng = np.random.default_rng(3)
    for trial in range(200):
        n = int(rng.integers(5, 3000))
        cand = np.sort(rng.choice(10 * n, size=n, replace=False))
        score = rng.integers(0, 4, size=n).astype(float)  # heavy ties
        if trial % 3 == 0:
            score[:] = 0.0
        k = int(rng.integers(1, 150))
        ref = cand[np.lexsort((cand, -score))][:k]
        assert np.array_equal(p2._topk(cand, score, k), ref)


def test_bm25_top_returns_only_matching_docs():
    cand = np.arange(10)
    score = np.array([0, 2.0, 0, 1.0, 0, 0, 3.0, 0, 0, 0])
    assert p2._bm25_top(cand, score, 100).tolist() == [6, 1, 3]
