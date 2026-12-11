# Phase 5 report: cost of topic-routed search (RQ2)

Generated 2026-11-30 01:06 UTC from `results/phase5_results_smoke.json`. Protocol: `results/phase5_protocol.md`. Every index is built on 99% of the corpus, then the held-out 1% is added (update workload). Queries run one at a time on one thread. Build and update costs are CPU seconds (all threads). Break-even Q* = extra fixed cost / per-query saving, in compute seconds; storage is reported separately. The Windows CPU timer ticks about every 16 ms, so update costs below about 0.05 s are approximate (wall times are kept in the results JSON).

**SMOKE RUN: small corpora, numbers are not results.**

## arxiv-small

1,000 documents x 4096, 500 sampled queries, 23 human topics (1.42 per document); k-means with the same number of clusters (fit 1.2 CPU s on 990 documents). Query mixes by how many human topics the exact top-10 spans: narrow (1 topic) 231, broad (3+) 65.

### Build, update and storage

| Family | Build CPU s | + clustering / labelling CPU s | Update (1%) CPU s | Stored vectors | Index MB |
|---|---|---|---|---|---|
| exact (flat) | 0.2 | 0.0 | 0.00 | 1,000 | 16 |
| HNSW | 5.0 | 0.0 | 0.22 | 1,000 | 17 |
| IVF-Flat | 1.8 | 0.0 | 0.00 | 1,000 | 18 |
| routed exact, human topics | 0.0 | 0.0 | 0.00 | 1,415 | 24 |
| routed exact, k-means | 0.0 | 1.5 | 0.02 | 1,000 | 17 |
| routed HNSW, human topics | 0.6 | 0.0 | 0.25 | 1,415 | 24 |
| routed HNSW, k-means | 0.0 | 1.5 | 0.00 | 1,000 | 17 |

### All configurations (mixed queries)

