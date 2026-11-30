# Phase 4 report: label quality (RQ1)

Generated 2026-11-29 23:32 UTC from `results/phase4_results_smoke.json`. Protocol: `results/phase4_protocol.md`. Filters keep a subset of the hybrid ranking (Phase 2 parameters of each unit's held-out fold) and never re-rank it, except in section 3, which uses dense rankers.

**SMOKE RUN: small subsets, numbers are not results.**

## 1. Human vs automatic labels (CQADupStack)

217 queries, 1000 documents, 12 forums. Ranker: hybrid (Phase 2), pooled top-100 union. Unfiltered nDCG@10: **0.863**.

Description labels match the forum for **76.4%** of documents; k-means purity 0.836, NMI 0.743; the predicted forum (centroid routing) is the query's true forum for **77.9%** of queries.

| Labels and routing | Target | Achieved share | nDCG@10 | Ratio vs unfiltered [95% CI] | Random (same share) | Oracle (same share) | Relevant kept | Short lists | Viable 98% | p Holm |
|---|---|---|---|---|---|---|---|---|---|---|
| human labels, true forum first (oracle-like) | 0.1 | 0.201 | **0.881** | 1.021 [1.011, 1.034] | 0.199 | 0.929 | 1.000 | 0.5% | yes | <0.001 |
| human labels, true forum first (oracle-like) | 0.25 | 0.367 | **0.871** | 1.010 [1.002, 1.020] | 0.346 | 0.908 | 1.000 | 0.0% | yes | 0.010 |
| human labels, true forum first (oracle-like) | 0.5 | 0.570 | **0.863** | 1.000 [1.000, 1.001] | 0.517 | 0.893 | 1.000 | 0.0% | yes | 0.714 |
| human labels, true forum first (oracle-like) | 0.75 | 0.785 | **0.863** | 1.000 [1.000, 1.000] | 0.702 | 0.878 | 1.000 | 0.0% | yes | 1.000 |
| human labels, predicted forum | 0.1 | 0.196 | **0.768** | 0.890 [0.843, 0.935] | 0.197 | 0.931 | 0.866 | 0.0% | no | <0.001 |
| human labels, predicted forum | 0.25 | 0.376 | **0.826** | 0.957 [0.925, 0.984] | 0.357 | 0.908 | 0.945 | 0.0% | no | 0.010 |
| human labels, predicted forum | 0.5 | 0.570 | **0.856** | 0.992 [0.977, 1.001] | 0.518 | 0.893 | 0.991 | 0.0% | yes | 1.000 |
| human labels, predicted forum | 0.75 | 0.785 | **0.863** | 1.000 [1.000, 1.000] | 0.702 | 0.878 | 1.000 | 0.0% | yes | 1.000 |
| description labels, predicted | 0.1 | 0.201 | **0.724** | 0.839 [0.785, 0.891] | 0.200 | 0.934 | 0.808 | 0.0% | no | <0.001 |
| description labels, predicted | 0.25 | 0.353 | **0.794** | 0.921 [0.880, 0.957] | 0.338 | 0.915 | 0.894 | 0.0% | no | <0.001 |
| description labels, predicted | 0.5 | 0.574 | **0.850** | 0.984 [0.963, 1.001] | 0.526 | 0.893 | 0.978 | 0.0% | yes | 0.512 |
| description labels, predicted | 0.75 | 0.796 | **0.857** | 0.993 [0.979, 1.000] | 0.697 | 0.877 | 0.993 | 0.0% | yes | 1.000 |
| k-means labels, predicted | 0.1 | 0.143 | **0.761** | 0.882 [0.830, 0.926] | 0.140 | 0.942 | 0.859 | 0.0% | no | <0.001 |
| k-means labels, predicted | 0.25 | 0.299 | **0.825** | 0.956 [0.925, 0.983] | 0.292 | 0.918 | 0.941 | 0.0% | no | <0.001 |
| k-means labels, predicted | 0.5 | 0.545 | **0.855** | 0.991 [0.975, 1.003] | 0.504 | 0.894 | 0.986 | 0.0% | yes | 1.000 |
| k-means labels, predicted | 0.75 | 0.785 | **0.860** | 0.997 [0.990, 1.000] | 0.690 | 0.877 | 0.995 | 0.0% | yes | 1.000 |

Short lists = queries whose kept part of the pool has fewer than 10 documents (documents outside the pool count as ranked below it).

**Contrasts** (nDCG@10, paired; Holm over the 12):

| Target | Contrast | Difference [95% CI] | p Holm |
|---|---|---|---|
| 0.1 | routing cost (true vs predicted forum) | +0.113 [+0.072, +0.156] | <0.001 |
| 0.1 | label cost (human vs description labels) | +0.045 [-0.004, +0.093] | 0.711 |
| 0.1 | label cost (human vs k-means labels) | +0.007 [-0.035, +0.050] | 1.000 |
| 0.25 | routing cost (true vs predicted forum) | +0.046 [+0.022, +0.073] | <0.001 |
| 0.25 | label cost (human vs description labels) | +0.031 [-0.001, +0.065] | 0.560 |
| 0.25 | label cost (human vs k-means labels) | +0.001 [-0.023, +0.024] | 1.000 |
| 0.5 | routing cost (true vs predicted forum) | +0.008 [+0.000, +0.020] | 1.000 |
| 0.5 | label cost (human vs description labels) | +0.006 [-0.012, +0.026] | 1.000 |
| 0.5 | label cost (human vs k-means labels) | +0.001 [-0.014, +0.016] | 1.000 |
| 0.75 | routing cost (true vs predicted forum) | +0.000 [+0.000, +0.000] | 1.000 |
| 0.75 | label cost (human vs description labels) | +0.006 [+0.000, +0.018] | 1.000 |
| 0.75 | label cost (human vs k-means labels) | +0.003 [+0.000, +0.009] | 1.000 |

## 2. Controlled label noise

### CQADupStack (human forum labels; a p share of posts moved to a random other forum, 3 seeds)

| Routing | Target | p | nDCG@10 | Ratio vs unfiltered | Difference vs clean [95% CI] | p Holm | Relevant kept |
|---|---|---|---|---|---|---|---|
| true | 0.1 | 0 | 0.881 | 1.021 | – | – | 1.000 |
| true | 0.1 | 0.1 | 0.807 | 0.935 | -0.075 [-0.097, -0.055] | <0.001 | 0.904 |
| true | 0.1 | 0.2 | 0.731 | 0.847 | -0.150 [-0.177, -0.123] | <0.001 | 0.812 |
| true | 0.1 | 0.3 | 0.668 | 0.774 | -0.214 [-0.244, -0.184] | <0.001 | 0.734 |
| true | 0.25 | 0 | 0.871 | 1.010 | – | – | 1.000 |
| true | 0.25 | 0.1 | 0.805 | 0.932 | -0.067 [-0.088, -0.048] | <0.001 | 0.912 |
| true | 0.25 | 0.2 | 0.749 | 0.868 | -0.122 [-0.146, -0.097] | <0.001 | 0.839 |
| true | 0.25 | 0.3 | 0.711 | 0.824 | -0.160 [-0.189, -0.131] | <0.001 | 0.792 |
| true | 0.5 | 0 | 0.863 | 1.000 | – | – | 1.000 |
| true | 0.5 | 0.1 | 0.817 | 0.946 | -0.047 [-0.065, -0.031] | <0.001 | 0.939 |
| true | 0.5 | 0.2 | 0.790 | 0.916 | -0.073 [-0.093, -0.052] | <0.001 | 0.901 |
| true | 0.5 | 0.3 | 0.771 | 0.893 | -0.092 [-0.118, -0.067] | <0.001 | 0.869 |
| centroid | 0.1 | 0 | 0.768 | 0.890 | – | – | 0.866 |
| centroid | 0.1 | 0.1 | 0.683 | 0.791 | -0.085 [-0.111, -0.061] | <0.001 | 0.769 |
| centroid | 0.1 | 0.2 | 0.612 | 0.709 | -0.156 [-0.187, -0.127] | <0.001 | 0.678 |
| centroid | 0.1 | 0.3 | 0.568 | 0.658 | -0.201 [-0.240, -0.164] | <0.001 | 0.621 |
| centroid | 0.25 | 0 | 0.826 | 0.957 | – | – | 0.945 |
| centroid | 0.25 | 0.1 | 0.753 | 0.872 | -0.073 [-0.098, -0.052] | <0.001 | 0.856 |
| centroid | 0.25 | 0.2 | 0.698 | 0.809 | -0.128 [-0.156, -0.099] | <0.001 | 0.782 |
| centroid | 0.25 | 0.3 | 0.662 | 0.767 | -0.164 [-0.199, -0.125] | <0.001 | 0.737 |
| centroid | 0.5 | 0 | 0.856 | 0.992 | – | – | 0.991 |
| centroid | 0.5 | 0.1 | 0.802 | 0.930 | -0.053 [-0.075, -0.034] | <0.001 | 0.924 |
| centroid | 0.5 | 0.2 | 0.781 | 0.905 | -0.075 [-0.098, -0.051] | <0.001 | 0.890 |
| centroid | 0.5 | 0.3 | 0.759 | 0.880 | -0.097 [-0.126, -0.065] | <0.001 | 0.856 |

### ClimRetrieve R (per report) (random leaf sets of the same size for a p share of documents; 20 seeds; p = 1 is a fully random anchor)

Unfiltered hybrid capped R@50: **0.844**.

| Filter | Target | p | Achieved selectivity | capped R@50 | Ratio vs unfiltered | Difference vs clean [95% CI] | p Holm | Relevant kept |
|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.0 | 0.247 | **0.630** | 0.747 | – | – | 0.644 |
| taxonomy, leaves | 0.1 | 0.1 | 0.237 | **0.605** | 0.717 | -0.025 [-0.042, -0.010] | 0.016 | 0.619 |
| taxonomy, leaves | 0.1 | 0.2 | 0.235 | **0.575** | 0.682 | -0.055 [-0.077, -0.035] | <0.001 | 0.587 |
| taxonomy, leaves | 0.1 | 0.3 | 0.231 | **0.558** | 0.661 | -0.072 [-0.098, -0.050] | <0.001 | 0.569 |
| taxonomy, leaves | 0.1 | 1.0 | 0.227 | **0.397** | 0.471 | – | – | 0.402 |
| taxonomy, leaves | 0.1 | random pruning at the clean filter's size | | 0.240 | | | | |
| taxonomy, leaves | 0.25 | 0.0 | 0.369 | **0.731** | 0.866 | – | – | 0.750 |
| taxonomy, leaves | 0.25 | 0.1 | 0.362 | **0.706** | 0.837 | -0.025 [-0.036, -0.012] | <0.001 | 0.728 |
| taxonomy, leaves | 0.25 | 0.2 | 0.355 | **0.677** | 0.802 | -0.054 [-0.074, -0.033] | <0.001 | 0.697 |
| taxonomy, leaves | 0.25 | 0.3 | 0.350 | **0.666** | 0.790 | -0.065 [-0.091, -0.038] | <0.001 | 0.688 |
| taxonomy, leaves | 0.25 | 1.0 | 0.325 | **0.519** | 0.615 | – | – | 0.535 |
| taxonomy, leaves | 0.25 | random pruning at the clean filter's size | | 0.355 | | | | |
| taxonomy, leaves | 0.5 | 0.0 | 0.611 | **0.813** | 0.963 | – | – | 0.874 |
| taxonomy, leaves | 0.5 | 0.1 | 0.603 | **0.803** | 0.952 | -0.010 [-0.015, -0.005] | <0.001 | 0.863 |
| taxonomy, leaves | 0.5 | 0.2 | 0.596 | **0.784** | 0.929 | -0.029 [-0.045, -0.014] | <0.001 | 0.841 |
| taxonomy, leaves | 0.5 | 0.3 | 0.588 | **0.775** | 0.918 | -0.038 [-0.057, -0.019] | <0.001 | 0.832 |
| taxonomy, leaves | 0.5 | 1.0 | 0.549 | **0.699** | 0.828 | – | – | 0.757 |
| taxonomy, leaves | 0.5 | random pruning at the clean filter's size | | 0.551 | | | | |
| taxonomy, leaves | 0.75 | 0.0 | 0.837 | **0.832** | 0.987 | – | – | 0.960 |
| taxonomy, leaves | 0.75 | 0.1 | 0.827 | **0.828** | 0.982 | -0.004 [-0.008, -0.000] | 0.720 | 0.952 |
| taxonomy, leaves | 0.75 | 0.2 | 0.819 | **0.825** | 0.978 | -0.007 [-0.016, +0.002] | 1.000 | 0.945 |
| taxonomy, leaves | 0.75 | 0.3 | 0.811 | **0.822** | 0.975 | -0.010 [-0.025, +0.005] | 1.000 | 0.936 |
| taxonomy, leaves | 0.75 | 1.0 | 0.779 | **0.808** | 0.958 | – | – | 0.916 |
| taxonomy, leaves | 0.75 | random pruning at the clean filter's size | | 0.724 | | | | |
| taxonomy, top level | 0.1 | 0.0 | 0.633 | **0.778** | 0.922 | – | – | 0.896 |
| taxonomy, top level | 0.1 | 0.1 | 0.645 | **0.778** | 0.923 | +0.001 [-0.004, +0.006] | 1.000 | 0.897 |
| taxonomy, top level | 0.1 | 0.2 | 0.659 | **0.782** | 0.927 | +0.004 [-0.005, +0.016] | 1.000 | 0.900 |
| taxonomy, top level | 0.1 | 0.3 | 0.673 | **0.786** | 0.932 | +0.008 [-0.004, +0.024] | 1.000 | 0.903 |
| taxonomy, top level | 0.1 | 1.0 | 0.764 | **0.799** | 0.947 | – | – | 0.911 |
| taxonomy, top level | 0.1 | random pruning at the clean filter's size | | 0.561 | | | | |
| taxonomy, top level | 0.25 | 0.0 | 0.648 | **0.798** | 0.946 | – | – | 0.917 |
| taxonomy, top level | 0.25 | 0.1 | 0.659 | **0.797** | 0.945 | -0.001 [-0.005, +0.004] | 1.000 | 0.916 |
| taxonomy, top level | 0.25 | 0.2 | 0.669 | **0.794** | 0.941 | -0.004 [-0.014, +0.007] | 1.000 | 0.912 |
| taxonomy, top level | 0.25 | 0.3 | 0.676 | **0.790** | 0.937 | -0.008 [-0.032, +0.012] | 1.000 | 0.907 |
| taxonomy, top level | 0.25 | 1.0 | 0.764 | **0.799** | 0.947 | – | – | 0.911 |
| taxonomy, top level | 0.25 | random pruning at the clean filter's size | | 0.575 | | | | |
| taxonomy, top level | 0.5 | 0.0 | 0.755 | **0.821** | 0.973 | – | – | 0.955 |
| taxonomy, top level | 0.5 | 0.1 | 0.741 | **0.820** | 0.972 | -0.001 [-0.005, +0.004] | 1.000 | 0.950 |
| taxonomy, top level | 0.5 | 0.2 | 0.745 | **0.820** | 0.972 | -0.001 [-0.008, +0.007] | 1.000 | 0.947 |
| taxonomy, top level | 0.5 | 0.3 | 0.755 | **0.822** | 0.974 | +0.001 [-0.009, +0.012] | 1.000 | 0.947 |
| taxonomy, top level | 0.5 | 1.0 | 0.786 | **0.810** | 0.960 | – | – | 0.924 |
| taxonomy, top level | 0.5 | random pruning at the clean filter's size | | 0.655 | | | | |
| taxonomy, top level | 0.75 | 0.0 | 0.940 | **0.829** | 0.982 | – | – | 0.979 |
| taxonomy, top level | 0.75 | 0.1 | 0.922 | **0.828** | 0.981 | -0.001 [-0.004, +0.002] | 1.000 | 0.977 |
| taxonomy, top level | 0.75 | 0.2 | 0.903 | **0.824** | 0.977 | -0.005 [-0.013, +0.001] | 1.000 | 0.972 |
| taxonomy, top level | 0.75 | 0.3 | 0.894 | **0.824** | 0.977 | -0.005 [-0.015, +0.003] | 1.000 | 0.970 |
| taxonomy, top level | 0.75 | 1.0 | 0.851 | **0.828** | 0.982 | – | – | 0.950 |
| taxonomy, top level | 0.75 | random pruning at the clean filter's size | | 0.801 | | | | |
| k-means, flat | 0.1 | 0.0 | 0.373 | **0.766** | 0.908 | – | – | 0.825 |
| k-means, flat | 0.1 | 0.1 | 0.351 | **0.716** | 0.848 | -0.050 [-0.065, -0.039] | <0.001 | 0.768 |
| k-means, flat | 0.1 | 0.2 | 0.334 | **0.675** | 0.801 | -0.091 [-0.104, -0.076] | <0.001 | 0.721 |
| k-means, flat | 0.1 | 0.3 | 0.308 | **0.624** | 0.740 | -0.142 [-0.167, -0.122] | <0.001 | 0.662 |
| k-means, flat | 0.1 | 1.0 | 0.201 | **0.306** | 0.363 | – | – | 0.314 |
| k-means, flat | 0.1 | random pruning at the clean filter's size | | 0.346 | | | | |
| k-means, flat | 0.25 | 0.0 | 0.436 | **0.787** | 0.933 | – | – | 0.854 |
| k-means, flat | 0.25 | 0.1 | 0.426 | **0.744** | 0.882 | -0.043 [-0.055, -0.032] | <0.001 | 0.807 |
| k-means, flat | 0.25 | 0.2 | 0.406 | **0.716** | 0.848 | -0.071 [-0.081, -0.060] | <0.001 | 0.774 |
| k-means, flat | 0.25 | 0.3 | 0.395 | **0.679** | 0.805 | -0.108 [-0.128, -0.089] | <0.001 | 0.733 |
| k-means, flat | 0.25 | 1.0 | 0.324 | **0.470** | 0.557 | – | – | 0.489 |
| k-means, flat | 0.25 | random pruning at the clean filter's size | | 0.409 | | | | |
| k-means, flat | 0.5 | 0.0 | 0.610 | **0.817** | 0.968 | – | – | 0.920 |
| k-means, flat | 0.5 | 0.1 | 0.592 | **0.794** | 0.941 | -0.023 [-0.033, -0.014] | <0.001 | 0.886 |
| k-means, flat | 0.5 | 0.2 | 0.576 | **0.775** | 0.918 | -0.042 [-0.056, -0.031] | <0.001 | 0.861 |
| k-means, flat | 0.5 | 0.3 | 0.570 | **0.754** | 0.894 | -0.063 [-0.086, -0.044] | <0.001 | 0.838 |
| k-means, flat | 0.5 | 1.0 | 0.547 | **0.668** | 0.792 | – | – | 0.734 |
| k-means, flat | 0.5 | random pruning at the clean filter's size | | 0.553 | | | | |
| k-means, flat | 0.75 | 0.0 | 0.838 | **0.852** | 1.010 | – | – | 0.980 |
| k-means, flat | 0.75 | 0.1 | 0.827 | **0.840** | 0.996 | -0.012 [-0.016, -0.008] | <0.001 | 0.966 |
| k-means, flat | 0.75 | 0.2 | 0.820 | **0.830** | 0.984 | -0.021 [-0.029, -0.014] | <0.001 | 0.955 |
| k-means, flat | 0.75 | 0.3 | 0.813 | **0.820** | 0.972 | -0.032 [-0.048, -0.017] | <0.001 | 0.944 |
| k-means, flat | 0.75 | 1.0 | 0.780 | **0.790** | 0.937 | – | – | 0.904 |
| k-means, flat | 0.75 | random pruning at the clean filter's size | | 0.735 | | | | |

### ClimRetrieve G_annotated (random leaf sets of the same size for a p share of documents; 20 seeds; p = 1 is a fully random anchor)

Unfiltered hybrid capped R@50: **0.343**.

| Filter | Target | p | Achieved selectivity | capped R@50 | Ratio vs unfiltered | Difference vs clean [95% CI] | p Holm | Relevant kept |
|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.0 | 0.189 | **0.323** | 0.943 | – | – | 0.641 |
| taxonomy, leaves | 0.1 | 0.1 | 0.191 | **0.316** | 0.922 | -0.007 [-0.018, +0.003] | 1.000 | 0.615 |
| taxonomy, leaves | 0.1 | 0.2 | 0.194 | **0.298** | 0.869 | -0.025 [-0.052, -0.003] | 0.360 | 0.585 |
| taxonomy, leaves | 0.1 | 0.3 | 0.195 | **0.294** | 0.859 | -0.029 [-0.054, -0.005] | 0.225 | 0.563 |
| taxonomy, leaves | 0.1 | 1.0 | 0.210 | **0.200** | 0.585 | – | – | 0.369 |
| taxonomy, leaves | 0.1 | random pruning at the clean filter's size | | 0.122 | | | | |
| taxonomy, leaves | 0.25 | 0.0 | 0.353 | **0.324** | 0.945 | – | – | 0.766 |
| taxonomy, leaves | 0.25 | 0.1 | 0.354 | **0.320** | 0.935 | -0.003 [-0.014, +0.006] | 1.000 | 0.748 |
| taxonomy, leaves | 0.25 | 0.2 | 0.342 | **0.310** | 0.904 | -0.014 [-0.030, -0.000] | 0.774 | 0.714 |
| taxonomy, leaves | 0.25 | 0.3 | 0.334 | **0.302** | 0.881 | -0.022 [-0.043, -0.004] | 0.330 | 0.685 |
| taxonomy, leaves | 0.25 | 1.0 | 0.304 | **0.237** | 0.693 | – | – | 0.511 |
| taxonomy, leaves | 0.25 | random pruning at the clean filter's size | | 0.176 | | | | |
| taxonomy, leaves | 0.5 | 0.0 | 0.557 | **0.343** | 1.000 | – | – | 0.862 |
| taxonomy, leaves | 0.5 | 0.1 | 0.546 | **0.336** | 0.981 | -0.007 [-0.015, -0.001] | <0.001 | 0.852 |
| taxonomy, leaves | 0.5 | 0.2 | 0.551 | **0.329** | 0.962 | -0.013 [-0.027, -0.003] | <0.001 | 0.848 |
| taxonomy, leaves | 0.5 | 0.3 | 0.551 | **0.330** | 0.963 | -0.013 [-0.022, -0.005] | <0.001 | 0.844 |
| taxonomy, leaves | 0.5 | 1.0 | 0.540 | **0.290** | 0.848 | – | – | 0.769 |
| taxonomy, leaves | 0.5 | random pruning at the clean filter's size | | 0.240 | | | | |
| taxonomy, leaves | 0.75 | 0.0 | 0.831 | **0.343** | 1.000 | – | – | 0.968 |
| taxonomy, leaves | 0.75 | 0.1 | 0.826 | **0.339** | 0.991 | -0.003 [-0.009, +0.000] | 1.000 | 0.961 |
| taxonomy, leaves | 0.75 | 0.2 | 0.820 | **0.336** | 0.980 | -0.007 [-0.017, -0.000] | 0.225 | 0.953 |
| taxonomy, leaves | 0.75 | 0.3 | 0.815 | **0.339** | 0.990 | -0.003 [-0.006, -0.001] | 0.028 | 0.953 |
| taxonomy, leaves | 0.75 | 1.0 | 0.771 | **0.324** | 0.945 | – | – | 0.915 |
| taxonomy, leaves | 0.75 | random pruning at the clean filter's size | | 0.297 | | | | |
| taxonomy, top level | 0.1 | 0.0 | 0.587 | **0.321** | 0.937 | – | – | 0.901 |
| taxonomy, top level | 0.1 | 0.1 | 0.601 | **0.322** | 0.940 | +0.001 [-0.001, +0.004] | 1.000 | 0.901 |
| taxonomy, top level | 0.1 | 0.2 | 0.617 | **0.319** | 0.930 | -0.002 [-0.013, +0.005] | 1.000 | 0.901 |
| taxonomy, top level | 0.1 | 0.3 | 0.632 | **0.322** | 0.940 | +0.001 [-0.004, +0.007] | 1.000 | 0.902 |
| taxonomy, top level | 0.1 | 1.0 | 0.737 | **0.322** | 0.939 | – | – | 0.904 |
| taxonomy, top level | 0.1 | random pruning at the clean filter's size | | 0.226 | | | | |
| taxonomy, top level | 0.25 | 0.0 | 0.587 | **0.321** | 0.937 | – | – | 0.901 |
| taxonomy, top level | 0.25 | 0.1 | 0.601 | **0.322** | 0.940 | +0.001 [-0.001, +0.004] | 1.000 | 0.901 |
| taxonomy, top level | 0.25 | 0.2 | 0.617 | **0.319** | 0.930 | -0.002 [-0.013, +0.005] | 1.000 | 0.901 |
| taxonomy, top level | 0.25 | 0.3 | 0.632 | **0.322** | 0.940 | +0.001 [-0.004, +0.007] | 1.000 | 0.902 |
| taxonomy, top level | 0.25 | 1.0 | 0.737 | **0.322** | 0.939 | – | – | 0.904 |
| taxonomy, top level | 0.25 | random pruning at the clean filter's size | | 0.226 | | | | |
| taxonomy, top level | 0.5 | 0.0 | 0.642 | **0.327** | 0.954 | – | – | 0.943 |
| taxonomy, top level | 0.5 | 0.1 | 0.656 | **0.328** | 0.958 | +0.001 [-0.001, +0.005] | 1.000 | 0.942 |
| taxonomy, top level | 0.5 | 0.2 | 0.672 | **0.324** | 0.945 | -0.003 [-0.013, +0.004] | 1.000 | 0.937 |
| taxonomy, top level | 0.5 | 0.3 | 0.686 | **0.328** | 0.956 | +0.001 [-0.003, +0.006] | 1.000 | 0.938 |
| taxonomy, top level | 0.5 | 1.0 | 0.766 | **0.322** | 0.941 | – | – | 0.921 |
| taxonomy, top level | 0.5 | random pruning at the clean filter's size | | 0.245 | | | | |
| taxonomy, top level | 0.75 | 0.0 | 0.923 | **0.327** | 0.954 | – | – | 0.968 |
| taxonomy, top level | 0.75 | 0.1 | 0.923 | **0.328** | 0.958 | +0.001 [-0.000, +0.005] | 1.000 | 0.968 |
| taxonomy, top level | 0.75 | 0.2 | 0.925 | **0.329** | 0.961 | +0.002 [-0.001, +0.007] | 1.000 | 0.970 |
| taxonomy, top level | 0.75 | 0.3 | 0.917 | **0.329** | 0.961 | +0.002 [-0.001, +0.007] | 1.000 | 0.967 |
| taxonomy, top level | 0.75 | 1.0 | 0.836 | **0.331** | 0.965 | – | – | 0.944 |
| taxonomy, top level | 0.75 | random pruning at the clean filter's size | | 0.324 | | | | |
| k-means, flat | 0.1 | 0.0 | 0.236 | **0.334** | 0.975 | – | – | 0.778 |
| k-means, flat | 0.1 | 0.1 | 0.232 | **0.316** | 0.923 | -0.018 [-0.028, -0.008] | <0.001 | 0.730 |
| k-means, flat | 0.1 | 0.2 | 0.226 | **0.314** | 0.916 | -0.020 [-0.034, -0.005] | 0.299 | 0.692 |
| k-means, flat | 0.1 | 0.3 | 0.214 | **0.291** | 0.849 | -0.043 [-0.066, -0.022] | 0.028 | 0.624 |
| k-means, flat | 0.1 | 1.0 | 0.196 | **0.189** | 0.553 | – | – | 0.326 |
| k-means, flat | 0.1 | random pruning at the clean filter's size | | 0.145 | | | | |
| k-means, flat | 0.25 | 0.0 | 0.368 | **0.325** | 0.948 | – | – | 0.857 |
| k-means, flat | 0.25 | 0.1 | 0.351 | **0.312** | 0.912 | -0.012 [-0.021, -0.004] | 0.052 | 0.807 |
| k-means, flat | 0.25 | 0.2 | 0.343 | **0.307** | 0.897 | -0.017 [-0.028, -0.004] | 0.330 | 0.773 |
| k-means, flat | 0.25 | 0.3 | 0.336 | **0.288** | 0.841 | -0.036 [-0.057, -0.018] | <0.001 | 0.722 |
| k-means, flat | 0.25 | 1.0 | 0.342 | **0.250** | 0.731 | – | – | 0.535 |
| k-means, flat | 0.25 | random pruning at the clean filter's size | | 0.191 | | | | |
| k-means, flat | 0.5 | 0.0 | 0.534 | **0.343** | 1.000 | – | – | 0.927 |
| k-means, flat | 0.5 | 0.1 | 0.546 | **0.338** | 0.987 | -0.004 [-0.009, +0.001] | 1.000 | 0.906 |
| k-means, flat | 0.5 | 0.2 | 0.545 | **0.335** | 0.977 | -0.008 [-0.012, -0.003] | <0.001 | 0.897 |
| k-means, flat | 0.5 | 0.3 | 0.532 | **0.325** | 0.948 | -0.018 [-0.028, -0.009] | <0.001 | 0.872 |
| k-means, flat | 0.5 | 1.0 | 0.548 | **0.289** | 0.845 | – | – | 0.742 |
| k-means, flat | 0.5 | random pruning at the clean filter's size | | 0.231 | | | | |
| k-means, flat | 0.75 | 0.0 | 0.856 | **0.343** | 1.000 | – | – | 0.975 |
| k-means, flat | 0.75 | 0.1 | 0.797 | **0.342** | 0.998 | -0.001 [-0.002, -0.000] | 0.361 | 0.969 |
| k-means, flat | 0.75 | 0.2 | 0.786 | **0.340** | 0.994 | -0.002 [-0.004, -0.001] | <0.001 | 0.965 |
| k-means, flat | 0.75 | 0.3 | 0.792 | **0.341** | 0.995 | -0.002 [-0.005, +0.002] | 1.000 | 0.961 |
| k-means, flat | 0.75 | 1.0 | 0.768 | **0.330** | 0.962 | – | – | 0.911 |
| k-means, flat | 0.75 | random pruning at the clean filter's size | | 0.298 | | | | |

### SciFact (random leaf sets of the same size for a p share of documents; 20 seeds; p = 1 is a fully random anchor)

Unfiltered hybrid nDCG@10: **0.858**.

| Filter | Target | p | Achieved selectivity | nDCG@10 | Ratio vs unfiltered | Difference vs clean [95% CI] | p Holm | Relevant kept |
|---|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.0 | 0.237 | **0.696** | 0.811 | – | – | 0.789 |
| taxonomy, leaves | 0.1 | 0.1 | 0.230 | **0.641** | 0.747 | -0.056 [-0.064, -0.047] | <0.001 | 0.724 |
| taxonomy, leaves | 0.1 | 0.2 | 0.219 | **0.595** | 0.693 | -0.101 [-0.115, -0.088] | <0.001 | 0.666 |
| taxonomy, leaves | 0.1 | 0.3 | 0.211 | **0.530** | 0.618 | -0.166 [-0.184, -0.148] | <0.001 | 0.592 |
| taxonomy, leaves | 0.1 | 1.0 | 0.147 | **0.144** | 0.168 | – | – | 0.154 |
| taxonomy, leaves | 0.1 | random pruning at the clean filter's size | | 0.224 | | | | |
| taxonomy, leaves | 0.25 | 0.0 | 0.369 | **0.748** | 0.871 | – | – | 0.858 |
| taxonomy, leaves | 0.25 | 0.1 | 0.357 | **0.693** | 0.807 | -0.055 [-0.064, -0.046] | <0.001 | 0.793 |
| taxonomy, leaves | 0.25 | 0.2 | 0.345 | **0.649** | 0.756 | -0.099 [-0.112, -0.086] | <0.001 | 0.737 |
| taxonomy, leaves | 0.25 | 0.3 | 0.335 | **0.600** | 0.700 | -0.147 [-0.165, -0.130] | <0.001 | 0.681 |
| taxonomy, leaves | 0.25 | 1.0 | 0.276 | **0.259** | 0.301 | – | – | 0.289 |
| taxonomy, leaves | 0.25 | random pruning at the clean filter's size | | 0.340 | | | | |
| taxonomy, leaves | 0.5 | 0.0 | 0.565 | **0.792** | 0.923 | – | – | 0.920 |
| taxonomy, leaves | 0.5 | 0.1 | 0.558 | **0.755** | 0.880 | -0.038 [-0.045, -0.031] | <0.001 | 0.873 |
| taxonomy, leaves | 0.5 | 0.2 | 0.555 | **0.725** | 0.845 | -0.067 [-0.080, -0.054] | <0.001 | 0.836 |
| taxonomy, leaves | 0.5 | 0.3 | 0.551 | **0.695** | 0.810 | -0.097 [-0.115, -0.081] | <0.001 | 0.801 |
| taxonomy, leaves | 0.5 | 1.0 | 0.551 | **0.492** | 0.574 | – | – | 0.566 |
| taxonomy, leaves | 0.5 | random pruning at the clean filter's size | | 0.502 | | | | |
| taxonomy, leaves | 0.75 | 0.0 | 0.791 | **0.838** | 0.977 | – | – | 0.980 |
| taxonomy, leaves | 0.75 | 0.1 | 0.787 | **0.816** | 0.951 | -0.023 [-0.028, -0.018] | <0.001 | 0.953 |
| taxonomy, leaves | 0.75 | 0.2 | 0.785 | **0.796** | 0.927 | -0.043 [-0.050, -0.036] | <0.001 | 0.926 |
| taxonomy, leaves | 0.75 | 0.3 | 0.781 | **0.778** | 0.906 | -0.061 [-0.071, -0.051] | <0.001 | 0.904 |
| taxonomy, leaves | 0.75 | 1.0 | 0.779 | **0.681** | 0.794 | – | – | 0.789 |
| taxonomy, leaves | 0.75 | random pruning at the clean filter's size | | 0.692 | | | | |
| taxonomy, top level | 0.1 | 0.0 | 0.517 | **0.717** | 0.836 | – | – | 0.833 |
| taxonomy, top level | 0.1 | 0.1 | 0.520 | **0.694** | 0.809 | -0.023 [-0.029, -0.017] | <0.001 | 0.806 |
| taxonomy, top level | 0.1 | 0.2 | 0.521 | **0.676** | 0.787 | -0.042 [-0.052, -0.033] | <0.001 | 0.782 |
| taxonomy, top level | 0.1 | 0.3 | 0.523 | **0.650** | 0.757 | -0.068 [-0.082, -0.054] | <0.001 | 0.750 |
| taxonomy, top level | 0.1 | 1.0 | 0.537 | **0.489** | 0.570 | – | – | 0.560 |
| taxonomy, top level | 0.1 | random pruning at the clean filter's size | | 0.459 | | | | |
| taxonomy, top level | 0.25 | 0.0 | 0.637 | **0.766** | 0.892 | – | – | 0.891 |
| taxonomy, top level | 0.25 | 0.1 | 0.634 | **0.744** | 0.866 | -0.022 [-0.029, -0.016] | <0.001 | 0.864 |
| taxonomy, top level | 0.25 | 0.2 | 0.603 | **0.715** | 0.833 | -0.051 [-0.061, -0.041] | <0.001 | 0.827 |
| taxonomy, top level | 0.25 | 0.3 | 0.523 | **0.650** | 0.757 | -0.116 [-0.140, -0.094] | <0.001 | 0.750 |
| taxonomy, top level | 0.25 | 1.0 | 0.537 | **0.489** | 0.570 | – | – | 0.560 |
| taxonomy, top level | 0.25 | random pruning at the clean filter's size | | 0.562 | | | | |
| taxonomy, top level | 0.5 | 0.0 | 0.637 | **0.766** | 0.892 | – | – | 0.891 |
| taxonomy, top level | 0.5 | 0.1 | 0.634 | **0.744** | 0.866 | -0.022 [-0.029, -0.016] | <0.001 | 0.864 |
| taxonomy, top level | 0.5 | 0.2 | 0.630 | **0.727** | 0.847 | -0.038 [-0.047, -0.031] | <0.001 | 0.842 |
| taxonomy, top level | 0.5 | 0.3 | 0.626 | **0.702** | 0.818 | -0.063 [-0.076, -0.051] | <0.001 | 0.813 |
| taxonomy, top level | 0.5 | 1.0 | 0.598 | **0.544** | 0.634 | – | – | 0.624 |
| taxonomy, top level | 0.5 | random pruning at the clean filter's size | | 0.562 | | | | |
| taxonomy, top level | 0.75 | 0.0 | 0.833 | **0.834** | 0.971 | – | – | 0.975 |
| taxonomy, top level | 0.75 | 0.1 | 0.830 | **0.822** | 0.958 | -0.012 [-0.016, -0.008] | <0.001 | 0.960 |
| taxonomy, top level | 0.75 | 0.2 | 0.824 | **0.804** | 0.937 | -0.029 [-0.037, -0.022] | <0.001 | 0.939 |
| taxonomy, top level | 0.75 | 0.3 | 0.820 | **0.793** | 0.924 | -0.040 [-0.052, -0.030] | <0.001 | 0.924 |
| taxonomy, top level | 0.75 | 1.0 | 0.821 | **0.707** | 0.824 | – | – | 0.823 |
| taxonomy, top level | 0.75 | random pruning at the clean filter's size | | 0.728 | | | | |
| k-means, flat | 0.1 | 0.0 | 0.160 | **0.717** | 0.835 | – | – | 0.810 |
| k-means, flat | 0.1 | 0.1 | 0.160 | **0.665** | 0.775 | -0.052 [-0.059, -0.044] | <0.001 | 0.747 |
| k-means, flat | 0.1 | 0.2 | 0.159 | **0.616** | 0.718 | -0.100 [-0.111, -0.089] | <0.001 | 0.688 |
| k-means, flat | 0.1 | 0.3 | 0.159 | **0.557** | 0.649 | -0.159 [-0.175, -0.143] | <0.001 | 0.621 |
| k-means, flat | 0.1 | 1.0 | 0.147 | **0.144** | 0.167 | – | – | 0.153 |
| k-means, flat | 0.1 | random pruning at the clean filter's size | | 0.150 | | | | |
| k-means, flat | 0.25 | 0.0 | 0.314 | **0.789** | 0.920 | – | – | 0.903 |
| k-means, flat | 0.25 | 0.1 | 0.309 | **0.741** | 0.863 | -0.048 [-0.057, -0.040] | <0.001 | 0.843 |
| k-means, flat | 0.25 | 0.2 | 0.304 | **0.696** | 0.811 | -0.093 [-0.106, -0.081] | <0.001 | 0.790 |
| k-means, flat | 0.25 | 0.3 | 0.302 | **0.648** | 0.755 | -0.141 [-0.158, -0.125] | <0.001 | 0.735 |
| k-means, flat | 0.25 | 1.0 | 0.276 | **0.263** | 0.306 | – | – | 0.291 |
| k-means, flat | 0.25 | random pruning at the clean filter's size | | 0.284 | | | | |
| k-means, flat | 0.5 | 0.0 | 0.538 | **0.838** | 0.976 | – | – | 0.968 |
| k-means, flat | 0.5 | 0.1 | 0.542 | **0.810** | 0.944 | -0.028 [-0.034, -0.020] | <0.001 | 0.934 |
| k-means, flat | 0.5 | 0.2 | 0.543 | **0.785** | 0.915 | -0.052 [-0.062, -0.043] | <0.001 | 0.905 |
| k-means, flat | 0.5 | 0.3 | 0.540 | **0.750** | 0.874 | -0.088 [-0.101, -0.075] | <0.001 | 0.862 |
| k-means, flat | 0.5 | 1.0 | 0.550 | **0.500** | 0.582 | – | – | 0.573 |
| k-means, flat | 0.5 | random pruning at the clean filter's size | | 0.482 | | | | |
| k-means, flat | 0.75 | 0.0 | 0.795 | **0.857** | 0.999 | – | – | 0.998 |
| k-means, flat | 0.75 | 0.1 | 0.795 | **0.842** | 0.981 | -0.015 [-0.018, -0.011] | <0.001 | 0.980 |
| k-means, flat | 0.75 | 0.2 | 0.789 | **0.830** | 0.968 | -0.027 [-0.032, -0.021] | <0.001 | 0.966 |
| k-means, flat | 0.75 | 0.3 | 0.783 | **0.813** | 0.947 | -0.044 [-0.052, -0.036] | <0.001 | 0.945 |
| k-means, flat | 0.75 | 1.0 | 0.780 | **0.688** | 0.801 | – | – | 0.796 |
| k-means, flat | 0.75 | random pruning at the clean filter's size | | 0.695 | | | | |

## 3. Cross-model complementarity (dense rankers)

Model A = bge-small, model B = e5-small. Each cell keeps the documents chosen by the labels (and routing) of one model and ranks them with one model's dense similarity. DiD = (other model's labels − ranker's own labels), averaged over the two rankers; > 0 means labels from a different model help more.

### ClimRetrieve R (per report)

Unfiltered dense capped R@50: A **0.790**, B **0.777**. Taxonomy labels agree between models: mean Jaccard 0.481, top-1 leaf 53.3%. τ: A 0.5936, B 0.8036.

| Filter | Target | Ranker | Labels from | capped R@50 | Ratio vs ranker's unfiltered [95% CI] | Viable 98% |
|---|---|---|---|---|---|---|
| k-means, flat | 0.25 | bge-small | bge-small | 0.768 | 0.973 [0.914, 1.029] | no |
| k-means, flat | 0.25 | bge-small | e5-small | 0.702 | 0.889 [0.822, 0.948] | no |
| k-means, flat | 0.25 | e5-small | bge-small | 0.754 | 0.970 [0.904, 1.029] | no |
| k-means, flat | 0.25 | e5-small | e5-small | 0.696 | 0.896 [0.830, 0.951] | no |
| k-means, flat | 0.5 | bge-small | bge-small | 0.774 | 0.981 [0.944, 1.021] | yes |
| k-means, flat | 0.5 | bge-small | e5-small | 0.751 | 0.950 [0.887, 1.002] | no |
| k-means, flat | 0.5 | e5-small | bge-small | 0.772 | 0.994 [0.957, 1.031] | yes |
| k-means, flat | 0.5 | e5-small | e5-small | 0.739 | 0.952 [0.885, 1.007] | no |
| taxonomy, leaves | 0.25 | bge-small | bge-small | 0.711 | 0.900 [0.823, 0.982] | no |
| taxonomy, leaves | 0.25 | bge-small | e5-small | 0.729 | 0.922 [0.837, 0.994] | no |
| taxonomy, leaves | 0.25 | e5-small | bge-small | 0.709 | 0.913 [0.846, 0.976] | no |
| taxonomy, leaves | 0.25 | e5-small | e5-small | 0.696 | 0.897 [0.804, 0.967] | no |
| taxonomy, leaves | 0.5 | bge-small | bge-small | 0.781 | 0.989 [0.935, 1.035] | yes |
| taxonomy, leaves | 0.5 | bge-small | e5-small | 0.768 | 0.972 [0.917, 1.029] | no |
| taxonomy, leaves | 0.5 | e5-small | bge-small | 0.780 | 1.004 [0.963, 1.042] | yes |
| taxonomy, leaves | 0.5 | e5-small | e5-small | 0.731 | 0.941 [0.885, 0.986] | no |

| Filter | Target | DiD [95% CI] | p Holm | Other − own labels, ranker A / ranker B |
|---|---|---|---|---|
| taxonomy, leaves | 0.25 | +0.015 [-0.003, +0.036] | 0.261 | +0.018 / +0.013 |
| taxonomy, leaves | 0.5 | +0.018 [+0.006, +0.031] | <0.001 | -0.014 / +0.049 |
| k-means, flat | 0.25 | -0.004 [-0.020, +0.010] | 1.000 | -0.066 / +0.058 |
| k-means, flat | 0.5 | +0.004 [-0.007, +0.017] | 1.000 | -0.024 / +0.032 |

### ClimRetrieve G_annotated

Unfiltered dense capped R@50: A **0.238**, B **0.285**. Taxonomy labels agree between models: mean Jaccard 0.481, top-1 leaf 53.3%. τ: A 0.5936, B 0.8036.

| Filter | Target | Ranker | Labels from | capped R@50 | Ratio vs ranker's unfiltered [95% CI] | Viable 98% |
|---|---|---|---|---|---|---|
| k-means, flat | 0.25 | bge-small | bge-small | 0.236 | 0.990 [0.968, 1.000] | yes |
| k-means, flat | 0.25 | bge-small | e5-small | 0.234 | 0.981 [0.928, 1.030] | yes |
| k-means, flat | 0.25 | e5-small | bge-small | 0.306 | 1.075 [0.981, 1.209] | yes |
| k-means, flat | 0.25 | e5-small | e5-small | 0.303 | 1.064 [0.970, 1.203] | yes |
| k-means, flat | 0.5 | bge-small | bge-small | 0.238 | 1.000 [1.000, 1.000] | yes |
| k-means, flat | 0.5 | bge-small | e5-small | 0.233 | 0.976 [0.919, 1.025] | no |
| k-means, flat | 0.5 | e5-small | bge-small | 0.308 | 1.083 [1.000, 1.215] | yes |
| k-means, flat | 0.5 | e5-small | e5-small | 0.303 | 1.064 [0.970, 1.203] | yes |
| taxonomy, leaves | 0.25 | bge-small | bge-small | 0.251 | 1.054 [0.985, 1.147] | yes |
| taxonomy, leaves | 0.25 | bge-small | e5-small | 0.247 | 1.037 [0.969, 1.103] | yes |
| taxonomy, leaves | 0.25 | e5-small | bge-small | 0.296 | 1.038 [0.915, 1.180] | yes |
| taxonomy, leaves | 0.25 | e5-small | e5-small | 0.308 | 1.081 [1.000, 1.215] | yes |
| taxonomy, leaves | 0.5 | bge-small | bge-small | 0.238 | 1.000 [1.000, 1.000] | yes |
| taxonomy, leaves | 0.5 | bge-small | e5-small | 0.244 | 1.024 [0.981, 1.075] | yes |
| taxonomy, leaves | 0.5 | e5-small | bge-small | 0.284 | 0.996 [0.984, 1.000] | yes |
| taxonomy, leaves | 0.5 | e5-small | e5-small | 0.282 | 0.990 [0.964, 1.000] | yes |

| Filter | Target | DiD [95% CI] | p Holm | Other − own labels, ranker A / ranker B |
|---|---|---|---|---|
| taxonomy, leaves | 0.25 | -0.008 [-0.022, +0.002] | 0.540 | -0.004 / -0.012 |
| taxonomy, leaves | 0.5 | +0.004 [-0.001, +0.009] | 0.540 | +0.006 / +0.001 |
| k-means, flat | 0.25 | +0.000 [-0.005, +0.006] | 1.000 | -0.002 / +0.003 |
| k-means, flat | 0.5 | -0.000 [-0.004, +0.004] | 1.000 | -0.006 / +0.005 |

### SciFact

Unfiltered dense nDCG@10: A **0.836**, B **0.817**. Taxonomy labels agree between models: mean Jaccard 0.516, top-1 leaf 63.0%. τ: A 0.6406, B 0.8131.

| Filter | Target | Ranker | Labels from | nDCG@10 | Ratio vs ranker's unfiltered [95% CI] | Viable 98% |
|---|---|---|---|---|---|---|
| k-means, flat | 0.25 | bge-small | bge-small | 0.781 | 0.934 [0.904, 0.962] | no |
| k-means, flat | 0.25 | bge-small | e5-small | 0.773 | 0.925 [0.888, 0.956] | no |
| k-means, flat | 0.25 | e5-small | bge-small | 0.766 | 0.938 [0.908, 0.966] | no |
| k-means, flat | 0.25 | e5-small | e5-small | 0.760 | 0.931 [0.898, 0.959] | no |
| k-means, flat | 0.5 | bge-small | bge-small | 0.821 | 0.982 [0.966, 0.998] | yes |
| k-means, flat | 0.5 | bge-small | e5-small | 0.822 | 0.984 [0.964, 0.998] | yes |
| k-means, flat | 0.5 | e5-small | bge-small | 0.803 | 0.984 [0.968, 0.997] | yes |
| k-means, flat | 0.5 | e5-small | e5-small | 0.801 | 0.981 [0.961, 0.996] | yes |
| taxonomy, leaves | 0.25 | bge-small | bge-small | 0.737 | 0.882 [0.838, 0.922] | no |
| taxonomy, leaves | 0.25 | bge-small | e5-small | 0.698 | 0.835 [0.787, 0.881] | no |
| taxonomy, leaves | 0.25 | e5-small | bge-small | 0.729 | 0.893 [0.851, 0.931] | no |
| taxonomy, leaves | 0.25 | e5-small | e5-small | 0.681 | 0.834 [0.784, 0.880] | no |
| taxonomy, leaves | 0.5 | bge-small | bge-small | 0.778 | 0.931 [0.897, 0.962] | no |
| taxonomy, leaves | 0.5 | bge-small | e5-small | 0.782 | 0.936 [0.902, 0.965] | no |
| taxonomy, leaves | 0.5 | e5-small | bge-small | 0.766 | 0.938 [0.905, 0.967] | no |
| taxonomy, leaves | 0.5 | e5-small | e5-small | 0.764 | 0.935 [0.902, 0.964] | no |

| Filter | Target | DiD [95% CI] | p Holm | Other − own labels, ranker A / ranker B |
|---|---|---|---|---|
| taxonomy, leaves | 0.25 | +0.004 [-0.003, +0.012] | 0.896 | -0.039 / +0.048 |
| taxonomy, leaves | 0.5 | +0.003 [-0.002, +0.009] | 0.896 | +0.004 / +0.002 |
| k-means, flat | 0.25 | -0.001 [-0.008, +0.005] | 0.896 | -0.007 / +0.005 |
| k-means, flat | 0.5 | +0.002 [-0.001, +0.005] | 0.896 | +0.001 / +0.003 |

## 4. Failure attribution

Each relevant document removed by a matched filter is attributed to *routing* (oracle routing with the same labels and budget keeps it), *label* (oracle routing also loses it and none of its nodes holds another relevant document) or *dispersion* (oracle routing loses it, but its node holds other relevant documents: the evidence spans more nodes than the budget). Removed / routing / label / dispersion: shares of the unit's relevant documents (inside its universe), averaged over units. Harmful columns: shares of the relevant documents that were in the unfiltered top 50, averaged over units that have any (Phase 3's harmful misses divide by all relevant documents instead). Units with one relevant document can only have routing losses.

