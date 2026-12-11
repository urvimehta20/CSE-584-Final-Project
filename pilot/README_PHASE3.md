# Phase 3: topic filters at matched selectivity (RQ1), how to run

To clone, install, and reproduce the paper, start at the [root README](../README.md). This file is the Phase 3 run notes.

Tests whether topic filters lose relevant evidence and whether any filter can match or beat the best unfiltered
ranker (hybrid, from Phase 2). Every filter keeps a subset of the same hybrid ranking, compared with random pruning
and an oracle filter that keep the same number of documents. Rules: `results/phase3_protocol.md`.

Requires Phase 2 results (`pilot\data\cache\phase2\`) and the committed SciFact taxonomy.

## Files
| File | What it does |
|---|---|
| `results/phase3_protocol.md` | Filters, matching rule, references, viability and primary contrast. **Commit first, alone.** |
| `src/phase3_filters.py` | Taxonomy and k-means topics, matched-selectivity filters, references, statistics |
| `src/phase3_report.py` | `PHASE3_REPORT.md`, `phase3_results.json`, `phase3_curves.csv`, `phase3_checks.txt` |
| `run_phase3.py` | Runs everything; each dataset in its own process; resumes after interruption |
| `tests/test_phase3.py` | Mask mapping, metrics, matching rule, k-means calibration, references, end-to-end runs |

## Steps (PowerShell, repo root, venv active)

```powershell
# 1. Commit the protocol ALONE before running anything
git add pilot/results/phase3_protocol.md
git commit -m "Phase 3 protocol (written before SciFact Phase 3 results)"

# 2. Smoke run (a few minutes)
python pilot\run_phase3.py --smoke
Get-Content pilot\results\phase3_checks_smoke.txt

# 3. Full run (about 5-15 minutes; SciFact embeds its 18 taxonomy descriptions once, using the GPU if available)
python pilot\run_phase3.py
Get-Content pilot\results\phase3_checks.txt

# 4. Commit
git add pilot/src/phase3_filters.py pilot/src/phase3_report.py pilot/run_phase3.py pilot/tests/test_phase3.py `
        pilot/README_PHASE3.md pilot/PLAN.md pilot/results/PHASE3_REPORT.md pilot/results/phase3_results.json `
        pilot/results/phase3_curves.csv pilot/results/phase3_checks.txt pilot/results/PHASE3_REPORT_smoke.md `
        pilot/results/phase3_results_smoke.json pilot/results/phase3_curves_smoke.csv pilot/results/phase3_checks_smoke.txt
git commit -m "Phase 3: topic filters at matched selectivity"
```

## What the checks verify
- Unfiltered results equal Phase 2's held-out hybrid on every metric (same ranker).
- Oracle filters never score below unfiltered; every matched filter reaches its target selectivity.
- k-means memberships are calibrated to the taxonomy's mean topics per document (within 0.05).
- SciFact uses the committed taxonomy (3 fields, 14 subfields); unit counts R 123, G 16, SciFact 300.
- **Legacy:** filter v2's B_leaf with dense ranking still gives −0.028 vs dense on ClimRetrieve R.

If the last step prints "Step failed", the report was still written: look for FAIL lines in `phase3_checks.txt`.

## Send back
`pilot\results\phase3_checks.txt` and `pilot\results\PHASE3_REPORT.md`.
