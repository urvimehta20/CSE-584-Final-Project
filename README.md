# When is hierarchy-guided vector retrieval worthwhile?

CSE 584 : Mythri Srinivasa, Kaustubh Hari Sethi, Urvi Mehta, Janani Giridharan.

The paper asks one scoped question:

> Given a strong unfiltered retriever, when does a topic hierarchy (or a k-means substitute) as a **pre-filter** preserve quality, and when does combining it with a second index beat the **best standalone** method after storage and update cost?

**Claim.** Hybrid lexical–dense fusion (`z(dense) + w·z(BM25)`) is a stronger standalone ranker than dense search on every dataset we ran. A topic tree in front of that ranker does not beat it at matched selectivity on ClimRetrieve (nested ratio 0.971; not viable at the pre-registered 98% bar). k-means matches or beats the hand ESG taxonomy. Topic-routed ANN stores extra vectors and never pays back against a single HNSW index. Hierarchy-guided retrieval is therefore **not a default RAG component** on these workloads.

Frozen numbers live under [`pilot/results/`](pilot/results/). Reports are generated from JSON. Protocols were committed before the runs they govern ([`preregistration_addendum_v2.md`](pilot/results/preregistration_addendum_v2.md)).

---

## How the code works

Experiment code lives under `pilot/`. Later experiments **plug into the same stack**; they do not rebuild retrieval.

```
chunks + gold  →  bge-small embeddings (cached)
               →  topic index (ESG 3→14, or k-means of the same size)
               →  rankers: dense, BM25, hybrid, RRF   (Phase 2)
               →  filters keep a subset of that ranking; they never re-rank  (Phase 3)
               →  topic-routed FAISS vs HNSW / IVF     (Phase 5)
               →  the same lists read as a prompt      (Phase 5B)
```

| Paper experiment | Runner | What it measures | Frozen report |
|---|---|---|---|
| 1. Best unfiltered ranker | `python pilot/run_phase2.py` | dense / BM25 / hybrid / RRF | [`PHASE2_REPORT.md`](pilot/results/PHASE2_REPORT.md) |
| 2. Topic filters at matched keep | `python pilot/run_phase3.py` | taxonomy vs k-means vs random / oracle; viability ≥ 0.98 | [`PHASE3_REPORT.md`](pilot/results/PHASE3_REPORT.md) |
| 3. Routed indexes vs ANN | `python pilot/run_phase5.py` | latency, retention@10, stored vectors, break-even Q\* | [`PHASE5_REPORT.md`](pilot/results/PHASE5_REPORT.md) |
| 4. Prompt tokens to 80% recall | `python pilot/run_phase5b.py` | reach of 80% recall; tokens (tiktoken o200k_base) | [`PHASE5B_REPORT.md`](pilot/results/PHASE5B_REPORT.md) |

Phase 1 (`run_phase1.py`) is setup only: export ClimRetrieve, download BEIR, fill the embedding cache, run acceptance checks. It is required before a full rerun of 2–5B.

**Protocol (every paper run).** 2-fold question split, seed 42; nested choice on the tune fold; paired cluster bootstrap 2,000; Holm within each family. Filters never re-rank the hybrid list. Keep rates 10 / 25 / 50 / 75%, matched to random and oracle of the same size.

**Datasets.** ClimRetrieve (32 reports, 8,464 chunks, 16 core questions, gold ≥ 2; settings R / G-annotated / G-full). SciFact and CQADupStack (BEIR). arXiv-medium (FANNS, 100k × 4096; no qrels; quality = neighbour retention vs exact top-10).

---

## Install

Python **3.10+**. CPU is enough to **read** the frozen reports. A full rerun needs disk, RAM, and first-time downloads (no GPU required; CUDA torch is optional).

```bash
git clone https://github.com/urvimehta20/CSE-584-Final-Project.git
cd CSE-584-Final-Project
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r pilot/requirements.txt
```

Pinned stack: `sentence-transformers`, `faiss-cpu`, `torch` (CPU wheel by default), `tiktoken`, `scikit-learn`, `pandas`. On Windows, `truststore` is included so BEIR downloads use the system certificate store.

---

## Reproducing the paper

### A. Frozen results 

Start here. The reports below are already generated from committed JSON.

1. [`pilot/results/PHASE2_REPORT.md`](pilot/results/PHASE2_REPORT.md) — hybrid wins (ClimRetrieve R capped R@50 **0.844** vs dense **0.790**).
2. [`pilot/results/PHASE3_REPORT.md`](pilot/results/PHASE3_REPORT.md) — nested filter / hybrid = **0.971** on ClimRetrieve R; **not** viable at 98%. SciFact **0.997** (barely yes).
3. [`pilot/results/PHASE5_REPORT.md`](pilot/results/PHASE5_REPORT.md) — HNSW ef=32 **1.49 ms**, retention **0.952**; routed exact (human, r=2) **44 ms** and **137,082** stored vectors. Routed HNSW **never** pays back vs HNSW once updates are counted.
4. [`pilot/results/PHASE5B_REPORT.md`](pilot/results/PHASE5B_REPORT.md) — aggressive filters make 80% recall unreachable; token savings among units that still reach 80% are small.

