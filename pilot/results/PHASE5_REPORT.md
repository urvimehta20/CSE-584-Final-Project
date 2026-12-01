# Phase 5 report: cost of topic-routed search (RQ2)

Generated 2026-12-01 05:40 UTC from `results/phase5_results.json`. Protocol: `results/phase5_protocol.md`, amended by `results/phase5_protocol_amendment.md`. Every index is built on 99% of the corpus, then the held-out 1% is added (update workload). Queries run one at a time on one thread. Build and update costs are CPU seconds (all threads). Break-even Q* = extra fixed cost / per-query saving, in compute seconds; storage is reported separately. The Windows CPU timer ticks about every 16 ms, so update costs below about 0.05 s are approximate (wall times are kept in the results JSON).

## arxiv-medium

100,000 documents x 4096, 2000 sampled queries, 37 human topics (1.37 per document); k-means with the same number of clusters (fit 16.3 CPU s on 50,000 documents). Query mixes by how many human topics the exact top-10 spans: narrow (1 topic) 1537, broad (3+) 82.

### Build, update and storage

| Family | Build CPU s | + clustering / labelling CPU s | Update (1%) CPU s | Stored vectors | Index MB | Warm-up before timing |
|---|---|---|---|---|---|---|
| exact (flat) | 8.3 | 0.0 | 0.20 | 100,000 | 1639 | 50 queries |
| HNSW | 3402.7 | 0.0 | 42.34 | 100,000 | 1666 | 0 queries |
| IVF-Flat | 424.8 | 0.0 | 1.97 | 100,000 | 1657 | 50 queries |
| routed exact, human topics | 4.1 | 0.0 | 1.19 | 137,082 | 2248 | 50 queries |
| routed exact, k-means | 3.4 | 27.5 | 1.11 | 100,000 | 1640 | 50 queries |
| routed HNSW, human topics | 3335.2 | 0.0 | 56.09 | 137,082 | 2285 | 0 queries |
| routed HNSW, k-means | 1458.2 | 27.5 | 6.53 | 100,000 | 1667 | 0 queries |

Measured without warm-up (first run): HNSW, routed HNSW, human topics, routed HNSW, k-means. Their first setting can be slower than it should be (cold caches); a selected setting marked † is such a first setting.

### All configurations (mixed queries)

| Family | Setting | Latency ms | p95 ms | Retention@10 | Scanned share |
|---|---|---|---|---|---|
| exact (flat) | – | 149.807 | 173.916 | 1.000 | – |
| HNSW | ef=16 | 0.973 | 1.570 | 0.894 | – |
| HNSW | ef=32 | 1.490 | 2.605 | 0.952 | – |
| HNSW | ef=64 | 1.859 | 2.906 | 0.982 | – |
| HNSW | ef=128 | 3.538 | 6.457 | 0.995 | – |
| HNSW | ef=256 | 5.175 | 7.700 | 0.999 | – |
| IVF-Flat | nprobe=1 | 2.381 | 4.478 | 0.372 | – |
| IVF-Flat | nprobe=2 | 2.277 | 3.488 | 0.530 | – |
| IVF-Flat | nprobe=4 | 2.570 | 4.050 | 0.680 | – |
| IVF-Flat | nprobe=8 | 2.881 | 4.098 | 0.801 | – |
| IVF-Flat | nprobe=16 | 3.877 | 5.473 | 0.886 | – |
| IVF-Flat | nprobe=32 | 5.696 | 6.876 | 0.943 | – |
| IVF-Flat | nprobe=64 | 9.786 | 11.685 | 0.973 | – |
| routed exact, human topics | r=1 | 30.630 | 41.003 | 0.804 | 0.214 |
| routed exact, human topics | r=2 | 44.377 | 57.056 | 0.974 | 0.306 |
| routed exact, human topics | r=3 | 51.850 | 75.427 | 0.980 | 0.356 |
| routed exact, human topics | r=4 | 72.670 | 122.042 | 0.982 | 0.396 |
| routed exact, human topics | r=5 | 61.598 | 87.479 | 0.984 | 0.435 |
| routed exact, human topics | r=6 | 68.296 | 96.034 | 0.986 | 0.479 |
| routed exact, human topics | r=8 | 79.925 | 105.856 | 0.988 | 0.565 |
| routed exact, human topics | r=10 | 92.338 | 115.214 | 0.990 | 0.650 |
| routed exact, human topics | r=12 | 109.238 | 141.331 | 0.993 | 0.759 |
| routed exact, human topics | r=16 | 132.580 | 151.825 | 0.996 | 0.967 |
| routed exact, k-means | r=1 | 3.553 | 6.291 | 0.622 | 0.021 |
| routed exact, k-means | r=2 | 6.337 | 10.052 | 0.823 | 0.043 |
| routed exact, k-means | r=3 | 9.159 | 13.256 | 0.898 | 0.063 |
| routed exact, k-means | r=4 | 12.509 | 17.988 | 0.930 | 0.084 |
| routed exact, k-means | r=5 | 18.934 | 33.070 | 0.949 | 0.105 |
| routed exact, k-means | r=6 | 18.647 | 24.072 | 0.961 | 0.128 |
| routed exact, k-means | r=8 | 24.700 | 29.302 | 0.976 | 0.177 |
| routed exact, k-means | r=10 | 31.911 | 36.081 | 0.985 | 0.228 |
| routed exact, k-means | r=12 | 38.833 | 42.032 | 0.992 | 0.278 |
| routed exact, k-means | r=16 | 52.805 | 58.103 | 0.998 | 0.379 |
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

