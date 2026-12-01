# Phase 5B protocol: recall–token frontier and lifecycle costs (RQ2, part B)

Implements the RQ2 items "recall–token frontier" and the ClimRetrieve / SciFact lifecycle costs of PLAN.md.
**Commit this file before running Phase 5B on your machine.**

## What had been seen when this was written (2026-11-29)

- All Phase 3 and Phase 4 results, and Phase 5A.
- The code was tested on ClimRetrieve R and G_annotated in the sandbox with a stand-in tokenizer (whitespace words,
  because the sandbox cannot download tiktoken's encodings). No token count from the real tokenizer has been seen;
  the stand-in run showed that filters reach 80% recall for fewer units than unfiltered and change recall at a 4k
  budget by a few points either way.

## Rankings

Unfiltered = Phase 2 hybrid, each unit with its held-out fold's parameters (as in Phases 3–4). Filtered = the same
ranking restricted to the chunks kept by each Phase 3 matched filter (taxonomy leaves, taxonomy top level, k-means
flat, k-means hierarchical leaves, k-means hierarchical top) at targets 10 / 25 / 50 / 75%; no re-ranking. The
filtered rankings must reproduce the Phase 3 held-out values exactly (check).

## Token costs

Same rule as the original project's experiment 2 (`src/followup_common.py`): tiktoken `o200k_base` (or
`cl100k_base` if that is unavailable), cost of a chunk = token length of its text + 8 tokens of per-chunk overhead.
A prompt is the ranking read top-down.

| Measure | Rule |
|---|---|
| tokens to r% recall | prompt tokens up to and including the chunk at which r% of the unit's relevant chunks have been read, r = 50 / 80 / 100%; unreachable if the ranking never gets there (a filter removed too many relevant chunks) |
| recall within B tokens | share of relevant chunks among the chunks whose cumulative cost fits in B = 500 / 1k / 2k / 4k / 8k tokens |

Relevant chunks and their denominators are those of Phase 2 (ClimRetrieve gold threshold 2; SciFact qrels).

**Primary:** recall within 4,000 tokens, filtered − unfiltered, paired cluster bootstrap (2,000 resamples), Holm over
the 20 filter configurations of a dataset. **Secondary:** share of units reaching 80% recall (paired difference);
median tokens to 80% recall (unreachable counts as infinite, so the median is "unreachable" when half or more units
cannot reach 80%); relative token saving to 80% among units that reach it both unfiltered and filtered (conditional on
reaching, so it favours aggressive filters and is always read next to the reach share).

## Lifecycle costs (ClimRetrieve R, G_annotated, SciFact)

CPU seconds to count the corpus's tokens, to compute taxonomy labels for the corpus (τ choice and assignment) and
for a random 1% of chunks, to fit k-means and label the corpus, and to label a 1% update with k-means; milliseconds
per query to route (taxonomy leaves at 50%) and to score dense similarities over the whole universe vs over the kept
chunks. These corpora are small, so these costs are reported to complete the lifecycle picture, not tested.

## Expected directions (written before the results)

- Aggressive filters (10–25%) lower the share of units that can reach 80% recall, most on ClimRetrieve G_annotated
  and SciFact; at 75% the reach share is close to unfiltered.
- Recall within 4k tokens changes little (within a few points) for most filters, because hybrid ranking already puts
  most retrievable evidence early; no filter is expected to raise it significantly.
- Among units that reach 80% both ways, filters save a modest share of tokens (single-digit to low double-digit
  percent), growing as the filter keeps less.
- Labelling and routing costs are negligible next to embedding the corpus.

## Checks (in `phase5b_checks.txt`)

Unfiltered = Phase 2 held-out hybrid; filtered rankings = Phase 3 held-out values; vectorized token curves = the
original project's functions on a spot sample (exact); recall never falls as the budget grows; unit counts (R 123,
G_annotated 16, SciFact 300).

## Outputs

`results/PHASE5B_REPORT.md`, `results/phase5b_results.json`, `results/phase5b_checks.txt`; per-dataset results in
`data/cache/phase5b/` (not committed).
