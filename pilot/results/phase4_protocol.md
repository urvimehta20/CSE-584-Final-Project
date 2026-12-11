# Phase 4 protocol: label quality (RQ1)

Implements the RQ1 label items of PLAN.md: human vs automatic labels, controlled label noise, cross-model
complementarity (2×2) and failure attribution. **Commit this file and `results/cqadupstack_forum_descriptions.json`
before running Phase 4 on your machine.**

## What had been seen when this was written (2026-11-29)

- The rules below were written into `src/phase4_labels.py` and `src/phase4_cqa.py` before any Phase 4 number on
  CQADupStack, SciFact or the second embedding model existed. Those paths were tested on fake data only.
- ClimRetrieve R and G_annotated label noise and attribution were computed during development (sandbox) to test
  the code. Seen:
  clean labels reproduce the Phase 3 held-out values exactly; quality falls as noise grows for taxonomy leaves
  and k-means; most removed relevant documents fall in the *routing* category. No rule was changed after that run.
- The cross-model code was tested on ClimRetrieve R and G_annotated with a synthetic stand-in for model B (a rotated, perturbed
  copy of bge-small). No e5-small number has been seen.
- The CQADupStack forum descriptions were written from the forum names and the sites' public topics, without
  reading corpus text.
- ClimRetrieve human labels (`data/question_topics.csv`, chunk annotations in `results/label_sample.csv`) are not
  filled in, so ClimRetrieve has no human-vs-automatic comparison. CQADupStack forums are the human reference.

## Ranker

Phase 2 hybrid, the best unfiltered ranker on every dataset. Each unit is ranked once, with the parameters of the
fold in which it is held out. Phase 4 makes no choices on tune folds (every configuration is reported), so no
tune-fold ranking is needed. A filter keeps a subset of that ranking and never re-ranks it.
CQADupStack is pooled exactly as in Phase 2 (union of the dense and BM25 top-1000). Documents outside the pool
count as ranked below it, so a kept list can be shorter than 10. The share of such queries is reported. The
cross-model 2×2 uses dense rankers (below).

## 1. Human vs automatic labels (CQADupStack, all 13,145 queries)

| Labels | Rule |
|---|---|
| human | the forum a post belongs to |
| auto_desc | forum whose description (`results/cqadupstack_forum_descriptions.json`, bge-small, embedded like a document) has the highest cosine with the document |
| kmeans | flat k-means, k = 12, on a 50,000-document random sample (seed 42), n_init = 10; every document assigned to the centroid with the highest cosine |

Routing: topics ordered by cosine between the query and each topic's centroid (mean embedding of its documents,
under that labelling). For human labels this is the *predicted forum*, the realistic router. **True routing**
(human labels only) puts the query's own forum first, then the centroid order. Because every relevant post is in
the query's forum, true routing keeps every relevant document by construction; it is an oracle-like upper bound,
not a realistic system. Targets 10/25/50/75% of the corpus: add whole topics in routing order until the kept share
first reaches the target.

References at each condition's achieved share, 20 seeds: *random* (each pooled document kept independently with
probability equal to the achieved share) and *oracle* (every relevant document kept, the rest at the matching
probability).

Contrasts (paired, per target): routing cost = human|true − human|centroid; label cost = human|centroid −
auto_desc|centroid and human|centroid − kmeans|centroid. Holm over the 12 contrasts.
Also reported: description-label accuracy against forums (overall and per forum), k-means purity and NMI against
forums, and how often the predicted forum is the true forum.

## 2. Controlled label noise

- **CQADupStack (human labels):** a p share of documents moves to a uniformly random other forum, p = 0.1, 0.2, 0.3,
  3 seeds. Centroids and topic sizes are recomputed from the noisy labels. True and centroid routing; targets
  10/25/50%. Compared with clean human labels and the same routing.
- **ClimRetrieve R, G_annotated and SciFact:** a p share of documents gets a uniformly random set of taxonomy
  leaves (or k-means clusters) of the same size, p = 0.1, 0.2, 0.3, 20 seeds; p = 1 (every document) is reported
  as a fully random anchor, not tested. Routing is unchanged (query vs node embeddings). Filters: taxonomy leaves,
  taxonomy top level (derived from the noisy leaves) and flat k-means; targets 10/25/50/75%. Values are averaged
  over seeds per unit, then compared with clean labels (paired cluster bootstrap; Holm over all p > 0 tests in a
  dataset).