| Family | Setting | Latency ms | p95 ms | Retention@10 | Scanned share |
|---|---|---|---|---|---|
| exact (flat) | – | 1.433 | 1.710 | 1.000 | – |
| HNSW | ef=16 | 0.238 | 0.384 | 0.962 | – |
| HNSW | ef=32 | 0.510 | 1.036 | 0.992 | – |
| HNSW | ef=64 | 0.892 | 1.852 | 0.999 | – |
| HNSW | ef=128 | 1.429 | 2.764 | 1.000 | – |
| HNSW | ef=256 | 1.297 | 2.812 | 1.000 | – |
| IVF-Flat | nprobe=1 | 0.064 | 0.100 | 0.358 | – |
| IVF-Flat | nprobe=2 | 0.064 | 0.095 | 0.532 | – |
| IVF-Flat | nprobe=4 | 0.078 | 0.115 | 0.708 | – |
| IVF-Flat | nprobe=8 | 0.125 | 0.177 | 0.848 | – |
| IVF-Flat | nprobe=16 | 0.251 | 0.356 | 0.947 | – |
| IVF-Flat | nprobe=32 | 0.585 | 0.709 | 0.994 | – |
| IVF-Flat | nprobe=64 | 1.073 | 1.304 | 0.999 | – |
| routed exact, human topics | r=1 | 0.677 | 1.735 | 0.857 | 0.261 |
| routed exact, human topics | r=2 | 0.599 | 0.862 | 0.931 | 0.346 |
| routed exact, human topics | r=3 | 0.762 | 1.038 | 0.945 | 0.420 |
| routed exact, human topics | r=4 | 0.990 | 1.305 | 0.955 | 0.493 |
| routed exact, human topics | r=5 | 1.152 | 1.524 | 0.965 | 0.565 |
| routed exact, human topics | r=6 | 1.116 | 1.361 | 0.975 | 0.658 |
| routed exact, human topics | r=8 | 1.572 | 2.535 | 0.986 | 0.821 |
| routed exact, human topics | r=10 | 1.551 | 1.763 | 0.991 | 0.945 |
| routed exact, human topics | r=12 | 1.724 | 1.975 | 0.994 | 1.055 |
| routed exact, human topics | r=16 | 2.024 | 2.235 | 0.999 | 1.244 |
| routed exact, k-means | r=1 | 0.071 | 0.119 | 0.575 | 0.058 |
| routed exact, k-means | r=2 | 0.125 | 0.259 | 0.748 | 0.117 |
| routed exact, k-means | r=3 | 0.310 | 1.078 | 0.844 | 0.168 |
| routed exact, k-means | r=4 | 0.301 | 0.470 | 0.894 | 0.215 |
| routed exact, k-means | r=5 | 0.437 | 0.711 | 0.917 | 0.253 |
| routed exact, k-means | r=6 | 0.502 | 0.677 | 0.933 | 0.286 |
| routed exact, k-means | r=8 | 0.705 | 0.875 | 0.956 | 0.361 |
| routed exact, k-means | r=10 | 1.100 | 1.850 | 0.972 | 0.445 |
| routed exact, k-means | r=12 | 1.223 | 2.568 | 0.987 | 0.531 |
| routed exact, k-means | r=16 | 1.277 | 1.585 | 0.998 | 0.695 |
| routed HNSW, human topics | r=1, ef=32 | 0.215 | 0.300 | 0.852 | 0.261 |
| routed HNSW, human topics | r=1, ef=64 | 0.314 | 0.474 | 0.856 | 0.261 |
| routed HNSW, human topics | r=1, ef=128 | 0.395 | 0.555 | 0.857 | 0.261 |
| routed HNSW, human topics | r=2, ef=32 | 0.340 | 0.525 | 0.927 | 0.346 |
| routed HNSW, human topics | r=2, ef=64 | 0.481 | 0.693 | 0.931 | 0.346 |
| routed HNSW, human topics | r=2, ef=128 | 0.793 | 1.545 | 0.931 | 0.346 |
| routed HNSW, human topics | r=3, ef=32 | 0.615 | 0.821 | 0.941 | 0.420 |
| routed HNSW, human topics | r=3, ef=64 | 0.649 | 0.837 | 0.945 | 0.420 |
| routed HNSW, human topics | r=3, ef=128 | 0.723 | 0.956 | 0.945 | 0.420 |
| routed HNSW, human topics | r=4, ef=32 | 0.651 | 0.888 | 0.950 | 0.493 |
| routed HNSW, human topics | r=4, ef=64 | 0.769 | 1.001 | 0.955 | 0.493 |
| routed HNSW, human topics | r=4, ef=128 | 0.846 | 1.106 | 0.955 | 0.493 |
| routed HNSW, k-means | r=1, ef=32 | 0.124 | 0.324 | 0.575 | 0.058 |
| routed HNSW, k-means | r=1, ef=64 | 0.097 | 0.182 | 0.575 | 0.058 |
| routed HNSW, k-means | r=1, ef=128 | 0.095 | 0.192 | 0.575 | 0.058 |
| routed HNSW, k-means | r=2, ef=32 | 0.276 | 0.597 | 0.748 | 0.117 |
| routed HNSW, k-means | r=2, ef=64 | 0.148 | 0.262 | 0.748 | 0.117 |
| routed HNSW, k-means | r=2, ef=128 | 0.145 | 0.267 | 0.748 | 0.117 |
| routed HNSW, k-means | r=3, ef=32 | 0.200 | 0.312 | 0.844 | 0.168 |
| routed HNSW, k-means | r=3, ef=64 | 0.262 | 0.509 | 0.844 | 0.168 |
| routed HNSW, k-means | r=3, ef=128 | 0.235 | 0.449 | 0.844 | 0.168 |
| routed HNSW, k-means | r=4, ef=32 | 0.301 | 0.414 | 0.894 | 0.215 |
| routed HNSW, k-means | r=4, ef=64 | 0.318 | 0.425 | 0.894 | 0.215 |
| routed HNSW, k-means | r=4, ef=128 | 0.386 | 0.573 | 0.894 | 0.215 |

### Cheapest configuration per family and break-even (neighbour retention@10)

Q* = queries before the routed index has paid back its extra build cost against the baseline (0 updates) and with 10 update batches of 1%; 'never' = no per-query saving.

**neighbour retention@10 ≥ 0.9, mixed queries** (n = 500). Cheapest: exact (flat) 1.43 ms, HNSW 0.24 ms, IVF-Flat 0.25 ms, routed exact, human topics 0.60 ms, routed exact, k-means 0.44 ms, routed HNSW, human topics 0.34 ms, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +0.834 | -0.2 | +0.00 | 0 | 0 | 1.44 |
| routed exact, human topics | HNSW | -0.361 | -5.0 | -0.22 | never | never | 1.41 |
| routed exact, human topics | IVF-Flat | -0.347 | -1.8 | +0.00 | never | never | 1.27 |
| routed exact, k-means | exact (flat) | +0.996 | +1.2 | +0.02 | 1,255 | 1,412 | 1.02 |
| routed exact, k-means | HNSW | -0.199 | -3.6 | -0.20 | never | never | 1.01 |
| routed exact, k-means | IVF-Flat | -0.186 | -0.3 | +0.02 | never | never | 0.91 |
| routed HNSW, human topics | exact (flat) | +1.093 | +0.4 | +0.25 | 357 | 2,645 | 1.46 |
| routed HNSW, human topics | HNSW | -0.102 | -4.4 | +0.03 | never | never | 1.44 |
| routed HNSW, human topics | IVF-Flat | -0.089 | -1.2 | +0.25 | never | never | 1.30 |

