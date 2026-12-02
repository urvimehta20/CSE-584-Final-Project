# Pre-registration addendum v2: baseline evaluation (RQ1 and RQ2)

Written on 2026-11-28, **before any Phase 2–5 result** (baselines on new datasets, matched-selectivity sweeps,
label experiments, cross-model runs, ANN/scale runs). This file does not edit `preregistration.md` or
`preregistration_addendum.md`; their rules still govern the follow-up study they were written for.

## What had already been seen when this was written

Disclosed so readers can judge how much these choices could have been shaped by results:

- Everything in `REPORT.md` (follow-up study) and `FILTER_V2_REPORT.md` (filter v2 variants).
- A quick check on ClimRetrieve with the existing harness and folds (capped Recall@50, pooled held-out):
  dense A 0.790 (R) / 0.103 (G-full); BM25 untuned 0.749 / 0.158; RRF dense+BM25 (k tuned) 0.817 / 0.153;
  hybrid_lex 0.845 / 0.146.
- Dense A and BM25 with the corpus restricted to reports annotated for each question (G-annotated):
  0.238 and 0.265.
- No result on SciFact, CQADupStack or arXiv. No matched-selectivity, label-noise, k-means, cross-model,
  ANN, update or break-even result on any dataset.

## 1. Datasets and their roles

| Dataset | RQ1 | RQ2 |
|---|---|---|
| ClimRetrieve | Primary domain experiment | Lifecycle costs, token savings |
| SciFact (BEIR, test split) | Cross-domain validation | Token savings, latency |
| CQADupStack (BEIR, 12 forums merged into one corpus) | Label accuracy, controlled label corruption | Optional |
| arXiv (Iff et al. 2025) | Not used (no relevance judgments) | ANN efficiency and scalability |

ClimRetrieve settings:
- **R**: per-report queries, universe = that report's chunks (unchanged from the follow-up study).
- **G-annotated (main corpus-wide setting)**: one unit per question, universe = chunks of every report that has
  a query for that question.
- **G-full (secondary)**: universe = all 8,464 chunks. Most chunks are unjudged for any question; recall is a
  lower bound and token costs are an upper bound.

## 2. Quality measures

| Dataset | Primary quality measure |
|---|---|
| ClimRetrieve | Capped Recall@50 (gold = relevance ≥ 2), macro over questions in G, over queries in R |
| SciFact | nDCG@10 (binary qrels) |
| CQADupStack | nDCG@10 (binary qrels) |
| arXiv | Neighbor retention: share of exact unfiltered top-10 still returned. A proxy, not evidence recall |

Secondary (reported, never used for viability): Recall@10, Recall@50, nDCG@10 where not primary, MRR@10,
gold retention, pruning-induced misses (and their rank under the unfiltered ranker), prompt tokens to reach
recall 0.8.

## 3. Quality requirement (viability)

A filtered configuration is **viable** on a dataset × workload × selectivity cell if its primary measure is
**≥ 98% of the primary measure of the unfiltered configuration that uses the same ranker** (point estimate of
the ratio). The paired cluster-bootstrap 95% CI of that ratio is reported alongside.

- 98% is a design choice, not an established standard. Break-even and viability tables are also reported at
  **95% and 100%**.
- arXiv uses neighbor retention at **0.90 and 0.95** as its two operating points. These are a separate, named
  proxy measure and are never compared with the 98% evidence threshold.
- Configurations that are not viable are reported as RQ1 findings; RQ2 cost analysis uses viable ones only.

## 4. Primary contrast

**Best filtered configuration vs the unfiltered configuration with the same ranker, at matched selectivity**,
on each dataset's primary measure. "Best" is chosen on the tuning fold only (nested selection, as AUTO in
filter v2). The ranker is the best unfiltered method from Phase 2 on that dataset; dense-only results are
reported for continuity with earlier reports.

All other method comparisons are secondary and use **Holm correction** across the comparisons in a table.

## 5. Protocol carried over

- 2-fold swap cross-fit over questions (ClimRetrieve) or queries (other datasets), seed 42. Tune on one fold,
  score on the other, pool held-out results.
