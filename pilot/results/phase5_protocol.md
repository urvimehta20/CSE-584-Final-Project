# Phase 5 protocol: cost of topic-routed search (RQ2, part A)

Implements the RQ2 items "cost instrumentation", "scale + ANN", "incremental update workload" and "break-even and
Pareto" of PLAN.md. **Commit this file before running Phase 5 on your machine.** The recall–token frontier and the
ClimRetrieve / SciFact lifecycle costs follow in Phase 5B.

## What had been seen when this was written (2026-11-29)

- The code was developed on synthetic data in the arXiv file format and on fake CQADupStack data. No arXiv number
  and no Phase 5 CQADupStack number has been seen.
- Known from earlier phases: on CQADupStack the predicted forum is the true forum for 77.9% of queries (Phase 4), and
  every RQ1 filter loses relevant evidence when it keeps less than about half the corpus.

## Change from PLAN.md

The plan's 100k and 1M arXiv subsets: arXiv vectors are 4096-dimensional, so 1M vectors are about 16 GB and do not fit
the 8 GB machine. Decision (2026-11-29, with the project owner): arXiv-medium (100,000 papers, the authors' own
subset) plus **CQADupStack (457,199 posts, 384-d bge-small)** as the large corpus. CQADupStack also has relevance
judgments, so it can report nDCG as well as neighbour retention.

## Corpora

| Corpus | Documents | Dim | Queries | Human topics | Quality |
|---|---|---|---|---|---|
| arXiv-medium (SPCL/arxiv-for-fanns-medium; stella_en_400M_v5, normalized) | 100,000 | 4096 | 2,000 sampled (seed 42) of 10,000 GPT-4o search terms | main categories (multi-label: a paper is indexed in each of its main categories) | neighbour retention@10 vs exact top-10 of the full corpus |
| CQADupStack (Phase 1) | 457,199 | 384 | 2,000 sampled (seed 42) of 13,145 | forum (one per post) | neighbour retention@10; nDCG@10 relative to exact dense nDCG@10 |

The CQADupStack ranker here is dense only (an ANN index serves dense vectors). Phase 4's hybrid results remain the
RQ1 quality reference.

## Index families (faiss, inner product)

| Family | Rule | Sweep |
|---|---|---|
| exact | IndexFlatIP | – |
| HNSW | IndexHNSWFlat, M = 32, efConstruction = 200 | efSearch 16, 32, 64, 128, 256 |
| IVF-Flat | IndexIVFFlat, nlist = power of two nearest 4√n (arXiv 1024, CQADupStack 2048), trained on min(n, 64·nlist) build vectors | nprobe 1, 2, 4, 8, 16, 32, 64 |
| routed exact (human / k-means) | one IndexFlatIP per topic; route to the r topics whose centroid (normalized mean of the topic's vectors) has the highest cosine with the query; merge the per-topic top-10 lists | r = 1, 2, 3, 4, 5, 6, 8, 10, 12, 16 (r < number of topics) |
| routed HNSW (human / k-means) | one HNSW index per topic (same M and efConstruction), same routing | r = 1–4 × efSearch 32, 64, 128 |

k-means: spherical k-means (faiss), as many clusters as human topics, 20 iterations, fitted on a 50,000-vector
random sample of the build set (seed 42); every document assigned to the closest centroid.

## Workload and costs

- **Build:** every index is built on 99% of the corpus (a random 1% is held out, seed 42). Build cost = CPU seconds of
  the process (all threads), including IVF training, k-means fitting and labelling for routed k-means indexes.
  Human topics are metadata and cost nothing to label.
- **Update (mandatory workload):** the held-out 1% is then added to every index without retraining (IVF keeps its
  centroids; routed indexes keep the k-means centroids, assign the new documents to them and update the routing
  centroids incrementally). Update cost = CPU seconds, including labelling. Quality is measured on the updated index
  (100% of the corpus), against exact neighbours of the full corpus.
- **Query cost:** each sampled query is searched alone, one thread (faiss single-threaded), wall time per query
  including routing and merging; mean and 95th percentile reported.
- **Storage:** bytes of the serialized faiss indexes plus id maps and centroids, reported separately (not converted
  to compute).

## Quality requirements and break-even

- arXiv: neighbour retention@10 ≥ 0.90 and ≥ 0.95 (named proxy, as in PLAN.md).
- CQADupStack: nDCG@10 ≥ 95 / 98 / 100% of exact dense nDCG@10 on the same queries (primary); retention ≥ 0.90 / 0.95
  also reported.
- For each family, the cheapest configuration (lowest mean latency) meeting the requirement is selected; families
  that never meet it are reported as such and get no break-even.
- Break-even of a routed family R against an unfiltered baseline B (exact, HNSW, IVF-Flat), both at the requirement:
  Q* = (fixed cost R − fixed cost B) / (latency B − latency R), in compute seconds; also with 10 update batches of 1%:
  Q*₁₀ = (fixed difference + 10 × update difference) / saving. No saving → "never". Q* is the number of queries after
  which R has paid back its extra build cost.
- Query mixes: by how many human topics the exact top-10 spans (greedy set cover): narrow = 1 topic, broad = 3 or
  more, mixed = all queries. Selection and break-even are computed per mix.

## Expected directions (written before the results)

- HNSW and IVF reach retention 0.95 at a small fraction of exact latency on both corpora.
- Routed exact search cuts latency roughly in proportion to the scanned share, but routing errors cap its retention
  at small r; it needs several topics to reach 0.95, especially for broad queries.
- Against the best unfiltered ANN index at the same requirement, routed indexes save little or nothing per query, so
  break-even is "never" or very large; against exact search it is finite.
- HNSW costs more per added document than exact or IVF; routed k-means indexes add clustering and labelling costs.
- Narrow queries favour routing more than broad ones.

## Checks (in `phase5_checks.txt`)

Corpus sizes (arXiv 100,000 × 4096; CQADupStack 457,199 × 384) and 2,000 sampled queries; our exact top-10 matches
the authors' ground truth (arXiv) and Phase 2's dense ranking (CQADupStack), WARN below 0.99 mean overlap; exact
index retention ≥ 0.999; every document stored after the update (once per human topic for multi-label topics); routed
exact retention grows with r (WARN).

## Smoke runs

`--smoke` uses arXiv-small (1,000 papers, the authors' debugging subset) and the Phase 1 CQADupStack smoke subset,
500 sampled queries; numbers are labelled and never reported.

## Outputs

`results/PHASE5_REPORT.md`, `results/phase5_results.json`, `results/phase5_checks.txt`,
`results/figures/phase5_pareto.png`; per-family results and per-query values in `data/cache/phase5/` (not committed).
Downloaded arXiv files go to `data/cache/arxiv/` (not committed).
