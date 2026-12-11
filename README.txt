README.txt
==========

When is hierarchy-guided vector retrieval worthwhile?
CSE 584 — Mythri Srinivasa, Kaustubh Hari Sethi, Urvi Mehta, Janani Giridharan.

Install first: see INSTALL.txt in this directory. Commands below assume the
virtual environment is active and the current directory is the repository root.


========================================================================
SECTION 1 — Usage
========================================================================

1.1 Small bundled text data (fastest way to run the tool)
---------------------------------------------------------

The portable filter kit ships a tiny synthetic corpus (CSV + JSON, no
download). Files:

  hybrid_filters_kit/demo_data/chunks.csv     paragraph texts
  hybrid_filters_kit/demo_data/queries.csv    questions
  hybrid_filters_kit/demo_data/qrels.csv      graded relevance
  hybrid_filters_kit/demo_data/topics.json    parent / leaf topic tree
  hybrid_filters_kit/demo_data/embeddings/    precomputed BGE arrays

Run every filter on that data (~15 seconds):

  cd hybrid_filters_kit
  python evaluate.py --data demo_data

Use a stricter metric so scores are not all 1.0 on the toy set:

  python evaluate.py --data demo_data --metric ndcg@3

Call the winning hybrid filter on one demo question:

  python use_in_your_code.py

evaluate.py command-line arguments:

  --data PATH            dataset folder (required; demo_data is the sample)
  --out PATH             results folder (default: <data>/results)
  --model NAME           Hugging Face id if embeddings/ is missing
                         (default: BAAI/bge-small-en-v1.5)
  --query-prefix TEXT    BGE query instruction (default is the official one;
                         pass '' for models that do not use a prefix)
  --gold-threshold FLOAT relevance >= this counts as gold (default 2.0)
  --metric NAME          capped_recall@K | recall@K | ndcg@K | mrr
                         (default capped_recall@50)
  --folds INT            question folds for cross-fitting (default 2)
  --seed INT             default 42
  --boot INT             cluster-bootstrap resamples (default 2000)
  --variants NAME ...    run only these filters; baseline A is always included
                         (names: A, B_leaf, hybrid_lex, hybrid_lex_topic, ...)

Output: <data>/results/summary.md, results.json, per_unit.csv.


1.2 Frozen paper numbers (no run required)
------------------------------------------

  pilot/results/PHASE2_REPORT.md
  pilot/results/PHASE3_REPORT.md
  pilot/results/PHASE5_REPORT.md
  pilot/results/PHASE5B_REPORT.md
  pilot/results/FILTER_V2_REPORT.md
  pilot/results/PHASE4_REPORT.md
  pilot/results/PHASE4B_REPORT.md

Protocols (written before the runs): pilot/results/phase{2,3,5,5b}_protocol.md
and pilot/results/preregistration_addendum_v2.md.


1.3 Paper harness (ClimRetrieve / SciFact / CQADupStack / arXiv)
----------------------------------------------------------------

Shared flags on the phase runners:

  --smoke [N]   subset run; N defaults to 1000 documents if omitted
  --force       recompute even if JSON for that dataset already exists

Phase 5 also accepts:

  --family NAME ...   only those index families
                      (e.g. --family flat ivf routed_flat_human)

Phase 4 also accepts:

  --skip-cqa          skip the long CQADupStack labeling step

Smoke (minutes; downloads SciFact + a CQA slice + BGE weights; Phase 5
downloads FANNS arXiv-small ~200 MB):

  python pilot/run_phase1.py --smoke
  python pilot/run_phase2.py --smoke
  python pilot/run_phase3.py --smoke
  python pilot/run_phase5.py --smoke
  python pilot/run_phase5b.py --smoke

Full rerun (Phase 1 first; CQADupStack embedding is the long CPU step;
Phase 5 downloads arXiv-medium ~1.9 GB once):

  python pilot/run_phase1.py
  python pilot/run_phase2.py
  python pilot/run_phase3.py
  python pilot/run_phase5.py
  python pilot/run_phase5b.py

Logs: pilot/logs/. Interrupted runs resume remaining datasets.

Optional extras (same folds / embeddings):

  bash pilot/run_filter_v2.sh
  python pilot/run_phase4.py
  python pilot/run_phase4b.py

Tests:

  cd pilot
  PYTHONPATH=src python -m pytest -q tests/test_phase1.py tests/test_phase2.py \
      tests/test_phase3.py tests/test_phase5.py tests/test_phase5b.py

If ClimRetrieve parquet is missing, rebuild it from the public clone
(see INSTALL.txt section 4), then:

  PYTHONPATH=pilot/src python -m load


========================================================================
SECTION 2 — Major functions and where they live
========================================================================

2.1 Dataset loaders
-------------------

pilot/src/config.py
  Paths, seed 42, gold threshold 2.0, BGE model id and query prefix,
  ClimRetrieve clone URL.

pilot/src/load.py
  load_sources()     read ClimRetrieve CSV/XLSX
  build_tables()     chunks / queries / qrels (gold = relevance >= 2)
  save_outputs()     write parquet under pilot/data/processed/
  main()             CLI: python -m load

pilot/src/data_beir.py
  RetrievalDataset   common corpus + qrels + per-query universe
  export-climretrieve / download / summary  CLI subcommands
  BEIR_URL           SciFact and CQADupStack zip download

pilot/src/evaluate.py
  assign_question_split()   2-fold question split, seed 42


2.2 Embeddings and lexical index
--------------------------------

pilot/src/embed_cache.py
  resolve_model() / prefixes()   BGE / e5 / gte instruction strings
  get_or_embed()                 L2-normalized float32 cache
  embed_dataset()                docs + queries for one dataset
  encode()                       sentence-transformers forward pass

