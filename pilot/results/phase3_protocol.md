# Phase 3 protocol: topic filters at matched selectivity (RQ1)

Implements pre-registration addendum v2 §3, §4 and §6 for RQ1. **Commit this file alone, before running Phase 3.**

## What had been seen when this was written (2026-11-29)

- The rules below were written into `src/phase3_filters.py` before any Phase 3 number was computed.
- ClimRetrieve Phase 3 results were then computed during development (sandbox) to test the code.
  **A bug found in that run was fixed:** the function mapping a filter's kept documents onto positions in the
  ranked list used the inverse mapping, so filters kept the wrong documents (relevant-document retention came out
  below random pruning). It was found because that result contradicted the earlier follow-up report, and the fix
  is verified against a direct set computation on 300 random cases (`tests/test_phase3.py`).
  **A second issue was fixed on review:** choices on a tune fold (best filter, tuned τ and λ) were made on tune
  units ranked with the *other* fold's hybrid parameters, which had been tuned on this fold's test units, so test
  information could influence the choice. Now every fold ranks all units with its own parameters (see "Ranking").
  Each filter's held-out values were unchanged by this fix; only the choices changed. No rule about which filters,
  targets, references or decisions was changed. Development results after both fixes (capped Recall@50, best
  filter chosen on the tune fold, held out, vs unfiltered hybrid): R 0.819 vs 0.844 (before the second fix:
  0.842), G_annotated 0.333 vs 0.343 (0.343), G_full 0.128 vs 0.138 (0.129).
- No Phase 3 result on SciFact had been seen. The SciFact taxonomy was committed before this protocol
  (`results/scifact_taxonomy.json`).

## Datasets and units

ClimRetrieve R (per-report queries, core questions), G_annotated (main corpus-wide), G_full (secondary); SciFact
(300 test queries). CQADupStack forum experiments are Phase 4. Units, folds and clusters as in Phase 2.

## Ranking: filters remove, never re-rank

Units are ranked by hybrid, the best unfiltered method of Phase 2 on every dataset, over their whole universe. A
filter keeps a subset of that list in the same order and never re-ranks it, so every difference from unfiltered
hybrid comes from which documents the filter removes. Each fold f has its own ranking of **all** units, with fold
f's k1, b and w (tuned on fold f's tune units in Phase 2). Held-out values come from fold f's ranking of its test
units; every choice made on fold f (best filter, tuned τ and λ) uses only fold f's ranking of its tune units, so
no test unit influences any choice. The unfiltered list reproduces Phase 2's held-out hybrid exactly (checked whenever Phase 2 ranked the
whole universe, which is the case for every full run; smoke runs use pooled fusion in Phase 2 and are not compared).

## Topic structures

| Structure | Nodes | Document membership |
|---|---|---|
| Taxonomy (ESG for ClimRetrieve; LLM-proposed for SciFact) | 3 top nodes, 14 leaves; parents inherit children | Existing rule: cosine(document, leaf description) ≥ τ, plus the top-1 leaf. τ = the **median** of the three `choose_taus` values (p50 of each document's second-highest leaf cosine), computed as in `run_followup.py` |
| Flat k-means | k = number of taxonomy leaves (14) | Same rule against cluster centroids; τ calibrated so mean memberships per document equal the taxonomy's |
| Hierarchical k-means | 3 top clusters; each split into sub-clusters in proportion to its size (at least 2), 14 leaves in total; tops inherit leaves | Same rule and calibration as flat |

k-means: scikit-learn KMeans on the L2-normalised bge-small document embeddings, n_init = 10, random_state = 42;
centroids normalised for cosine. Queries are routed by cosine between the query embedding and node embeddings
(taxonomy: embedded descriptions, no prefix, as for ESG; k-means: centroids).

## Filters

- **Matched (5 filters × 4 targets):** `tax_leaf`, `tax_pillar` (taxonomy top level), `km_flat`,
  `km_hier_leaf`, `km_hier_top`, at targets 10%, 25%, 50%, 75% of each unit's universe. Rule (pre-registration
  §6): rank the nodes by query score and add them until the kept share first reaches the target; the achieved
  selectivity, which can exceed the target, is recorded.
- **Tuned, for continuity with filter v2:** `tax_tuned_leaf` (top-λ leaves, λ ∈ {1, 2, 3}) and
  `tax_tuned_pillar` (top-λ top nodes, λ ∈ {1, 2}), with τ among the three `choose_taus` values; (τ, λ) chosen on
  the tune fold by the primary measure (mean rounded to 10 decimals, ties to the first grid point).
- **References, at exactly the filter's kept count per unit, 100 seeds each:** *random* (uniform sample of the
  universe) and *oracle* (all relevant documents, then uniform fill; if a filter keeps fewer documents than there
  are relevant ones, the oracle keeps all relevant documents and its achieved selectivity is reported). They are
  references, not guaranteed floor and ceiling. Seeds depend on the fold, unit and kept count. Random at the exact target is also reported for curves.

## Measures

Primary: capped Recall@50 (ClimRetrieve), nDCG@10 (SciFact); secondary metrics as in Phase 2, computed on the
filtered list. Diagnostics: achieved selectivity; **relevant kept** (share of relevant documents the filter keeps);
**harmful misses** (share of relevant documents that the unfiltered ranking had in its top 50 and the filter
removed).

## Statistics and decisions

- **Viability** (pre-registration §3): ratio of mean primary measure, filtered / unfiltered, ≥ 0.98; also
  reported at 0.95 and 1.00, with a paired cluster-bootstrap 95% CI of the ratio (2,000 resamples, seed 42).
- **Primary contrast** (pre-registration §4): on each tune fold, the matched configuration (20 candidates) with
  the highest mean primary measure (ties to the first in method, then target order); held-out results pooled;
  compared with unfiltered hybrid: difference, ratio, CIs, two-sided bootstrap p. No multiplicity correction
  (single pre-registered contrast).
- **Secondary:** every filter configuration vs unfiltered and vs its random reference; Holm correction within each
  dataset, separately for the two families.
- **Legacy check:** filter v2's B_leaf, with dense ranking and its tuned (τ, λ), must reproduce −0.028 vs dense
  on ClimRetrieve R (within 0.0015).

## Smoke runs

`--smoke` uses the Phase 2 smoke results and the Phase 1 smoke subsets; numbers are labelled and never reported.

## Outputs

`results/phase3_results.json`, `results/PHASE3_REPORT.md`, `results/phase3_curves.csv`,
`results/phase3_checks.txt`; per-unit values in `data/cache/phase3/` (not committed).