Routed cheaper overall = when the routed index uses less total compute (build + queries) than the baseline: *after Q* queries* (faster queries repay a dearer build; Q* = pre-registered break-even), *below N queries* (cheaper build but slower queries: the baseline catches up after N queries), *always* or *never*; also with 10 update batches of 1%.

**neighbour retention@10 ≥ 0.9, mixed queries** (n = 2000). Cheapest: exact (flat) 149.81 ms, HNSW 1.49 ms, IVF-Flat 5.70 ms, routed exact, human topics 44.38 ms, routed exact, k-means 12.51 ms, routed HNSW, human topics 1.62 ms, routed HNSW, k-means 2.59 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +105.431 | -4.2 | +0.98 | always | after 53 queries | 1.37 |
| routed exact, human topics | HNSW | -42.887 | -3398.6 | -41.16 | below 79,247 queries | below 88,844 queries | 1.35 |
| routed exact, human topics | IVF-Flat | -38.680 | -420.8 | -0.78 | below 10,878 queries | below 11,080 queries | 1.36 |
| routed exact, k-means | exact (flat) | +137.298 | +22.6 | +0.91 | after 165 queries | after 231 queries | 1.00 |
| routed exact, k-means | HNSW | -11.019 | -3371.8 | -41.23 | below 305,997 queries | below 343,419 queries | 0.98 |
| routed exact, k-means | IVF-Flat | -6.813 | -393.9 | -0.86 | below 57,819 queries | below 59,081 queries | 0.99 |
| routed HNSW, human topics | exact (flat) | +148.192 | +3326.9 | +55.89 | after 22,450 queries | after 26,221 queries | 1.39 |
| routed HNSW, human topics | HNSW | -0.125 | -67.5 | +13.75 | below 540,472 queries | never | 1.37 |
| routed HNSW, human topics | IVF-Flat | +4.081 | +2910.3 | +54.12 | after 713,090 queries | after 845,707 queries | 1.38 |
| routed HNSW, k-means | exact (flat) | +147.219 | +1477.4 | +6.33 | after 10,036 queries | after 10,465 queries | 1.02 |
| routed HNSW, k-means | HNSW | -1.098 | -1917.0 | -35.81 | below 1,746,255 queries | below 2,072,485 queries | 1.00 |
| routed HNSW, k-means | IVF-Flat | +3.109 | +1060.9 | +4.56 | after 341,287 queries | after 355,964 queries | 1.01 |

