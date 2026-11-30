"""Phase 4 tests. Run from pilot/:  python -m pytest -q tests/test_phase4.py"""
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import bm25_index as bi  # noqa: E402
import data_beir as db  # noqa: E402
import embed_cache as ec  # noqa: E402
import phase2_baselines as p2  # noqa: E402
import phase3_filters as p3  # noqa: E402
import phase4_cqa as p4c  # noqa: E402
import phase4_labels as p4  # noqa: E402

_n = lambda x: (x / np.linalg.norm(x, axis=1, keepdims=True)).astype(np.float32)  # noqa: E731


def test_corrupt_keeps_set_sizes_and_share():
    rng = np.random.default_rng(0)
    mem = rng.random((1000, 14)) < 0.2
    mem[np.arange(1000), rng.integers(0, 14, 1000)] = True
    for p in (0.0, 0.1, 0.3, 1.0):
        out, rows = p4.corrupt(mem, p, np.random.default_rng(1))
        assert rows.size == round(p * 1000)
        assert (out.sum(1) == mem.sum(1)).all()                      # same number of nodes per document
        untouched = np.setdiff1d(np.arange(1000), rows)
        assert (out[untouched] == mem[untouched]).all()


def test_attribution_categories():
    # 3 relevant docs; nodes: d0 {0}, d1 {0}, d2 {2}
    mem_gold = np.array([[1, 0, 0], [1, 0, 0], [0, 0, 1]], dtype=bool)
    kept = np.array([False, True, False])
    kept_or = np.array([True, True, False])
    cat = p4.attribute(mem_gold, kept, kept_or)
    assert cat.tolist() == [0, -1, 1]                                 # routing, kept, label (isolated)
    mem_gold = np.array([[1, 0], [1, 0], [0, 1], [0, 1]], dtype=bool)
    cat = p4.attribute(mem_gold, np.array([True, True, False, False]), np.array([True, True, False, False]))
    assert cat.tolist() == [-1, -1, 2, 2]                             # dispersion: second evidence group


def test_oracle_routing_takes_the_node_with_most_relevant_docs_first():
    mem_gold = np.array([[0, 1, 0], [0, 1, 0], [1, 0, 0]], dtype=bool)
    s = p4.oracle_scores(mem_gold, np.array([0.9, -0.5, 0.8]))
    assert np.argmax(s) == 1 and s[0] > s[2]


def test_matched_topics_and_true_forum_first():
    sizes = np.array([10, 30, 60])
    sel, share, used = p4c.matched_topics(sizes, np.array([0.9, 0.8, 0.1]), 0.25)
    assert sel.tolist() == [True, True, False] and abs(share - 0.4) < 1e-12 and used == 2
    sel, share, used = p4c.matched_topics(sizes, np.array([0.9, 0.8, 0.1]), 0.25, first=2)
    assert sel.tolist() == [False, False, True] and used == 1


def test_noisy_codes_move_to_another_topic():
    codes = np.random.default_rng(0).integers(0, 12, 5000).astype(np.int16)
    out = p4c.noisy_codes(codes, 0.2, np.random.default_rng(1))
    assert (out != codes).sum() == 1000 and out.min() >= 0 and out.max() < 12


def _fake_cqa(tmp: Path):
    rng = np.random.default_rng(1)
    vocab = [f"w{i}" for i in range(3000)]
    folders = {}
    for f in db.CQA_FORUMS:
        docs = [{"_id": str(i), "title": "t", "text": " ".join(rng.choice(vocab, 30))} for i in range(150)]
        qs, qrels = [], []
        for i in range(10):
            g1, g2 = i * 5, i * 5 + 1
            words = docs[g1]["text"].split()[:3] + list(rng.choice(vocab, 4))
            qs.append({"_id": f"x{i}", "text": " ".join(words)})
            qrels += [(f"x{i}", str(g1), 1), (f"x{i}", str(g2), 1)]
        folders[f] = (docs, qs, qrels)
    with zipfile.ZipFile(tmp / "cqadupstack.zip", "w") as z:
        for sub, (docs, qs, qrels) in folders.items():
            base = f"cqadupstack/{sub}/"
            z.writestr(base + "corpus.jsonl", "\n".join(json.dumps(d) for d in docs))
            z.writestr(base + "queries.jsonl", "\n".join(json.dumps(q) for q in qs))
            z.writestr(base + "qrels/test.tsv", "query-id\tcorpus-id\tscore\n"
                       + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in qrels))


