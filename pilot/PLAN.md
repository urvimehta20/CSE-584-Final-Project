<<<<<<< HEAD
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
=======
# Baseline Evaluation Plan (final)

Project: When is hierarchy-guided vector retrieval worthwhile? (CSE 584)
Code base: `pilot/` on branch `filter-v2-hybrid` (harness: `src/fv2.py`, `src/run_followup.py`, `src/followup_common.py`).
Keep the existing protocol: 2-fold swap cross-fit over questions (seed 42), tune on one fold / score on the other,
paired cluster bootstrap (2,000 resamples, resample questions for ClimRetrieve).

## Findings that motivated this plan (reproduced 2026-11-28 with the existing harness)

Capped Recall@50, pooled held-out, same folds and tuning rule:

| method | R (per-report) | G (whole corpus) |
|---|---|---|
| A: dense cosine (bge-small) | 0.790 | 0.103 |
| BM25 alone (untuned, k1=1.2, b=0.75) | 0.749 | 0.158 |
| RRF dense + BM25 (k tuned) | 0.817 | 0.153 |
| hybrid_lex (z(cos) + w*z(BM25)) | 0.845 | 0.146 |

- In G, plain BM25 beats both A and hybrid_lex. hybrid_lex is standard score fusion, not a filter.
- Restricting G to reports annotated for each question: A 0.103 -> 0.238, BM25 0.158 -> 0.265.
  About half of A's corpus-wide loss is unjudged / other-company text.
- From REPORT.md: B_pillar miss rate 0.018 at selectivity 0.69 (random pruning would lose ~0.31),
  yet zero change in Recall@50: the filter removes gold the ranker already ranks low.

## Structure

Shared foundation -> RQ1 (reliability) -> viability check -> RQ2 (cost).
Viability is judged per dataset x workload x selectivity. Configurations that fail are reported as RQ1 findings.

## Datasets

| Dataset | RQ1 | RQ2 | Topic structure | Quality measure |
|---|---|---|---|---|
| ClimRetrieve | Primary domain experiment | Lifecycle costs, token savings | ESG taxonomy (3 pillars -> 14 leaves) | Capped Recall@50 (graded 0-3, gold >= 2) |
| SciFact (BEIR) | Cross-domain validation | Token savings, latency | Generated taxonomy + k-means (document the rule before building) | nDCG@10 |
| CQADupStack (BEIR, 12 forums merged into one corpus) | Label accuracy, controlled corruption | Optional | Forum = reference metadata | nDCG@10 |
| arXiv (Iff et al. 2025, FANNS) | Not applicable (no relevance judgments) | ANN efficiency, scalability | arXiv categories | Neighbor retention vs exact unfiltered top-k (proxy) |

Notes:
- ClimRetrieve G: main universe = chunks of reports annotated for the question; full 8,464-chunk G is secondary.
- CQADupStack: duplicates always share the query's forum, so the true-forum filter is oracle-like by construction.
  Route queries with a predicted forum (same router as automatic labels). State this bias in the report.
- arXiv: check whether the release includes text and queries or only stella embeddings; if only embeddings, use them as-is.

## Quality requirements (pre-register before new results)

- Evidence quality (ClimRetrieve, SciFact, CQADupStack): configuration keeps >= 98% of the primary metric of the
  unfiltered configuration using the same ranker. 98% is a design choice; report break-even at 95 / 98 / 100%.
- arXiv: neighbor retention at 0.90 and 0.95 (separate, named proxy measure; not evidence recall).
- Primary contrast: best filtered vs unfiltered, same ranker, matched selectivity. Holm correction on secondary comparisons.
- Write the expected direction for each conditional-analysis factor.

## Checklist (18 items)

### Shared foundation
- [ ] Pre-registration addendum and quality requirements (commit before running)
- [ ] Standard BEIR-format loader (convert ClimRetrieve) + embedding cache keyed by dataset and model
- [ ] Baselines: dense, BM25 (real index: bm25s or Pyserini; tune k1, b), hybrid score fusion, RRF (tune k); equal tuning budget
- [ ] Baseline validation: published BEIR SciFact BM25 / dense nDCG@10 as a sanity check (not exact reproduction unless configs identical)