**neighbour retention@10 ≥ 0.9, narrow queries** (n = 231). Cheapest: exact (flat) 1.44 ms, HNSW 0.21 ms, IVF-Flat 0.25 ms, routed exact, human topics 0.59 ms, routed exact, k-means 0.28 ms, routed HNSW, human topics 0.22 ms, routed HNSW, k-means 0.21 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +0.852 | -0.2 | +0.00 | 0 | 0 | 1.44 |
| routed exact, human topics | HNSW | -0.378 | -5.0 | -0.22 | never | never | 1.41 |
| routed exact, human topics | IVF-Flat | -0.337 | -1.8 | +0.00 | never | never | 1.27 |
| routed exact, k-means | exact (flat) | +1.158 | +1.2 | +0.02 | 1,080 | 1,214 | 1.02 |
| routed exact, k-means | HNSW | -0.072 | -3.6 | -0.20 | never | never | 1.01 |
| routed exact, k-means | IVF-Flat | -0.031 | -0.3 | +0.02 | never | never | 0.91 |
| routed HNSW, human topics | exact (flat) | +1.222 | +0.4 | +0.25 | 320 | 2,366 | 1.46 |
| routed HNSW, human topics | HNSW | -0.009 | -4.4 | +0.03 | never | never | 1.44 |
| routed HNSW, human topics | IVF-Flat | +0.033 | -1.2 | +0.25 | 0 | 41,150 | 1.30 |
| routed HNSW, k-means | exact (flat) | +1.238 | +1.3 | +0.00 | 1,023 | 1,023 | 1.04 |
| routed HNSW, k-means | HNSW | +0.007 | -3.5 | -0.22 | 0 | 0 | 1.02 |
| routed HNSW, k-means | IVF-Flat | +0.049 | -0.3 | +0.00 | 0 | 0 | 0.92 |

**neighbour retention@10 ≥ 0.9, broad queries** (n = 65). Cheapest: exact (flat) 1.41 ms, HNSW 0.32 ms, IVF-Flat 0.59 ms, routed exact, human topics 1.15 ms, routed exact, k-means 1.15 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +0.261 | -0.2 | +0.00 | 0 | 0 | 1.44 |
| routed exact, human topics | HNSW | -0.830 | -5.0 | -0.22 | never | never | 1.41 |
| routed exact, human topics | IVF-Flat | -0.560 | -1.8 | +0.00 | never | never | 1.27 |
| routed exact, k-means | exact (flat) | +0.263 | +1.2 | +0.02 | 4,745 | 5,337 | 1.02 |
| routed exact, k-means | HNSW | -0.828 | -3.6 | -0.20 | never | never | 1.01 |
| routed exact, k-means | IVF-Flat | -0.557 | -0.3 | +0.02 | never | never | 0.91 |

**neighbour retention@10 ≥ 0.95, mixed queries** (n = 500). Cheapest: exact (flat) 1.43 ms, HNSW 0.24 ms, IVF-Flat 0.58 ms, routed exact, human topics 0.99 ms, routed exact, k-means 0.71 ms, routed HNSW, human topics 0.65 ms, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +0.444 | -0.2 | +0.00 | 0 | 0 | 1.44 |
| routed exact, human topics | HNSW | -0.751 | -5.0 | -0.22 | never | never | 1.41 |
| routed exact, human topics | IVF-Flat | -0.405 | -1.8 | +0.00 | never | never | 1.27 |
| routed exact, k-means | exact (flat) | +0.728 | +1.2 | +0.02 | 1,717 | 1,931 | 1.02 |
| routed exact, k-means | HNSW | -0.467 | -3.6 | -0.20 | never | never | 1.01 |
| routed exact, k-means | IVF-Flat | -0.120 | -0.3 | +0.02 | never | never | 0.91 |
| routed HNSW, human topics | exact (flat) | +0.782 | +0.4 | +0.25 | 500 | 3,698 | 1.46 |
| routed HNSW, human topics | HNSW | -0.413 | -4.4 | +0.03 | never | never | 1.44 |
| routed HNSW, human topics | IVF-Flat | -0.067 | -1.2 | +0.25 | never | never | 1.30 |