**neighbour retention@10 ≥ 0.9, narrow queries** (n = 1537). Cheapest: exact (flat) 149.36 ms, HNSW 0.97 ms †, IVF-Flat 3.87 ms, routed exact, human topics 44.24 ms, routed exact, k-means 9.23 ms, routed HNSW, human topics 1.59 ms, routed HNSW, k-means 2.02 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +105.117 | -4.2 | +0.98 | always | after 53 queries | 1.37 |
| routed exact, human topics | HNSW | -43.269 | -3398.6 | -41.16 | below 78,546 queries | below 88,058 queries | 1.35 |
| routed exact, human topics | IVF-Flat | -40.370 | -420.8 | -0.78 | below 10,423 queries | below 10,616 queries | 1.36 |
| routed exact, k-means | exact (flat) | +140.129 | +22.6 | +0.91 | after 161 queries | after 226 queries | 1.00 |
| routed exact, k-means | HNSW | -8.257 | -3371.8 | -41.23 | below 408,338 queries | below 458,274 queries | 0.98 |
| routed exact, k-means | IVF-Flat | -5.358 | -393.9 | -0.86 | below 73,511 queries | below 75,115 queries | 0.99 |
| routed HNSW, human topics | exact (flat) | +147.774 | +3326.9 | +55.89 | after 22,513 queries | after 26,295 queries | 1.39 |
| routed HNSW, human topics | HNSW | -0.612 | -67.5 | +13.75 | below 110,308 queries | never | 1.37 |
| routed HNSW, human topics | IVF-Flat | +2.287 | +2910.3 | +54.12 | after 1,272,822 queries | after 1,509,536 queries | 1.38 |
| routed HNSW, k-means | exact (flat) | +147.337 | +1477.4 | +6.33 | after 10,028 queries | after 10,457 queries | 1.02 |
| routed HNSW, k-means | HNSW | -1.050 | -1917.0 | -35.81 | below 1,826,172 queries | below 2,167,331 queries | 1.00 |
| routed HNSW, k-means | IVF-Flat | +1.849 | +1060.9 | +4.56 | after 573,723 queries | after 598,397 queries | 1.01 |

**neighbour retention@10 ≥ 0.9, broad queries** (n = 82). Cheapest: exact (flat) 153.90 ms, HNSW 2.09 ms, IVF-Flat 9.91 ms, routed exact, human topics 112.47 ms, routed exact, k-means 31.03 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +41.432 | -4.2 | +0.98 | always | after 135 queries | 1.37 |
| routed exact, human topics | HNSW | -110.376 | -3398.6 | -41.16 | below 30,791 queries | below 34,520 queries | 1.35 |
| routed exact, human topics | IVF-Flat | -102.565 | -420.8 | -0.78 | below 4,102 queries | below 4,179 queries | 1.36 |
| routed exact, k-means | exact (flat) | +122.875 | +22.6 | +0.91 | after 184 queries | after 258 queries | 1.00 |
| routed exact, k-means | HNSW | -28.933 | -3371.8 | -41.23 | below 116,536 queries | below 130,787 queries | 0.98 |
| routed exact, k-means | IVF-Flat | -21.122 | -393.9 | -0.86 | below 18,649 queries | below 19,056 queries | 0.99 |

**neighbour retention@10 ≥ 0.95, mixed queries** (n = 2000). Cheapest: exact (flat) 149.81 ms, HNSW 1.49 ms, IVF-Flat 9.79 ms, routed exact, human topics 44.38 ms, routed exact, k-means 18.65 ms, routed HNSW, human topics 2.43 ms, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +105.431 | -4.2 | +0.98 | always | after 53 queries | 1.37 |
| routed exact, human topics | HNSW | -42.887 | -3398.6 | -41.16 | below 79,247 queries | below 88,844 queries | 1.35 |
| routed exact, human topics | IVF-Flat | -34.590 | -420.8 | -0.78 | below 12,164 queries | below 12,390 queries | 1.36 |
| routed exact, k-means | exact (flat) | +131.160 | +22.6 | +0.91 | after 172 queries | after 242 queries | 1.00 |
| routed exact, k-means | HNSW | -17.157 | -3371.8 | -41.23 | below 196,526 queries | below 220,559 queries | 0.98 |
| routed exact, k-means | IVF-Flat | -8.861 | -393.9 | -0.86 | below 44,456 queries | below 45,425 queries | 0.99 |
| routed HNSW, human topics | exact (flat) | +147.374 | +3326.9 | +55.89 | after 22,574 queries | after 26,367 queries | 1.39 |
| routed HNSW, human topics | HNSW | -0.943 | -67.5 | +13.75 | below 71,644 queries | never | 1.37 |
| routed HNSW, human topics | IVF-Flat | +7.353 | +2910.3 | +54.12 | after 395,776 queries | after 469,381 queries | 1.38 |