@pytest.mark.parametrize("pooled", [False, True])
def test_cqa_end_to_end_with_fake_data(tmp_path, monkeypatch, pooled):
    _fake_cqa(tmp_path)
    monkeypatch.setattr(db, "BEIR_RAW", tmp_path)
    monkeypatch.setattr(bi, "CACHE", tmp_path / "bm25")
    monkeypatch.setattr(p2, "OUT", tmp_path / "p2")
    monkeypatch.setattr(p2, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(p4c, "OUT", tmp_path / "p4")
    monkeypatch.setattr(p4c, "KM_SAMPLE", 1000)
    if pooled:
        monkeypatch.setattr(p2, "POOL_THRESHOLD", 100)
        monkeypatch.setattr(p2, "POOL", 300)

    def fake_embed(ds, model="bge-small", batch=64, allow_compute=True):
        r = np.random.default_rng(0)
        forum = ds.doc_meta["forum"].astype(str).to_numpy()
        fvec = {f: r.normal(size=16) for f in db.CQA_FORUMS}
        D = np.stack([fvec[f] for f in forum]) + 1.2 * r.normal(size=(len(ds.doc_ids), 16))
        Q = np.stack([D[ds.gold_idx(q)[0]] + 1.5 * r.normal(size=16) for q in ds.query_ids])
        return {"docs": _n(D), "queries": _n(Q)}

    monkeypatch.setattr(ec, "embed_dataset", fake_embed)
    monkeypatch.setattr(ec, "get_or_embed", lambda d, m, k, texts, *a, **kw: _n(
        np.random.default_rng(len(texts)).normal(size=(len(texts), 16))))
    p2.run(["cqadupstack"], None, True, log=lambda *a: None)
    (tmp_path / "p4").mkdir()
    r = p4c.evaluate(None, log=lambda *a: None)
    assert r["pooled"] == pooled
    assert abs(r["unfiltered"]["ndcg10"] - r["phase2_hybrid_heldout"]["ndcg10"]) < 1e-12
    assert r["unfiltered"]["ndcg10"] < 0.999                          # the fake task is not trivial
    S = r["summary"]
    for t in S["human|true"]:
        assert S["human|true"][t]["gold_retention"] == 1.0
    for c in ("human|true", "human|centroid", "auto_desc|centroid", "kmeans|centroid"):
        for t, row in S[c].items():
            assert row["selectivity"] >= float(t) - 1e-12
            assert S[c + "@oracle"][t]["ndcg10"] >= r["unfiltered"]["ndcg10"] - 1e-9
            a = r["attribution"][c][t]
            assert abs(a["lost"] - (a["routing"] + a["label"] + a["dispersion"])) < 1e-12
            assert abs(a["lost"] - (1 - row["gold_retention"])) < 1e-9
    for p in p4c.NOISE_P:
        assert S[f"noise|{p}|true"]["0.1"]["gold_retention"] < 1.0


def _fake_scifact(tmp: Path):
    rng = np.random.default_rng(4)
    vocab = [f"w{i}" for i in range(800)]
    docs = [{"_id": str(i), "title": "", "text": " ".join(rng.choice(vocab, 25))} for i in range(400)]
    qs = [{"_id": f"q{i}", "text": " ".join(docs[i * 3]["text"].split()[:5])} for i in range(60)]
    with zipfile.ZipFile(tmp / "scifact.zip", "w") as z:
        z.writestr("scifact/corpus.jsonl", "\n".join(json.dumps(d) for d in docs))
        z.writestr("scifact/queries.jsonl", "\n".join(json.dumps(q) for q in qs))
        z.writestr("scifact/qrels/test.tsv", "query-id\tcorpus-id\tscore\n"
                   + "".join(f"q{i}\t{i * 3}\t1\nq{i}\t{i * 3 + 1}\t1\n" for i in range(60)))


def test_scifact_noise_attr_and_xmodel_with_fake_data(tmp_path, monkeypatch):
    _fake_scifact(tmp_path)
    monkeypatch.setattr(db, "BEIR_RAW", tmp_path)
    monkeypatch.setattr(bi, "CACHE", tmp_path / "bm25")
    monkeypatch.setattr(p2, "OUT", tmp_path / "p2")
    monkeypatch.setattr(p2, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(p3, "OUT", tmp_path / "p3")
    monkeypatch.setattr(p4, "OUT", tmp_path / "p4")
    monkeypatch.setattr(p4, "NOISE_SEEDS", 3)
    (tmp_path / "p3").mkdir()

    def fake_embed(ds, model="bge-small", batch=64, allow_compute=True):
        r = np.random.default_rng(0 if model == "bge-small" else 9)
        D = r.normal(size=(len(ds.doc_ids), 16))
        Q = np.stack([D[ds.gold_idx(q)[0]] + r.normal(size=16) for q in ds.query_ids])
        return {"docs": _n(D), "queries": _n(Q)}

    monkeypatch.setattr(ec, "embed_dataset", fake_embed)
    monkeypatch.setattr(ec, "get_or_embed", lambda d, m, k, texts, *a, **kw: _n(
        np.random.default_rng(len(texts) + (m == "bge-small")).normal(size=(len(texts), 16))))
    p2.run(["scifact"], None, True, log=lambda *a: None)
    ref = p3.evaluate("scifact", None, log=lambda *a: None)
    r = p4.evaluate_noise_attr("scifact", None, log=lambda *a: None)
    pm = r["primary"]
    assert abs(r["unfiltered"][pm] - r["phase2_hybrid_heldout"][pm]) < 1e-12
    for f in p4.NOISE_FILTERS:
        for t in r["noise"][f]:
            assert abs(r["noise"][f][t]["0.0"][pm] - ref["summary"][f][t][pm]) < 1e-12   # clean = Phase 3
    for f, byt in r["attribution"].items():
        for t, a in byt.items():
            assert abs(a["lost"] - (a["routing"] + a["label"] + a["dispersion"])) < 1e-12
    x = p4.evaluate_xmodel("scifact", None, log=lambda *a: None)
    unf = {c["ranker"]: c[pm] for c in x["cells"] if c["labels"] == "none"}
    assert abs(unf[p4.MODEL_A] - x["phase2_dense_heldout"][pm]) < 1e-12
    assert len(x["cells"]) == 2 + 2 * 2 * len(p4.XM_FILTERS) * len(p4.XM_TARGETS)
    assert len(x["did"]) == len(p4.XM_FILTERS) * len(p4.XM_TARGETS)


def test_climretrieve_r_clean_noise_matches_phase3():
    """Uses the real ClimRetrieve data and the Phase 2 / Phase 3 caches; skipped if they are missing."""
    p3path = p3.OUT / "climretrieve__R.json"
    p2path = p2.OUT / "climretrieve__R.json"
    if not (p3path.exists() and p2path.exists()):
        pytest.skip("Phase 2 / Phase 3 ClimRetrieve R results not found")
    ref = json.loads(p3path.read_text(encoding="utf-8"))
    old = p4.NOISE_P
    try:
        p4.NOISE_P = (0.0,)
        r = p4.evaluate_noise_attr("climretrieve/R", None, log=lambda *a: None)
    finally:
        p4.NOISE_P = old
    for f in p4.NOISE_FILTERS:
        for t in r["noise"][f]:
            assert abs(r["noise"][f][t]["0.0"]["cr50"] - ref["summary"][f][t]["cr50"]) < 1e-12