- Paired cluster bootstrap, 2,000 resamples. Clusters are questions for ClimRetrieve, queries elsewhere.
- Every baseline gets a comparable tuning budget on the same folds (BM25 k1 and b, RRF k, fusion weight).
- Random reference uses seeds 0–99; the same seeds are used for every method that involves random choice.
- Published BEIR numbers are a sanity check for baselines, not a reproduction requirement unless the
  configuration is identical.
- BEIR convention (ignore identical ids): a document whose id equals the query id is never retrieved. Applied
  to CQADupStack as a safeguard; the number of such ids is reported for every dataset (Phase 1 found 0 for both
  SciFact and CQADupStack, so the rule does not change any result).

## 6. Matched selectivity

Target selectivities: 10%, 25%, 50%, 75%, 100% of each query's universe. Rule: rank topic nodes or clusters by
query score and add them until the candidate set first reaches the target. Achieved selectivity is recorded.
Random reference: uniform sample of the universe at the achieved selectivity of the method it is compared to.
Optimistic (oracle) reference: all gold plus random fill to the same selectivity. Neither is a guaranteed
floor or ceiling; they are references.

## 7. Known biases, stated in advance

- **CQADupStack**: relevant (duplicate) posts are always in the query's own forum, so filtering by the query's
  true forum cannot lose evidence. Queries are therefore routed by a **predicted** forum, using the same router
  as automatic labels. Forum membership is reference metadata, not perfect semantic ground truth.
- **ClimRetrieve G-full**: unjudged chunks (see §1).
- **arXiv**: no relevance judgments; quality is the neighbor-retention proxy.
- **NQ-style training overlap** does not apply (NQ is not used), but dense models may have seen BEIR-adjacent
  data; noted when comparing dense and BM25.

## 8. SciFact topic hierarchy (fixed now, built in Phase 3)

1. Draw 200 abstracts uniformly at random from the SciFact corpus (seed 42). No queries or qrels are used.
2. An LLM proposes **3 top-level fields and 12–15 subfields**, each with a name and a one-sentence description.
   The prompt and the raw output are committed.
3. Node descriptions are embedded the same way as the ESG taxonomy nodes.
4. Assignment uses the existing rule: cosine ≥ τ plus forced top-1 leaf; parents inherit children. τ values
   come from `choose_taus` (p25/p50/p75 of each document's second-highest leaf cosine), computed on corpus
   statistics only.
5. The taxonomy file is committed before any SciFact filtering result is computed.
6. If no LLM is available, SciFact uses hierarchical k-means only, and the report says so.

## 9. Expected directions (conditional analysis)

| Condition | Expected effect on filtering benefit (filtered − unfiltered, same ranker) |
|---|---|
| Lexical overlap between query and gold | Lower benefit when overlap is high (BM25/hybrid already finds the evidence) |
| Semantic similarity of query and gold | Lower benefit when similarity is high (dense already ranks gold high) |
| Query specificity (low routing entropy) | Higher benefit for specific queries |
| Evidence dispersion (# topics among gold) | Lower benefit, more pruning-induced misses, when gold spans many topics |
| Topic separability (silhouette) | Higher benefit when topics are well separated |
| Label quality (agreement with reference labels) | Higher benefit, fewer misses, with better labels |
| Label corruption rate (CQADupStack) | Recall falls monotonically as corruption rises from 0% |
| Labeler ≠ ranker (cross-model 2×2) | Filtering helps more when labeling and ranking models differ |
| Corpus size (arXiv subsets) | Latency saving grows with corpus size |

## 10. RQ2 cost accounting

- Build, update and per-query costs in **compute-seconds** on the stated hardware. Storage in bytes, reported
  separately as a constraint relative to the base vector index.
- Update workload: add 1% of the corpus; time re-labeling, re-clustering and index updates.
- Break-even: Q* = (extra build cost + number of updates × per-update cost) / per-query saving, for viable
  configurations only, under narrow, mixed and broad query mixes.
