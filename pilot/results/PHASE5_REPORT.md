# Phase 5 report: cost of topic-routed search (RQ2)

Generated 2026-11-30 02:46 UTC from `results/phase5_results.json`. Protocol: `results/phase5_protocol.md`. Every index is built on 99% of the corpus, then the held-out 1% is added (update workload). Queries run one at a time on one thread. Build and update costs are CPU seconds (all threads). Break-even Q* = extra fixed cost / per-query saving, in compute seconds; storage is reported separately. The Windows CPU timer ticks about every 16 ms, so update costs below about 0.05 s are approximate (wall times are kept in the results JSON).

## arxiv-medium

100,000 documents x 4096, 2000 sampled queries, 37 human topics (1.37 per document); k-means with the same number of clusters (fit 16.3 CPU s on 50,000 documents). Query mixes by how many human topics the exact top-10 spans: narrow (1 topic) 1537, broad (3+) 82.

### Build, update and storage

| Family | Build CPU s | + clustering / labelling CPU s | Update (1%) CPU s | Stored vectors | Index MB |
|---|---|---|---|---|---|
| exact (flat) | 4.3 | 0.0 | 0.05 | 100,000 | 1639 |
| HNSW | 3402.7 | 0.0 | 42.34 | 100,000 | 1666 |
| IVF-Flat | 453.0 | 0.0 | 2.73 | 100,000 | 1657 |
| routed exact, human topics | 5.2 | 0.0 | 1.36 | 137,082 | 2248 |
| routed exact, k-means | 4.5 | 27.5 | 1.80 | 100,000 | 1640 |
| routed HNSW, human topics | 3335.2 | 0.0 | 56.09 | 137,082 | 2285 |
| routed HNSW, k-means | 1458.2 | 27.5 | 6.53 | 100,000 | 1667 |

### All configurations (mixed queries)