### RQ1: reliability
- [ ] Matched-selectivity sweep (10/25/50/75/100%, per query) with random reference (seeded, same seeds across methods) and optimistic oracle reference (all gold + random fill)
- [ ] Human-reference labels vs automatic labels (CQADupStack forums; ClimRetrieve E_human if finished)
- [ ] Controlled label noise on CQADupStack: 0% control, 10/20/30% corruption, multiple seeds
- [ ] Taxonomy vs flat k-means vs hierarchical k-means (3 -> 14), soft membership matched to taxonomy's mean topics per chunk
- [ ] Cross-model complementarity: 2 rankers x {no filter, labels from model A, labels from model B} = 6 cells; test = difference-in-differences (does filtering help more when labeler != ranker?). ClimRetrieve + SciFact at 25% and 50%
- [ ] Failure attribution: wrong routing vs wrong chunk label vs multi-topic question (use oracle routing)
- [ ] Conditional analysis (optional): lexical overlap, semantic similarity, query specificity (routing entropy), evidence dispersion (# topics among gold), topic separability (silhouette), label quality

Matching rule for selectivity: rank topic nodes / clusters by query score, add until the target is reached; record achieved selectivity.

### RQ2: cost-effectiveness
- [ ] Cost instrumentation: labeling time, hierarchy build time, storage bytes, routing overhead per query
- [ ] Scale + ANN on arXiv subsets (100K, 1M): exact, HNSW, IVF-Flat, routing + ANN; latency at neighbor retention 0.90 / 0.95. Keep true neighbors and near-duplicate distractors in every subset
- [ ] Recall-token frontier: prompt tokens to reach 80% recall (ClimRetrieve, SciFact)
- [ ] Incremental update workload (mandatory): add 1% of corpus; time re-labeling, re-clustering, index update
- [ ] Break-even and Pareto: Q* = (build + updates x per-update cost) / per-query saving, in compute-seconds; storage reported separately as a constraint; narrow / mixed / broad query mixes; only viable configs
- [ ] Filtered HNSW pre- vs post-filter (optional)
- [ ] Full 2.7M arXiv (optional)

## Order of work
1. Foundation (all four items) + cost instrumentation
2. RQ1: selectivity sweep, human vs automatic labels, label noise, taxonomy vs k-means, cross-model 2x2
3. RQ1 failure attribution + RQ2 scale, tokens, updates, break-even
4. Optional items, figures, report

Cut first: full arXiv, filtered HNSW variants, conditional regression, hierarchical k-means on arXiv, reranker.
Never cut: foundation, RQ1 sweep / labels / noise / k-means / 2x2, RQ2 instrumentation / scale / updates / break-even.

## Conventions
- Every new variant plugs into `fv2.py`-style `(ranked_indices, candidate_count)` functions and `score_units`.
- Every reported number is generated from a results JSON by a report script (as in REPORT.md / FILTER_V2_REPORT.md).
- Commit pre-registration changes before the results they govern.

## Phase status
| Phase | Scope | Status |
|---|---|---|
| 1 | Pre-registration v2, unified loader, embedding cache, checks | **Done 2026-11-28.** Full local run (Windows, RTX 3050, 8 GB RAM): 0 FAIL. ClimRetrieve A 0.790 / 0.103 / 0.238, B_leaf − A −0.028; SciFact 5,183 docs / 300 queries; CQADupStack 457,199 docs / 13,145 queries, 12 forums. Sanity dense Recall@10: SciFact 0.830, CQADupStack 0.489 (2,000-query sample) |
| 2 | Baselines: BM25 index, dense, hybrid, RRF, equal tuning, BEIR sanity check | **Done 2026-11-29** (full run 0 FAIL; hybrid best everywhere; BEIR sanity within 0.02). Bundle delivered 2026-11-28. Protocol: results/phase2_protocol.md. ClimRetrieve computed in the sandbox during development (dense 0.790 / 0.238 / 0.103 reproduced; best = hybrid in all three settings); four bug fixes made after that run are listed in the protocol. SciFact / CQADupStack tested on fake data only; first real run is local |
| 3 | RQ1 matched-selectivity sweep, references, taxonomy vs k-means (incl. current B_leaf / B_pillar / D_matched on the best Phase 2 ranker) | **Done 2026-11-29** (full run 0 FAIL). Primary contrast: R 0.819 vs 0.844, G_annotated 0.333 vs 0.343, G_full 0.128 vs 0.138 (none viable at 98%); SciFact 0.733 vs 0.735 (ratio 0.997, CI [0.993, 1.000], viable). Filters beat random everywhere except G_full; k-means matches or beats the taxonomy. Figure: results/figures/phase3_frontier.png |
| 4 | RQ1 labels: human vs automatic, label noise, cross-model 2×2, failure attribution | **Done 2026-11-29** (full run 0 FAIL). CQADupStack: true-forum routing 1.017 of unfiltered at 10% (oracle-like), predicted forum 0.880; routing cost +0.054 nDCG, label cost about 0 (automatic labels slightly better at 10%). Noise lowers quality monotonically (relevant kept ≈ 1 − p with true routing). Cross-model DiD not supported (1/12 significant, a label-quality effect). Attribution: routing dominates; dispersion large on G_annotated |
| 4B | RQ1 robustness: topics as a soft signal (hybrid-filters kit soft filters) on all datasets | Bundle delivered 2026-12-01. Protocol: results/phase4b_protocol.md. ClimRetrieve R run in the sandbox (dense replications reproduce the kit exactly); other datasets tested on fake data |
| 5 | RQ2: cost instrumentation, arXiv, ANN, updates, break-even | **5A done 2026-11-29** (0 FAIL): HNSW dominates (retention 0.95 at 1.5 ms arXiv / 0.34 ms CQADupStack vs exact 148 / 58 ms); routed exact pays back against exact within ~10-350 queries but never against HNSW / IVF; routed HNSW is cheaper to build (−57% arXiv k-means, −30% CQADupStack) but slower per query. 5A warm-up re-run and 5B done 2026-12-01 (0 FAIL): no filter raises recall within 4k prompt tokens; aggressive filters make 80% recall unreachable for many questions |
| 6 | Final report | Not started |

## Decisions log
- 2026-11-28: SciFact taxonomy rule fixed in preregistration_addendum_v2.md §8 (LLM proposes 3 fields / 12–15 subfields from 200 random abstracts; existing cosine assignment rule).
- 2026-11-28: ClimRetrieve G question ids are `cq_NN` in sorted question-text order (matches question_texts.json).
- 2026-11-28: CQADupStack ids are `<forum>/<original id>`; doc text = title + ". " + body.
- 2026-11-28: Windows support: run_phase1.py runner (cross-platform), explicit UTF-8 file I/O, atomic BEIR downloads.
- 2026-11-28: CQADupStack applies BEIR's ignore-identical-ids rule as a safeguard (Phase 1 full run: 0 query ids occur as doc ids, so it has no effect). Phase 2+ rankers still call `RetrievalDataset.mask_excluded`.
- 2026-11-28: Embedding is resumable (10,000-text shards) for long CPU runs.
- 2026-11-28: 8 GB RAM support: CQADupStack texts are disk-backed (LazyTexts, one-time streaming store in data/beir_raw/cqadupstack_prepared/); embeddings are assembled on disk and memory-mapped. Phase 2 BM25 on CQADupStack must also be memory-aware.
- 2026-11-28: Phase 2 BM25 uses standard English stopwords + Snowball stemming (no dataset-specific stoplist); the filter-v2 BM25 with its ClimRetrieve stoplist is kept as a legacy row.
- 2026-11-28: Phase 2 observation recorded, not acted on: ClimRetrieve R, RRF chose k = 200 (grid edge) in both folds.
- 2026-11-28: Phase 2 review fixes: BM25 returns only documents with a query term; RRF gives non-matching documents no BM25 rank; exact tie-breaking by doc index; duplicate comparisons removed before Holm; fold choices saved with the runs; exact BM25 vocabulary instead of hashing.
- 2026-11-29: SciFact taxonomy proposed by Claude Opus 5.5 from title + first 400 chars of the 200 seed-42 sampled abstracts: 3 fields, 14 subfields (results/scifact_taxonomy.json, record in results/scifact_taxonomy_record.md). Committed before any Phase 3 result.
- 2026-11-29: Phase 3 filters never re-rank: each unit is ranked once by hybrid and filters keep a subset of that list. Taxonomy tau = median of choose_taus; k-means memberships calibrated to the taxonomy's mean topics per document.
- 2026-11-29: Phase 3 review fix: each fold ranks all units with its own hybrid parameters; choices on a fold use only its tune units (previously tune units were ranked with parameters tuned on that fold's test units).
- 2026-11-29: Phase 4 design: no tune-fold choices (all configurations reported), so each unit is ranked once with its held-out fold's hybrid parameters. CQADupStack automatic labels = forum descriptions (results/cqadupstack_forum_descriptions.json) and k-means (k = 12, 50k-document sample); routing by topic centroids; true-forum routing is the oracle-like upper bound. Second model for the 2×2 = e5-small-v2 with dense rankers. Failure attribution uses oracle routing with the same labels and budget (routing / label / dispersion).
- 2026-11-29: ClimRetrieve human labels (question_topics.csv, label_sample.csv) are still empty, so ClimRetrieve has no human-vs-automatic comparison in Phase 4.
- 2026-11-29: RQ2 scale corpora (decided with the project owner): arXiv-medium (100k x 4096) + CQADupStack (457k x 384) instead of arXiv 100k + 1M (1M x 4096 is about 16 GB, beyond the 8 GB machine). CQADupStack also gives nDCG. Phase 5 split: 5A ANN / updates / break-even, 5B token frontier and ClimRetrieve / SciFact lifecycle.
- 2026-11-29 (after Phase 5A results): 50 untimed warm-up queries before each timed setting; exact / IVF / routed-exact families re-run on both corpora, HNSW families keep first-run timings (flagged). Break-even reported in both directions (routed cheaper after Q* queries, or cheaper below N queries when its build is cheaper but queries slower).
- 2026-11-29: Phase 5B token rule reuses the original project's experiment 2 (o200k_base, +8 tokens per chunk, budgets 500-8000, recall targets 0.5/0.8/1.0); primary = recall within 4k tokens vs unfiltered.
- 2026-12-01: Phase 4B added after reviewing the hybrid-filters-kit branch: only the soft (score-bonus) filters are new relative to Phases 2-4 (hybrid_lex = Phase 2 hybrid; hard filters = Phase 3). They are tested on top of hybrid with a = 0 in the grid, plus a topic-free control and a dense replication, instead of porting all 15 kit filters (most already failed on ClimRetrieve; multiplicity).
>>>>>>> origin/baseline-eval
