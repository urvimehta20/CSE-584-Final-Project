# Related work and how this project is not a RAG survey

This note is the literature distinction the project was asked to make. We reuse existing **evaluation infrastructure**; we do not repeat existing **method bake-offs**.

## Existing benchmarks we sit on (and do not re-do)

**BEIR** (Thakur et al., 2021) already compared BM25, dense, and several neural retrievers on the same datasets, including SciFact and CQADupStack. **MTEB** (Muennighoff et al.) extends that for embedding models. Published BEIR nDCG@10 numbers are a **sanity check** for our unfiltered dense and BM25 rows (protocol: within 0.05 is a warning, not a failure). We are not claiming a new BEIR leaderboard, a new embedding model, or a reproduction of ColBERT / SPLADE / DPR.

What BEIR does *not* measure, and what we do:

1. Topic / hierarchy **pre-filtering** on top of the **best unfiltered ranker**, at **matched selectivity**, with a viability bar (filtered / unfiltered ≥ 0.98).
2. Hand taxonomy vs **flat and hierarchical k-means** at the same candidate budget.
3. **Storage, build, 1% update, and break-even query count** of a second (routed) index versus standalone HNSW / IVF.

If a paper already answered “hybrid vs dense vs BM25 on SciFact,” citing BEIR is enough. Our Phase 2 table exists so that Phase 3 filters are compared with **hybrid**, not with a weak dense-only baseline.

## Lines of work we are not competing with

| Line | Typical claim | Why we do not re-implement it |
|---|---|---|
| **RAPTOR** (Sarthi et al.) | Recursive clustering + LLM summaries for *generation* | Different object (tree of summaries, not a cheap topic pre-filter of passages). |
| **GraphRAG** (Edge et al. / Microsoft) | Knowledge graph + community summaries | Graph construction and LLM summarization, not retrieval pre-filtering. |
| **ColBERT, SPLADE, learned sparse** | Strong standalone retrievers | Out of scope. Our standalone bar is tuned BM25 + dense fusion + RRF, which BEIR already showed is the right *class* of baseline. Adding ColBERT would be a stronger standalone, not a hierarchy result. |
| **FANNS / Iff et al. 2025** | Filtered ANN at arXiv scale | We reuse their **embeddings and attributes** as an RQ2 corpus. We do not propose a new ANN algorithm. Quality is neighbor retention, never mixed with ClimRetrieve recall. |
| **Metadata / faceted IR** | Filter by gold metadata | CQADupStack forums *are* metadata. True-forum routing cannot lose evidence (duplicates share a forum). We therefore **do not** treat CQA as a hierarchy-quality test. |

## Combined systems and extra indexes

The review asked: if you combine approaches, show they beat the **best standalone** method, and account for storing multiple indexes.

Three combinations appear in this repo, each with an explicit standalone control:

1. **Dense + BM25 (hybrid / RRF)** vs dense alone and BM25 alone. Hybrid **does** win on quality. Extra cost = posting lists + vectors. This is standard score fusion, not a new index family.
2. **Topic filter + hybrid** vs unfiltered hybrid, same ranker, matched selectivity. The filter **does not** meet the 98% viability bar on ClimRetrieve. Extra cost = topic labels (taxonomy or k-means), not a second vector index.
3. **Topic routing + exact / HNSW** vs unfiltered exact and unfiltered HNSW. Routed HNSW can **cut build time** and **increase stored vectors** (documents stored once per topic). It does **not** beat plain HNSW on query latency. Break-even Q\* is reported in compute-seconds; storage is reported in bytes as a separate constraint.

A system that “stores several indexes and routes among them” is only justified if (3) beats (HNSW) on the operating point you care about. On our measurements it does not.

## ClimRetrieve vs generic RAG

ClimRetrieve (Schimanski et al.) is an expert-annotated climate-disclosure corpus. Using it as the **primary domain** experiment is the scoped setting: ESG has a real 3×14 topic tree. SciFact tests whether a **generated** 3×14 tree (fixed from 200 abstracts, committed before any filter result) behaves the same outside climate text. We do not pool those datasets.

## What we still do not claim

- Topic labels are not human-verified on ClimRetrieve (`question_topics.csv` was never filled). Automatic cosine assignment is the labeler.
- Global ClimRetrieve (G-full) has unjudged chunks; recall is a lower bound and token cost an upper bound.
- n = 16 core questions: cluster bootstrap CIs are wide. Negative viability on ClimRetrieve is a point-estimate rule plus CIs, not a large-n IR benchmark.
- We did not run LLM labeling (e.g. Qwen as a separate topic assigner) in this tree. That is a follow-up, not a missing BEIR run.
