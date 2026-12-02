# Phase 2 protocol: strong unfiltered baselines

Implements pre-registration addendum v2 §2–§5 for Phase 2. **Commit this file alone, before running Phase 2.**

## What had been seen when this was written (2026-11-28)

- The grids, fusion rules, selection rules and best-ranker rule below were written into
  `src/phase2_baselines.py` before any Phase 2 number was computed.
- ClimRetrieve Phase 2 results were then computed during development (sandbox) to test the code. No grid,
  selection rule or best-ranker rule was changed afterwards; only the bug fixes listed next. One observation
  from that run is recorded instead of acted on: in setting R, RRF selected k = 200, the largest grid value,
  in both folds.
- **Corrections made after that development run** (bug fixes, not tuning; no grid or selection rule changed):
  (1) BM25 now returns only documents that contain at least one query term. Before, when fewer than 100
  documents matched, the rest of BM25's top-100 was filled with non-matching documents in file order, so a
  relevant document could count as a hit by luck (ClimRetrieve R: BM25 0.732 → 0.717). (2) In RRF, documents
  without any query term get no BM25 rank (contribution 0); before, they received one. (3) Ties at the top-k
  cut-off are broken by document index for every corpus size (before, arbitrarily on large corpora).
  (4) Duplicate comparisons are removed before the Holm correction. (5) BM25 terms use an exact vocabulary
  instead of 2^21 hash buckets, which could have merged rare terms on CQADupStack's large vocabulary
  (no change on ClimRetrieve: 3 of 632,631 postings were affected).
- No Phase 2 result on SciFact or CQADupStack had been seen.

## Methods (all unfiltered)

| Method | Definition | Grid (9 points each) |
|---|---|---|
| dense | exact cosine, cached bge-small-en-v1.5 embeddings | none (no parameters) |
| bm25 | Lucene BM25, see below | (k1, b) ∈ {0.9, 1.2, 1.5} × {0.4, 0.75, 1.0} |
| hybrid | z(dense) + w · z(bm25), z-scores over the candidate set | w ∈ {0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0} |
| rrf | 1/(k + r_dense) + 1/(k + r_bm25), 1-based ranks | k ∈ {1, 5, 10, 20, 40, 60, 80, 100, 200} |

bm25, hybrid and rrf each get 9 grid points; hybrid and rrf use the BM25 setting chosen on the same tune fold
(nested). dense has no parameters. Untuned references are also reported: **bm25_default**
(k1 = 0.9, b = 0.4, the Anserini default) and **rrf_default** (k = 60 on bm25_default).

### BM25
- Tokens: lowercase; sklearn's default token pattern (2+ word characters); sklearn's English stopword list;
  Snowball English stemming. No dataset-specific stopwords (the earlier filter-v2 BM25 used a ClimRetrieve
  stoplist; it is reported separately as a legacy row for continuity).
- Exact vocabulary (every distinct term gets its own posting list; no hashing, so no collisions).
- BM25 returns only documents with at least one query term (score > 0), as Lucene does; its list can be
  shorter than 100. Ties are broken by document index everywhere.
- idf = ln(1 + (N − df + 0.5) / (df + 0.5)); score = Σ over unique query terms of
  idf · tf · (k1 + 1) / (tf + k1 · (1 − b + b · dl / avgdl)). Corpus statistics come from the whole corpus.

### Candidate sets
- Corpora up to 20,000 documents, and every per-report or restricted universe: fusion over the whole universe.
- Larger corpora (CQADupStack, 457,199 posts): fusion over the union of the dense top-1,000 and BM25 top-1,000;
  scores on that pool are exact. A document outside one method's top-1,000 gets rank ∞ (RRF contribution 0).
- In RRF, a document without any query term is not in BM25's list (rank ∞). In hybrid, its BM25 score is 0.
- BEIR's ignore-identical-ids rule is applied (no effect in the data used, Phase 1).

## Evaluation
- Units: ClimRetrieve core questions (R: per-report queries; G_annotated / G_full: one unit per question);
  SciFact and CQADupStack: all test queries.
- Folds: ClimRetrieve uses the existing seed-42 question folds (`core_folds`); SciFact and CQADupStack use a
  seed-42 random split of queries into halves. 2-fold swap; every unit is held out once; results pooled.
- Selection: the grid point with the highest mean primary measure on the tune fold; ties go to the first
  grid point.
- Metrics on the top-100 ranking: capped Recall@50, Recall@10, Recall@50, nDCG@10 (gain = graded relevance for
  ClimRetrieve, 1 for binary datasets), MRR@10. Primary: capped Recall@50 for ClimRetrieve, nDCG@10 otherwise.
- Statistics: paired cluster bootstrap (2,000 resamples, seed 42) of held-out primary-measure differences;
  clusters are questions for ClimRetrieve, queries otherwise. Two-sided bootstrap p-values, Holm-corrected
  within each dataset over the comparisons {each method vs dense} ∪ {each other method vs the best}.

## Best unfiltered ranker (used by Phase 3)
Highest pooled held-out primary measure, rounded to 3 decimals; ties go to the simpler method
(dense < bm25 < rrf < hybrid). Phase 3 uses that dataset's best ranker, with its per-fold tuned parameters.

## Sanity check against published numbers (not a reproduction requirement)
Untuned dense and bm25_default nDCG@10 in BEIR's own setting:

| Dataset | Setting | Published BM25 | Published bge-small-en-v1.5 |
|---|---|---|---|
| SciFact | whole corpus, 300 test queries | 0.665 (BEIR paper, Thakur et al. 2021) | 0.713 (model card, MTEB SciFact) |
| CQADupStack | each forum searched separately, mean over 12 forums | 0.299 (BEIR paper; not re-verified) | 0.391 (model card, mean of the 12 MTEB CQADupStack forums) |

Differences are expected from tokenization (BEIR's BM25 runs on Elasticsearch/Lucene analyzers), BM25 statistics
(our CQADupStack index is merged across forums) and evaluation tooling. Large gaps (> 0.05) are investigated
before Phase 3.

## Smoke runs
`--smoke` runs exist only to test the pipeline: SciFact and CQADupStack use the Phase 1 smoke subsets, and the
fusion pool is reduced to 100 for corpora above 500 documents (so the pooled code path is exercised). Smoke
numbers are labelled as such and are never reported.

## Outputs
- `results/phase2_results.json`, `results/PHASE2_REPORT.md`, `results/phase2_checks.txt`.
- Held-out top-100 rankings per method and dataset in `data/cache/runs/` (not committed; regenerable), used by
  Phase 3.