Protocols: `pilot/results/phase{2,3,5,5b}_protocol.md` and [`preregistration_addendum_v2.md`](pilot/results/preregistration_addendum_v2.md).

Related-work note: [`docs/related_work.md`](docs/related_work.md).

### B. Smoke rerun 

From the repo root, with the venv active:

```bash
python pilot/run_phase1.py --smoke    # BEIR download + ~1,000-doc embeddings; expect 0 FAIL in phase1_checks_smoke.txt
python pilot/run_phase2.py --smoke    # unfiltered rankers
python pilot/run_phase3.py --smoke    # topic filters on that hybrid ranking
python pilot/run_phase5.py --smoke    # small ANN (downloads arXiv-small, ~200 MB)
python pilot/run_phase5b.py --smoke   # token frontier
```

Logs: `pilot/logs/`. Interrupted runs resume. `--force` recomputes a phase that already has results.

Optional tests:

```bash
cd pilot
PYTHONPATH=src python -m pytest -q tests/test_phase1.py tests/test_phase2.py tests/test_phase3.py tests/test_phase5.py tests/test_phase5b.py
```

The BEIR case in `test_phase1.py` skips until SciFact and CQADupStack have been downloaded.

### C. Full rerun 

Needs Phase 1 first. CQADupStack embedding is the long CPU step. Phase 5 downloads FANNS arXiv-medium once (~1.9 GB).

```bash
python pilot/run_phase1.py     # then confirm pilot/results/phase1_checks.txt is 0 FAIL
python pilot/run_phase2.py
python pilot/run_phase3.py
python pilot/run_phase5.py
python pilot/run_phase5b.py
```

Reports are regenerated from JSON by `pilot/src/phase{2,3,5,5b}_report.py`. Compare them to the committed `PHASE*_REPORT.md` files.

**ClimRetrieve tables.** Processed parquet and the original bge-small arrays, if present, live under `pilot/data/processed/` (imported into the cache by Phase 1). To rebuild from the public clone:

```bash
git clone https://github.com/tobischimanski/ClimRetrieve.git pilot/data/raw/ClimRetrieve
PYTHONPATH=pilot/src python -m load
```

Caches (`pilot/data/cache/`, BEIR raw files, logs) are gitignored.

---

## Extra experiments (optional)

These reuse the same folds, embeddings, and statistics. Frozen outputs are already under `pilot/results/`.

| Extra | How to run | Report |
|---|---|---|
| Filter-v2: 15 variants vs dense A (`hybrid_lex` named the control) | `bash pilot/run_filter_v2.sh` | [`FILTER_V2_REPORT.md`](pilot/results/FILTER_V2_REPORT.md) |
| Portable 15-filter kit | `cd hybrid_filters_kit && python evaluate.py --data demo_data` | kit README |
| Phase 4: label quality / routing vs labels | `python pilot/run_phase4.py` | [`PHASE4_REPORT.md`](pilot/results/PHASE4_REPORT.md) |
| Phase 4B: topics as a soft score bonus | `python pilot/run_phase4b.py` | [`PHASE4B_REPORT.md`](pilot/results/PHASE4B_REPORT.md) |
| Qwen2.5-7B topic labels | `pilot/src/classify_topics.py` (local chat API) + `evaluate_topics.py` | `pilot/results/topic_*.csv`, `topic_plots/` |


---

## Layout

```
pilot/run_phase{1,2,3,5,5b}.py   paper experiment runners
pilot/src/data_beir.py           ClimRetrieve + SciFact + CQADupStack
pilot/src/embed_cache.py         bge-small cache
pilot/src/bm25_index.py          stemmed BM25
pilot/src/taxonomy.py            ESG 3→14 + cosine assignment
pilot/src/phase2_baselines.py    Experiment 1
pilot/src/phase3_filters.py      Experiment 2
pilot/src/phase5_ann.py          Experiment 3
pilot/src/phase5b_tokens.py      Experiment 4
pilot/results/                   frozen JSON, protocols, generated reports
hybrid_filters_kit/              15-filter kit (extra)
docs/related_work.md             positioning vs RAPTOR, GraphRAG, FANNS, BEIR
```

Per-phase notes: `pilot/README.md` and `pilot/README_PHASE*.md`.