| Family | Setting | Latency ms | p95 ms | Retention@10 | Scanned share |
|---|---|---|---|---|---|
| exact (flat) | – | 147.508 | 202.809 | 1.000 | – |
| HNSW | ef=16 | 0.973 | 1.570 | 0.894 | – |
| HNSW | ef=32 | 1.490 | 2.605 | 0.952 | – |
| HNSW | ef=64 | 1.859 | 2.906 | 0.982 | – |
| HNSW | ef=128 | 3.538 | 6.457 | 0.995 | – |
| HNSW | ef=256 | 5.175 | 7.700 | 0.999 | – |
| IVF-Flat | nprobe=1 | 2.718 | 5.100 | 0.372 | – |
| IVF-Flat | nprobe=2 | 1.861 | 2.466 | 0.530 | – |
| IVF-Flat | nprobe=4 | 2.108 | 2.990 | 0.680 | – |
| IVF-Flat | nprobe=8 | 2.775 | 4.299 | 0.801 | – |
| IVF-Flat | nprobe=16 | 3.778 | 5.490 | 0.886 | – |
| IVF-Flat | nprobe=32 | 5.563 | 6.919 | 0.943 | – |
| IVF-Flat | nprobe=64 | 9.642 | 13.459 | 0.973 | – |
| routed exact, human topics | r=1 | 30.295 | 45.541 | 0.804 | 0.214 |
| routed exact, human topics | r=2 | 44.371 | 70.519 | 0.974 | 0.306 |
| routed exact, human topics | r=3 | 52.533 | 77.367 | 0.980 | 0.356 |
| routed exact, human topics | r=4 | 65.468 | 106.053 | 0.982 | 0.396 |
| routed exact, human topics | r=5 | 76.657 | 151.897 | 0.984 | 0.435 |
| routed exact, human topics | r=6 | 74.573 | 123.692 | 0.986 | 0.479 |
| routed exact, human topics | r=8 | 77.686 | 102.462 | 0.988 | 0.565 |
| routed exact, human topics | r=10 | 90.398 | 115.330 | 0.990 | 0.650 |
| routed exact, human topics | r=12 | 105.673 | 130.888 | 0.993 | 0.759 |
| routed exact, human topics | r=16 | 236.564 | 184.096 | 0.996 | 0.967 |
| routed exact, k-means | r=1 | 5.316 | 13.040 | 0.622 | 0.021 |
| routed exact, k-means | r=2 | 9.231 | 17.671 | 0.823 | 0.043 |
| routed exact, k-means | r=3 | 9.489 | 13.921 | 0.898 | 0.063 |
| routed exact, k-means | r=4 | 12.091 | 16.700 | 0.930 | 0.084 |
| routed exact, k-means | r=5 | 15.638 | 21.764 | 0.949 | 0.105 |
| routed exact, k-means | r=6 | 19.373 | 25.585 | 0.961 | 0.128 |
| routed exact, k-means | r=8 | 25.519 | 30.617 | 0.976 | 0.177 |
| routed exact, k-means | r=10 | 33.218 | 38.086 | 0.985 | 0.228 |
| routed exact, k-means | r=12 | 40.846 | 47.552 | 0.992 | 0.278 |
| routed exact, k-means | r=16 | 53.914 | 59.293 | 0.998 | 0.379 |
| routed HNSW, human topics | r=1, ef=32 | 1.244 | 2.029 | 0.778 | 0.214 |
| routed HNSW, human topics | r=1, ef=64 | 1.392 | 2.121 | 0.795 | 0.214 |
| routed HNSW, human topics | r=1, ef=128 | 2.087 | 3.181 | 0.802 | 0.214 |
| routed HNSW, human topics | r=2, ef=32 | 1.615 | 2.182 | 0.939 | 0.306 |
| routed HNSW, human topics | r=2, ef=64 | 2.433 | 3.326 | 0.962 | 0.306 |
| routed HNSW, human topics | r=2, ef=128 | 3.796 | 5.114 | 0.971 | 0.306 |
| routed HNSW, human topics | r=3, ef=32 | 2.150 | 2.824 | 0.946 | 0.356 |
| routed HNSW, human topics | r=3, ef=64 | 3.246 | 4.305 | 0.968 | 0.356 |
| routed HNSW, human topics | r=3, ef=128 | 5.173 | 6.841 | 0.977 | 0.356 |
| routed HNSW, human topics | r=4, ef=32 | 2.681 | 3.422 | 0.949 | 0.396 |
| routed HNSW, human topics | r=4, ef=64 | 4.185 | 5.727 | 0.971 | 0.396 |
| routed HNSW, human topics | r=4, ef=128 | 6.287 | 7.995 | 0.979 | 0.396 |
| routed HNSW, k-means | r=1, ef=32 | 0.917 | 1.283 | 0.614 | 0.021 |
| routed HNSW, k-means | r=1, ef=64 | 1.098 | 1.516 | 0.620 | 0.021 |
| routed HNSW, k-means | r=1, ef=128 | 1.505 | 2.168 | 0.622 | 0.021 |
| routed HNSW, k-means | r=2, ef=32 | 1.417 | 1.859 | 0.812 | 0.043 |
| routed HNSW, k-means | r=2, ef=64 | 2.026 | 2.621 | 0.821 | 0.043 |
| routed HNSW, k-means | r=2, ef=128 | 2.960 | 3.860 | 0.823 | 0.043 |
| routed HNSW, k-means | r=3, ef=32 | 2.020 | 2.493 | 0.886 | 0.063 |
| routed HNSW, k-means | r=3, ef=64 | 2.900 | 3.557 | 0.895 | 0.063 |
| routed HNSW, k-means | r=3, ef=128 | 4.236 | 5.286 | 0.897 | 0.063 |
| routed HNSW, k-means | r=4, ef=32 | 2.588 | 3.115 | 0.917 | 0.084 |
| routed HNSW, k-means | r=4, ef=64 | 4.011 | 5.096 | 0.927 | 0.084 |
| routed HNSW, k-means | r=4, ef=128 | 6.442 | 9.792 | 0.929 | 0.084 |

### Cheapest configuration per family and break-even (neighbour retention@10)

Q* = queries before the routed index has paid back its extra build cost against the baseline (0 updates) and with 10 update batches of 1%; 'never' = no per-query saving.

**neighbour retention@10 ≥ 0.9, mixed queries** (n = 2000). Cheapest: exact (flat) 147.51 ms, HNSW 1.49 ms, IVF-Flat 5.56 ms, routed exact, human topics 44.37 ms, routed exact, k-means 12.09 ms, routed HNSW, human topics 1.62 ms, routed HNSW, k-means 2.59 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +103.137 | +0.9 | +1.31 | 9 | 136 | 1.37 |
| routed exact, human topics | HNSW | -42.881 | -3397.5 | -40.98 | never | never | 1.35 |
| routed exact, human topics | IVF-Flat | -38.808 | -447.8 | -1.38 | never | never | 1.36 |
| routed exact, k-means | exact (flat) | +135.417 | +27.6 | +1.75 | 204 | 333 | 1.00 |
| routed exact, k-means | HNSW | -10.601 | -3370.7 | -40.55 | never | never | 0.98 |
| routed exact, k-means | IVF-Flat | -6.527 | -421.0 | -0.94 | never | never | 0.99 |
| routed HNSW, human topics | exact (flat) | +145.893 | +3330.8 | +56.05 | 22,831 | 26,672 | 1.39 |
| routed HNSW, human topics | HNSW | -0.125 | -67.5 | +13.75 | never | never | 1.37 |
| routed HNSW, human topics | IVF-Flat | +3.948 | +2882.2 | +53.36 | 729,979 | 865,124 | 1.38 |
| routed HNSW, k-means | exact (flat) | +144.920 | +1481.4 | +6.48 | 10,222 | 10,670 | 1.02 |
| routed HNSW, k-means | HNSW | -1.098 | -1917.0 | -35.81 | never | never | 1.00 |
| routed HNSW, k-means | IVF-Flat | +2.976 | +1032.7 | +3.80 | 347,079 | 359,839 | 1.01 |