- Noise can change the achieved selectivity, most at the coarse top level, where random leaves spread documents
  over more top nodes. Achieved selectivity is reported with every result.

## 3. Cross-model complementarity (ClimRetrieve R, G_annotated, SciFact)

Models: A = bge-small-en-v1.5 (all earlier phases), B = e5-small-v2 ("query: " / "passage: " prefixes; taxonomy
descriptions embedded as passages). Rankers: dense A and dense B (exact cosine, no parameters, all units; hybrid is
not used here because its BM25 half is shared by both models and would dilute the model effect). Labels from
model X: taxonomy memberships (same rule: τ = median of `choose_taus` on model X's similarities) or flat k-means
on model X's document embeddings (calibrated to the model-X taxonomy's mean leaves per document), with query
routing by model X. Filters: taxonomy leaves and flat k-means; targets 25% and 50%. 6 cells per filter and target:
ranker {A, B} × {no filter, labels A, labels B}. The kept set depends only on the labels, so both rankers see the
same kept documents.

Test: difference-in-differences per unit, ½[(F(B labels | A ranker) − F(A | A)) + (F(A | B) − F(B | B))], i.e.
filtering with the *other* model's labels minus filtering with the ranker's own labels, averaged over the two
rankers (the unfiltered term cancels). Paired cluster bootstrap, two-sided; Holm over the 4 tests per dataset.
Also reported: label agreement between the models (mean per-document Jaccard of taxonomy leaf sets; top-1 leaf
agreement).

## 4. Failure attribution (ClimRetrieve R, G_annotated, SciFact; CQADupStack clean conditions)

For every relevant document (inside the unit's universe) that a matched filter removes:

| Category | Rule |
|---|---|
| routing | oracle routing with the same labels and budget keeps it (oracle routing orders nodes by how many of the unit's relevant documents they hold, ties by query cosine, and adds them until the same target is reached) |
| label | oracle routing also removes it, and none of its nodes holds another relevant document of the unit |
| dispersion | oracle routing also removes it, but one of its nodes holds other relevant documents: the evidence spans more nodes than the budget allows (multi-topic question) |

Shares are of the unit's relevant documents, averaged over units, for all removed relevant documents and for the
*harmful* ones (in the unfiltered top 50). The three categories always sum to the removed share. A unit with one
relevant document can only have routing losses (oracle routing always takes its node first), so SciFact and
CQADupStack, where most queries have one or two relevant documents, lean towards routing by construction.

## Expected directions (written before the results)

- Routing cost ≥ 0 and label costs ≥ 0 on CQADupStack (true ≥ predicted forum; human ≥ automatic labels).
- Quality falls monotonically with noise; the fall is smaller at larger targets. On CQADupStack with true routing at
  the smallest target, the share of relevant documents kept falls roughly to 1 − p.
- Cross-model: difference-in-differences > 0 (labels from a different model help more, as PLAN.md hypothesises).
  Tested two-sided.
- Attribution: no direction pre-registered beyond the construction note above.

## Statistics

Viability, ratio CIs and bootstrap as in Phase 3 (filtered / unfiltered ≥ 0.98, also 0.95 and 1.00; paired cluster
bootstrap, 2,000 resamples, seed 42). Clusters: ClimRetrieve questions, SciFact and CQADupStack queries.

## Checks (in `phase4_checks.txt`)

Unfiltered = Phase 2 held-out hybrid (CQADupStack, ClimRetrieve, SciFact); dense A unfiltered = Phase 2 held-out
dense; clean-label noise rows = Phase 3 held-out values (when Phase 3 results are present); true forum routing keeps
every relevant document; oracle reference ≥ unfiltered; attribution categories sum to the removed share; every
filter reaches its target; unit counts.

## Smoke runs

`--smoke` uses the Phase 2 smoke results and Phase 1 smoke subsets; numbers are labelled and never reported.

## Outputs

`results/PHASE4_REPORT.md`, `results/phase4_results.json`, `results/phase4_checks.txt`; per-dataset results and
per-unit values in `data/cache/phase4/` (not committed).
