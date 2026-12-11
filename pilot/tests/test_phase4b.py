"""Phase 4B tests. Run from pilot/:  python -m pytest -q tests/test_phase4b.py"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bm25_index as bi  # noqa: E402
import data_beir as db  # noqa: E402
import embed_cache as ec  # noqa: E402
import phase2_baselines as p2  # noqa: E402
import phase4b_report as rep  # noqa: E402
import phase4b_soft as s4  # noqa: E402
from test_phase4 import _fake_cqa, _fake_scifact, _n  # noqa: E402


def test_grids_start_with_a_zero_and_match_the_kit():
    g = s4.grids()
    for v in s4.PRIMARY_VARIANTS:
        assert g[v][0]["a"] == 0.0                   # ties fall back to plain hybrid
    assert len(g["dense_soft_route"]) == 6 * 7 and len(g["dense_centroid"]) == 3 * 5


def test_profile_is_z_scored_per_topic():
    rng = np.random.default_rng(0)
    D, L = _n(rng.normal(size=(500, 8))), _n(rng.normal(size=(4, 8)))
    P = s4.profile(D, L)
    assert np.allclose(P.mean(0), 0, atol=1e-5) and np.allclose(P.std(0), 1, atol=1e-3)


def _setup(tmp_path, monkeypatch, maker):
    maker(tmp_path)
    monkeypatch.setattr(db, "BEIR_RAW", tmp_path)
    monkeypatch.setattr(bi, "CACHE", tmp_path / "bm25")
    monkeypatch.setattr(p2, "OUT", tmp_path / "p2")
    monkeypatch.setattr(p2, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(s4, "OUT", tmp_path / "p4b")
    monkeypatch.setattr(s4, "KM_SAMPLE", 1000)
    (tmp_path / "p4b").mkdir()

    def fake_embed(ds, model="bge-small", batch=64, allow_compute=True):
        r = np.random.default_rng(0)
        if ds.name == "cqadupstack":
            forum = ds.doc_meta["forum"].astype(str).to_numpy()
            fv = {f: r.normal(size=16) for f in db.CQA_FORUMS}
            D = np.stack([fv[f] for f in forum]) + 1.2 * r.normal(size=(len(ds.doc_ids), 16))
            Q = np.stack([D[ds.gold_idx(q)[0]] + 1.5 * r.normal(size=16) for q in ds.query_ids])
        else:
            D = r.normal(size=(len(ds.doc_ids), 16))
            Q = np.stack([D[ds.gold_idx(q)[0]] + r.normal(size=16) for q in ds.query_ids])
        return {"docs": _n(D), "queries": _n(Q)}

    monkeypatch.setattr(ec, "embed_dataset", fake_embed)
    monkeypatch.setattr(ec, "get_or_embed", lambda d, m, k, texts, *a, **kw: _n(
        np.random.default_rng(len(texts) + 1).normal(size=(len(texts), 16))))


def _check(r):
    assert abs(r["hybrid_heldout"] - r["phase2_heldout"]["hybrid"]) < 1e-12
    assert abs(r["dense_heldout"] - r["phase2_heldout"]["dense"]) < 1e-12
    for v, x in r["variants"].items():
        assert x["units_better"] + x["units_same"] + x["units_worse"] == r["n_units"]
        for fid, c in x["chosen"].items():
            assert c["params"] == s4.grids()[v][c["index"]]
    assert "p_holm" in r["variants"]["hyb_topic_desc"]["diff"]


def test_scifact_end_to_end(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, _fake_scifact)
    p2.run(["scifact"], None, True, log=lambda *a: None)
    s4.run(["scifact"], None, True, log=lambda *a: None)
    _check(json.loads((tmp_path / "p4b" / "scifact.json").read_text()))


@pytest.mark.parametrize("pooled", [False, True])
def test_cqadupstack_end_to_end(tmp_path, monkeypatch, pooled):
    _setup(tmp_path, monkeypatch, _fake_cqa)
    if pooled:
        monkeypatch.setattr(p2, "POOL_THRESHOLD", 100)
        monkeypatch.setattr(p2, "POOL", 300)
    p2.run(["cqadupstack"], None, True, log=lambda *a: None)
    s4.run(["cqadupstack"], None, True, log=lambda *a: None)
    r = json.loads((tmp_path / "p4b" / "cqadupstack.json").read_text())
    assert r["pooled"] == pooled
    _check(r)


def test_report_runs(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, _fake_scifact)
    p2.run(["scifact"], None, True, log=lambda *a: None)
    s4.run(["scifact"], None, True, log=lambda *a: None)
    monkeypatch.setattr(rep, "OUT", tmp_path / "p4b")
    monkeypatch.setattr(rep, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(rep, "DATASETS", ("scifact",))
    (tmp_path / "results").mkdir()
    assert rep.main([]) == 1                      # only the fake dataset's unit count fails (60, not 300)
    fails = [x for x in (tmp_path / "results" / "phase4b_checks.txt").read_text().splitlines() if x.startswith("FAIL")]
    assert len(fails) == 1 and "unit count" in fails[0]