### ClimRetrieve R (per report)

| Filter | Target | Removed | Routing | Label | Dispersion | Harmful removed | Harmful: routing / label / dispersion |
|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.356 | 0.292 | 0.007 | 0.057 | 0.267 | 0.231 / 0.004 / 0.032 |
| taxonomy, leaves | 0.25 | 0.250 | 0.202 | 0.004 | 0.044 | 0.165 | 0.145 / 0.001 / 0.018 |
| taxonomy, leaves | 0.5 | 0.126 | 0.097 | 0.004 | 0.025 | 0.067 | 0.057 / 0.001 / 0.009 |
| taxonomy, leaves | 0.75 | 0.040 | 0.032 | 0.002 | 0.006 | 0.019 | 0.015 / 0.001 / 0.003 |
| taxonomy, top level | 0.1 | 0.104 | 0.084 | 0.003 | 0.017 | 0.095 | 0.078 / 0.003 / 0.014 |
| taxonomy, top level | 0.25 | 0.083 | 0.063 | 0.003 | 0.017 | 0.074 | 0.057 / 0.003 / 0.014 |
| taxonomy, top level | 0.5 | 0.045 | 0.035 | 0.003 | 0.008 | 0.041 | 0.030 / 0.003 / 0.008 |
| taxonomy, top level | 0.75 | 0.021 | 0.020 | 0.000 | 0.001 | 0.020 | 0.018 / 0.000 / 0.002 |
| k-means, flat | 0.1 | 0.175 | 0.139 | 0.002 | 0.034 | 0.117 | 0.097 / 0.002 / 0.017 |
| k-means, flat | 0.25 | 0.146 | 0.116 | 0.001 | 0.029 | 0.086 | 0.075 / 0.000 / 0.010 |
| k-means, flat | 0.5 | 0.080 | 0.064 | 0.001 | 0.015 | 0.044 | 0.041 / 0.000 / 0.003 |
| k-means, flat | 0.75 | 0.020 | 0.016 | 0.000 | 0.005 | 0.000 | 0.000 / 0.000 / 0.000 |
| k-means, hierarchical leaves | 0.1 | 0.205 | 0.165 | 0.002 | 0.038 | 0.145 | 0.122 / 0.000 / 0.023 |
| k-means, hierarchical leaves | 0.25 | 0.124 | 0.090 | 0.002 | 0.032 | 0.065 | 0.047 / 0.000 / 0.018 |
| k-means, hierarchical leaves | 0.5 | 0.082 | 0.065 | 0.001 | 0.016 | 0.041 | 0.030 / 0.000 / 0.010 |
| k-means, hierarchical leaves | 0.75 | 0.027 | 0.027 | 0.000 | 0.000 | 0.012 | 0.012 / 0.000 / 0.000 |
| k-means, hierarchical top | 0.1 | 0.034 | 0.024 | 0.001 | 0.010 | 0.019 | 0.017 / 0.000 / 0.002 |
| k-means, hierarchical top | 0.25 | 0.034 | 0.024 | 0.001 | 0.010 | 0.019 | 0.017 / 0.000 / 0.002 |
| k-means, hierarchical top | 0.5 | 0.010 | 0.003 | 0.001 | 0.006 | 0.002 | 0.002 / 0.000 / 0.000 |
| k-means, hierarchical top | 0.75 | 0.002 | 0.000 | 0.001 | 0.001 | 0.000 | 0.000 / 0.000 / 0.000 |

