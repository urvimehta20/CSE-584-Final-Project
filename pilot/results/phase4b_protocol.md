# Phase 4B protocol: topics as a soft signal (RQ1 robustness)

Phases 3–4 used topics as a **hard filter** (documents outside the routed topics are removed). The
hybrid-filters kit (branch `hybrid-filters-kit`) also tested **soft** filters on ClimRetrieve: the topic adds a
bonus to each document's score and nothing is removed. This phase applies those soft filters to every dataset, on top
of the strongest ranker, to test whether topics help when used in the most favourable way.
**Commit this file before running Phase 4B on your machine.**

## What had been seen when this was written (2026-12-01)

- All results of Phases 1–5B, and the kit's ClimRetrieve results (soft routing on dense +0.028, n.s.;
  hybrid + topic bonus 0.828 vs hybrid 0.845).
- ClimRetrieve R was run in the sandbox to test the code. Seen: the dense replications reproduce the kit's published
  numbers exactly (soft routing 0.818, +0.028 [−0.005, +0.075]; feedback centroid 0.793, +0.004); the bonuses on top
  of hybrid change capped R@50 by +0.001 to +0.004, none significant. No rule was changed after that run.
- G_annotated, SciFact and CQADupStack were tested on fake data only.

## Variants

PROF[c, l] = cosine between document c and topic l, z-scored per topic over the whole corpus; p(l | q) =
softmax(query–topic cosine / T); z(·) = z-score over the candidates of the query (as in the Phase 2 fusion).

| Family | Variant | Score | Grid |
|---|---|---|---|
| primary (base = Phase 2 hybrid) | hybrid + topic bonus, described topics | hybrid + a · z(PROF · p(l\|q)) | a ∈ {0, 0.1, 0.2, 0.3, 0.5} × T ∈ {0.02, 0.05, 0.1} |
| | hybrid + topic bonus, k-means topics | same, with k-means centroids as topic vectors | same |
| | hybrid + feedback-centroid bonus (topic-free control) | hybrid + a · z(cos(c, mean of the hybrid top-m)) | a ∈ {0, 0.1, 0.2, 0.3, 0.5} × m ∈ {5, 10, 20} |
| secondary (base = dense; kit replication, kit grids) | soft topic routing (kit `soft_route`) | cos + α · PROF · p(l\|q) / 10 | T ∈ {0.01, 0.02, 0.05, 0.1, 0.2, 1.0} × α ∈ {0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 1.6} |
| | feedback centroid (kit `centroid_soft`) | cos + α · cos(c, mean of the cosine top-m) / 10 | m ∈ {5, 10, 20} × α ∈ {0.1, 0.2, 0.3, 0.5, 0.8} |

- Hybrid = Phase 2's z(dense) + w · z(BM25) with each fold's own BM25 (k1, b) and w; those are not re-tuned here.
  CQADupStack uses Phase 2's pooled candidates (dense ∪ BM25 top-1000).
- Described topics: ClimRetrieve = ESG taxonomy leaves (14), SciFact = the committed SciFact taxonomy leaves (14),
  CQADupStack = the 12 forum descriptions of Phase 4. k-means: flat k-means with the same k (Phase 3 rule;
  CQADupStack: 50,000-document sample, seed 42).
- The topic-free control separates "topics help" from "any re-ranking with a feedback signal helps".

## Tuning and tests

2-fold swap cross-fit with the Phase 2 folds. Each fold ranks every unit with its own parameters; for each variant
the setting with the best tune-fold mean is frozen (ties: first in grid order, so a = 0, plain hybrid, wins ties)
and scored on the held-out fold. Because a = 0 is in the primary grids, tuning can always fall back to hybrid.
Primary metric: capped R@50 (ClimRetrieve), nDCG@10 (SciFact, CQADupStack). Test: held-out variant − held-out base,
paired cluster bootstrap (2,000 resamples, seed 42), Holm over the 3 primary variants per dataset and separately over
the 2 secondary variants. A variant improves on its base if Holm p < 0.05 and the 95% CI lies above 0.
The best setting in hindsight (highest held-out mean over all units) is reported as an optimistic upper bound only.

## Expected directions (written before the results)

- No primary variant significantly improves on hybrid on any dataset (topic information comes from the same
  embeddings that hybrid already uses).
- The topic-free control does about as well as the topic bonuses.
- Soft topic routing may help the weaker dense ranker a little (as in the kit), but stays below hybrid.

## Checks (in `phase4b_checks.txt`)

Base hybrid and base dense equal the Phase 2 held-out values exactly; on ClimRetrieve R the two dense replications
reproduce the kit's published numbers; unit counts (R 123, G_annotated 16, SciFact 300, CQADupStack 13,145).

## Outputs

`results/PHASE4B_REPORT.md`, `results/phase4b_results.json`, `results/phase4b_checks.txt`; per-dataset results in
`data/cache/phase4b/` (not committed).
