# Experiments

Install, frozen reports, smoke run, and full rerun: see the root [`README.md`](../README.md).

Python 3.10+, CPU is enough to **read** the frozen reports. Re-running SciFact / CQADupStack / arXiv needs disk, RAM, and a first-time download.

```bash
cd /path/to/CSE_584FInalProject
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r pilot/requirements.txt
```

Processed ClimRetrieve tables and bge-small embeddings are already under `pilot/data/processed/`. Raw ClimRetrieve (gitignored) is only needed if you rebuild those tables:

```bash
# optional rebuild from the ClimRetrieve clone
git clone https://github.com/tobischimanski/ClimRetrieve.git pilot/data/raw/ClimRetrieve
PYTHONPATH=pilot/src python -m load   # from repo root, or: cd pilot && PYTHONPATH=src python src/load.py
```

## Frozen reports (no rerun)

| Read this | Produced from |
|---|---|
| [`results/PHASE2_REPORT.md`](results/PHASE2_REPORT.md) | `results/phase2_results.json` |
| [`results/PHASE3_REPORT.md`](results/PHASE3_REPORT.md) | `results/phase3_results.json` |
| [`results/PHASE5_REPORT.md`](results/PHASE5_REPORT.md) | `results/phase5_results.json` |
| [`results/PHASE5B_REPORT.md`](results/PHASE5B_REPORT.md) | `results/phase5b_results.json` |

The `PHASE*_REPORT.md` files are already generated. Re-running `src/phase*_report.py` needs the per-dataset files under `data/cache/` from a full run (that directory is gitignored). You do **not** need to rerun anything to read the paper numbers.

## Full rerun

Caches go in `data/cache/` (gitignored). Interrupted runs resume.

```bash
cd /path/to/CSE_584FInalProject
python pilot/run_phase1.py          # BEIR download + embeddings; CQADupStack is the long step
python pilot/run_phase2.py          # unfiltered dense / BM25 / hybrid / RRF
python pilot/run_phase3.py          # topic filters on the Phase 2 hybrid ranker
python pilot/run_phase5.py          # ANN + routed indexes (downloads arXiv-medium ~1.9 GB)
python pilot/run_phase5b.py         # token frontier (needs tiktoken)
```

Smoke subsets: add `--smoke` to any of the runners.

Tests (from `pilot/`):

```bash
cd pilot
PYTHONPATH=src python -m pytest -q tests/test_phase1.py tests/test_phase2.py tests/test_phase3.py tests/test_phase5.py tests/test_phase5b.py
```

`test_phase1.py`’s BEIR case skips until SciFact and CQADupStack are downloaded.

## Layout

```
pilot/src/data_beir.py          ClimRetrieve + SciFact + CQADupStack loader
pilot/src/embed_cache.py        bge-small cache keyed by dataset
pilot/src/bm25_index.py         stemmed BM25 (exact vocab)
pilot/src/taxonomy.py           ESG 3×14 tree + cosine assignment
pilot/src/phase2_baselines.py   Experiment 1
pilot/src/phase3_filters.py     Experiment 2
pilot/src/phase5_ann.py         Experiment 3
pilot/src/phase5b_tokens.py     Experiment 4
pilot/results/                  frozen JSON, protocols, generated reports
```
