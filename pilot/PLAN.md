# Paper experiments (scoped)

Project: *When is hierarchy-guided vector retrieval worthwhile?*

This is the experiment list that remains on `main`. Earlier branches also ran a 15-filter survey, CQADupStack forum-oracle / label-noise / e5-small 2×2, and a hybrid-filters kit. Those are **out of scope** for the paper: they either survey methods the review asked us not to survey, or they use an oracle-like metadata filter.

## Research questions

- **RQ1 (reliability).** On top of the best *unfiltered* ranker, does a topic hierarchy (or k-means at matched membership) keep ≥ 98% of the primary metric at matched selectivity?
- **RQ2 (cost).** When a filter is viable, does combining topic routing with an ANN index beat the best standalone index after build, 1% updates, storage, and per-query latency?

Viability is judged per dataset × workload × selectivity. Configurations that fail RQ1 are reported as RQ1 findings; RQ2 cost analysis uses viable configs and, for ANN, the retention operating points 0.90 / 0.95.

## Experiments (all done; reports generated from JSON)

| # | Code | Report | Status |
|---|---|---|---|
| 0 | `run_phase1.py` | `results/phase1_checks.txt` | Done. Unified loader + embedding cache. |
| 1 | `run_phase2.py` | `results/PHASE2_REPORT.md` | Done. dense / BM25 / hybrid / RRF; hybrid best everywhere. |
| 2 | `run_phase3.py` | `results/PHASE3_REPORT.md` | Done. Matched-selectivity taxonomy vs k-means vs unfiltered hybrid. |
| 3 | `run_phase5.py` | `results/PHASE5_REPORT.md` | Done. Exact / HNSW / IVF vs routed variants; storage; Q\*. |
| 4 | `run_phase5b.py` | `results/PHASE5B_REPORT.md` | Done. Recall–token frontier; labeling lifecycle. |

## Cut (do not re-add)

- 15 ClimRetrieve filter variants (soft route, PRF, learned, hybrid_route, …)
- Phase 4 CQADupStack true-forum / predicted-forum / e5-small DiD
- Phase 4B soft topic bonuses on hybrid
- Full 2.7M arXiv, filtered HNSW pre vs post, LLM reranker, GraphRAG, RAPTOR
- Human ClimRetrieve labels (template was never filled)

## Conventions

- Plug new variants into the Phase 2/3 unit + `(ranked_indices, candidate_count)` pattern.
- Every number in a `*_REPORT.md` is written from a results JSON.
- Commit protocol markdown before the run it governs.