**neighbour retention@10 ≥ 0.95, narrow queries** (n = 231). Cheapest: exact (flat) 1.44 ms, HNSW 0.21 ms, IVF-Flat 0.25 ms, routed exact, human topics 0.59 ms, routed exact, k-means 0.31 ms, routed HNSW, human topics 0.22 ms, routed HNSW, k-means 0.31 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +0.852 | -0.2 | +0.00 | 0 | 0 | 1.44 |
| routed exact, human topics | HNSW | -0.378 | -5.0 | -0.22 | never | never | 1.41 |
| routed exact, human topics | IVF-Flat | -0.337 | -1.8 | +0.00 | never | never | 1.27 |
| routed exact, k-means | exact (flat) | +1.129 | +1.2 | +0.02 | 1,107 | 1,246 | 1.02 |
| routed exact, k-means | HNSW | -0.101 | -3.6 | -0.20 | never | never | 1.01 |
| routed exact, k-means | IVF-Flat | -0.060 | -0.3 | +0.02 | never | never | 0.91 |
| routed HNSW, human topics | exact (flat) | +1.222 | +0.4 | +0.25 | 320 | 2,366 | 1.46 |
| routed HNSW, human topics | HNSW | -0.009 | -4.4 | +0.03 | never | never | 1.44 |
| routed HNSW, human topics | IVF-Flat | +0.033 | -1.2 | +0.25 | 0 | 41,150 | 1.30 |
| routed HNSW, k-means | exact (flat) | +1.130 | +1.3 | +0.00 | 1,120 | 1,120 | 1.04 |
| routed HNSW, k-means | HNSW | -0.100 | -3.5 | -0.22 | never | never | 1.02 |
| routed HNSW, k-means | IVF-Flat | -0.059 | -0.3 | +0.00 | never | never | 0.92 |

**neighbour retention@10 ≥ 0.95, broad queries** (n = 65). Cheapest: exact (flat) 1.41 ms, HNSW 0.57 ms, IVF-Flat 0.59 ms, routed exact, human topics 1.50 ms, routed exact, k-means 1.33 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.096 | -0.2 | +0.00 | never | never | 1.44 |
| routed exact, human topics | HNSW | -0.932 | -5.0 | -0.22 | never | never | 1.41 |
| routed exact, human topics | IVF-Flat | -0.916 | -1.8 | +0.00 | never | never | 1.27 |
| routed exact, k-means | exact (flat) | +0.078 | +1.2 | +0.02 | 16,023 | 18,023 | 1.02 |
| routed exact, k-means | HNSW | -0.758 | -3.6 | -0.20 | never | never | 1.01 |
| routed exact, k-means | IVF-Flat | -0.743 | -0.3 | +0.02 | never | never | 0.91 |

### Latency–retention Pareto front (mixed queries)

| Latency ms | Retention@10 | Family | Setting |
|---|---|---|---|
| 0.064 | 0.358 | IVF-Flat | 1 |
| 0.064 | 0.532 | IVF-Flat | 2 |
| 0.071 | 0.575 | routed exact, k-means | [1, 0] |
| 0.078 | 0.708 | IVF-Flat | 4 |
| 0.125 | 0.748 | routed exact, k-means | [2, 0] |
| 0.125 | 0.848 | IVF-Flat | 8 |
| 0.215 | 0.852 | routed HNSW, human topics | [1, 32] |
| 0.238 | 0.962 | HNSW | 16 |
| 0.510 | 0.992 | HNSW | 32 |
| 0.585 | 0.994 | IVF-Flat | 32 |
| 0.892 | 0.999 | HNSW | 64 |
| 1.073 | 0.999 | IVF-Flat | 64 |
| 1.297 | 1.000 | HNSW | 256 |

## cqadupstack-smoke

1,000 documents x 384, 217 sampled queries, 12 human topics (1.00 per document); k-means with the same number of clusters (fit 0.2 CPU s on 990 documents). Query mixes by how many human topics the exact top-10 spans: narrow (1 topic) 51, broad (3+) 109.

### Build, update and storage