**neighbour retention@10 ≥ 0.9, narrow queries** (n = 1537). Cheapest: exact (flat) 146.70 ms, HNSW 0.97 ms, IVF-Flat 3.79 ms, routed exact, human topics 44.25 ms, routed exact, k-means 9.51 ms, routed HNSW, human topics 1.59 ms, routed HNSW, k-means 2.02 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +102.453 | +0.9 | +1.31 | 9 | 137 | 1.37 |
| routed exact, human topics | HNSW | -43.275 | -3397.5 | -40.98 | never | never | 1.35 |
| routed exact, human topics | IVF-Flat | -40.457 | -447.8 | -1.38 | never | never | 1.36 |
| routed exact, k-means | exact (flat) | +137.196 | +27.6 | +1.75 | 201 | 329 | 1.00 |
| routed exact, k-means | HNSW | -8.532 | -3370.7 | -40.55 | never | never | 0.98 |
| routed exact, k-means | IVF-Flat | -5.714 | -421.0 | -0.94 | never | never | 0.99 |
| routed HNSW, human topics | exact (flat) | +145.115 | +3330.8 | +56.05 | 22,953 | 26,815 | 1.39 |
| routed HNSW, human topics | HNSW | -0.612 | -67.5 | +13.75 | never | never | 1.37 |
| routed HNSW, human topics | IVF-Flat | +2.206 | +2882.2 | +53.36 | 1,306,740 | 1,548,664 | 1.38 |
| routed HNSW, k-means | exact (flat) | +144.678 | +1481.4 | +6.48 | 10,239 | 10,687 | 1.02 |
| routed HNSW, k-means | HNSW | -1.050 | -1917.0 | -35.81 | never | never | 1.00 |
| routed HNSW, k-means | IVF-Flat | +1.768 | +1032.7 | +3.80 | 584,047 | 605,520 | 1.01 |

**neighbour retention@10 ≥ 0.9, broad queries** (n = 82). Cheapest: exact (flat) 154.41 ms, HNSW 2.09 ms, IVF-Flat 10.58 ms, routed exact, human topics 102.01 ms, routed exact, k-means 32.62 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +52.407 | +0.9 | +1.31 | 17 | 268 | 1.37 |
| routed exact, human topics | HNSW | -99.914 | -3397.5 | -40.98 | never | never | 1.35 |
| routed exact, human topics | IVF-Flat | -91.430 | -447.8 | -1.38 | never | never | 1.36 |
| routed exact, k-means | exact (flat) | +121.792 | +27.6 | +1.75 | 227 | 371 | 1.00 |
| routed exact, k-means | HNSW | -30.529 | -3370.7 | -40.55 | never | never | 0.98 |
| routed exact, k-means | IVF-Flat | -22.045 | -421.0 | -0.94 | never | never | 0.99 |

**neighbour retention@10 ≥ 0.95, mixed queries** (n = 2000). Cheapest: exact (flat) 147.51 ms, HNSW 1.49 ms, IVF-Flat 9.64 ms, routed exact, human topics 44.37 ms, routed exact, k-means 19.37 ms, routed HNSW, human topics 2.43 ms, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +103.137 | +0.9 | +1.31 | 9 | 136 | 1.37 |
| routed exact, human topics | HNSW | -42.881 | -3397.5 | -40.98 | never | never | 1.35 |
| routed exact, human topics | IVF-Flat | -34.730 | -447.8 | -1.38 | never | never | 1.36 |
| routed exact, k-means | exact (flat) | +128.136 | +27.6 | +1.75 | 216 | 352 | 1.00 |
| routed exact, k-means | HNSW | -17.883 | -3370.7 | -40.55 | never | never | 0.98 |
| routed exact, k-means | IVF-Flat | -9.731 | -421.0 | -0.94 | never | never | 0.99 |
| routed HNSW, human topics | exact (flat) | +145.075 | +3330.8 | +56.05 | 22,959 | 26,823 | 1.39 |
| routed HNSW, human topics | HNSW | -0.943 | -67.5 | +13.75 | never | never | 1.37 |
| routed HNSW, human topics | IVF-Flat | +7.209 | +2882.2 | +53.36 | 399,799 | 473,817 | 1.38 |