**neighbour retention@10 ≥ 0.95, narrow queries** (n = 1537). Cheapest: exact (flat) 149.36 ms, HNSW 1.49 ms, IVF-Flat 5.68 ms, routed exact, human topics 44.24 ms, routed exact, k-means 18.48 ms, routed HNSW, human topics 1.59 ms, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +105.117 | -4.2 | +0.98 | always | after 53 queries | 1.37 |
| routed exact, human topics | HNSW | -42.752 | -3398.6 | -41.16 | below 79,497 queries | below 89,124 queries | 1.35 |
| routed exact, human topics | IVF-Flat | -38.558 | -420.8 | -0.78 | below 10,912 queries | below 11,115 queries | 1.36 |
| routed exact, k-means | exact (flat) | +130.878 | +22.6 | +0.91 | after 173 queries | after 242 queries | 1.00 |
| routed exact, k-means | HNSW | -16.991 | -3371.8 | -41.23 | below 198,444 queries | below 222,713 queries | 0.98 |
| routed exact, k-means | IVF-Flat | -12.797 | -393.9 | -0.86 | below 30,780 queries | below 31,452 queries | 0.99 |
| routed HNSW, human topics | exact (flat) | +147.774 | +3326.9 | +55.89 | after 22,513 queries | after 26,295 queries | 1.39 |
| routed HNSW, human topics | HNSW | -0.095 | -67.5 | +13.75 | below 710,571 queries | never | 1.37 |
| routed HNSW, human topics | IVF-Flat | +4.099 | +2910.3 | +54.12 | after 710,081 queries | after 842,139 queries | 1.38 |

**neighbour retention@10 ≥ 0.95, broad queries** (n = 82). Cheapest: exact (flat) 153.90 ms, HNSW 3.56 ms, IVF-Flat none, routed exact, human topics 128.93 ms, routed exact, k-means 51.85 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +24.975 | -4.2 | +0.98 | always | after 225 queries | 1.37 |
| routed exact, human topics | HNSW | -125.371 | -3398.6 | -41.16 | below 27,109 queries | below 30,391 queries | 1.35 |
| routed exact, k-means | exact (flat) | +102.054 | +22.6 | +0.91 | after 222 queries | after 311 queries | 1.00 |
| routed exact, k-means | HNSW | -48.292 | -3371.8 | -41.23 | below 69,821 queries | below 78,360 queries | 0.98 |

### Latency–retention Pareto front (mixed queries)

| Latency ms | Retention@10 | Family | Setting |
|---|---|---|---|
| 0.917 | 0.614 | routed HNSW, k-means | [1, 32] |
| 0.973 | 0.894 | HNSW | 16 |
| 1.490 | 0.952 | HNSW | 32 |
| 1.859 | 0.982 | HNSW | 64 |
| 3.538 | 0.995 | HNSW | 128 |
| 5.175 | 0.999 | HNSW | 256 |
| 149.807 | 1.000 | exact (flat) | None |

## cqadupstack

457,199 documents x 384, 2000 sampled queries, 12 human topics (1.00 per document); k-means with the same number of clusters (fit 0.7 CPU s on 50,000 documents). Query mixes by how many human topics the exact top-10 spans: narrow (1 topic) 1296, broad (3+) 314.

### Build, update and storage

| Family | Build CPU s | + clustering / labelling CPU s | Update (1%) CPU s | Stored vectors | Index MB | Warm-up before timing |
|---|---|---|---|---|---|---|
| exact (flat) | 1.2 | 0.0 | 0.28 | 457,199 | 706 | 50 queries |
| HNSW | 3596.6 | 0.0 | 48.12 | 457,199 | 830 | 0 queries |
| IVF-Flat | 266.6 | 0.0 | 0.92 | 457,199 | 713 | 50 queries |
| routed exact, human topics | 1.1 | 0.0 | 0.20 | 457,199 | 706 | 50 queries |
| routed exact, k-means | 1.0 | 5.7 | 0.12 | 457,199 | 706 | 50 queries |
| routed HNSW, human topics | 2520.0 | 0.0 | 49.36 | 457,199 | 830 | 0 queries |
| routed HNSW, k-means | 2511.0 | 5.7 | 40.89 | 457,199 | 830 | 0 queries |

Measured without warm-up (first run): HNSW, routed HNSW, human topics, routed HNSW, k-means. Their first setting can be slower than it should be (cold caches); a selected setting marked † is such a first setting.

### All configurations (mixed queries)

