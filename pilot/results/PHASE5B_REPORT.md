# Phase 5B report: recall–token frontier and lifecycle costs (RQ2)

Generated 2026-12-01 04:26 UTC from `results/phase5b_results.json`. Protocol: `results/phase5b_protocol.md`. Each ranking (held-out hybrid, Phase 2 parameters; filters keep a subset and never re-rank) is read top-down as a prompt; a chunk costs its token length + 8. Recall counts the unit's relevant chunks. Δ recall@4k: paired cluster bootstrap vs unfiltered, Holm over the 20 filters of a dataset. Token saving: among units that reach 80% recall both unfiltered and filtered (conditional on reaching, so it favours aggressive filters; read it with the reach column).

## ClimRetrieve R (per report)

123 units (16 bootstrap clusters). Tokenizer o200k_base; chunks: median 271, mean 243, 95th percentile 314 tokens (+8 per chunk).

| Filter | Target | capped R@50 | Reach 80% | Median tokens to 80% | Recall @1k | @2k | @4k | @8k | Δ recall@4k [95% CI] | p Holm | Δ reach 80% | Token saving to 80% (both reach, n) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| unfiltered | – | 0.844 | 1.000 | 7,186 | 0.287 | 0.402 | **0.560** | 0.727 | – | – | – | – |
| taxonomy, leaves | 0.1 | 0.630 | 0.447 | unreachable | 0.258 | 0.365 | **0.510** | 0.608 | -0.050 [-0.101, +0.000] | 0.950 | -0.553 | +8.6% (55) |
| taxonomy, leaves | 0.25 | 0.731 | 0.602 | 8,623 | 0.274 | 0.384 | **0.561** | 0.687 | +0.001 [-0.054, +0.058] | 1.000 | -0.398 | +8.0% (74) |
| taxonomy, leaves | 0.5 | 0.813 | 0.756 | 6,903 | 0.290 | 0.410 | **0.573** | 0.731 | +0.014 [-0.008, +0.038] | 1.000 | -0.244 | +6.3% (93) |
| taxonomy, leaves | 0.75 | 0.832 | 0.911 | 6,903 | 0.291 | 0.403 | **0.560** | 0.733 | +0.000 [-0.002, +0.003] | 1.000 | -0.089 | +2.2% (112) |
| taxonomy, top level | 0.1 | 0.778 | 0.829 | 9,052 | 0.264 | 0.372 | **0.527** | 0.687 | -0.032 [-0.079, +0.002] | 1.000 | -0.171 | +5.2% (102) |
| taxonomy, top level | 0.25 | 0.798 | 0.862 | 8,581 | 0.273 | 0.386 | **0.539** | 0.704 | -0.020 [-0.050, +0.004] | 1.000 | -0.138 | +5.1% (106) |
| taxonomy, top level | 0.5 | 0.821 | 0.935 | 7,367 | 0.279 | 0.394 | **0.551** | 0.721 | -0.009 [-0.037, +0.012] | 1.000 | -0.065 | +3.1% (115) |
| taxonomy, top level | 0.75 | 0.829 | 0.976 | 7,367 | 0.279 | 0.394 | **0.559** | 0.709 | -0.001 [-0.027, +0.020] | 1.000 | -0.024 | +1.2% (120) |
| k-means, flat | 0.1 | 0.766 | 0.732 | 8,192 | 0.269 | 0.391 | **0.523** | 0.693 | -0.037 [-0.078, -0.009] | 0.020 | -0.268 | +10.1% (90) |
| k-means, flat | 0.25 | 0.787 | 0.789 | 7,352 | 0.276 | 0.396 | **0.540** | 0.716 | -0.019 [-0.051, +0.004] | 1.000 | -0.211 | +8.1% (97) |
| k-means, flat | 0.5 | 0.817 | 0.870 | 7,776 | 0.291 | 0.410 | **0.559** | 0.710 | -0.001 [-0.012, +0.007] | 1.000 | -0.130 | +4.5% (107) |
| k-means, flat | 0.75 | 0.852 | 0.951 | 7,166 | 0.287 | 0.403 | **0.561** | 0.733 | +0.001 [+0.000, +0.004] | 1.000 | -0.049 | +1.9% (117) |
| k-means, hierarchical leaves | 0.1 | 0.745 | 0.667 | 8,378 | 0.272 | 0.394 | **0.527** | 0.691 | -0.033 [-0.083, +0.010] | 1.000 | -0.333 | +8.8% (82) |
| k-means, hierarchical leaves | 0.25 | 0.808 | 0.772 | 6,736 | 0.291 | 0.416 | **0.565** | 0.747 | +0.005 [-0.020, +0.028] | 1.000 | -0.228 | +7.3% (95) |
| k-means, hierarchical leaves | 0.5 | 0.823 | 0.862 | 6,907 | 0.291 | 0.408 | **0.559** | 0.733 | -0.001 [-0.012, +0.006] | 1.000 | -0.138 | +4.9% (106) |
| k-means, hierarchical leaves | 0.75 | 0.833 | 0.951 | 7,367 | 0.291 | 0.403 | **0.557** | 0.718 | -0.003 [-0.014, +0.003] | 1.000 | -0.049 | +1.8% (117) |
| k-means, hierarchical top | 0.1 | 0.839 | 0.935 | 7,186 | 0.287 | 0.408 | **0.557** | 0.744 | -0.003 [-0.011, +0.000] | 1.000 | -0.065 | +5.1% (115) |
| k-means, hierarchical top | 0.25 | 0.839 | 0.935 | 7,186 | 0.287 | 0.408 | **0.557** | 0.744 | -0.003 [-0.011, +0.000] | 1.000 | -0.065 | +5.0% (115) |
| k-means, hierarchical top | 0.5 | 0.847 | 0.976 | 7,186 | 0.287 | 0.403 | **0.559** | 0.730 | -0.001 [-0.004, +0.000] | 1.000 | -0.024 | +2.5% (120) |
| k-means, hierarchical top | 0.75 | 0.845 | 1.000 | 7,186 | 0.287 | 0.402 | **0.560** | 0.727 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | +0.9% (123) |

