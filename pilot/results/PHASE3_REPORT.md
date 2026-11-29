# Phase 3 report: topic filters at matched selectivity (RQ1)

Generated 2026-11-29 19:32 UTC from `results/phase3_results.json`.
Protocol: `results/phase3_protocol.md`. Every filter keeps a subset of the same hybrid ranking (Phase 2's per-fold parameters) and never re-ranks it, so differences come only from which documents are removed. Random and oracle references keep the same number of documents as the filter they are compared with (100 seeds).

## Primary contrast (pre-registered)

Best matched filter chosen on each tune fold (nested), held out, vs unfiltered hybrid:

| Dataset | Selected (fold 0 / fold 1) | Filtered | Unfiltered | Ratio [95% CI] | Diff [95% CI] | p | Viable 95 / 98 / 100% |
|---|---|---|---|---|---|---|---|
| ClimRetrieve R (per report) | km_flat@0.75 / km_hier_leaf@0.5 | 0.819 | 0.844 | 0.971 [0.926, 1.000] | -0.025 [-0.062, +0.000] | 0.071 | yes / no / no |
| ClimRetrieve G_annotated (main corpus-wide) | km_hier_leaf@0.25 / km_hier_leaf@0.1 | 0.333 | 0.343 | 0.971 [0.895, 1.049] | -0.010 [-0.046, +0.015] | 0.753 | yes / no / no |
| ClimRetrieve G_full (secondary) | km_flat@0.1 / tax_leaf@0.25 | 0.128 | 0.138 | 0.928 [0.776, 1.222] | -0.010 [-0.048, +0.019] | 0.640 | no / no / no |
| SciFact | km_hier_leaf@0.75 / km_flat@0.75 | 0.733 | 0.735 | 0.997 [0.993, 1.000] | -0.002 [-0.005, +0.000] | 0.249 | yes / yes / no |

## ClimRetrieve R (per report)

123 units (16 bootstrap clusters), 8464 documents. Primary: capped R@50. Unfiltered hybrid: **0.844**.

| Filter | Target | Achieved selectivity | capped R@50 | Random (same size) | Oracle (same size) | Ratio vs unfiltered | Relevant kept (filter / random) | Harmful misses | Viable 98% | p Holm vs unfiltered | p Holm vs random |
|---|---|---|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.247 | **0.630** | 0.236 | 0.979 | 0.747 | 0.644 / 0.244 | 0.233 | no | <0.001 | <0.001 |
| taxonomy, leaves | 0.25 | 0.369 | **0.731** | 0.359 | 0.968 | 0.866 | 0.750 / 0.370 | 0.136 | no | <0.001 | <0.001 |
| taxonomy, leaves | 0.5 | 0.611 | **0.813** | 0.555 | 0.911 | 0.963 | 0.874 / 0.612 | 0.055 | no | 1.000 | <0.001 |
| taxonomy, leaves | 0.75 | 0.837 | **0.832** | 0.725 | 0.865 | 0.987 | 0.960 / 0.838 | 0.015 | yes | 1.000 | <0.001 |
| taxonomy, top level | 0.1 | 0.633 | **0.778** | 0.560 | 0.901 | 0.922 | 0.896 / 0.634 | 0.083 | no | 0.770 | <0.001 |
| taxonomy, top level | 0.25 | 0.648 | **0.798** | 0.575 | 0.900 | 0.946 | 0.917 / 0.649 | 0.063 | no | 0.832 | <0.001 |
| taxonomy, top level | 0.5 | 0.755 | **0.821** | 0.658 | 0.878 | 0.973 | 0.955 / 0.759 | 0.038 | no | 1.000 | <0.001 |
| taxonomy, top level | 0.75 | 0.940 | **0.829** | 0.804 | 0.853 | 0.982 | 0.979 / 0.942 | 0.018 | yes | 1.000 | 0.065 |
| k-means, flat | 0.1 | 0.373 | **0.766** | 0.339 | 0.953 | 0.908 | 0.825 / 0.365 | 0.100 | no | <0.001 | <0.001 |
| k-means, flat | 0.25 | 0.436 | **0.787** | 0.402 | 0.945 | 0.933 | 0.854 / 0.431 | 0.074 | no | 0.072 | <0.001 |
| k-means, flat | 0.5 | 0.610 | **0.817** | 0.545 | 0.906 | 0.968 | 0.920 / 0.604 | 0.042 | no | 0.705 | <0.001 |
| k-means, flat | 0.75 | 0.838 | **0.852** | 0.727 | 0.873 | 1.010 | 0.980 / 0.836 | 0.000 | yes | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.1 | 0.358 | **0.745** | 0.330 | 0.953 | 0.883 | 0.795 / 0.355 | 0.119 | no | <0.001 | <0.001 |
| k-means, hierarchical leaves | 0.25 | 0.443 | **0.808** | 0.408 | 0.939 | 0.958 | 0.876 / 0.441 | 0.050 | no | 0.288 | <0.001 |
| k-means, hierarchical leaves | 0.5 | 0.609 | **0.823** | 0.552 | 0.907 | 0.975 | 0.918 / 0.610 | 0.031 | no | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.75 | 0.831 | **0.833** | 0.728 | 0.872 | 0.987 | 0.973 / 0.833 | 0.012 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.1 | 0.663 | **0.839** | 0.581 | 0.903 | 0.995 | 0.966 / 0.657 | 0.019 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.25 | 0.670 | **0.839** | 0.587 | 0.900 | 0.995 | 0.966 / 0.665 | 0.019 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.5 | 0.842 | **0.847** | 0.727 | 0.870 | 1.004 | 0.990 / 0.840 | 0.002 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.75 | 0.952 | **0.845** | 0.808 | 0.849 | 1.002 | 0.998 / 0.951 | 0.000 | yes | 1.000 | <0.001 |
| taxonomy top-λ leaves (tuned τ, λ) | tuned | 0.680 | **0.808** | 0.609 | – | 0.958 | 0.918 / 0.674 | 0.039 | no | 0.072 | <0.001 |
| taxonomy top-λ top level (tuned τ, λ) | tuned | 0.828 | **0.816** | 0.704 | – | 0.968 | 0.955 / 0.823 | 0.039 | no | 1.000 | <0.001 |

Matched configurations meeting the quality requirement: 95%: 13/20, 98%: 8/20, 100%: 3/20.
Harmful misses = share of relevant documents that the unfiltered ranking had in its top 50 and the filter removed.

Topic structures: taxonomy 14 leaves / 3 top nodes (τ = 0.5936, the median of 0.5544, 0.5936, 0.6276), 2.73 leaves per document; k-means flat k = 14 (2.73/doc); hierarchical 3 → 14 ([6, 3, 5], 2.73/doc).
Tuned top-λ choices: {"tax_tuned_leaf": {"0": {"tau": 0.5543902069330215, "lambda": 3}, "1": {"tau": 0.5543902069330215, "lambda": 3}}, "tax_tuned_pillar": {"0": {"tau": 0.5543902069330215, "lambda": 2}, "1": {"tau": 0.6276345402002335, "lambda": 2}}}.
Legacy check: filter v2's B_leaf with dense ranking gives -0.0276 vs dense (expected −0.028).

## ClimRetrieve G_annotated (main corpus-wide)

16 units (16 bootstrap clusters), 8464 documents. Primary: capped R@50. Unfiltered hybrid: **0.343**.

| Filter | Target | Achieved selectivity | capped R@50 | Random (same size) | Oracle (same size) | Ratio vs unfiltered | Relevant kept (filter / random) | Harmful misses | Viable 98% | p Holm vs unfiltered | p Holm vs random |
|---|---|---|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.189 | **0.323** | 0.122 | 0.624 | 0.943 | 0.641 / 0.188 | 0.031 | no | 1.000 | <0.001 |
| taxonomy, leaves | 0.25 | 0.353 | **0.324** | 0.179 | 0.488 | 0.945 | 0.766 / 0.351 | 0.024 | no | 1.000 | <0.001 |
| taxonomy, leaves | 0.5 | 0.557 | **0.343** | 0.241 | 0.413 | 1.000 | 0.862 / 0.557 | 0.000 | yes | 1.000 | <0.001 |
| taxonomy, leaves | 0.75 | 0.831 | **0.343** | 0.294 | 0.354 | 1.000 | 0.968 / 0.826 | 0.000 | yes | 1.000 | <0.001 |
| taxonomy, top level | 0.1 | 0.587 | **0.321** | 0.227 | 0.405 | 0.937 | 0.901 / 0.586 | 0.025 | no | 1.000 | <0.001 |
| taxonomy, top level | 0.25 | 0.587 | **0.321** | 0.227 | 0.405 | 0.937 | 0.901 / 0.586 | 0.025 | no | 1.000 | <0.001 |
| taxonomy, top level | 0.5 | 0.642 | **0.327** | 0.244 | 0.380 | 0.954 | 0.943 / 0.640 | 0.019 | no | 1.000 | <0.001 |
| taxonomy, top level | 0.75 | 0.923 | **0.327** | 0.322 | 0.348 | 0.954 | 0.968 / 0.919 | 0.019 | no | 1.000 | 0.648 |
| k-means, flat | 0.1 | 0.236 | **0.334** | 0.149 | 0.618 | 0.975 | 0.778 / 0.241 | 0.028 | no | 1.000 | <0.001 |
| k-means, flat | 0.25 | 0.368 | **0.325** | 0.195 | 0.499 | 0.948 | 0.857 / 0.371 | 0.020 | no | 1.000 | <0.001 |
| k-means, flat | 0.5 | 0.534 | **0.343** | 0.231 | 0.418 | 1.000 | 0.927 / 0.537 | 0.002 | yes | 1.000 | <0.001 |
| k-means, flat | 0.75 | 0.856 | **0.343** | 0.297 | 0.350 | 1.000 | 0.975 / 0.855 | 0.000 | yes | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.1 | 0.235 | **0.332** | 0.135 | 0.593 | 0.970 | 0.769 / 0.237 | 0.023 | no | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.25 | 0.387 | **0.344** | 0.197 | 0.497 | 1.004 | 0.894 / 0.386 | 0.002 | yes | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.5 | 0.548 | **0.344** | 0.236 | 0.413 | 1.004 | 0.935 / 0.550 | 0.002 | yes | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.75 | 0.818 | **0.343** | 0.295 | 0.355 | 1.000 | 0.969 / 0.820 | 0.000 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.1 | 0.579 | **0.343** | 0.235 | 0.398 | 1.000 | 0.972 / 0.578 | 0.002 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.25 | 0.579 | **0.343** | 0.235 | 0.398 | 1.000 | 0.972 / 0.578 | 0.002 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.5 | 0.660 | **0.343** | 0.254 | 0.378 | 1.000 | 0.972 / 0.662 | 0.002 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.75 | 0.919 | **0.343** | 0.326 | 0.350 | 1.000 | 0.991 / 0.922 | 0.002 | yes | 1.000 | <0.001 |
| taxonomy top-λ leaves (tuned τ, λ) | tuned | 0.185 | **0.294** | 0.111 | – | 0.860 | 0.495 / 0.183 | 0.077 | no | 1.000 | <0.001 |
| taxonomy top-λ top level (tuned τ, λ) | tuned | 0.692 | **0.312** | 0.249 | – | 0.910 | 0.881 / 0.694 | 0.036 | no | 1.000 | <0.001 |

Matched configurations meeting the quality requirement: 95%: 15/20, 98%: 11/20, 100%: 11/20.
Harmful misses = share of relevant documents that the unfiltered ranking had in its top 50 and the filter removed.

Topic structures: taxonomy 14 leaves / 3 top nodes (τ = 0.5936, the median of 0.5544, 0.5936, 0.6276), 2.73 leaves per document; k-means flat k = 14 (2.73/doc); hierarchical 3 → 14 ([6, 3, 5], 2.73/doc).
Tuned top-λ choices: {"tax_tuned_leaf": {"0": {"tau": 0.6276345402002335, "lambda": 1}, "1": {"tau": 0.6276345402002335, "lambda": 3}}, "tax_tuned_pillar": {"0": {"tau": 0.5543902069330215, "lambda": 2}, "1": {"tau": 0.6276345402002335, "lambda": 1}}}.

## ClimRetrieve G_full (secondary)

16 units (16 bootstrap clusters), 8464 documents. Primary: capped R@50. Unfiltered hybrid: **0.138**.

| Filter | Target | Achieved selectivity | capped R@50 | Random (same size) | Oracle (same size) | Ratio vs unfiltered | Relevant kept (filter / random) | Harmful misses | Viable 98% | p Holm vs unfiltered | p Holm vs random |
|---|---|---|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.187 | **0.135** | 0.061 | 0.322 | 0.973 | 0.641 / 0.189 | 0.017 | no | 1.000 | 0.066 |
| taxonomy, leaves | 0.25 | 0.351 | **0.132** | 0.097 | 0.260 | 0.952 | 0.763 / 0.355 | 0.017 | no | 1.000 | 1.000 |
| taxonomy, leaves | 0.5 | 0.561 | **0.144** | 0.121 | 0.199 | 1.043 | 0.886 / 0.555 | 0.000 | yes | 1.000 | 1.000 |
| taxonomy, leaves | 0.75 | 0.824 | **0.138** | 0.127 | 0.155 | 1.000 | 0.973 / 0.823 | 0.000 | yes | 1.000 | 1.000 |
| taxonomy, top level | 0.1 | 0.560 | **0.126** | 0.108 | 0.202 | 0.908 | 0.901 / 0.561 | 0.020 | no | 1.000 | 1.000 |
| taxonomy, top level | 0.25 | 0.560 | **0.126** | 0.108 | 0.202 | 0.908 | 0.901 / 0.561 | 0.020 | no | 1.000 | 1.000 |
| taxonomy, top level | 0.5 | 0.611 | **0.129** | 0.119 | 0.190 | 0.930 | 0.943 / 0.612 | 0.016 | no | 1.000 | 1.000 |
| taxonomy, top level | 0.75 | 0.988 | **0.123** | 0.136 | 0.138 | 0.887 | 0.982 / 0.989 | 0.016 | no | 1.000 | 1.000 |
| k-means, flat | 0.1 | 0.264 | **0.132** | 0.083 | 0.296 | 0.955 | 0.762 / 0.259 | 0.018 | no | 1.000 | 0.532 |
| k-means, flat | 0.25 | 0.353 | **0.130** | 0.094 | 0.261 | 0.939 | 0.855 / 0.353 | 0.018 | no | 1.000 | 1.000 |
| k-means, flat | 0.5 | 0.517 | **0.141** | 0.114 | 0.213 | 1.017 | 0.932 / 0.518 | 0.000 | yes | 1.000 | 1.000 |
| k-means, flat | 0.75 | 0.774 | **0.138** | 0.124 | 0.161 | 1.000 | 0.994 / 0.771 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical leaves | 0.1 | 0.260 | **0.134** | 0.076 | 0.293 | 0.971 | 0.769 / 0.259 | 0.016 | no | 1.000 | 0.231 |
| k-means, hierarchical leaves | 0.25 | 0.370 | **0.148** | 0.102 | 0.260 | 1.068 | 0.894 / 0.370 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical leaves | 0.5 | 0.534 | **0.141** | 0.116 | 0.213 | 1.017 | 0.948 / 0.541 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical leaves | 0.75 | 0.778 | **0.138** | 0.125 | 0.161 | 1.000 | 0.988 / 0.777 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical top | 0.1 | 0.535 | **0.143** | 0.117 | 0.209 | 1.035 | 0.972 / 0.541 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical top | 0.25 | 0.535 | **0.143** | 0.117 | 0.209 | 1.035 | 0.972 / 0.541 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical top | 0.5 | 0.535 | **0.143** | 0.117 | 0.209 | 1.035 | 0.972 / 0.541 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical top | 0.75 | 0.823 | **0.138** | 0.128 | 0.156 | 1.000 | 0.999 / 0.823 | 0.000 | yes | 1.000 | 1.000 |
| taxonomy top-λ leaves (tuned τ, λ) | tuned | 0.180 | **0.113** | 0.061 | – | 0.819 | 0.555 / 0.181 | 0.039 | no | 1.000 | 0.300 |
| taxonomy top-λ top level (tuned τ, λ) | tuned | 0.588 | **0.120** | 0.116 | – | 0.867 | 0.875 / 0.591 | 0.023 | no | 1.000 | 1.000 |

Matched configurations meeting the quality requirement: 95%: 15/20, 98%: 11/20, 100%: 11/20.
Harmful misses = share of relevant documents that the unfiltered ranking had in its top 50 and the filter removed.

Topic structures: taxonomy 14 leaves / 3 top nodes (τ = 0.5936, the median of 0.5544, 0.5936, 0.6276), 2.73 leaves per document; k-means flat k = 14 (2.73/doc); hierarchical 3 → 14 ([6, 3, 5], 2.73/doc).
Tuned top-λ choices: {"tax_tuned_leaf": {"0": {"tau": 0.5935922265052795, "lambda": 1}, "1": {"tau": 0.6276345402002335, "lambda": 2}}, "tax_tuned_pillar": {"0": {"tau": 0.5543902069330215, "lambda": 1}, "1": {"tau": 0.6276345402002335, "lambda": 1}}}.

## SciFact

300 units (300 bootstrap clusters), 5183 documents. Primary: nDCG@10. Unfiltered hybrid: **0.735**.

| Filter | Target | Achieved selectivity | nDCG@10 | Random (same size) | Oracle (same size) | Ratio vs unfiltered | Relevant kept (filter / random) | Harmful misses | Viable 98% | p Holm vs unfiltered | p Holm vs random |
|---|---|---|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.253 | **0.607** | 0.218 | 0.849 | 0.826 | 0.794 / 0.254 | 0.195 | no | <0.001 | <0.001 |
| taxonomy, leaves | 0.25 | 0.376 | **0.647** | 0.313 | 0.822 | 0.881 | 0.858 / 0.376 | 0.135 | no | <0.001 | <0.001 |
| taxonomy, leaves | 0.5 | 0.567 | **0.685** | 0.447 | 0.788 | 0.932 | 0.920 / 0.565 | 0.077 | no | <0.001 | <0.001 |
| taxonomy, leaves | 0.75 | 0.790 | **0.717** | 0.605 | 0.757 | 0.976 | 0.980 / 0.795 | 0.020 | no | 0.040 | <0.001 |
| taxonomy, top level | 0.1 | 0.523 | **0.619** | 0.407 | 0.791 | 0.842 | 0.840 / 0.522 | 0.152 | no | <0.001 | <0.001 |
| taxonomy, top level | 0.25 | 0.646 | **0.661** | 0.507 | 0.778 | 0.899 | 0.894 / 0.645 | 0.106 | no | <0.001 | <0.001 |
| taxonomy, top level | 0.5 | 0.646 | **0.661** | 0.507 | 0.778 | 0.899 | 0.894 / 0.645 | 0.106 | no | <0.001 | <0.001 |
| taxonomy, top level | 0.75 | 0.839 | **0.714** | 0.629 | 0.752 | 0.971 | 0.975 / 0.834 | 0.025 | no | 0.070 | <0.001 |
| k-means, flat | 0.1 | 0.180 | **0.655** | 0.155 | 0.869 | 0.891 | 0.848 / 0.176 | 0.142 | no | <0.001 | <0.001 |
| k-means, flat | 0.25 | 0.307 | **0.702** | 0.261 | 0.833 | 0.956 | 0.913 / 0.310 | 0.078 | no | <0.001 | <0.001 |
| k-means, flat | 0.5 | 0.550 | **0.725** | 0.435 | 0.789 | 0.987 | 0.967 / 0.550 | 0.030 | yes | 0.288 | <0.001 |
| k-means, flat | 0.75 | 0.784 | **0.733** | 0.599 | 0.759 | 0.998 | 0.990 / 0.786 | 0.010 | yes | 0.624 | <0.001 |
| k-means, hierarchical leaves | 0.1 | 0.159 | **0.618** | 0.141 | 0.877 | 0.842 | 0.794 / 0.160 | 0.197 | no | <0.001 | <0.001 |
| k-means, hierarchical leaves | 0.25 | 0.296 | **0.709** | 0.250 | 0.836 | 0.965 | 0.918 / 0.295 | 0.079 | no | 0.018 | <0.001 |
| k-means, hierarchical leaves | 0.5 | 0.540 | **0.724** | 0.431 | 0.790 | 0.985 | 0.973 / 0.541 | 0.024 | yes | 0.288 | <0.001 |
| k-means, hierarchical leaves | 0.75 | 0.797 | **0.735** | 0.600 | 0.758 | 1.000 | 1.000 / 0.793 | 0.000 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.1 | 0.424 | **0.682** | 0.342 | 0.808 | 0.928 | 0.881 / 0.422 | 0.114 | no | <0.001 | <0.001 |
| k-means, hierarchical top | 0.25 | 0.424 | **0.682** | 0.342 | 0.808 | 0.928 | 0.881 / 0.422 | 0.114 | no | <0.001 | <0.001 |
| k-means, hierarchical top | 0.5 | 0.650 | **0.708** | 0.506 | 0.777 | 0.963 | 0.938 / 0.649 | 0.058 | no | <0.001 | <0.001 |
| k-means, hierarchical top | 0.75 | 0.893 | **0.728** | 0.662 | 0.744 | 0.990 | 0.983 / 0.894 | 0.013 | yes | 0.360 | <0.001 |
| taxonomy top-λ leaves (tuned τ, λ) | tuned | 0.639 | **0.699** | 0.491 | – | 0.951 | 0.957 / 0.639 | 0.043 | no | <0.001 | <0.001 |
| taxonomy top-λ top level (tuned τ, λ) | tuned | 0.902 | **0.725** | 0.672 | – | 0.986 | 0.988 / 0.901 | 0.012 | yes | 0.288 | <0.001 |

Matched configurations meeting the quality requirement: 95%: 10/20, 98%: 5/20, 100%: 1/20.
Harmful misses = share of relevant documents that the unfiltered ranking had in its top 50 and the filter removed.

Topic structures: taxonomy 14 leaves / 3 top nodes (τ = 0.6386, the median of 0.6081, 0.6386, 0.6635), 2.07 leaves per document; k-means flat k = 14 (2.07/doc); hierarchical 3 → 14 ([5, 5, 4], 2.07/doc).
Tuned top-λ choices: {"tax_tuned_leaf": {"0": {"tau": 0.6080657243728638, "lambda": 3}, "1": {"tau": 0.6080657243728638, "lambda": 3}}, "tax_tuned_pillar": {"0": {"tau": 0.6080657243728638, "lambda": 2}, "1": {"tau": 0.6080657243728638, "lambda": 2}}}.