| Family | Setting | Latency ms | p95 ms | Retention@10 | nDCG@10 | Scanned share |
|---|---|---|---|---|---|---|
| exact (flat) | – | 58.381 | 60.704 | 1.000 | 0.3796 | – |
| HNSW | ef=16 | 0.213 | 0.378 | 0.892 | 0.3607 | – |
| HNSW | ef=32 | 0.335 | 0.562 | 0.952 | 0.3719 | – |
| HNSW | ef=64 | 0.638 | 1.013 | 0.981 | 0.3746 | – |
| HNSW | ef=128 | 0.883 | 1.270 | 0.993 | 0.3775 | – |
| HNSW | ef=256 | 1.543 | 2.200 | 0.998 | 0.3790 | – |
| IVF-Flat | nprobe=1 | 0.216 | 0.331 | 0.415 | 0.2070 | – |
| IVF-Flat | nprobe=2 | 0.314 | 0.733 | 0.550 | 0.2552 | – |
| IVF-Flat | nprobe=4 | 0.381 | 0.633 | 0.670 | 0.2889 | – |
| IVF-Flat | nprobe=8 | 0.530 | 0.664 | 0.767 | 0.3188 | – |
| IVF-Flat | nprobe=16 | 0.815 | 0.999 | 0.846 | 0.3444 | – |
| IVF-Flat | nprobe=32 | 1.313 | 1.561 | 0.906 | 0.3552 | – |
| IVF-Flat | nprobe=64 | 2.313 | 2.685 | 0.949 | 0.3662 | – |
| routed exact, human topics | r=1 | 5.544 | 8.762 | 0.770 | 0.3073 | 0.092 |
| routed exact, human topics | r=2 | 10.062 | 14.404 | 0.893 | 0.3463 | 0.174 |
| routed exact, human topics | r=3 | 14.825 | 19.043 | 0.940 | 0.3580 | 0.259 |
| routed exact, human topics | r=4 | 20.317 | 24.310 | 0.966 | 0.3681 | 0.345 |
| routed exact, human topics | r=5 | 31.815 | 38.300 | 0.979 | 0.3725 | 0.429 |
| routed exact, human topics | r=6 | 29.619 | 32.816 | 0.986 | 0.3739 | 0.512 |
| routed exact, human topics | r=8 | 39.113 | 42.726 | 0.996 | 0.3788 | 0.678 |
| routed exact, human topics | r=10 | 48.773 | 52.990 | 0.999 | 0.3796 | 0.844 |
| routed exact, k-means | r=1 | 5.790 | 9.015 | 0.786 | 0.3119 | 0.090 |
| routed exact, k-means | r=2 | 10.708 | 14.094 | 0.921 | 0.3518 | 0.178 |
| routed exact, k-means | r=3 | 15.508 | 18.889 | 0.962 | 0.3642 | 0.266 |
| routed exact, k-means | r=4 | 21.260 | 26.744 | 0.978 | 0.3701 | 0.353 |
| routed exact, k-means | r=5 | 29.151 | 39.448 | 0.989 | 0.3757 | 0.440 |
| routed exact, k-means | r=6 | 30.922 | 35.562 | 0.993 | 0.3766 | 0.526 |
| routed exact, k-means | r=8 | 40.706 | 45.313 | 0.997 | 0.3789 | 0.698 |
| routed exact, k-means | r=10 | 50.405 | 53.990 | 1.000 | 0.3796 | 0.860 |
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

Routed cheaper overall = when the routed index uses less total compute (build + queries) than the baseline: *after Q* queries* (faster queries repay a dearer build; Q* = pre-registered break-even), *below N queries* (cheaper build but slower queries: the baseline catches up after N queries), *always* or *never*; also with 10 update batches of 1%.