| Family | Build CPU s | + clustering / labelling CPU s | Update (1%) CPU s | Stored vectors | Index MB |
|---|---|---|---|---|---|
| exact (flat) | 0.0 | 0.0 | 0.00 | 1,000 | 2 |
| HNSW | 0.2 | 0.0 | 0.00 | 1,000 | 2 |
| IVF-Flat | 0.2 | 0.0 | 0.00 | 1,000 | 2 |
| routed exact, human topics | 0.0 | 0.0 | 0.00 | 1,000 | 2 |
| routed exact, k-means | 0.0 | 0.2 | 0.00 | 1,000 | 2 |
| routed HNSW, human topics | 0.0 | 0.0 | 0.00 | 1,000 | 2 |
| routed HNSW, k-means | 0.0 | 0.2 | 0.00 | 1,000 | 2 |

### All configurations (mixed queries)

| Family | Setting | Latency ms | p95 ms | Retention@10 | nDCG@10 | Scanned share |
|---|---|---|---|---|---|---|
| exact (flat) | – | 0.036 | 0.036 | 1.000 | 0.8593 | – |
| HNSW | ef=16 | 0.030 | 0.047 | 0.965 | 0.8511 | – |
| HNSW | ef=32 | 0.036 | 0.046 | 0.991 | 0.8594 | – |
| HNSW | ef=64 | 0.048 | 0.055 | 0.999 | 0.8593 | – |
| HNSW | ef=128 | 0.070 | 0.079 | 1.000 | 0.8593 | – |
| HNSW | ef=256 | 0.104 | 0.118 | 1.000 | 0.8593 | – |
| IVF-Flat | nprobe=1 | 0.014 | 0.016 | 0.323 | 0.5946 | – |
| IVF-Flat | nprobe=2 | 0.015 | 0.017 | 0.496 | 0.7111 | – |
| IVF-Flat | nprobe=4 | 0.019 | 0.024 | 0.644 | 0.7729 | – |
| IVF-Flat | nprobe=8 | 0.019 | 0.022 | 0.799 | 0.8337 | – |
| IVF-Flat | nprobe=16 | 0.025 | 0.034 | 0.906 | 0.8482 | – |
| IVF-Flat | nprobe=32 | 0.032 | 0.039 | 0.977 | 0.8504 | – |
| IVF-Flat | nprobe=64 | 0.039 | 0.043 | 0.998 | 0.8593 | – |
| routed exact, human topics | r=1 | 0.050 | 0.072 | 0.659 | 0.7082 | 0.110 |
| routed exact, human topics | r=2 | 0.054 | 0.061 | 0.808 | 0.7837 | 0.226 |
| routed exact, human topics | r=3 | 0.073 | 0.112 | 0.874 | 0.8065 | 0.314 |
| routed exact, human topics | r=4 | 0.079 | 0.103 | 0.926 | 0.8362 | 0.408 |
| routed exact, human topics | r=5 | 0.091 | 0.117 | 0.959 | 0.8500 | 0.497 |
| routed exact, human topics | r=6 | 0.107 | 0.160 | 0.971 | 0.8494 | 0.572 |
| routed exact, human topics | r=8 | 0.152 | 0.295 | 0.988 | 0.8570 | 0.720 |
| routed exact, human topics | r=10 | 0.145 | 0.168 | 0.997 | 0.8593 | 0.865 |
| routed exact, k-means | r=1 | 0.041 | 0.047 | 0.631 | 0.7028 | 0.086 |
| routed exact, k-means | r=2 | 0.053 | 0.064 | 0.794 | 0.7683 | 0.171 |
| routed exact, k-means | r=3 | 0.064 | 0.072 | 0.867 | 0.8054 | 0.253 |
| routed exact, k-means | r=4 | 0.081 | 0.109 | 0.924 | 0.8098 | 0.337 |
| routed exact, k-means | r=5 | 0.093 | 0.117 | 0.947 | 0.8204 | 0.422 |
| routed exact, k-means | r=6 | 0.101 | 0.130 | 0.966 | 0.8422 | 0.506 |
| routed exact, k-means | r=8 | 0.126 | 0.160 | 0.987 | 0.8495 | 0.676 |
| routed exact, k-means | r=10 | 0.155 | 0.206 | 0.997 | 0.8546 | 0.846 |
| routed HNSW, human topics | r=1, ef=32 | 0.062 | 0.078 | 0.657 | 0.7084 | 0.110 |
| routed HNSW, human topics | r=1, ef=64 | 0.067 | 0.077 | 0.659 | 0.7082 | 0.110 |
| routed HNSW, human topics | r=1, ef=128 | 0.076 | 0.101 | 0.659 | 0.7082 | 0.110 |
| routed HNSW, human topics | r=2, ef=32 | 0.099 | 0.119 | 0.805 | 0.7838 | 0.226 |
| routed HNSW, human topics | r=2, ef=64 | 0.085 | 0.121 | 0.808 | 0.7837 | 0.226 |
| routed HNSW, human topics | r=2, ef=128 | 0.104 | 0.172 | 0.808 | 0.7837 | 0.226 |
| routed HNSW, human topics | r=3, ef=32 | 0.162 | 0.343 | 0.871 | 0.8066 | 0.314 |
| routed HNSW, human topics | r=3, ef=64 | 0.154 | 0.282 | 0.874 | 0.8065 | 0.314 |
| routed HNSW, human topics | r=3, ef=128 | 0.146 | 0.223 | 0.874 | 0.8065 | 0.314 |
| routed HNSW, human topics | r=4, ef=32 | 0.112 | 0.147 | 0.923 | 0.8363 | 0.408 |
| routed HNSW, human topics | r=4, ef=64 | 0.129 | 0.165 | 0.926 | 0.8362 | 0.408 |
| routed HNSW, human topics | r=4, ef=128 | 0.146 | 0.189 | 0.926 | 0.8362 | 0.408 |
| routed HNSW, k-means | r=1, ef=32 | 0.061 | 0.073 | 0.631 | 0.7028 | 0.086 |
| routed HNSW, k-means | r=1, ef=64 | 0.068 | 0.082 | 0.631 | 0.7028 | 0.086 |
| routed HNSW, k-means | r=1, ef=128 | 0.079 | 0.105 | 0.631 | 0.7028 | 0.086 |
| routed HNSW, k-means | r=2, ef=32 | 0.096 | 0.125 | 0.794 | 0.7637 | 0.171 |
| routed HNSW, k-means | r=2, ef=64 | 0.080 | 0.094 | 0.794 | 0.7683 | 0.171 |
| routed HNSW, k-means | r=2, ef=128 | 0.087 | 0.106 | 0.794 | 0.7683 | 0.171 |
| routed HNSW, k-means | r=3, ef=32 | 0.092 | 0.131 | 0.866 | 0.8008 | 0.253 |
| routed HNSW, k-means | r=3, ef=64 | 0.144 | 0.338 | 0.867 | 0.8054 | 0.253 |
| routed HNSW, k-means | r=3, ef=128 | 0.160 | 0.278 | 0.867 | 0.8054 | 0.253 |
| routed HNSW, k-means | r=4, ef=32 | 0.112 | 0.135 | 0.923 | 0.8052 | 0.337 |
| routed HNSW, k-means | r=4, ef=64 | 0.126 | 0.151 | 0.924 | 0.8098 | 0.337 |
| routed HNSW, k-means | r=4, ef=128 | 0.142 | 0.189 | 0.924 | 0.8098 | 0.337 |