### ClimRetrieve G_annotated

| Filter | Target | Removed | Routing | Label | Dispersion | Harmful removed | Harmful: routing / label / dispersion |
|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.359 | 0.207 | 0.017 | 0.134 | 0.076 | 0.039 / 0.016 / 0.021 |
| taxonomy, leaves | 0.25 | 0.234 | 0.126 | 0.017 | 0.091 | 0.052 | 0.036 / 0.016 / 0.000 |
| taxonomy, leaves | 0.5 | 0.138 | 0.107 | 0.001 | 0.030 | 0.000 | 0.000 / 0.000 / 0.000 |
| taxonomy, leaves | 0.75 | 0.032 | 0.025 | 0.001 | 0.006 | 0.000 | 0.000 / 0.000 / 0.000 |
| taxonomy, top level | 0.1 | 0.099 | 0.065 | 0.000 | 0.034 | 0.045 | 0.029 / 0.000 / 0.016 |
| taxonomy, top level | 0.25 | 0.099 | 0.065 | 0.000 | 0.034 | 0.045 | 0.029 / 0.000 / 0.016 |
| taxonomy, top level | 0.5 | 0.057 | 0.023 | 0.000 | 0.034 | 0.024 | 0.008 / 0.000 / 0.016 |
| taxonomy, top level | 0.75 | 0.032 | 0.012 | 0.000 | 0.021 | 0.024 | 0.008 / 0.000 / 0.016 |
| k-means, flat | 0.1 | 0.222 | 0.123 | 0.000 | 0.099 | 0.068 | 0.064 / 0.000 / 0.004 |
| k-means, flat | 0.25 | 0.143 | 0.048 | 0.000 | 0.095 | 0.030 | 0.026 / 0.000 / 0.004 |
| k-means, flat | 0.5 | 0.073 | 0.015 | 0.000 | 0.058 | 0.004 | 0.000 / 0.000 / 0.004 |
| k-means, flat | 0.75 | 0.025 | 0.018 | 0.000 | 0.007 | 0.000 | 0.000 / 0.000 / 0.000 |
| k-means, hierarchical leaves | 0.1 | 0.231 | 0.121 | 0.000 | 0.110 | 0.045 | 0.041 / 0.000 / 0.004 |
| k-means, hierarchical leaves | 0.25 | 0.106 | 0.012 | 0.000 | 0.095 | 0.004 | 0.000 / 0.000 / 0.004 |
| k-means, hierarchical leaves | 0.5 | 0.065 | 0.010 | 0.000 | 0.054 | 0.004 | 0.000 / 0.000 / 0.004 |
| k-means, hierarchical leaves | 0.75 | 0.031 | 0.023 | 0.000 | 0.009 | 0.000 | 0.000 / 0.000 / 0.000 |
| k-means, hierarchical top | 0.1 | 0.028 | 0.000 | 0.000 | 0.028 | 0.004 | 0.000 / 0.000 / 0.004 |
| k-means, hierarchical top | 0.25 | 0.028 | 0.000 | 0.000 | 0.028 | 0.004 | 0.000 / 0.000 / 0.004 |
| k-means, hierarchical top | 0.5 | 0.028 | 0.000 | 0.000 | 0.028 | 0.004 | 0.000 / 0.000 / 0.004 |
| k-means, hierarchical top | 0.75 | 0.009 | 0.000 | 0.000 | 0.009 | 0.004 | 0.000 / 0.000 / 0.004 |