**neighbour retention@10 ≥ 0.95, narrow queries** (n = 1537). Cheapest: exact (flat) 146.70 ms, HNSW 1.49 ms, IVF-Flat 5.55 ms, routed exact, human topics 44.25 ms, routed exact, k-means 15.66 ms, routed HNSW, human topics 1.59 ms, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +102.453 | +0.9 | +1.31 | 9 | 137 | 1.37 |
| routed exact, human topics | HNSW | -42.758 | -3397.5 | -40.98 | never | never | 1.35 |
| routed exact, human topics | IVF-Flat | -38.700 | -447.8 | -1.38 | never | never | 1.36 |
| routed exact, k-means | exact (flat) | +131.041 | +27.6 | +1.75 | 211 | 344 | 1.00 |
| routed exact, k-means | HNSW | -14.170 | -3370.7 | -40.55 | never | never | 0.98 |
| routed exact, k-means | IVF-Flat | -10.112 | -421.0 | -0.94 | never | never | 0.99 |
| routed HNSW, human topics | exact (flat) | +145.115 | +3330.8 | +56.05 | 22,953 | 26,815 | 1.39 |
| routed HNSW, human topics | HNSW | -0.095 | -67.5 | +13.75 | never | never | 1.37 |
| routed HNSW, human topics | IVF-Flat | +3.963 | +2882.2 | +53.36 | 727,281 | 861,927 | 1.38 |

**neighbour retention@10 ≥ 0.95, broad queries** (n = 82). Cheapest: exact (flat) 154.41 ms, HNSW 3.56 ms, IVF-Flat none, routed exact, human topics 135.91 ms, routed exact, k-means 53.02 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +18.504 | +0.9 | +1.31 | 49 | 758 | 1.37 |
| routed exact, human topics | HNSW | -132.354 | -3397.5 | -40.98 | never | never | 1.35 |
| routed exact, k-means | exact (flat) | +101.393 | +27.6 | +1.75 | 273 | 445 | 1.00 |
| routed exact, k-means | HNSW | -49.466 | -3370.7 | -40.55 | never | never | 0.98 |

### Latency–retention Pareto front (mixed queries)

| Latency ms | Retention@10 | Family | Setting |
|---|---|---|---|
| 0.917 | 0.614 | routed HNSW, k-means | [1, 32] |
| 0.973 | 0.894 | HNSW | 16 |
| 1.490 | 0.952 | HNSW | 32 |
| 1.859 | 0.982 | HNSW | 64 |
| 3.538 | 0.995 | HNSW | 128 |
| 5.175 | 0.999 | HNSW | 256 |
| 147.508 | 1.000 | exact (flat) | None |

## cqadupstack

457,199 documents x 384, 2000 sampled queries, 12 human topics (1.00 per document); k-means with the same number of clusters (fit 0.7 CPU s on 50,000 documents). Query mixes by how many human topics the exact top-10 spans: narrow (1 topic) 1296, broad (3+) 314.

### Build, update and storage

| Family | Build CPU s | + clustering / labelling CPU s | Update (1%) CPU s | Stored vectors | Index MB |
|---|---|---|---|---|---|
| exact (flat) | 1.0 | 0.0 | 0.36 | 457,199 | 706 |
| HNSW | 3596.6 | 0.0 | 48.12 | 457,199 | 830 |
| IVF-Flat | 265.6 | 0.0 | 0.92 | 457,199 | 713 |
| routed exact, human topics | 1.0 | 0.0 | 0.09 | 457,199 | 706 |
| routed exact, k-means | 1.1 | 5.7 | 0.11 | 457,199 | 706 |
| routed HNSW, human topics | 2520.0 | 0.0 | 49.36 | 457,199 | 830 |
| routed HNSW, k-means | 2511.0 | 5.7 | 40.89 | 457,199 | 830 |

### All configurations (mixed queries)