### Cheapest configuration per family and break-even (neighbour retention@10)

Q* = queries before the routed index has paid back its extra build cost against the baseline (0 updates) and with 10 update batches of 1%; 'never' = no per-query saving.

**neighbour retention@10 ≥ 0.9, mixed queries** (n = 217). Cheapest: exact (flat) 0.04 ms, HNSW 0.03 ms, IVF-Flat 0.03 ms, routed exact, human topics 0.08 ms, routed exact, k-means 0.08 ms, routed HNSW, human topics 0.11 ms, routed HNSW, k-means 0.11 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.043 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.049 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.054 | -0.2 | +0.00 | never | never | 0.89 |
| routed exact, k-means | exact (flat) | -0.045 | +0.2 | +0.00 | never | never | 1.01 |
| routed exact, k-means | HNSW | -0.051 | +0.0 | +0.00 | never | never | 0.86 |
| routed exact, k-means | IVF-Flat | -0.056 | +0.0 | +0.00 | never | never | 0.89 |
| routed HNSW, human topics | exact (flat) | -0.075 | +0.0 | +0.00 | never | never | 1.19 |
| routed HNSW, human topics | HNSW | -0.081 | -0.2 | +0.00 | never | never | 1.01 |
| routed HNSW, human topics | IVF-Flat | -0.086 | -0.2 | +0.00 | never | never | 1.05 |
| routed HNSW, k-means | exact (flat) | -0.075 | +0.3 | +0.00 | never | never | 1.19 |
| routed HNSW, k-means | HNSW | -0.081 | +0.0 | +0.00 | never | never | 1.01 |
| routed HNSW, k-means | IVF-Flat | -0.086 | +0.0 | +0.00 | never | never | 1.05 |

