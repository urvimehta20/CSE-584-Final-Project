# Phase 2: strong unfiltered baselines (how to run)

This file is the Phase 2 run notes.

Runs dense, BM25, hybrid fusion and RRF on every dataset with the same tuning budget, compares them with paired
bootstrap CIs, checks BM25 / dense against published BEIR numbers, and picks the **best unfiltered ranker per
dataset**, which Phase 3 uses as the base for the filtering experiments. Rules: `results/phase2_protocol.md`.

Requires Phase 1 (its embedding cache in `pilot\data\cache\emb`).

## Files
| File | What it does |
|---|---|
| `results/phase2_protocol.md` | Grids, fusion, selection and best-ranker rules. **Commit first, alone.** |
| `src/bm25_index.py` | Memory-light BM25 (stemming, standard stopwords, exact vocabulary), cached index, k1/b tuned at query time |
| `src/phase2_baselines.py` | Cross-fit tuning and evaluation of all methods; saves held-out rankings for Phase 3 |
| `src/phase2_report.py` | `results/PHASE2_REPORT.md`, `results/phase2_results.json`, `results/phase2_checks.txt` |
| `run_phase2.py` | Runs everything; each dataset in its own process; resumes after interruption |
| `tests/test_phase2.py` | BM25 formula, ClimRetrieve regression, pooled-vs-full equivalence, statistics |

## Steps (Command Prompt, from the repo root, venv active)

```cmd
REM 1. Commit the protocol ALONE before running anything
git add pilot/results/phase2_protocol.md
git commit -m "Phase 2 protocol (written before SciFact/CQADupStack Phase 2 results)"

REM 2. New package: the BM25 stemmer
python -m pip install snowballstemmer

REM 3. Smoke run (a few minutes)
python pilot\run_phase2.py --smoke
type pilot\results\phase2_checks_smoke.txt

REM 4. Full run (CQADupStack is the long step: about 30-45 minutes on a laptop CPU)
python pilot\run_phase2.py
type pilot\results\phase2_checks.txt

REM 5. Commit and push
git add pilot/src/bm25_index.py pilot/src/phase2_baselines.py pilot/src/phase2_report.py pilot/run_phase2.py ^
        pilot/tests/test_phase2.py pilot/README_PHASE2.md pilot/requirements.txt pilot/PLAN.md ^
        pilot/results/PHASE2_REPORT.md pilot/results/phase2_results.json pilot/results/phase2_checks.txt
git commit -m "Phase 2: strong unfiltered baselines on all datasets"
git push
```

## What to expect
- **ClimRetrieve** (three settings): seconds each. **SciFact**: about a minute.
- **CQADupStack**: the BM25 index is built once (a few minutes, progress lines every 20,000 posts), then three
  passes over the 13,145 queries with progress lines every 1,000 queries. Memory stays well inside 8 GB: the
  index and embeddings are read from disk as needed.
- If anything interrupts the run, run the same command again: finished datasets are skipped.
- If the last step prints "Step failed", the report was still written: open `phase2_checks.txt` and look for
  FAIL lines (the report step exits with an error code whenever a check fails).
- WARN lines in the BEIR sanity check mean our untuned numbers differ from the published ones by more than 0.05.
  That is not a failure, but tell me about it before Phase 3.

## What the checks verify
- Every dataset has results for all methods, with metrics in [0, 1] and choices inside the grids.
- The saved held-out rankings (used by Phase 3) reproduce the reported metrics exactly.
- **Regression:** dense capped R@50 on ClimRetrieve is still 0.790 (R), 0.238 (G_annotated), 0.103 (G_full).
- **Legacy rows:** the old filter-v2 harness still gives 0.790 / 0.749 / 0.817 / 0.845 (R) and
  0.103 / 0.158 / 0.153 / 0.146 (G_full).
- Unit counts: SciFact 300, CQADupStack 13,145, ClimRetrieve G 16.
- BEIR sanity (WARN only): untuned dense / BM25 nDCG@10 within 0.05 of published numbers.

## Send back
`pilot\results\phase2_checks.txt` and `pilot\results\PHASE2_REPORT.md` (or the last ~40 lines of
`pilot\logs\phase2.log` if a step fails).
