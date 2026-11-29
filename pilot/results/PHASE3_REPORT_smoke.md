# Phase 3 report: topic filters at matched selectivity (RQ1)

Generated 2026-11-29 19:16 UTC from `results/phase3_results_smoke.json` (**SMOKE run: not for reporting**).
Protocol: `results/phase3_protocol.md`. Every filter keeps a subset of the same hybrid ranking (Phase 2's per-fold parameters) and never re-ranks it, so differences come only from which documents are removed. Random and oracle references keep the same number of documents as the filter they are compared with (100 seeds).

## Primary contrast (pre-registered)

Best matched filter chosen on each tune fold (nested), held out, vs unfiltered hybrid:

| Dataset | Selected (fold 0 / fold 1) | Filtered | Unfiltered | Ratio [95% CI] | Diff [95% CI] | p | Viable 95 / 98 / 100% |
|---|---|---|---|---|---|---|---|
| ClimRetrieve R (per report) | km_flat@0.75 / km_hier_leaf@0.5 | 0.819 | 0.844 | 0.971 [0.926, 1.000] | -0.025 [-0.062, +0.000] | 0.071 | yes / no / no |
| ClimRetrieve G_annotated (main corpus-wide) | km_hier_leaf@0.25 / km_hier_leaf@0.1 | 0.333 | 0.343 | 0.971 [0.895, 1.049] | -0.010 [-0.046, +0.015] | 0.753 | yes / no / no |
| ClimRetrieve G_full (secondary) | km_hier_leaf@0.25 / km_hier_leaf@0.1 | 0.164 | 0.141 | 1.164 [1.000, 1.756] | +0.023 [+0.000, +0.067] | 0.248 | yes / yes / yes |
| SciFact | km_flat@0.75 / km_hier_leaf@0.75 | 0.857 | 0.858 | 0.999 [0.995, 1.000] | -0.001 [-0.004, +0.000] | 0.759 | yes / yes / no |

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

16 units (16 bootstrap clusters), 8464 documents. Primary: capped R@50. Unfiltered hybrid: **0.141**.

| Filter | Target | Achieved selectivity | capped R@50 | Random (same size) | Oracle (same size) | Ratio vs unfiltered | Relevant kept (filter / random) | Harmful misses | Viable 98% | p Holm vs unfiltered | p Holm vs random |
|---|---|---|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.187 | **0.142** | 0.060 | 0.317 | 1.011 | 0.641 / 0.185 | 0.018 | yes | 1.000 | 0.114 |
| taxonomy, leaves | 0.25 | 0.351 | **0.143** | 0.094 | 0.253 | 1.016 | 0.763 / 0.352 | 0.016 | yes | 1.000 | 0.848 |
| taxonomy, leaves | 0.5 | 0.561 | **0.143** | 0.120 | 0.206 | 1.016 | 0.886 / 0.558 | 0.000 | yes | 1.000 | 1.000 |
| taxonomy, leaves | 0.75 | 0.824 | **0.141** | 0.141 | 0.171 | 1.000 | 0.973 / 0.829 | 0.000 | yes | 1.000 | 1.000 |
| taxonomy, top level | 0.1 | 0.560 | **0.125** | 0.113 | 0.212 | 0.889 | 0.901 / 0.559 | 0.017 | no | 1.000 | 1.000 |
| taxonomy, top level | 0.25 | 0.560 | **0.125** | 0.113 | 0.212 | 0.889 | 0.901 / 0.559 | 0.017 | no | 1.000 | 1.000 |
| taxonomy, top level | 0.5 | 0.611 | **0.125** | 0.123 | 0.198 | 0.889 | 0.943 / 0.608 | 0.016 | no | 1.000 | 1.000 |
| taxonomy, top level | 0.75 | 0.988 | **0.125** | 0.137 | 0.141 | 0.889 | 0.982 / 0.988 | 0.016 | no | 1.000 | 1.000 |
| k-means, flat | 0.1 | 0.264 | **0.164** | 0.079 | 0.284 | 1.164 | 0.762 / 0.267 | 0.018 | yes | 1.000 | <0.001 |
| k-means, flat | 0.25 | 0.353 | **0.162** | 0.091 | 0.246 | 1.148 | 0.855 / 0.357 | 0.018 | yes | 1.000 | <0.001 |
| k-means, flat | 0.5 | 0.517 | **0.141** | 0.115 | 0.211 | 1.000 | 0.932 / 0.518 | 0.000 | yes | 1.000 | 1.000 |
| k-means, flat | 0.75 | 0.774 | **0.141** | 0.140 | 0.182 | 1.000 | 0.994 / 0.771 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical leaves | 0.1 | 0.260 | **0.164** | 0.071 | 0.285 | 1.164 | 0.769 / 0.260 | 0.016 | yes | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.25 | 0.370 | **0.143** | 0.092 | 0.248 | 1.016 | 0.894 / 0.364 | 0.000 | yes | 1.000 | 0.374 |
| k-means, hierarchical leaves | 0.5 | 0.534 | **0.141** | 0.116 | 0.208 | 1.000 | 0.948 / 0.537 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical leaves | 0.75 | 0.778 | **0.141** | 0.139 | 0.180 | 1.000 | 0.988 / 0.777 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical top | 0.1 | 0.535 | **0.141** | 0.111 | 0.208 | 1.000 | 0.972 / 0.532 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical top | 0.25 | 0.535 | **0.141** | 0.111 | 0.208 | 1.000 | 0.972 / 0.532 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical top | 0.5 | 0.535 | **0.141** | 0.111 | 0.208 | 1.000 | 0.972 / 0.532 | 0.000 | yes | 1.000 | 1.000 |
| k-means, hierarchical top | 0.75 | 0.823 | **0.141** | 0.145 | 0.169 | 1.000 | 0.999 / 0.826 | 0.000 | yes | 1.000 | 1.000 |
| taxonomy top-λ leaves (tuned τ, λ) | tuned | 0.193 | **0.139** | 0.058 | – | 0.984 | 0.563 / 0.193 | 0.022 | yes | 1.000 | 0.198 |
| taxonomy top-λ top level (tuned τ, λ) | tuned | 0.588 | **0.121** | 0.112 | – | 0.857 | 0.875 / 0.585 | 0.020 | no | 1.000 | 1.000 |

Matched configurations meeting the quality requirement: 95%: 16/20, 98%: 16/20, 100%: 16/20.
Harmful misses = share of relevant documents that the unfiltered ranking had in its top 50 and the filter removed.

Topic structures: taxonomy 14 leaves / 3 top nodes (τ = 0.5936, the median of 0.5544, 0.5936, 0.6276), 2.73 leaves per document; k-means flat k = 14 (2.73/doc); hierarchical 3 → 14 ([6, 3, 5], 2.73/doc).
Tuned top-λ choices: {"tax_tuned_leaf": {"0": {"tau": 0.6276345402002335, "lambda": 1}, "1": {"tau": 0.5935922265052795, "lambda": 2}}, "tax_tuned_pillar": {"0": {"tau": 0.5543902069330215, "lambda": 1}, "1": {"tau": 0.6276345402002335, "lambda": 1}}}.

## SciFact

300 units (300 bootstrap clusters), 1000 documents. Primary: nDCG@10. Unfiltered hybrid: **0.858**.

| Filter | Target | Achieved selectivity | nDCG@10 | Random (same size) | Oracle (same size) | Ratio vs unfiltered | Relevant kept (filter / random) | Harmful misses | Viable 98% | p Holm vs unfiltered | p Holm vs random |
|---|---|---|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.237 | **0.696** | 0.221 | 0.926 | 0.811 | 0.789 / 0.237 | 0.201 | no | <0.001 | <0.001 |
| taxonomy, leaves | 0.25 | 0.369 | **0.748** | 0.335 | 0.906 | 0.871 | 0.858 / 0.365 | 0.135 | no | <0.001 | <0.001 |
| taxonomy, leaves | 0.5 | 0.565 | **0.792** | 0.507 | 0.886 | 0.923 | 0.920 / 0.568 | 0.077 | no | <0.001 | <0.001 |
| taxonomy, leaves | 0.75 | 0.791 | **0.838** | 0.690 | 0.871 | 0.977 | 0.980 / 0.789 | 0.020 | no | 0.030 | <0.001 |
| taxonomy, top level | 0.1 | 0.517 | **0.717** | 0.460 | 0.892 | 0.836 | 0.833 / 0.516 | 0.163 | no | <0.001 | <0.001 |
| taxonomy, top level | 0.25 | 0.637 | **0.766** | 0.564 | 0.883 | 0.892 | 0.891 / 0.635 | 0.109 | no | <0.001 | <0.001 |
| taxonomy, top level | 0.5 | 0.637 | **0.766** | 0.564 | 0.883 | 0.892 | 0.891 / 0.635 | 0.109 | no | <0.001 | <0.001 |
| taxonomy, top level | 0.75 | 0.833 | **0.834** | 0.725 | 0.867 | 0.971 | 0.975 / 0.834 | 0.025 | no | 0.016 | <0.001 |
| k-means, flat | 0.1 | 0.160 | **0.717** | 0.152 | 0.937 | 0.835 | 0.810 / 0.159 | 0.183 | no | <0.001 | <0.001 |
| k-means, flat | 0.25 | 0.314 | **0.789** | 0.286 | 0.911 | 0.920 | 0.903 / 0.312 | 0.091 | no | <0.001 | <0.001 |
| k-means, flat | 0.5 | 0.538 | **0.838** | 0.480 | 0.888 | 0.976 | 0.968 / 0.534 | 0.032 | no | 0.021 | <0.001 |
| k-means, flat | 0.75 | 0.795 | **0.857** | 0.695 | 0.870 | 0.999 | 0.998 / 0.796 | 0.002 | yes | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.1 | 0.154 | **0.672** | 0.145 | 0.938 | 0.783 | 0.763 / 0.153 | 0.231 | no | <0.001 | <0.001 |
| k-means, hierarchical leaves | 0.25 | 0.312 | **0.795** | 0.289 | 0.912 | 0.926 | 0.908 / 0.314 | 0.089 | no | <0.001 | <0.001 |
| k-means, hierarchical leaves | 0.5 | 0.538 | **0.851** | 0.481 | 0.887 | 0.992 | 0.978 / 0.540 | 0.018 | yes | 1.000 | <0.001 |
| k-means, hierarchical leaves | 0.75 | 0.789 | **0.857** | 0.689 | 0.871 | 0.999 | 0.997 / 0.788 | 0.003 | yes | 1.000 | <0.001 |
| k-means, hierarchical top | 0.1 | 0.422 | **0.744** | 0.380 | 0.899 | 0.867 | 0.848 / 0.422 | 0.149 | no | <0.001 | <0.001 |
| k-means, hierarchical top | 0.25 | 0.422 | **0.744** | 0.380 | 0.899 | 0.867 | 0.848 / 0.422 | 0.149 | no | <0.001 | <0.001 |
| k-means, hierarchical top | 0.5 | 0.652 | **0.809** | 0.575 | 0.880 | 0.943 | 0.928 / 0.650 | 0.068 | no | <0.001 | <0.001 |
| k-means, hierarchical top | 0.75 | 0.897 | **0.853** | 0.774 | 0.863 | 0.994 | 0.990 / 0.896 | 0.007 | yes | 1.000 | <0.001 |
| taxonomy top-λ leaves (tuned τ, λ) | tuned | 0.629 | **0.818** | 0.552 | – | 0.953 | 0.957 / 0.625 | 0.043 | no | <0.001 | <0.001 |
| taxonomy top-λ top level (tuned τ, λ) | tuned | 0.896 | **0.847** | 0.775 | – | 0.987 | 0.988 / 0.895 | 0.012 | yes | 0.205 | <0.001 |

Matched configurations meeting the quality requirement: 95%: 7/20, 98%: 4/20, 100%: 0/20.
Harmful misses = share of relevant documents that the unfiltered ranking had in its top 50 and the filter removed.

Topic structures: taxonomy 14 leaves / 3 top nodes (τ = 0.6406, the median of 0.6110, 0.6406, 0.6653), 2.06 leaves per document; k-means flat k = 14 (2.06/doc); hierarchical 3 → 14 ([4, 5, 5], 2.06/doc).
Tuned top-λ choices: {"tax_tuned_leaf": {"0": {"tau": 0.6110316812992096, "lambda": 3}, "1": {"tau": 0.6110316812992096, "lambda": 3}}, "tax_tuned_pillar": {"0": {"tau": 0.6110316812992096, "lambda": 2}, "1": {"tau": 0.6110316812992096, "lambda": 2}}}.

