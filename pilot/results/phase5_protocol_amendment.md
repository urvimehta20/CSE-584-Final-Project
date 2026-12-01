# Phase 5A protocol amendment (written after the first full Phase 5A run, 2026-11-29)

Both changes were made **after** seeing the Phase 5A results. They change measurement hygiene and reporting, not the
pre-registered selection rule, quality requirements or break-even definition.

## 1. Warm-up before timing

The first full run timed every setting from its first query. Two artifacts followed: the first setting of a sweep ran
on cold caches (IVF-Flat with nprobe = 1 came out slower than nprobe = 2 on both corpora), and arXiv routed exact
search with human topics had a few very slow queries (mean above the 95th percentile at r = 16), consistent with
memory pressure. None of these settings was ever selected.

From now on, 50 untimed queries are run before each setting (`WARMUP = 50` in `src/phase5_ann.py`; each result file
records `warmup_queries`). The families whose indexes are cheap to rebuild (exact, IVF-Flat, routed exact with
human topics and with k-means) are re-run on both corpora with warm-up. The HNSW-based families (about an hour of
build each) keep their first-run timings; the report marks families measured without warm-up and flags (†) any
selected setting that is the first, cold-measured setting of such a family. A cold first setting can only look
slower than it is, so this can only understate HNSW, the strongest family.

## 2. Break-even reported in both directions

The pre-registered break-even Q* covers a routed index that is dearer to build but faster per query. The first run
also showed the opposite case: routed HNSW is cheaper to build and update than one HNSW index (graph building grows
faster than linearly) but slower per query. The report now states, for every routed / baseline pair, when the routed
index uses less total compute (build + queries; also with 10 updates):

- *after Q\* queries*: dearer build, faster queries (the pre-registered Q\*);
- *below N queries*: cheaper build, slower queries; the baseline catches up after N = extra fixed cost / per-query loss;
- *always* or *never*.

The quality requirement still applies first: a routed family that does not reach the requirement is not compared.