**neighbour retention@10 ≥ 0.9, mixed queries** (n = 2000). Cheapest: exact (flat) 58.38 ms, HNSW 0.34 ms, IVF-Flat 1.31 ms, routed exact, human topics 14.82 ms, routed exact, k-means 10.71 ms, routed HNSW, human topics 0.86 ms, routed HNSW, k-means 0.92 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +43.556 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, human topics | HNSW | -14.489 | -3595.5 | -47.92 | below 248,147 queries | below 281,221 queries | 0.85 |
| routed exact, human topics | IVF-Flat | -13.512 | -265.6 | -0.72 | below 19,655 queries | below 20,187 queries | 0.99 |
| routed exact, k-means | exact (flat) | +47.673 | +5.5 | -0.16 | after 115 queries | after 83 queries | 1.00 |
| routed exact, k-means | HNSW | -10.372 | -3589.8 | -48.00 | below 346,094 queries | below 392,370 queries | 0.85 |
| routed exact, k-means | IVF-Flat | -9.395 | -259.9 | -0.80 | below 27,662 queries | below 28,510 queries | 0.99 |
| routed HNSW, human topics | exact (flat) | +57.526 | +2518.7 | +49.08 | after 43,784 queries | after 52,316 queries | 1.18 |
| routed HNSW, human topics | HNSW | -0.520 | -1076.6 | +1.23 | below 2,070,893 queries | below 2,047,149 queries | 1.00 |
| routed HNSW, human topics | IVF-Flat | +0.457 | +2253.3 | +48.44 | after 4,926,430 queries | after 5,985,415 queries | 1.17 |
| routed HNSW, k-means | exact (flat) | +57.465 | +2515.5 | +40.61 | after 43,773 queries | after 50,840 queries | 1.18 |
| routed HNSW, k-means | HNSW | -0.580 | -1079.9 | -7.23 | below 1,860,332 queries | below 1,984,959 queries | 1.00 |
| routed HNSW, k-means | IVF-Flat | +0.397 | +2250.1 | +39.97 | after 5,670,556 queries | after 6,677,838 queries | 1.17 |

**neighbour retention@10 ≥ 0.9, narrow queries** (n = 1296). Cheapest: exact (flat) 58.33 ms, HNSW 0.21 ms †, IVF-Flat 1.33 ms, routed exact, human topics 10.21 ms, routed exact, k-means 10.61 ms, routed HNSW, human topics 0.63 ms, routed HNSW, k-means 0.62 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +48.126 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, human topics | HNSW | -9.999 | -3595.5 | -47.92 | below 359,579 queries | below 407,505 queries | 0.85 |
| routed exact, human topics | IVF-Flat | -8.877 | -265.6 | -0.72 | below 29,918 queries | below 30,728 queries | 0.99 |
| routed exact, k-means | exact (flat) | +47.724 | +5.5 | -0.16 | after 115 queries | after 83 queries | 1.00 |
| routed exact, k-means | HNSW | -10.401 | -3589.8 | -48.00 | below 345,144 queries | below 391,294 queries | 0.85 |
| routed exact, k-means | IVF-Flat | -9.279 | -259.9 | -0.80 | below 28,010 queries | below 28,868 queries | 0.99 |
| routed HNSW, human topics | exact (flat) | +57.704 | +2518.7 | +49.08 | after 43,649 queries | after 52,154 queries | 1.18 |
| routed HNSW, human topics | HNSW | -0.421 | -1076.6 | +1.23 | below 2,554,993 queries | below 2,525,698 queries | 1.00 |
| routed HNSW, human topics | IVF-Flat | +0.701 | +2253.3 | +48.44 | after 3,214,484 queries | after 3,905,468 queries | 1.17 |
| routed HNSW, k-means | exact (flat) | +57.706 | +2515.5 | +40.61 | after 43,591 queries | after 50,628 queries | 1.18 |
| routed HNSW, k-means | HNSW | -0.419 | -1079.9 | -7.23 | below 2,579,393 queries | below 2,752,192 queries | 1.00 |
| routed HNSW, k-means | IVF-Flat | +0.704 | +2250.1 | +39.97 | after 3,197,418 queries | after 3,765,387 queries | 1.17 |

**neighbour retention@10 ≥ 0.9, broad queries** (n = 314). Cheapest: exact (flat) 58.61 ms, HNSW 0.71 ms, IVF-Flat none, routed exact, human topics 28.08 ms, routed exact, k-means 21.36 ms, routed HNSW, human topics none, routed HNSW, k-means 1.87 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +30.532 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, human topics | HNSW | -27.361 | -3595.5 | -47.92 | below 131,409 queries | below 148,923 queries | 0.85 |
| routed exact, k-means | exact (flat) | +37.251 | +5.5 | -0.16 | after 148 queries | after 106 queries | 1.00 |
| routed exact, k-means | HNSW | -20.643 | -3589.8 | -48.00 | below 173,898 queries | below 197,149 queries | 0.85 |
| routed HNSW, k-means | exact (flat) | +56.734 | +2515.5 | +40.61 | after 44,337 queries | after 51,495 queries | 1.18 |
| routed HNSW, k-means | HNSW | -1.160 | -1079.9 | -7.23 | below 931,269 queries | below 993,657 queries | 1.00 |