**neighbour retention@10 ≥ 0.9, narrow queries** (n = 51). Cheapest: exact (flat) 0.04 ms, HNSW 0.03 ms, IVF-Flat 0.02 ms, routed exact, human topics 0.05 ms, routed exact, k-means 0.05 ms, routed HNSW, human topics 0.07 ms, routed HNSW, k-means 0.08 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.012 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.024 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.034 | -0.2 | +0.00 | never | never | 0.89 |
| routed exact, k-means | exact (flat) | -0.013 | +0.2 | +0.00 | never | never | 1.01 |
| routed exact, k-means | HNSW | -0.025 | +0.0 | +0.00 | never | never | 0.86 |
| routed exact, k-means | IVF-Flat | -0.035 | +0.0 | +0.00 | never | never | 0.89 |
| routed HNSW, human topics | exact (flat) | -0.026 | +0.0 | +0.00 | never | never | 1.19 |
| routed HNSW, human topics | HNSW | -0.038 | -0.2 | +0.00 | never | never | 1.01 |
| routed HNSW, human topics | IVF-Flat | -0.047 | -0.2 | +0.00 | never | never | 1.05 |
| routed HNSW, k-means | exact (flat) | -0.039 | +0.3 | +0.00 | never | never | 1.19 |
| routed HNSW, k-means | HNSW | -0.051 | +0.0 | +0.00 | never | never | 1.01 |
| routed HNSW, k-means | IVF-Flat | -0.061 | +0.0 | +0.00 | never | never | 1.05 |

**neighbour retention@10 ≥ 0.9, broad queries** (n = 109). Cheapest: exact (flat) 0.04 ms, HNSW 0.03 ms, IVF-Flat 0.03 ms, routed exact, human topics 0.09 ms, routed exact, k-means 0.09 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.058 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.060 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.061 | -0.2 | +0.00 | never | never | 0.89 |
| routed exact, k-means | exact (flat) | -0.058 | +0.2 | +0.00 | never | never | 1.01 |
| routed exact, k-means | HNSW | -0.060 | +0.0 | +0.00 | never | never | 0.86 |
| routed exact, k-means | IVF-Flat | -0.060 | +0.0 | +0.00 | never | never | 0.89 |

**neighbour retention@10 ≥ 0.95, mixed queries** (n = 217). Cheapest: exact (flat) 0.04 ms, HNSW 0.03 ms, IVF-Flat 0.03 ms, routed exact, human topics 0.09 ms, routed exact, k-means 0.10 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.055 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.061 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.059 | -0.2 | +0.00 | never | never | 0.89 |
| routed exact, k-means | exact (flat) | -0.065 | +0.2 | +0.00 | never | never | 1.01 |
| routed exact, k-means | HNSW | -0.071 | +0.0 | +0.00 | never | never | 0.86 |
| routed exact, k-means | IVF-Flat | -0.069 | +0.0 | +0.00 | never | never | 0.89 |

**neighbour retention@10 ≥ 0.95, narrow queries** (n = 51). Cheapest: exact (flat) 0.04 ms, HNSW 0.03 ms, IVF-Flat 0.03 ms, routed exact, human topics 0.05 ms, routed exact, k-means 0.07 ms, routed HNSW, human topics 0.07 ms, routed HNSW, k-means 0.09 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.012 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.024 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.027 | -0.2 | +0.00 | never | never | 0.89 |
| routed exact, k-means | exact (flat) | -0.027 | +0.2 | +0.00 | never | never | 1.01 |
| routed exact, k-means | HNSW | -0.039 | +0.0 | +0.00 | never | never | 0.86 |
| routed exact, k-means | IVF-Flat | -0.042 | +0.0 | +0.00 | never | never | 0.89 |
| routed HNSW, human topics | exact (flat) | -0.026 | +0.0 | +0.00 | never | never | 1.19 |
| routed HNSW, human topics | HNSW | -0.038 | -0.2 | +0.00 | never | never | 1.01 |
| routed HNSW, human topics | IVF-Flat | -0.041 | -0.2 | +0.00 | never | never | 1.05 |
| routed HNSW, k-means | exact (flat) | -0.051 | +0.3 | +0.00 | never | never | 1.19 |
| routed HNSW, k-means | HNSW | -0.063 | +0.0 | +0.00 | never | never | 1.01 |
| routed HNSW, k-means | IVF-Flat | -0.066 | +0.0 | +0.00 | never | never | 1.05 |