| Family | Setting | Latency ms | p95 ms | Retention@10 | nDCG@10 | Scanned share |
|---|---|---|---|---|---|---|
| exact (flat) | – | 58.367 | 64.787 | 1.000 | 0.3796 | – |
| HNSW | ef=16 | 0.213 | 0.378 | 0.892 | 0.3607 | – |
| HNSW | ef=32 | 0.335 | 0.562 | 0.952 | 0.3719 | – |
| HNSW | ef=64 | 0.638 | 1.013 | 0.981 | 0.3746 | – |
| HNSW | ef=128 | 0.883 | 1.270 | 0.993 | 0.3775 | – |
| HNSW | ef=256 | 1.543 | 2.200 | 0.998 | 0.3790 | – |
| IVF-Flat | nprobe=1 | 0.465 | 1.120 | 0.415 | 0.2070 | – |
| IVF-Flat | nprobe=2 | 0.282 | 0.543 | 0.550 | 0.2552 | – |
| IVF-Flat | nprobe=4 | 0.359 | 0.544 | 0.670 | 0.2889 | – |
| IVF-Flat | nprobe=8 | 0.570 | 0.740 | 0.767 | 0.3188 | – |
| IVF-Flat | nprobe=16 | 0.852 | 1.076 | 0.846 | 0.3444 | – |
| IVF-Flat | nprobe=32 | 1.490 | 2.077 | 0.906 | 0.3552 | – |
| IVF-Flat | nprobe=64 | 2.410 | 2.925 | 0.949 | 0.3662 | – |
| routed exact, human topics | r=1 | 5.624 | 8.738 | 0.770 | 0.3073 | 0.092 |
| routed exact, human topics | r=2 | 10.254 | 14.785 | 0.893 | 0.3463 | 0.174 |
| routed exact, human topics | r=3 | 15.429 | 19.534 | 0.940 | 0.3580 | 0.259 |
| routed exact, human topics | r=4 | 20.114 | 24.182 | 0.966 | 0.3681 | 0.345 |
| routed exact, human topics | r=5 | 24.776 | 28.000 | 0.979 | 0.3725 | 0.429 |
| routed exact, human topics | r=6 | 29.752 | 33.383 | 0.986 | 0.3739 | 0.512 |
| routed exact, human topics | r=8 | 39.450 | 44.001 | 0.996 | 0.3788 | 0.678 |
| routed exact, human topics | r=10 | 48.919 | 52.220 | 0.999 | 0.3796 | 0.844 |
| routed exact, k-means | r=1 | 5.506 | 7.361 | 0.786 | 0.3119 | 0.090 |
| routed exact, k-means | r=2 | 10.358 | 13.736 | 0.921 | 0.3518 | 0.178 |
| routed exact, k-means | r=3 | 15.415 | 18.766 | 0.962 | 0.3642 | 0.266 |
| routed exact, k-means | r=4 | 20.478 | 24.607 | 0.978 | 0.3701 | 0.353 |
| routed exact, k-means | r=5 | 25.488 | 29.740 | 0.989 | 0.3757 | 0.440 |
| routed exact, k-means | r=6 | 30.681 | 35.089 | 0.993 | 0.3766 | 0.526 |
| routed exact, k-means | r=8 | 40.413 | 45.207 | 0.997 | 0.3789 | 0.698 |
| routed exact, k-means | r=10 | 50.140 | 54.142 | 1.000 | 0.3796 | 0.860 |
| routed HNSW, human topics | r=1, ef=32 | 0.414 | 0.899 | 0.749 | 0.3048 | 0.092 |
| routed HNSW, human topics | r=1, ef=64 | 0.661 | 1.147 | 0.764 | 0.3064 | 0.092 |
| routed HNSW, human topics | r=1, ef=128 | 0.831 | 1.283 | 0.769 | 0.3066 | 0.092 |
| routed HNSW, human topics | r=2, ef=32 | 0.638 | 0.978 | 0.867 | 0.3428 | 0.174 |
| routed HNSW, human topics | r=2, ef=64 | 1.027 | 1.644 | 0.884 | 0.3447 | 0.174 |
| routed HNSW, human topics | r=2, ef=128 | 1.594 | 2.117 | 0.890 | 0.3454 | 0.174 |
| routed HNSW, human topics | r=3, ef=32 | 0.855 | 1.127 | 0.914 | 0.3539 | 0.259 |
| routed HNSW, human topics | r=3, ef=64 | 1.373 | 1.788 | 0.932 | 0.3564 | 0.259 |
| routed HNSW, human topics | r=3, ef=128 | 2.255 | 2.844 | 0.938 | 0.3571 | 0.259 |
| routed HNSW, human topics | r=4, ef=32 | 1.118 | 1.456 | 0.939 | 0.3639 | 0.345 |
| routed HNSW, human topics | r=4, ef=64 | 1.878 | 2.580 | 0.957 | 0.3665 | 0.345 |
| routed HNSW, human topics | r=4, ef=128 | 2.980 | 3.723 | 0.963 | 0.3672 | 0.345 |
| routed HNSW, k-means | r=1, ef=32 | 0.343 | 0.602 | 0.764 | 0.3082 | 0.090 |
| routed HNSW, k-means | r=1, ef=64 | 0.567 | 0.842 | 0.779 | 0.3104 | 0.090 |
| routed HNSW, k-means | r=1, ef=128 | 0.749 | 0.979 | 0.784 | 0.3118 | 0.090 |
| routed HNSW, k-means | r=2, ef=32 | 0.647 | 1.085 | 0.895 | 0.3478 | 0.178 |
| routed HNSW, k-means | r=2, ef=64 | 0.916 | 1.166 | 0.913 | 0.3503 | 0.178 |
| routed HNSW, k-means | r=2, ef=128 | 1.457 | 1.760 | 0.919 | 0.3518 | 0.178 |
| routed HNSW, k-means | r=3, ef=32 | 0.949 | 1.537 | 0.935 | 0.3605 | 0.266 |
| routed HNSW, k-means | r=3, ef=64 | 1.428 | 2.071 | 0.953 | 0.3627 | 0.266 |
| routed HNSW, k-means | r=3, ef=128 | 2.905 | 5.997 | 0.959 | 0.3642 | 0.266 |
| routed HNSW, k-means | r=4, ef=32 | 1.236 | 1.756 | 0.951 | 0.3663 | 0.353 |
| routed HNSW, k-means | r=4, ef=64 | 1.853 | 2.435 | 0.969 | 0.3685 | 0.353 |
| routed HNSW, k-means | r=4, ef=128 | 2.906 | 3.373 | 0.976 | 0.3700 | 0.353 |