### SciFact

| Filter | Target | Removed | Routing | Label | Dispersion | Harmful removed | Harmful: routing / label / dispersion |
|---|---|---|---|---|---|---|---|
| taxonomy, leaves | 0.1 | 0.211 | 0.206 | 0.003 | 0.002 | 0.205 | 0.200 / 0.003 / 0.002 |
| taxonomy, leaves | 0.25 | 0.142 | 0.140 | 0.002 | 0.000 | 0.138 | 0.136 / 0.002 / 0.000 |
| taxonomy, leaves | 0.5 | 0.080 | 0.080 | 0.000 | 0.000 | 0.078 | 0.078 / 0.000 / 0.000 |
| taxonomy, leaves | 0.75 | 0.020 | 0.020 | 0.000 | 0.000 | 0.020 | 0.020 / 0.000 / 0.000 |
| taxonomy, top level | 0.1 | 0.167 | 0.159 | 0.005 | 0.002 | 0.167 | 0.159 / 0.005 / 0.002 |
| taxonomy, top level | 0.25 | 0.109 | 0.107 | 0.002 | 0.000 | 0.111 | 0.110 / 0.002 / 0.000 |
| taxonomy, top level | 0.5 | 0.109 | 0.107 | 0.002 | 0.000 | 0.111 | 0.110 / 0.002 / 0.000 |
| taxonomy, top level | 0.75 | 0.025 | 0.025 | 0.000 | 0.000 | 0.026 | 0.026 / 0.000 / 0.000 |
| k-means, flat | 0.1 | 0.190 | 0.190 | 0.000 | 0.000 | 0.187 | 0.187 / 0.000 / 0.000 |
| k-means, flat | 0.25 | 0.097 | 0.097 | 0.000 | 0.000 | 0.092 | 0.092 / 0.000 / 0.000 |
| k-means, flat | 0.5 | 0.032 | 0.032 | 0.000 | 0.000 | 0.032 | 0.032 / 0.000 / 0.000 |
| k-means, flat | 0.75 | 0.002 | 0.002 | 0.000 | 0.000 | 0.002 | 0.002 / 0.000 / 0.000 |
| k-means, hierarchical leaves | 0.1 | 0.237 | 0.234 | 0.003 | 0.000 | 0.235 | 0.232 / 0.003 / 0.000 |
| k-means, hierarchical leaves | 0.25 | 0.092 | 0.092 | 0.000 | 0.000 | 0.091 | 0.091 / 0.000 / 0.000 |
| k-means, hierarchical leaves | 0.5 | 0.022 | 0.022 | 0.000 | 0.000 | 0.019 | 0.019 / 0.000 / 0.000 |
| k-means, hierarchical leaves | 0.75 | 0.003 | 0.003 | 0.000 | 0.000 | 0.003 | 0.003 / 0.000 / 0.000 |
| k-means, hierarchical top | 0.1 | 0.152 | 0.152 | 0.000 | 0.000 | 0.152 | 0.152 / 0.000 / 0.000 |
| k-means, hierarchical top | 0.25 | 0.152 | 0.152 | 0.000 | 0.000 | 0.152 | 0.152 / 0.000 / 0.000 |
| k-means, hierarchical top | 0.5 | 0.072 | 0.072 | 0.000 | 0.000 | 0.070 | 0.070 / 0.000 / 0.000 |
| k-means, hierarchical top | 0.75 | 0.010 | 0.010 | 0.000 | 0.000 | 0.007 | 0.007 / 0.000 / 0.000 |

