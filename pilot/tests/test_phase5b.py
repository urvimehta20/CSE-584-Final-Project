"""Phase 5B tests. Run from pilot/:  python -m pytest -q tests/test_phase5b.py"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bm25_index as bi  # noqa: E402
import data_beir as db  # noqa: E402
import embed_cache as ec  # noqa: E402
import followup_common as fc  # noqa: E402
import phase2_baselines as p2  # noqa: E402
import phase3_filters as p3  # noqa: E402
import phase5b_report as rep  # noqa: E402
import phase5b_tokens as t5  # noqa: E402


class _Enc:
    def encode(self, s):
        return s.split()


def test_token_curve_matches_original_functions():
    rng = np.random.default_rng(0)
    costs = rng.integers(5, 400, 3000).astype(np.int32)
    for _ in range(300):
        n = int(rng.integers(1, 3000))
        ranked = rng.permutation(3000)[:n]
        gold = rng.choice(3000, size=int(rng.integers(1, 30)), replace=False)
        got = t5.token_curve(ranked, gold, costs, fc.RECALL_TARGETS, fc.TOKEN_BUDGETS)
        for r in fc.RECALL_TARGETS:
            ref = fc.tokens_until_recall(ranked, gold, costs, r)
            assert got[f"tokens_r{r}"] == ref["tokens"] and got[f"reachable_r{r}"] == ref["reachable"]
        for b in fc.TOKEN_BUDGETS:
            assert abs(got[f"recall_budget_{b}"] - fc.recall_at_token_budget(ranked, gold, costs, b)) < 1e-12


def test_end_to_end_on_fake_scifact(tmp_path, monkeypatch):
<<<<<<< HEAD
    from fakes import _n, fake_scifact
    fake_scifact(tmp_path)
=======
    from test_phase4 import _fake_scifact, _n
    _fake_scifact(tmp_path)
>>>>>>> origin/baseline-eval
    monkeypatch.setattr(db, "BEIR_RAW", tmp_path)
    monkeypatch.setattr(bi, "CACHE", tmp_path / "bm25")
    monkeypatch.setattr(p2, "OUT", tmp_path / "p2")
    monkeypatch.setattr(p2, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(p3, "OUT", tmp_path / "p3")
    monkeypatch.setattr(t5, "OUT", tmp_path / "p5b")
    monkeypatch.setattr(rep, "OUT", tmp_path / "p5b")
    monkeypatch.setattr(rep, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(rep, "DATASETS", ("scifact",))
    monkeypatch.setattr(fc, "load_tokenizer", lambda: (_Enc(), "whitespace-test"))
    (tmp_path / "p3").mkdir()
    (tmp_path / "results").mkdir()

    def fake_embed(ds, model="bge-small", batch=64, allow_compute=True):
        r = np.random.default_rng(0)
        D = r.normal(size=(len(ds.doc_ids), 16))
        Q = np.stack([D[ds.gold_idx(q)[0]] + r.normal(size=16) for q in ds.query_ids])
        return {"docs": _n(D), "queries": _n(Q)}

    monkeypatch.setattr(ec, "embed_dataset", fake_embed)
    monkeypatch.setattr(ec, "get_or_embed", lambda d, m, k, texts, *a, **kw: _n(
        np.random.default_rng(len(texts) + 1).normal(size=(len(texts), 16))))
    p2.run(["scifact"], None, True, log=lambda *a: None)
    p3.run(["scifact"], None, True, log=lambda *a: None)
    t5.run(["scifact"], None, True, log=lambda *a: None)
    r = json.loads((tmp_path / "p5b" / "scifact.json").read_text())
    assert r["spot_check_max_diff"] == 0
    for f in t5.FILTERS:
        for t in t5.TARGETS:
            assert abs(r["summary"][f][str(t)]["primary_metric_mean"] - r["phase3_summary"][f][str(t)]["ndcg10"]) < 1e-12
    assert rep.main([]) == 1                      # FAIL only on the unit count of the fake dataset (60, not 300)
    lines = (tmp_path / "results" / "phase5b_checks.txt").read_text().splitlines()
    fails = [x for x in lines if x.startswith("FAIL")]
    assert len(fails) == 1 and "unit count" in fails[0]