**neighbour retention@10 ≥ 0.95, mixed queries** (n = 2000). Cheapest: exact (flat) 58.38 ms, HNSW 0.34 ms, IVF-Flat none, routed exact, human topics 20.32 ms, routed exact, k-means 15.51 ms, routed HNSW, human topics 1.88 ms, routed HNSW, k-means 1.24 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +38.065 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, human topics | HNSW | -19.981 | -3595.5 | -47.92 | below 179,945 queries | below 203,928 queries | 0.85 |
| routed exact, k-means | exact (flat) | +42.873 | +5.5 | -0.16 | after 128 queries | after 92 queries | 1.00 |
| routed exact, k-means | HNSW | -15.173 | -3589.8 | -48.00 | below 236,596 queries | below 268,231 queries | 0.85 |
| routed HNSW, human topics | exact (flat) | +56.503 | +2518.7 | +49.08 | after 44,577 queries | after 53,263 queries | 1.18 |
| routed HNSW, human topics | HNSW | -1.543 | -1076.6 | +1.23 | below 697,843 queries | below 689,842 queries | 1.00 |
| routed HNSW, k-means | exact (flat) | +57.145 | +2515.5 | +40.61 | after 44,019 queries | after 51,125 queries | 1.18 |
| routed HNSW, k-means | HNSW | -0.901 | -1079.9 | -7.23 | below 1,198,484 queries | below 1,278,773 queries | 1.00 |

**neighbour retention@10 ≥ 0.95, narrow queries** (n = 1296). Cheapest: exact (flat) 58.33 ms, HNSW 0.32 ms, IVF-Flat 2.33 ms, routed exact, human topics 10.21 ms, routed exact, k-means 10.61 ms, routed HNSW, human topics 0.85 ms, routed HNSW, k-means 0.90 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +48.126 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, human topics | HNSW | -9.889 | -3595.5 | -47.92 | below 363,578 queries | below 412,037 queries | 0.85 |
| routed exact, human topics | IVF-Flat | -7.875 | -265.6 | -0.72 | below 33,723 queries | below 34,636 queries | 0.99 |
| routed exact, k-means | exact (flat) | +47.724 | +5.5 | -0.16 | after 115 queries | after 83 queries | 1.00 |
| routed exact, k-means | HNSW | -10.291 | -3589.8 | -48.00 | below 348,833 queries | below 395,476 queries | 0.85 |
| routed exact, k-means | IVF-Flat | -8.277 | -259.9 | -0.80 | below 31,399 queries | below 32,362 queries | 0.99 |
| routed HNSW, human topics | exact (flat) | +57.481 | +2518.7 | +49.08 | after 43,819 queries | after 52,357 queries | 1.18 |
| routed HNSW, human topics | HNSW | -0.534 | -1076.6 | +1.23 | below 2,014,522 queries | below 1,991,425 queries | 1.00 |
| routed HNSW, human topics | IVF-Flat | +1.480 | +2253.3 | +48.44 | after 1,522,965 queries | after 1,850,342 queries | 1.17 |
| routed HNSW, k-means | exact (flat) | +57.433 | +2515.5 | +40.61 | after 43,798 queries | after 50,869 queries | 1.18 |
| routed HNSW, k-means | HNSW | -0.583 | -1079.9 | -7.23 | below 1,853,738 queries | below 1,977,924 queries | 1.00 |
| routed HNSW, k-means | IVF-Flat | +1.431 | +2250.1 | +39.97 | after 1,571,875 queries | after 1,851,094 queries | 1.17 |

**neighbour retention@10 ≥ 0.95, broad queries** (n = 314). Cheapest: exact (flat) 58.61 ms, HNSW 1.03 ms, IVF-Flat none, routed exact, human topics 39.19 ms, routed exact, k-means 29.05 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +19.423 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, human topics | HNSW | -38.152 | -3595.5 | -47.92 | below 94,242 queries | below 106,803 queries | 0.85 |
| routed exact, k-means | exact (flat) | +29.558 | +5.5 | -0.16 | after 186 queries | after 133 queries | 1.00 |
| routed exact, k-means | HNSW | -28.017 | -3589.8 | -48.00 | below 128,133 queries | below 145,265 queries | 0.85 |

### Cheapest configuration per family and break-even (nDCG@10 / exact nDCG@10)

Routed cheaper overall = when the routed index uses less total compute (build + queries) than the baseline: *after Q* queries* (faster queries repay a dearer build; Q* = pre-registered break-even), *below N queries* (cheaper build but slower queries: the baseline catches up after N queries), *always* or *never*; also with 10 update batches of 1%.

