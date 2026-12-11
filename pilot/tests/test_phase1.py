"""Pytest wrapper for Phase 1 checks.  Run from pilot/:  python -m pytest -q tests/test_phase1.py"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import phase1_checks as pc  # noqa: E402
from data_beir import BEIR_RAW  # noqa: E402


def test_climretrieve_structure_and_regression():
    rep, summary = pc.Report(), {}
    pc.climretrieve_checks(rep, summary)
    assert rep.n_fail == 0, "\n".join(rep.lines)


<<<<<<< HEAD
def test_legacy_harness_is_skipped():
    rep, summary = pc.Report(), {"regression": {}}
    pc.harness_check(rep, summary)
    assert rep.n_fail == 0, "\n".join(rep.lines)
    assert any("SKIP" in line and "filter-v2" in line for line in rep.lines)
=======
def test_existing_harness_reproduces_b_leaf():
    rep, summary = pc.Report(), {"regression": {}}
    pc.harness_check(rep, summary)
    assert rep.n_fail == 0, "\n".join(rep.lines)
>>>>>>> origin/baseline-eval


@pytest.mark.skipif(not (BEIR_RAW / "scifact").exists() or not (BEIR_RAW / "cqadupstack").exists(),
                    reason="BEIR datasets not downloaded yet (run run_phase1.sh first)")
def test_beir_datasets():
    rep, summary = pc.Report(), {}
    pc.beir_checks(rep, summary, smoke=None, compute=False)
    assert rep.n_fail == 0, "\n".join(rep.lines)
