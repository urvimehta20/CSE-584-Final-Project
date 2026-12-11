# Phase 4B: topics as a soft signal (RQ1 robustness), how to run

This file is the Phase 4B run notes.

Phases 3–4 tested topics as a hard filter. This phase tests the soft filters from the hybrid-filters kit (topics add
a score bonus; nothing is removed) on every dataset, on top of the Phase 2 hybrid ranker, plus a topic-free control
and a replication of the kit's dense results. Rules: `results/phase4b_protocol.md`.

Requires the Phase 2 results and the Phase 4 forum descriptions (already committed). No downloads.

## Files
| File | What it does |
|---|---|
| `results/phase4b_protocol.md` | Variants, grids, tuning, tests, expected directions. **Commit first.** |
| `src/phase4b_soft.py` | Ranks every unit with every soft-filter setting per fold; nested selection; bootstrap |
| `src/phase4b_report.py` | `PHASE4B_REPORT.md`, `phase4b_results.json`, `phase4b_checks.txt` |
| `run_phase4b.py` | Runs the four datasets and the report; resumes after interruption |
| `tests/test_phase4b.py` | Grids, topic profiles, end-to-end on fake SciFact and CQADupStack (pooled and not) |

## Steps (PowerShell, repo root, venv active)

```powershell
# 1. Commit the protocol BEFORE running anything
git add pilot/results/phase4b_protocol.md
git commit -m "Phase 4B protocol: topics as a soft signal (written before Phase 4B results)"

# 2. Tests (under a minute)
python -m pytest -q pilot/tests/test_phase4b.py

# 3. Smoke run, then full run (CQADupStack is the longest step, roughly 20-40 minutes)
python pilot\run_phase4b.py --smoke
Get-Content pilot\results\phase4b_checks_smoke.txt
python pilot\run_phase4b.py
Get-Content pilot\results\phase4b_checks.txt

# 4. Commit
git add pilot/src/phase4b_soft.py pilot/src/phase4b_report.py pilot/run_phase4b.py pilot/tests/test_phase4b.py `
        pilot/README_PHASE4B.md pilot/PLAN.md `
        pilot/results/PHASE4B_REPORT.md pilot/results/phase4b_results.json pilot/results/phase4b_checks.txt `
        pilot/results/PHASE4B_REPORT_smoke.md pilot/results/phase4b_results_smoke.json pilot/results/phase4b_checks_smoke.txt
git commit -m "Phase 4B: topics as a soft signal on top of hybrid (0 FAIL)"
git push
```

## What the checks verify
- The base hybrid and dense rankings equal Phase 2's held-out values exactly.
- On ClimRetrieve R, the dense soft-routing and feedback-centroid replications reproduce the kit's published numbers.
- Unit counts: R 123, G_annotated 16, SciFact 300, CQADupStack 13,145.

## Send back
`pilot\results\phase4b_checks.txt` and `pilot\results\PHASE4B_REPORT.md`.