**nDCG@10 / exact nDCG@10 ≥ 0.95, mixed queries** (n = 2000). Cheapest: exact (flat) 58.38 ms, HNSW 0.21 ms †, IVF-Flat 2.31 ms, routed exact, human topics 20.32 ms, routed exact, k-means 15.51 ms, routed HNSW, human topics 1.12 ms, routed HNSW, k-means 1.24 ms.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +38.065 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, human topics | HNSW | -20.103 | -3595.5 | -47.92 | below 178,852 queries | below 202,689 queries | 0.85 |
| routed exact, human topics | IVF-Flat | -18.003 | -265.6 | -0.72 | below 14,752 queries | below 15,151 queries | 0.99 |
| routed exact, k-means | exact (flat) | +42.873 | +5.5 | -0.16 | after 128 queries | after 92 queries | 1.00 |
| routed exact, k-means | HNSW | -15.295 | -3589.8 | -48.00 | below 234,706 queries | below 266,089 queries | 0.85 |
| routed exact, k-means | IVF-Flat | -13.195 | -259.9 | -0.80 | below 19,697 queries | below 20,300 queries | 0.99 |
| routed HNSW, human topics | exact (flat) | +57.263 | +2518.7 | +49.08 | after 43,985 queries | after 52,555 queries | 1.18 |
| routed HNSW, human topics | HNSW | -0.904 | -1076.6 | +1.23 | below 1,190,304 queries | below 1,176,656 queries | 1.00 |
| routed HNSW, human topics | IVF-Flat | +1.196 | +2253.3 | +48.44 | after 1,884,358 queries | after 2,289,420 queries | 1.17 |
| routed HNSW, k-means | exact (flat) | +57.145 | +2515.5 | +40.61 | after 44,019 queries | after 51,125 queries | 1.18 |
| routed HNSW, k-means | HNSW | -1.023 | -1079.9 | -7.23 | below 1,055,426 queries | below 1,126,131 queries | 1.00 |
| routed HNSW, k-means | IVF-Flat | +1.077 | +2250.1 | +39.97 | after 2,088,956 queries | after 2,460,025 queries | 1.17 |

**nDCG@10 / exact nDCG@10 ≥ 0.98, mixed queries** (n = 2000). Cheapest: exact (flat) 58.38 ms, HNSW 0.64 ms, IVF-Flat none, routed exact, human topics 29.62 ms, routed exact, k-means 29.15 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +28.762 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, human topics | HNSW | -28.981 | -3595.5 | -47.92 | below 124,064 queries | below 140,599 queries | 0.85 |
| routed exact, k-means | exact (flat) | +29.230 | +5.5 | -0.16 | after 188 queries | after 135 queries | 1.00 |
| routed exact, k-means | HNSW | -28.514 | -3589.8 | -48.00 | below 125,899 queries | below 142,733 queries | 0.85 |

**nDCG@10 / exact nDCG@10 ≥ 1.0, mixed queries** (n = 2000). Cheapest: exact (flat) 58.38 ms, HNSW none, IVF-Flat none, routed exact, human topics 48.77 ms, routed exact, k-means 50.40 ms, routed HNSW, human topics none, routed HNSW, k-means none.

| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | Routed cheaper overall | … with 10 updates | Storage × |
|---|---|---|---|---|---|---|---|
| routed exact, human topics | exact (flat) | +9.608 | -0.2 | -0.08 | always | always | 1.00 |
| routed exact, k-means | exact (flat) | +7.976 | +5.5 | -0.16 | after 690 queries | after 494 queries | 1.00 |

### Latency–retention Pareto front (mixed queries)

| Latency ms | Retention@10 | Family | Setting |
|---|---|---|---|
| 0.213 | 0.892 | HNSW | 16 |
| 0.335 | 0.952 | HNSW | 32 |
| 0.638 | 0.981 | HNSW | 64 |
| 0.883 | 0.993 | HNSW | 128 |
| 1.543 | 0.998 | HNSW | 256 |
| 48.773 | 0.999 | routed exact, human topics | [10, 0] |
| 50.405 | 1.000 | routed exact, k-means | [10, 0] |
| 58.381 | 1.000 | exact (flat) | None |

![Latency vs neighbour retention](figures/phase5_pareto.png)

Latency per query (one thread, log scale) against neighbour retention@10 for every configuration; dotted lines at 0.90 and 0.95.

