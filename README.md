# When is hierarchy-guided vector retrieval worthwhile?

CSE 584 course paper. We do **not** survey RAG. We ask one scoped question:

> Given a strong unfiltered retriever, when does a topic hierarchy (or a cheap cluster substitute) as a **pre-filter** preserve quality, and when does combining it with a second index beat the **best standalone** method after storage and update cost?

Frozen results live under [`pilot/results/`](pilot/results/). Every reported number is generated from JSON by a report script. Protocols were committed before the runs they govern ([`preregistration_addendum_v2.md`](pilot/results/preregistration_addendum_v2.md)).

## What this repo contains (and what it does not)

Four experiments, in the order a reviewer should read them:

| Experiment | Question | Main result (already measured) |
|---|---|---|
| **1. Standalone baselines** | What is the best *unfiltered* ranker? | **Hybrid** (z-dense + z-BM25) wins on ClimRetrieve, SciFact, and CQADupStack. Dense or BM25 alone is not the right baseline. |
| **2. Topic filters at matched selectivity** | Does a hierarchy beat that ranker if we hold candidate count fixed? | **No** on ClimRetrieve at the pre-registered 98% viability bar. SciFact is barely viable (ratio 0.997). **k-means matches or beats the hand taxonomy.** |
| **3. Combined indexes vs ANN** | Does routing + HNSW beat plain HNSW, and what extra storage does routing cost? | **HNSW dominates latency.** Routed exact can pay back vs brute-force exact; it never pays back vs HNSW. Human-topic routing stores extra vectors (e.g. 137k vs 100k on arXiv-medium). |
| **4. Prompt-token frontier** | Do filters reduce tokens to 80% recall? | Aggressive filters often make 80% recall **unreachable**. Token savings among units that still reach 80% are small. |

Deliberately **not** in this tree (they do not answer the review):

- A 15-method RAG bake-off (hard/soft filters, PRF, learned gates).
- GraphRAG / RAPTOR / LLM-tree generation.
- CQADupStack forum-oracle and e5-small 2×2 (label-quality side quest; true-forum routing is oracle-like by construction).
- Full 2.7M arXiv, ColBERT/SPLADE, LLM rerankers.

Positioning against BEIR, MTEB, RAPTOR, GraphRAG, and FANNS: [`docs/related_work.md`](docs/related_work.md).

## Headline numbers (from committed JSON)

**Best standalone ranker** ([`PHASE2_REPORT.md`](pilot/results/PHASE2_REPORT.md)):

| Dataset | Metric | dense | BM25 | hybrid | winner |
|---|---|---|---|---|---|
| ClimRetrieve R | capped R@50 | 0.790 | 0.717 | **0.844** | hybrid |
| ClimRetrieve G (annotated) | capped R@50 | 0.238 | 0.254 | **0.343** | hybrid |
| SciFact | nDCG@10 | 0.706 | 0.687 | **0.735** | hybrid |
| CQADupStack | nDCG@10 | 0.375 | 0.284 | **0.393** | hybrid |

**Filters vs that ranker** ([`PHASE3_REPORT.md`](pilot/results/PHASE3_REPORT.md)), nested selection, matched selectivity:

| Dataset | Filtered | Unfiltered hybrid | Ratio [95% CI] | Viable at 98%? |
|---|---|---|---|---|
| ClimRetrieve R | 0.819 | 0.844 | 0.971 [0.926, 1.000] | no |
| ClimRetrieve G annotated | 0.333 | 0.343 | 0.971 [0.895, 1.049] | no |
| SciFact | 0.733 | 0.735 | 0.997 [0.993, 1.000] | yes |

**Combo vs standalone ANN** ([`PHASE5_REPORT.md`](pilot/results/PHASE5_REPORT.md)), arXiv-medium 100k × 4096:

| Index | Latency | Retention@10 | Stored vectors | Index size |
|---|---|---|---|---|
| Exact | 150 ms | 1.00 | 100,000 | 1.6 GB |
| **HNSW (ef=32)** | **1.5 ms** | **0.95** | 100,000 | 1.7 GB |
| Routed exact, human topics (r=2) | 44 ms | 0.97 | **137,082** | **2.3 GB** |
| Routed HNSW, k-means | cheaper to *build* (−57%) | — | 100,000 | 1.7 GB; **slower per query** than plain HNSW |

Break-even Q\* is extra build cost / per-query saving. Routed exact pays back against exact in tens–hundreds of queries; **never** against HNSW.

## Reproduce

See [`pilot/README.md`](pilot/README.md). Frozen reports do not require a GPU. Re-running Phase 1–5 needs BEIR downloads, bge-small embeddings, and (for Phase 5) the FANNS arXiv vectors.

## Datasets

- **ClimRetrieve** (primary domain): 32 reports, 8,464 paragraphs, 16 core ESG questions. Gold = relevance ≥ 2. Settings: R (per report), G-annotated (reports that have the question), G-full (all chunks; recall is a lower bound).
- **SciFact** (BEIR): cross-domain check; nDCG@10. Taxonomy written from 200 abstracts *before* any filter result.
- **CQADupStack** (BEIR, 12 forums merged): large sparse corpus for baselines and ANN; not used as a hierarchy test (duplicates always share a forum).
- **arXiv-medium** (Iff et al., FANNS): 100k × 4096 embeddings, no qrels. Quality = neighbor retention vs exact top-10.

## Claim, in one paragraph

Hybrid lexical–dense fusion is a stronger standalone retriever than dense search on every dataset we ran. Putting a topic tree (or k-means) in front of that ranker does not beat it at matched selectivity on ClimRetrieve, and k-means is as good as the hand-written ESG taxonomy. Combining topic routing with a second ANN index increases stored vectors and does not beat a single HNSW index on query latency. Hierarchy-guided retrieval is therefore **not worthwhile** as a default RAG component on these workloads; it is a negative, cost-accounted result against the best standalone methods, not a new combined system.