### Cheapest configuration per family and break-even (neighbour retention@10)

Q* = queries before the routed index has paid back its extra build cost against the baseline (0 updates) and with 10 update batches of 1%; 'never' = no per-query saving.

**neighbour retention@10 ≥ 0.9, mixed queries** (n = 2000). Cheapest: exact (flat) 58.37 ms, HNSW 0.34 ms, IVF-Flat 1.49 ms, routed exact, human topics 15.43 ms, routed exact, k-means 10.36 ms, routed HNSW, human topics 0.86 ms, routed HNSW, k-means 0.92 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +42.939 | +0.0 | -0.27 | 0 | 0 | 1.00 |
| routed exact, human topics | HNSW | -15.093 | -3595.5 | -48.03 | never | never | 0.85 |
| routed exact, human topics | IVF-Flat | -13.938 | -264.5 | -0.83 | never | never | 0.99 |
| routed exact, k-means | exact (flat) | +48.009 | +5.8 | -0.25 | 121 | 69 | 1.00 |
| routed exact, k-means | HNSW | -10.023 | -3589.8 | -48.02 | never | never | 0.85 |
| routed exact, k-means | IVF-Flat | -8.868 | -258.7 | -0.81 | never | never | 0.99 |
| routed HNSW, human topics | exact (flat) | +57.512 | +2518.9 | +49.00 | 43,798 | 52,318 | 1.18 |
| routed HNSW, human topics | HNSW | -0.520 | -1076.6 | +1.23 | never | never | 1.00 |
| routed HNSW, human topics | IVF-Flat | +0.635 | +2254.4 | +48.44 | 3,548,545 | 4,310,975 | 1.17 |
| routed HNSW, k-means | exact (flat) | +57.451 | +2515.7 | +40.53 | 43,788 | 50,843 | 1.18 |
| routed HNSW, k-means | HNSW | -0.580 | -1079.9 | -7.23 | never | never | 1.00 |
| routed HNSW, k-means | IVF-Flat | +0.575 | +2251.1 | +39.97 | 3,917,029 | 4,612,492 | 1.17 |

**neighbour retention@10 ≥ 0.9, narrow queries** (n = 1296). Cheapest: exact (flat) 58.26 ms, HNSW 0.21 ms, IVF-Flat 1.52 ms, routed exact, human topics 10.38 ms, routed exact, k-means 10.26 ms, routed HNSW, human topics 0.63 ms, routed HNSW, k-means 0.62 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +47.884 | +0.0 | -0.27 | 0 | 0 | 1.00 |
| routed exact, human topics | HNSW | -10.170 | -3595.5 | -48.03 | never | never | 0.85 |
| routed exact, human topics | IVF-Flat | -8.857 | -264.5 | -0.83 | never | never | 0.99 |
| routed exact, k-means | exact (flat) | +48.001 | +5.8 | -0.25 | 121 | 69 | 1.00 |
| routed exact, k-means | HNSW | -10.053 | -3589.8 | -48.02 | never | never | 0.85 |
| routed exact, k-means | IVF-Flat | -8.741 | -258.7 | -0.81 | never | never | 0.99 |
| routed HNSW, human topics | exact (flat) | +57.633 | +2518.9 | +49.00 | 43,707 | 52,209 | 1.18 |
| routed HNSW, human topics | HNSW | -0.421 | -1076.6 | +1.23 | never | never | 1.00 |
| routed HNSW, human topics | IVF-Flat | +0.891 | +2254.4 | +48.44 | 2,529,298 | 3,072,735 | 1.17 |
| routed HNSW, k-means | exact (flat) | +57.636 | +2515.7 | +40.53 | 43,648 | 50,680 | 1.18 |
| routed HNSW, k-means | HNSW | -0.419 | -1079.9 | -7.23 | never | never | 1.00 |
| routed HNSW, k-means | IVF-Flat | +0.894 | +2251.1 | +39.97 | 2,517,950 | 2,965,008 | 1.17 |

