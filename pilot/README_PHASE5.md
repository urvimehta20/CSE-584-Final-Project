# Phase 5 (part A): cost of topic-routed search (RQ2), how to run

This file is the Phase 5 run notes.

Measures whether routing queries to topic partitions saves enough per-query compute to pay back its build and update
costs, compared with unfiltered exact search and unfiltered ANN indexes (HNSW, IVF-Flat), at fixed quality
requirements. Corpora: arXiv-medium (100,000 papers, 4096-d, downloaded once, about 1.9 GB) and CQADupStack
(457,199 posts, already embedded). Rules: `results/phase5_protocol.md`. The token frontier and ClimRetrieve / SciFact
lifecycle costs follow in Phase 5B.

Requires faiss (`pip install faiss-cpu==1.9.0`, already in requirements.txt), the Phase 1 CQADupStack embeddings and
the Phase 2 CQADupStack results. About 6 GB of free disk space (arXiv download plus converted copy).

## Files
| File | What it does |
|---|---|
| `results/phase5_protocol.md` | Corpora, index families, workload, costs, quality requirements, break-even. **Commit first.** |
| `src/phase5_data.py` | Downloads and converts arXiv-for-FANNS; loads CQADupStack embeddings and judgments |
| `src/phase5_ann.py` | Builds (99%), updates (+1%) and searches every index family; one result file per family |
| `src/phase5_report.py` | `PHASE5_REPORT.md`, `phase5_results.json`, `phase5_checks.txt`, `figures/phase5_pareto.png` |
| `run_phase5.py` | Runs everything; resumes after interruption |
| `tests/test_phase5.py` | File formats, exact search, routing, set cover, end-to-end on fake corpora |

## Steps (PowerShell, repo root, venv active)

```powershell
# 0. faiss present? (prints a version; if not: pip install faiss-cpu==1.9.0)
python -c "import faiss; print(faiss.__version__)"

# 1. Commit the protocol BEFORE running anything
git add pilot/results/phase5_protocol.md
git commit -m "Phase 5 protocol (written before Phase 5 results)"

# 2. Tests (under a minute)
python -m pytest -q pilot/tests/test_phase5.py

# 3. Smoke run (downloads arXiv-small, about 200 MB)
python pilot\run_phase5.py --smoke
Get-Content pilot\results\phase5_checks_smoke.txt

# 4. Full run (downloads arXiv-medium once; roughly 1-2 hours, mostly HNSW builds and exact searches)
python pilot\run_phase5.py
Get-Content pilot\results\phase5_checks.txt

# 5. Commit
git add pilot/src/phase5_data.py pilot/src/phase5_ann.py pilot/src/phase5_report.py pilot/run_phase5.py `
        pilot/tests/test_phase5.py pilot/README_PHASE5.md pilot/PLAN.md `
        pilot/results/PHASE5_REPORT.md pilot/results/phase5_results.json pilot/results/phase5_checks.txt `
        pilot/results/figures/phase5_pareto.png `
        pilot/results/PHASE5_REPORT_smoke.md pilot/results/phase5_results_smoke.json pilot/results/phase5_checks_smoke.txt `
        pilot/results/figures/phase5_pareto_smoke.png
git commit -m "Phase 5A: cost of topic-routed search vs unfiltered ANN"
```

Close other programs during the full run: query latency is measured, so background load adds noise, and the 4096-d
arXiv indexes use a few GB of memory. If the run stops, rerun the same command; finished families are skipped.

## What the checks verify
- Corpus sizes (arXiv 100,000 × 4096, CQADupStack 457,199 × 384) and 2,000 sampled queries.
- Our exact top-10 matches the authors' arXiv ground truth and Phase 2's CQADupStack dense ranking (WARN below 0.99).
- The exact index has retention 1; every document is stored after the update (once per human topic on arXiv).
- Routed exact retention grows with the number of routed topics (WARN otherwise).

If the last step prints "Step failed", the report was still written: look for FAIL lines in `phase5_checks.txt`.

## Send back
`pilot\results\phase5_checks.txt`, `pilot\results\PHASE5_REPORT.md` and `pilot\results\figures\phase5_pareto.png`.