pilot/src/embed.py
  Thin wrapper used by older ClimRetrieve-only paths.

pilot/src/bm25_index.py
  Analyzer           lowercase, sklearn token pattern, Snowball stemmer
  BM25Index          CSC posting lists; Lucene BM25 at query time
  build_or_load()    cache under pilot/data/cache/bm25/


2.3 Topic structure
-------------------

pilot/src/taxonomy.py
  build_taxonomy()              ESG 3 pillars → 14 leaves
  embed_nodes()                 node description embeddings
  choose_taus()                 τ from 2nd-highest leaf cosine (p25/p50/p75)
  assign_leaves()               cosine >= τ plus forced top-1
  membership_for_level()        lift leaf membership to pillar
  route_top_lambda()            keep top-λ nodes for a query

pilot/src/topic_structures.py
  taxonomy_spec() / model_topics()   taxonomy vs k-means of the same size
  heldout_context()                  Phase 2 hybrid ranking on the test fold

pilot/src/phase3_filters.py
  kmeans_topics()     flat and hierarchical k-means substitutes
  matched_keep()      add nodes by query score until keep-rate hits 10/25/50/75%
  RankedUnit          metrics on a filtered prefix of an unfiltered ranking
  evaluate()          RQ1: taxonomy vs k-means vs random vs oracle


2.4 Unfiltered rankers (Experiment 1 / Phase 2)
-----------------------------------------------

pilot/src/phase2_baselines.py
  evaluate()     dense cosine, BM25 grid, hybrid z(dense)+w·z(BM25), RRF
  boot_diff()    paired cluster bootstrap (2,000)
  holm()         Holm correction within a dataset
  run() / main() CLI used by pilot/run_phase2.py

pilot/src/phase2_report.py
  Writes PHASE2_REPORT.md from the JSON under pilot/data/cache/phase2/.


2.5 Filters on the hybrid list (Experiment 2 / Phase 3)
-------------------------------------------------------

pilot/src/phase3_filters.py   matched-selectivity pre-filters (never re-rank)
pilot/src/phase3_report.py    viability vs 0.98 of the unfiltered hybrid
pilot/src/phase3_figure.py    figures for the Phase 3 report

pilot/src/fv2.py              15 filter variants vs dense baseline A
  v_A, v_B_leaf, v_soft_route, v_hybrid, v_hybrid_topic, ...
  tune() / score_units()

pilot/src/fv2_sensitivity.py / fv2_stress.py / fv2_report.py
  Weight sweep, stress cases, FILTER_V2_REPORT.md

Same 15 filters, dataset-agnostic, in hybrid_filters_kit/filters.py:

  FilterContext       embeddings + BM25, built once
  v_A                 unfiltered dense cosine
  v_B_leaf            hard leaf-topic prune
  v_hybrid_lex        z(dense)+w·z(BM25)  (best unfiltered in the study)
  v_hybrid_lex_topic  hybrid plus a topic bonus
  v_soft_route, v_prf_*, v_centroid_soft, v_learned, v_lex_prefilter, ...

hybrid_filters_kit/evaluate.py
  load_dataset()               CSV/JSON (+ embeddings if present)
  capped_recall / ndcg / mrr   metrics
  cluster_bootstrap_mean()     question-cluster 95% CI
  run_setting()                cross-fit tune then held-out test


2.6 Topic-routed ANN vs standalone ANN (Experiment 3 / Phase 5)
---------------------------------------------------------------

pilot/src/phase5_data.py
  download_arxiv() / prepare_arxiv()   FANNS tensors from Hugging Face

pilot/src/phase5_ann.py
  exact_topk()        brute-force inner product (memory-mapped)
  nlist_for()         IVF list count
  evaluate_index()    latency, retention@10, stored bytes
  run_family()        flat, HNSW, IVF, routed exact, routed HNSW
  spread()            topics covering the exact top-10

pilot/src/phase5_report.py
  PHASE5_REPORT.md including Q* break-even vs HNSW.


2.7 Prompt-token frontier (Experiment 4 / Phase 5B)
---------------------------------------------------

pilot/src/phase5b_tokens.py
  token_curve()   tokens until 50/80/100% recall; recall at 500..8k tokens
  evaluate()      unfiltered vs every Phase 3 matched filter

pilot/src/followup_common.py
  Original +8 token overhead rule (tiktoken o200k_base).

pilot/src/phase5b_report.py
  PHASE5B_REPORT.md.


2.8 Extra label / routing studies (Phase 4 / 4B / Qwen)
-------------------------------------------------------

pilot/src/phase4_labels.py
  evaluate_noise_attr()   flip labels; attribute harmful misses
  evaluate_xmodel()       BGE vs e5 topic assignments

pilot/src/phase4b_soft.py
  Topic score as a soft bonus on the hybrid list (not a hard prune).

pilot/src/classify_topics.py
  Optional Qwen2.5-7B leaf labels via a local chat API.

pilot/src/evaluate_topics.py
  Retrieval with those labels vs cosine taxonomy labels.


2.9 Runners (thin CLI wrappers; set PYTHONPATH=pilot/src)
---------------------------------------------------------

  pilot/run_phase1.py     export, BEIR download, embed cache, checks
  pilot/run_phase2.py     unfiltered rankers
  pilot/run_phase3.py     matched filters
  pilot/run_phase4.py     label quality
  pilot/run_phase4b.py    soft topic bonus
  pilot/run_phase5.py     ANN cost
  pilot/run_phase5b.py    token frontier
  pilot/run_filter_v2.sh  15-variant filter study

Acceptance checks: pilot/src/phase1_checks.py
Unit tests:        pilot/tests/test_phase{1,2,3,5,5b}.py