### CQADupStack

| Filter | Target | Removed | Routing | Label | Dispersion | Harmful removed | Harmful: routing / label / dispersion |
|---|---|---|---|---|---|---|---|
| human labels, true forum first (oracle-like) | 0.1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 / 0.000 / 0.000 |
| human labels, true forum first (oracle-like) | 0.25 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 / 0.000 / 0.000 |
| human labels, true forum first (oracle-like) | 0.5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 / 0.000 / 0.000 |
| human labels, true forum first (oracle-like) | 0.75 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 / 0.000 / 0.000 |
| human labels, predicted forum | 0.1 | 0.134 | 0.134 | 0.000 | 0.000 | 0.131 | 0.131 / 0.000 / 0.000 |
| human labels, predicted forum | 0.25 | 0.055 | 0.055 | 0.000 | 0.000 | 0.052 | 0.052 / 0.000 / 0.000 |
| human labels, predicted forum | 0.5 | 0.009 | 0.009 | 0.000 | 0.000 | 0.009 | 0.009 / 0.000 / 0.000 |
| human labels, predicted forum | 0.75 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 / 0.000 / 0.000 |
| description labels, predicted | 0.1 | 0.192 | 0.181 | 0.007 | 0.004 | 0.185 | 0.175 / 0.007 / 0.003 |
| description labels, predicted | 0.25 | 0.106 | 0.103 | 0.000 | 0.003 | 0.098 | 0.095 / 0.000 / 0.002 |
| description labels, predicted | 0.5 | 0.022 | 0.022 | 0.000 | 0.000 | 0.022 | 0.022 / 0.000 / 0.000 |
| description labels, predicted | 0.75 | 0.007 | 0.007 | 0.000 | 0.000 | 0.007 | 0.007 / 0.000 / 0.000 |
| k-means labels, predicted | 0.1 | 0.141 | 0.139 | 0.002 | 0.001 | 0.139 | 0.137 / 0.002 / 0.000 |
| k-means labels, predicted | 0.25 | 0.059 | 0.059 | 0.000 | 0.000 | 0.055 | 0.055 / 0.000 / 0.000 |
| k-means labels, predicted | 0.5 | 0.014 | 0.014 | 0.000 | 0.000 | 0.014 | 0.014 / 0.000 / 0.000 |
| k-means labels, predicted | 0.75 | 0.005 | 0.005 | 0.000 | 0.000 | 0.005 | 0.005 / 0.000 / 0.000 |