**neighbour retention@10 ≥ 0.9, broad queries** (n = 314). Cheapest: exact (flat) 59.19 ms, HNSW 0.71 ms, IVF-Flat none, routed exact, human topics 24.82 ms, routed exact, k-means 20.67 ms, routed HNSW, human topics none, routed HNSW, k-means 1.87 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +34.375 | +0.0 | -0.27 | 0 | 0 | 1.00 |
| routed exact, human topics | HNSW | -24.104 | -3595.5 | -48.03 | never | never | 0.85 |
| routed exact, k-means | exact (flat) | +38.525 | +5.8 | -0.25 | 151 | 86 | 1.00 |
| routed exact, k-means | HNSW | -19.954 | -3589.8 | -48.02 | never | never | 0.85 |
| routed HNSW, k-means | exact (flat) | +57.319 | +2515.7 | +40.53 | 43,889 | 50,960 | 1.18 |
| routed HNSW, k-means | HNSW | -1.160 | -1079.9 | -7.23 | never | never | 1.00 |

**neighbour retention@10 ≥ 0.95, mixed queries** (n = 2000). Cheapest: exact (flat) 58.37 ms, HNSW 0.34 ms, IVF-Flat none, routed exact, human topics 20.11 ms, routed exact, k-means 15.41 ms, routed HNSW, human topics 1.88 ms, routed HNSW, k-means 1.24 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +38.253 | +0.0 | -0.27 | 0 | 0 | 1.00 |
| routed exact, human topics | HNSW | -19.779 | -3595.5 | -48.03 | never | never | 0.85 |
| routed exact, k-means | exact (flat) | +42.952 | +5.8 | -0.25 | 135 | 77 | 1.00 |
| routed exact, k-means | HNSW | -15.079 | -3589.8 | -48.02 | never | never | 0.85 |
| routed HNSW, human topics | exact (flat) | +56.489 | +2518.9 | +49.00 | 44,592 | 53,266 | 1.18 |
| routed HNSW, human topics | HNSW | -1.543 | -1076.6 | +1.23 | never | never | 1.00 |
| routed HNSW, k-means | exact (flat) | +57.131 | +2515.7 | +40.53 | 44,033 | 51,128 | 1.18 |
| routed HNSW, k-means | HNSW | -0.901 | -1079.9 | -7.23 | never | never | 1.00 |

**neighbour retention@10 ≥ 0.95, narrow queries** (n = 1296). Cheapest: exact (flat) 58.26 ms, HNSW 0.32 ms, IVF-Flat 2.44 ms, routed exact, human topics 10.38 ms, routed exact, k-means 10.26 ms, routed HNSW, human topics 0.85 ms, routed HNSW, k-means 0.90 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +47.884 | +0.0 | -0.27 | 0 | 0 | 1.00 |
| routed exact, human topics | HNSW | -10.060 | -3595.5 | -48.03 | never | never | 0.85 |
| routed exact, human topics | IVF-Flat | -7.931 | -264.5 | -0.83 | never | never | 0.99 |
| routed exact, k-means | exact (flat) | +48.001 | +5.8 | -0.25 | 121 | 69 | 1.00 |
| routed exact, k-means | HNSW | -9.943 | -3589.8 | -48.02 | never | never | 0.85 |
| routed exact, k-means | IVF-Flat | -7.815 | -258.7 | -0.81 | never | never | 0.99 |
| routed HNSW, human topics | exact (flat) | +57.410 | +2518.9 | +49.00 | 43,876 | 52,412 | 1.18 |
| routed HNSW, human topics | HNSW | -0.534 | -1076.6 | +1.23 | never | never | 1.00 |
| routed HNSW, human topics | IVF-Flat | +1.594 | +2254.4 | +48.44 | 1,414,324 | 1,718,201 | 1.17 |
| routed HNSW, k-means | exact (flat) | +57.362 | +2515.7 | +40.53 | 43,856 | 50,922 | 1.18 |
| routed HNSW, k-means | HNSW | -0.583 | -1079.9 | -7.23 | never | never | 1.00 |
| routed HNSW, k-means | IVF-Flat | +1.546 | +2251.1 | +39.97 | 1,456,233 | 1,714,785 | 1.17 |

