# Phase 5B and the Phase 5A update, how to run

This file is the Phase 5B run notes.

This phase does two things:
1. **Phase 5A update.** Adds 50 untimed warm-up queries before each timed setting, re-runs the cheap index families
   (exact, IVF-Flat, routed exact) on both corpora, and reports break-even in both directions (when routing is
   cheaper because of faster queries, and when it is cheaper because of a cheaper build). Rules:
   `results/phase5_protocol_amendment.md`. The HNSW families keep their first-run results.
2. **Phase 5B.** Recall–token frontier (prompt tokens needed to reach 50 / 80 / 100% recall, recall within
   500–8,000 tokens) for unfiltered vs every Phase 3 filter, plus lifecycle costs, on ClimRetrieve R, G_annotated
   and SciFact. Rules: `results/phase5b_protocol.md`.

## Files
| File | What it does |
|---|---|
| `results/phase5_protocol_amendment.md` | Warm-up and two-way break-even for Phase 5A (written after the first run). **Commit first.** |
| `results/phase5b_protocol.md` | Token measures, primary test, lifecycle costs, expected directions. **Commit first.** |
| `src/phase5_ann.py`, `src/phase5_report.py`, `run_phase5.py` | Phase 5A with warm-up, `--family`, two-way break-even |
| `src/phase5b_tokens.py`, `src/phase5b_report.py`, `run_phase5b.py` | Phase 5B |
| `tests/test_phase5.py`, `tests/test_phase5b.py` | Tests (Phase 5B: token curves equal the original project's functions) |

## Steps (PowerShell, repo root, venv active)

```powershell
# 1. Commit the two protocol files BEFORE running anything
git add pilot/results/phase5_protocol_amendment.md pilot/results/phase5b_protocol.md
git commit -m "Phase 5A amendment and Phase 5B protocol (written before the new runs)"

# 2. Tests
python -m pytest -q pilot/tests/test_phase5.py pilot/tests/test_phase5b.py

# 3. Phase 5A update: re-run only the cheap families with warm-up (about an hour), then the report
python pilot\run_phase5.py --family flat ivf routed_flat_human routed_flat_kmeans
Get-Content pilot\results\phase5_checks.txt

# 4. Phase 5B: smoke, then full (minutes; the first run downloads tiktoken's o200k_base encoding)
python pilot\run_phase5b.py --smoke
Get-Content pilot\results\phase5b_checks_smoke.txt
python pilot\run_phase5b.py
Get-Content pilot\results\phase5b_checks.txt

# 5. Commit
git add pilot/src/phase5_ann.py pilot/src/phase5_report.py pilot/run_phase5.py pilot/tests/test_phase5.py `
        pilot/src/phase5b_tokens.py pilot/src/phase5b_report.py pilot/run_phase5b.py pilot/tests/test_phase5b.py `
        pilot/README_PHASE5B.md pilot/PLAN.md `
        pilot/results/PHASE5_REPORT.md pilot/results/phase5_results.json pilot/results/phase5_checks.txt `
        pilot/results/figures/phase5_pareto.png `
        pilot/results/PHASE5B_REPORT.md pilot/results/phase5b_results.json pilot/results/phase5b_checks.txt `
        pilot/results/PHASE5B_REPORT_smoke.md pilot/results/phase5b_results_smoke.json pilot/results/phase5b_checks_smoke.txt
git commit -m "Phase 5A warm-up re-run + two-way break-even; Phase 5B token frontier and lifecycle costs"
```

Close other programs during step 3 (latency is measured). Step 3 and step 4 are independent; either can go first.

## What the checks verify (Phase 5B)
- Unfiltered results equal Phase 2's held-out hybrid; every filtered ranking reproduces the Phase 3 held-out value.
- The vectorized token curves give exactly the original project's numbers on a spot sample.
- Recall never falls as the token budget grows; unit counts R 123, G_annotated 16, SciFact 300.

## Send back
`phase5_checks.txt`, `PHASE5_REPORT.md`, `figures/phase5_pareto.png`, `phase5b_checks.txt` and `PHASE5B_REPORT.md`
(all in `pilot\results\`).