**neighbour retention@10 ≥ 0.95, broad queries** (n = 109). Cheapest: exact (flat) 0.04 ms, HNSW 0.04 ms, IVF-Flat 0.03 ms, routed exact, human topics 0.14 ms, routed exact, k-means 0.13 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.109 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.106 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.112 | -0.2 | +0.00 | never | never | 0.89 |
| routed exact, k-means | exact (flat) | -0.091 | +0.2 | +0.00 | never | never | 1.01 |
| routed exact, k-means | HNSW | -0.088 | +0.0 | +0.00 | never | never | 0.86 |
| routed exact, k-means | IVF-Flat | -0.094 | +0.0 | +0.00 | never | never | 0.89 |

### Cheapest configuration per family and break-even (nDCG@10 / exact nDCG@10)

Q* = queries before the routed index has paid back its extra build cost against the baseline (0 updates) and with 10 update batches of 1%; 'never' = no per-query saving.

**nDCG@10 / exact nDCG@10 ≥ 0.95, mixed queries** (n = 217). Cheapest: exact (flat) 0.04 ms, HNSW 0.03 ms, IVF-Flat 0.02 ms, routed exact, human topics 0.08 ms, routed exact, k-means 0.09 ms, routed HNSW, human topics 0.11 ms, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.043 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.049 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.061 | -0.2 | +0.00 | never | never | 0.89 |
| routed exact, k-means | exact (flat) | -0.056 | +0.2 | +0.00 | never | never | 1.01 |
| routed exact, k-means | HNSW | -0.062 | +0.0 | +0.00 | never | never | 0.86 |
| routed exact, k-means | IVF-Flat | -0.074 | +0.0 | +0.00 | never | never | 0.89 |
| routed HNSW, human topics | exact (flat) | -0.075 | +0.0 | +0.00 | never | never | 1.19 |
| routed HNSW, human topics | HNSW | -0.081 | -0.2 | +0.00 | never | never | 1.01 |
| routed HNSW, human topics | IVF-Flat | -0.093 | -0.2 | +0.00 | never | never | 1.05 |

**nDCG@10 / exact nDCG@10 ≥ 0.98, mixed queries** (n = 217). Cheapest: exact (flat) 0.04 ms, HNSW 0.03 ms, IVF-Flat 0.03 ms, routed exact, human topics 0.09 ms, routed exact, k-means 0.10 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.055 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.061 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.066 | -0.2 | +0.00 | never | never | 0.89 |
| routed exact, k-means | exact (flat) | -0.065 | +0.2 | +0.00 | never | never | 1.01 |
| routed exact, k-means | HNSW | -0.071 | +0.0 | +0.00 | never | never | 0.86 |
| routed exact, k-means | IVF-Flat | -0.076 | +0.0 | +0.00 | never | never | 0.89 |

**nDCG@10 / exact nDCG@10 ≥ 1.0, mixed queries** (n = 217). Cheapest: exact (flat) 0.04 ms, HNSW 0.04 ms, IVF-Flat 0.04 ms, routed exact, human topics 0.15 ms, routed exact, k-means none, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | -0.109 | +0.0 | +0.00 | never | never | 1.01 |
| routed exact, human topics | HNSW | -0.109 | -0.2 | +0.00 | never | never | 0.86 |
| routed exact, human topics | IVF-Flat | -0.107 | -0.2 | +0.00 | never | never | 0.89 |

### Latency–retention Pareto front (mixed queries)

| Latency ms | Retention@10 | Family | Setting |
|---|---|---|---|
| 0.014 | 0.323 | IVF-Flat | 1 |
| 0.015 | 0.496 | IVF-Flat | 2 |
| 0.019 | 0.799 | IVF-Flat | 8 |
| 0.025 | 0.906 | IVF-Flat | 16 |
| 0.030 | 0.965 | HNSW | 16 |
| 0.032 | 0.977 | IVF-Flat | 32 |
| 0.036 | 1.000 | exact (flat) | None |

![Latency vs neighbour retention](figures/phase5_pareto_smoke.png)

Latency per query (one thread, log scale) against neighbour retention@10 for every configuration; dotted lines at 0.90 and 0.95.