**neighbour retention@10 ≥ 0.95, broad queries** (n = 314). Cheapest: exact (flat) 59.19 ms, HNSW 1.03 ms, IVF-Flat none, routed exact, human topics 39.34 ms, routed exact, k-means 25.71 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +19.851 | +0.0 | -0.27 | 0 | 0 | 1.00 |
| routed exact, human topics | HNSW | -38.309 | -3595.5 | -48.03 | never | never | 0.85 |
| routed exact, k-means | exact (flat) | +33.485 | +5.8 | -0.25 | 174 | 99 | 1.00 |
| routed exact, k-means | HNSW | -24.675 | -3589.8 | -48.02 | never | never | 0.85 |

### Cheapest configuration per family and break-even (nDCG@10 / exact nDCG@10)

Q* = queries before the routed index has paid back its extra build cost against the baseline (0 updates) and with 10 update batches of 1%; 'never' = no per-query saving.

**nDCG@10 / exact nDCG@10 ≥ 0.95, mixed queries** (n = 2000). Cheapest: exact (flat) 58.37 ms, HNSW 0.21 ms, IVF-Flat 2.41 ms, routed exact, human topics 20.11 ms, routed exact, k-means 15.41 ms, routed HNSW, human topics 1.12 ms, routed HNSW, k-means 1.24 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +38.253 | +0.0 | -0.27 | 0 | 0 | 1.00 |
| routed exact, human topics | HNSW | -19.901 | -3595.5 | -48.03 | never | never | 0.85 |
| routed exact, human topics | IVF-Flat | -17.704 | -264.5 | -0.83 | never | never | 0.99 |
| routed exact, k-means | exact (flat) | +42.952 | +5.8 | -0.25 | 135 | 77 | 1.00 |
| routed exact, k-means | HNSW | -15.202 | -3589.8 | -48.02 | never | never | 0.85 |
| routed exact, k-means | IVF-Flat | -13.005 | -258.7 | -0.81 | never | never | 0.99 |
| routed HNSW, human topics | exact (flat) | +57.250 | +2518.9 | +49.00 | 43,999 | 52,558 | 1.18 |
| routed HNSW, human topics | HNSW | -0.904 | -1076.6 | +1.23 | never | never | 1.00 |
| routed HNSW, human topics | IVF-Flat | +1.292 | +2254.4 | +48.44 | 1,744,385 | 2,119,178 | 1.17 |
| routed HNSW, k-means | exact (flat) | +57.131 | +2515.7 | +40.53 | 44,033 | 51,128 | 1.18 |
| routed HNSW, k-means | HNSW | -1.023 | -1079.9 | -7.23 | never | never | 1.00 |
| routed HNSW, k-means | IVF-Flat | +1.174 | +2251.1 | +39.97 | 1,917,993 | 2,258,531 | 1.17 |

**nDCG@10 / exact nDCG@10 ≥ 0.98, mixed queries** (n = 2000). Cheapest: exact (flat) 58.37 ms, HNSW 0.64 ms, IVF-Flat none, routed exact, human topics 24.78 ms, routed exact, k-means 25.49 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +33.591 | +0.0 | -0.27 | 0 | 0 | 1.00 |
| routed exact, human topics | HNSW | -24.138 | -3595.5 | -48.03 | never | never | 0.85 |
| routed exact, k-means | exact (flat) | +32.879 | +5.8 | -0.25 | 177 | 101 | 1.00 |
| routed exact, k-means | HNSW | -24.851 | -3589.8 | -48.02 | never | never | 0.85 |

**nDCG@10 / exact nDCG@10 ≥ 1.0, mixed queries** (n = 2000). Cheapest: exact (flat) 58.37 ms, HNSW none, IVF-Flat none, routed exact, human topics 48.92 ms, routed exact, k-means 50.14 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Q* | Q* (10 updates) | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +9.449 | +0.0 | -0.27 | 2 | 0 | 1.00 |
| routed exact, k-means | exact (flat) | +8.227 | +5.8 | -0.25 | 707 | 403 | 1.00 |

### Latency–retention Pareto front (mixed queries)

| Latency ms | Retention@10 | Family | Setting |
|---|---|---|---|
| 0.213 | 0.892 | HNSW | 16 |
| 0.335 | 0.952 | HNSW | 32 |
| 0.638 | 0.981 | HNSW | 64 |
| 0.883 | 0.993 | HNSW | 128 |
| 1.543 | 0.998 | HNSW | 256 |
| 48.919 | 0.999 | routed exact, human topics | [10, 0] |
| 50.140 | 1.000 | routed exact, k-means | [10, 0] |
| 58.367 | 1.000 | exact (flat) | None |

![Latency vs neighbour retention](figures/phase5_pareto.png)

Latency per query (one thread, log scale) against neighbour retention@10 for every configuration; dotted lines at 0.90 and 0.95.