**Lifecycle costs** (CPU seconds; the Windows CPU timer ticks about every 16 ms, so values below 0.05 s are approximate):

| Step | Cost |
|---|---|
| Count tokens of the corpus (8,464 chunks) | 2.02 s |
| Taxonomy labels for the corpus (τ choice + assignment) | 0.391 s |
| Taxonomy labels for a 1% update (85 chunks) | 0.0000 s |
| k-means fit + labels (flat and hierarchical) | 41.48 s |
| k-means labels for a 1% update | 0.0000 s |
| Route a query (taxonomy leaves, 50%) | 0.051 ms |
| Dense scoring per query: whole universe vs kept chunks (taxonomy leaves, 50%) | 0.257 ms vs 0.150 ms |

## ClimRetrieve G_annotated

16 units (16 bootstrap clusters). Tokenizer o200k_base; chunks: median 271, mean 243, 95th percentile 314 tokens (+8 per chunk).

| Filter | Target | capped R@50 | Reach 80% | Median tokens to 80% | Recall @1k | @2k | @4k | @8k | Δ recall@4k [95% CI] | p Holm | Δ reach 80% | Token saving to 80% (both reach, n) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| unfiltered | – | 0.343 | 1.000 | 158,908 | 0.059 | 0.105 | **0.165** | 0.233 | – | – | – | – |
| taxonomy, leaves | 0.1 | 0.323 | 0.250 | unreachable | 0.059 | 0.090 | **0.150** | 0.236 | -0.015 [-0.048, +0.006] | 1.000 | -0.750 | +8.6% (4) |
| taxonomy, leaves | 0.25 | 0.324 | 0.375 | unreachable | 0.044 | 0.090 | **0.150** | 0.239 | -0.015 [-0.048, +0.006] | 1.000 | -0.625 | +0.5% (6) |
| taxonomy, leaves | 0.5 | 0.343 | 0.812 | 148,634 | 0.059 | 0.105 | **0.165** | 0.236 | +0.000 [+0.000, +0.000] | 1.000 | -0.188 | -0.4% (13) |
| taxonomy, leaves | 0.75 | 0.343 | 1.000 | 155,339 | 0.059 | 0.105 | **0.165** | 0.233 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | +1.0% (16) |
| taxonomy, top level | 0.1 | 0.321 | 0.812 | 161,102 | 0.044 | 0.088 | **0.149** | 0.213 | -0.016 [-0.047, +0.000] | 1.000 | -0.188 | -7.4% (13) |
| taxonomy, top level | 0.25 | 0.321 | 0.812 | 161,102 | 0.044 | 0.088 | **0.149** | 0.213 | -0.016 [-0.047, +0.000] | 1.000 | -0.188 | -7.4% (13) |
| taxonomy, top level | 0.5 | 0.327 | 0.875 | 157,654 | 0.044 | 0.089 | **0.149** | 0.216 | -0.016 [-0.047, +0.000] | 1.000 | -0.125 | -1.9% (14) |
| taxonomy, top level | 0.75 | 0.327 | 0.938 | 159,000 | 0.044 | 0.089 | **0.149** | 0.216 | -0.016 [-0.047, +0.000] | 1.000 | -0.062 | -6.3% (15) |
| k-means, flat | 0.1 | 0.334 | 0.500 | unreachable | 0.044 | 0.089 | **0.154** | 0.245 | -0.011 [-0.045, +0.009] | 1.000 | -0.500 | +23.8% (8) |
| k-means, flat | 0.25 | 0.325 | 0.625 | 182,383 | 0.044 | 0.089 | **0.149** | 0.219 | -0.016 [-0.047, +0.000] | 1.000 | -0.375 | +7.6% (10) |
| k-means, flat | 0.5 | 0.343 | 0.938 | 147,952 | 0.059 | 0.105 | **0.165** | 0.233 | +0.000 [+0.000, +0.000] | 1.000 | -0.062 | +2.4% (15) |
| k-means, flat | 0.75 | 0.343 | 1.000 | 158,703 | 0.059 | 0.105 | **0.165** | 0.233 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | +1.2% (16) |
| k-means, hierarchical leaves | 0.1 | 0.332 | 0.500 | unreachable | 0.044 | 0.090 | **0.154** | 0.257 | -0.010 [-0.045, +0.010] | 1.000 | -0.500 | +17.0% (8) |
| k-means, hierarchical leaves | 0.25 | 0.344 | 0.750 | 180,737 | 0.059 | 0.106 | **0.167** | 0.236 | +0.002 [+0.000, +0.007] | 1.000 | -0.250 | +6.8% (12) |
| k-means, hierarchical leaves | 0.5 | 0.344 | 0.875 | 159,804 | 0.059 | 0.106 | **0.165** | 0.234 | +0.000 [+0.000, +0.000] | 1.000 | -0.125 | +3.0% (14) |
| k-means, hierarchical leaves | 0.75 | 0.343 | 1.000 | 157,158 | 0.059 | 0.105 | **0.165** | 0.233 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | +2.1% (16) |
| k-means, hierarchical top | 0.1 | 0.343 | 1.000 | 150,029 | 0.059 | 0.105 | **0.165** | 0.233 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | +0.8% (16) |
| k-means, hierarchical top | 0.25 | 0.343 | 1.000 | 150,029 | 0.059 | 0.105 | **0.165** | 0.233 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | +0.8% (16) |
| k-means, hierarchical top | 0.5 | 0.343 | 1.000 | 152,260 | 0.059 | 0.105 | **0.165** | 0.233 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | -0.3% (16) |
| k-means, hierarchical top | 0.75 | 0.343 | 1.000 | 155,567 | 0.059 | 0.105 | **0.165** | 0.233 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | -0.2% (16) |

**Lifecycle costs** (CPU seconds; the Windows CPU timer ticks about every 16 ms, so values below 0.05 s are approximate):

| Step | Cost |
|---|---|
| Count tokens of the corpus (8,464 chunks) | 1.95 s |
| Taxonomy labels for the corpus (τ choice + assignment) | 0.188 s |
| Taxonomy labels for a 1% update (85 chunks) | 0.0000 s |
| k-means fit + labels (flat and hierarchical) | 44.86 s |
| k-means labels for a 1% update | 0.0000 s |
| Route a query (taxonomy leaves, 50%) | 0.424 ms |
| Dense scoring per query: whole universe vs kept chunks (taxonomy leaves, 50%) | 4.992 ms vs 3.363 ms |

## SciFact

300 units (300 bootstrap clusters). Tokenizer o200k_base; chunks: median 301, mean 323, 95th percentile 546 tokens (+8 per chunk).

| Filter | Target | nDCG@10 | Reach 80% | Median tokens to 80% | Recall @1k | @2k | @4k | @8k | Δ recall@4k [95% CI] | p Holm | Δ reach 80% | Token saving to 80% (both reach, n) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| unfiltered | – | 0.735 | 1.000 | 525 | 0.720 | 0.811 | **0.877** | 0.926 | – | – | – | – |
| taxonomy, leaves | 0.1 | 0.607 | 0.783 | 672 | 0.603 | 0.673 | **0.722** | 0.749 | -0.155 [-0.202, -0.110] | <0.001 | -0.217 | +5.2% (235) |
| taxonomy, leaves | 0.25 | 0.647 | 0.850 | 607 | 0.642 | 0.713 | **0.766** | 0.794 | -0.111 [-0.151, -0.073] | <0.001 | -0.150 | +4.4% (255) |
| taxonomy, leaves | 0.5 | 0.685 | 0.920 | 546 | 0.678 | 0.756 | **0.815** | 0.853 | -0.062 [-0.097, -0.033] | <0.001 | -0.080 | +2.3% (276) |
| taxonomy, leaves | 0.75 | 0.717 | 0.980 | 530 | 0.706 | 0.796 | **0.857** | 0.906 | -0.020 [-0.037, -0.007] | 0.025 | -0.020 | +0.4% (294) |
| taxonomy, top level | 0.1 | 0.619 | 0.830 | 646 | 0.636 | 0.693 | **0.754** | 0.787 | -0.123 [-0.164, -0.084] | <0.001 | -0.170 | +3.2% (249) |
| taxonomy, top level | 0.25 | 0.661 | 0.890 | 602 | 0.670 | 0.734 | **0.800** | 0.833 | -0.077 [-0.112, -0.045] | <0.001 | -0.110 | +2.7% (267) |
| taxonomy, top level | 0.5 | 0.661 | 0.890 | 602 | 0.670 | 0.734 | **0.800** | 0.833 | -0.077 [-0.112, -0.045] | <0.001 | -0.110 | +2.7% (267) |
| taxonomy, top level | 0.75 | 0.714 | 0.973 | 530 | 0.710 | 0.787 | **0.854** | 0.901 | -0.023 [-0.042, -0.007] | 0.012 | -0.027 | +0.7% (292) |
| k-means, flat | 0.1 | 0.655 | 0.847 | 574 | 0.643 | 0.714 | **0.765** | 0.806 | -0.112 [-0.152, -0.075] | <0.001 | -0.153 | +3.8% (254) |
| k-means, flat | 0.25 | 0.702 | 0.913 | 526 | 0.691 | 0.766 | **0.825** | 0.865 | -0.052 [-0.080, -0.027] | <0.001 | -0.087 | +2.1% (274) |
| k-means, flat | 0.5 | 0.725 | 0.967 | 525 | 0.713 | 0.801 | **0.860** | 0.899 | -0.017 [-0.037, +0.000] | 0.222 | -0.033 | +0.8% (290) |
| k-means, flat | 0.75 | 0.733 | 0.990 | 522 | 0.720 | 0.811 | **0.874** | 0.919 | -0.003 [-0.017, +0.007] | 1.000 | -0.010 | +0.3% (297) |
| k-means, hierarchical leaves | 0.1 | 0.618 | 0.793 | 671 | 0.604 | 0.672 | **0.720** | 0.754 | -0.157 [-0.200, -0.117] | <0.001 | -0.207 | +3.5% (238) |
| k-means, hierarchical leaves | 0.25 | 0.709 | 0.917 | 522 | 0.696 | 0.772 | **0.825** | 0.861 | -0.052 [-0.077, -0.030] | <0.001 | -0.083 | +1.2% (275) |
| k-means, hierarchical leaves | 0.5 | 0.724 | 0.973 | 522 | 0.710 | 0.790 | **0.856** | 0.905 | -0.021 [-0.038, -0.007] | 0.007 | -0.027 | -0.7% (292) |
| k-means, hierarchical leaves | 0.75 | 0.735 | 1.000 | 525 | 0.720 | 0.811 | **0.877** | 0.926 | +0.000 [+0.000, +0.000] | 1.000 | +0.000 | +0.0% (300) |
| k-means, hierarchical top | 0.1 | 0.682 | 0.877 | 534 | 0.669 | 0.737 | **0.783** | 0.830 | -0.094 [-0.128, -0.062] | <0.001 | -0.123 | +0.9% (263) |
| k-means, hierarchical top | 0.25 | 0.682 | 0.877 | 534 | 0.669 | 0.737 | **0.783** | 0.830 | -0.094 [-0.128, -0.062] | <0.001 | -0.123 | +0.9% (263) |
| k-means, hierarchical top | 0.5 | 0.708 | 0.937 | 525 | 0.689 | 0.766 | **0.829** | 0.878 | -0.048 [-0.073, -0.027] | <0.001 | -0.063 | +1.3% (281) |
| k-means, hierarchical top | 0.75 | 0.728 | 0.983 | 525 | 0.713 | 0.801 | **0.864** | 0.913 | -0.013 [-0.027, -0.003] | 0.184 | -0.017 | +0.2% (295) |

**Lifecycle costs** (CPU seconds; the Windows CPU timer ticks about every 16 ms, so values below 0.05 s are approximate):

| Step | Cost |
|---|---|
| Count tokens of the corpus (5,183 chunks) | 1.83 s |
| Taxonomy labels for the corpus (τ choice + assignment) | 0.016 s |
| Taxonomy labels for a 1% update (52 chunks) | 0.0000 s |
| k-means fit + labels (flat and hierarchical) | 36.33 s |
| k-means labels for a 1% update | 0.0000 s |
| Route a query (taxonomy leaves, 50%) | 0.276 ms |
| Dense scoring per query: whole universe vs kept chunks (taxonomy leaves, 50%) | 10.865 ms vs 6.486 ms |

