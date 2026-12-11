# Phase 2 report: strong unfiltered baselines

Generated 2026-11-29 16:07 UTC from `results/phase2_results_smoke.json` (**SMOKE run, 1000 docs per BEIR dataset: not for reporting**).
Protocol: `results/phase2_protocol.md`. All numbers are pooled held-out results of the 2-fold cross-fit.

## Best unfiltered ranker per dataset (used by Phase 3)

| Dataset | Primary | dense | bm25 | hybrid | rrf | Best |
|---|---|---|---|---|---|---|
| ClimRetrieve R (per report) | capped R@50 | 0.790 | 0.717 | 0.844 | 0.837 | **hybrid** |
| ClimRetrieve G_annotated (main corpus-wide) | capped R@50 | 0.238 | 0.254 | 0.343 | 0.327 | **hybrid** |
| ClimRetrieve G_full (secondary) | capped R@50 | 0.103 | 0.120 | 0.133 | 0.106 | **hybrid** |
| SciFact | nDCG@10 | 0.836 | 0.816 | 0.860 | 0.858 | **hybrid** |
| CQADupStack (12 forums merged) | nDCG@10 | 0.859 | 0.731 | 0.863 | 0.850 | **hybrid** |

## ClimRetrieve R (per report)

123 units (16 bootstrap clusters), 8464 documents, fusion over the whole universe. Primary: capped R@50.

| Method | capped R@50 | R@10 | R@50 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|
| dense | **0.790** | 0.447 | 0.790 | 0.365 | 0.460 |
| bm25 | **0.717** | 0.363 | 0.717 | 0.293 | 0.366 |
| hybrid | **0.844** | 0.467 | 0.844 | 0.394 | 0.497 |
| rrf | **0.837** | 0.446 | 0.837 | 0.379 | 0.488 |
| bm25_default | **0.720** | 0.362 | 0.720 | 0.291 | 0.365 |
| rrf_default | **0.820** | 0.445 | 0.820 | 0.377 | 0.487 |

Chosen on each tune fold:

| Fold | BM25 (k1, b) | hybrid w | rrf k |
|---|---|---|---|
| 0 | (0.9, 0.4) | 0.3 | 200 |
| 1 | (1.2, 0.4) | 0.5 | 200 |

Paired differences in capped R@50 (95% cluster-bootstrap CI; Holm-corrected p):

| Comparison | Mean diff | 95% CI | p (Holm) |
|---|---|---|---|
| bm25 − dense | -0.073 | [-0.131, +0.001] | 0.102 |
| hybrid − dense | +0.054 | [+0.023, +0.096] | <0.001 |
| rrf − dense | +0.047 | [+0.012, +0.094] | 0.009 |
| hybrid − bm25 | +0.127 | [+0.066, +0.177] | <0.001 |
| hybrid − rrf | +0.006 | [-0.011, +0.021] | 0.465 |

Legacy filter-v2 harness (its own BM25 with a ClimRetrieve stoplist; capped R@50), for continuity with earlier reports:

| dense | bm25_fv2 | rrf_fv2 | hybrid_lex_fv2 |
|---|---|---|---|
| 0.790 | 0.749 | 0.817 | 0.845 |

## ClimRetrieve G_annotated (main corpus-wide)

16 units (16 bootstrap clusters), 8464 documents, fusion over the whole universe. Primary: capped R@50.

| Method | capped R@50 | R@10 | R@50 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|
| dense | **0.238** | 0.101 | 0.232 | 0.330 | 0.540 |
| bm25 | **0.254** | 0.105 | 0.249 | 0.216 | 0.443 |
| hybrid | **0.343** | 0.134 | 0.335 | 0.328 | 0.585 |
| rrf | **0.327** | 0.104 | 0.320 | 0.306 | 0.615 |
| bm25_default | **0.258** | 0.111 | 0.252 | 0.245 | 0.475 |
| rrf_default | **0.326** | 0.117 | 0.318 | 0.323 | 0.620 |

Chosen on each tune fold:

| Fold | BM25 (k1, b) | hybrid w | rrf k |
|---|---|---|---|
| 0 | (1.5, 0.75) | 0.3 | 100 |
| 1 | (0.9, 0.4) | 0.3 | 100 |

Paired differences in capped R@50 (95% cluster-bootstrap CI; Holm-corrected p):

| Comparison | Mean diff | 95% CI | p (Holm) |
|---|---|---|---|
| bm25 − dense | +0.016 | [-0.098, +0.165] | 0.938 |
| hybrid − dense | +0.104 | [+0.014, +0.239] | 0.024 |
| rrf − dense | +0.089 | [-0.004, +0.224] | 0.184 |
| hybrid − bm25 | +0.088 | [+0.044, +0.131] | <0.001 |
| hybrid − rrf | +0.016 | [+0.002, +0.031] | 0.036 |

## ClimRetrieve G_full (secondary)

16 units (16 bootstrap clusters), 8464 documents, fusion over dense/BM25 top-100 pool. Primary: capped R@50.

| Method | capped R@50 | R@10 | R@50 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|
| dense | **0.103** | 0.040 | 0.100 | 0.102 | 0.200 |
| bm25 | **0.120** | 0.042 | 0.119 | 0.098 | 0.269 |
| hybrid | **0.133** | 0.056 | 0.131 | 0.127 | 0.308 |
| rrf | **0.106** | 0.062 | 0.104 | 0.138 | 0.290 |
| bm25_default | **0.119** | 0.043 | 0.118 | 0.092 | 0.242 |
| rrf_default | **0.104** | 0.044 | 0.102 | 0.129 | 0.269 |

Chosen on each tune fold:

| Fold | BM25 (k1, b) | hybrid w | rrf k |
|---|---|---|---|
| 0 | (1.5, 0.4) | 1.0 | 80 |
| 1 | (1.2, 0.75) | 2.0 | 20 |

Paired differences in capped R@50 (95% cluster-bootstrap CI; Holm-corrected p):

| Comparison | Mean diff | 95% CI | p (Holm) |
|---|---|---|---|
| bm25 − dense | +0.017 | [-0.060, +0.129] | 1.000 |
| hybrid − dense | +0.030 | [-0.039, +0.135] | 1.000 |
| rrf − dense | +0.003 | [-0.025, +0.043] | 1.000 |
| hybrid − bm25 | +0.013 | [-0.015, +0.040] | 1.000 |
| hybrid − rrf | +0.026 | [-0.023, +0.096] | 1.000 |

Legacy filter-v2 harness (its own BM25 with a ClimRetrieve stoplist; capped R@50), for continuity with earlier reports:

| dense | bm25_fv2 | rrf_fv2 | hybrid_lex_fv2 |
|---|---|---|---|
| 0.103 | 0.158 | 0.153 | 0.146 |

## SciFact

300 units (300 bootstrap clusters), 1000 documents, fusion over dense/BM25 top-100 pool. Primary: nDCG@10.

| Method | capped R@50 | R@10 | R@50 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|
| dense | 0.980 | 0.922 | 0.980 | **0.836** | 0.814 |
| bm25 | 0.955 | 0.888 | 0.955 | **0.816** | 0.799 |
| hybrid | 0.990 | 0.932 | 0.990 | **0.860** | 0.840 |
| rrf | 0.987 | 0.943 | 0.987 | **0.858** | 0.836 |
| bm25_default | 0.950 | 0.888 | 0.950 | **0.798** | 0.775 |
| rrf_default | 0.987 | 0.937 | 0.987 | **0.850** | 0.828 |

Chosen on each tune fold:

| Fold | BM25 (k1, b) | hybrid w | rrf k |
|---|---|---|---|
| 0 | (1.5, 1.0) | 0.5 | 5 |
| 1 | (1.5, 1.0) | 0.7 | 5 |

Paired differences in nDCG@10 (95% cluster-bootstrap CI; Holm-corrected p):

| Comparison | Mean diff | 95% CI | p (Holm) |
|---|---|---|---|
| bm25 − dense | -0.019 | [-0.051, +0.012] | 0.440 |
| hybrid − dense | +0.024 | [+0.003, +0.044] | 0.076 |
| rrf − dense | +0.022 | [+0.004, +0.040] | 0.076 |
| hybrid − bm25 | +0.043 | [+0.022, +0.065] | <0.001 |
| hybrid − rrf | +0.002 | [-0.007, +0.011] | 0.715 |

BEIR sanity check, untuned, whole corpus (BEIR) (nDCG@10):

| Method | Ours | Published | Difference | Source |
|---|---|---|---|---|
| dense | 0.836 | 0.713 | +0.123 | bge-small-en-v1.5 model card (MTEB SciFact) |
| bm25 | 0.798 | 0.665 | +0.133 | BEIR paper (Thakur et al., 2021) |

## CQADupStack (12 forums merged)

217 units (217 bootstrap clusters), 1000 documents, fusion over dense/BM25 top-100 pool. Primary: nDCG@10.

| Method | capped R@50 | R@10 | R@50 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|
| dense | 0.974 | 0.925 | 0.970 | **0.859** | 0.860 |
| bm25 | 0.881 | 0.809 | 0.878 | **0.731** | 0.739 |
| hybrid | 0.971 | 0.919 | 0.968 | **0.863** | 0.866 |
| rrf | 0.962 | 0.921 | 0.959 | **0.850** | 0.854 |
| bm25_default | 0.877 | 0.794 | 0.874 | **0.710** | 0.713 |
| rrf_default | 0.963 | 0.883 | 0.960 | **0.805** | 0.812 |

Chosen on each tune fold:

| Fold | BM25 (k1, b) | hybrid w | rrf k |
|---|---|---|---|
| 0 | (1.2, 0.75) | 0.3 | 1 |
| 1 | (1.2, 0.75) | 0.1 | 1 |

Paired differences in nDCG@10 (95% cluster-bootstrap CI; Holm-corrected p):

| Comparison | Mean diff | 95% CI | p (Holm) |
|---|---|---|---|
| bm25 − dense | -0.128 | [-0.171, -0.086] | <0.001 |
| hybrid − dense | +0.004 | [-0.009, +0.018] | 0.656 |
| rrf − dense | -0.010 | [-0.029, +0.011] | 0.656 |
| hybrid − bm25 | +0.132 | [+0.093, +0.170] | <0.001 |
| hybrid − rrf | +0.013 | [-0.003, +0.029] | 0.318 |

BEIR sanity check, untuned, per-forum (BEIR) (nDCG@10):

| Method | Ours | Published | Difference | Source |
|---|---|---|---|---|
| dense | 0.902 | 0.391 | +0.511 | bge-small-en-v1.5 model card, mean of 12 MTEB CQADupStack forums |
| bm25 | 0.797 | 0.299 | +0.498 | BEIR paper, CQADupStack average (not re-verified here) |

## Notes

- ClimRetrieve R (per report), fold 0: rrf k = 200 is at the edge of its grid.
- ClimRetrieve R (per report), fold 1: rrf k = 200 is at the edge of its grid.
- CQADupStack (12 forums merged), fold 0: rrf k = 1 is at the edge of its grid.
- CQADupStack (12 forums merged), fold 1: hybrid w = 0.1 is at the edge of its grid.
- CQADupStack (12 forums merged), fold 1: rrf k = 1 is at the edge of its grid.
- Grid edges are reported, not acted on: changing a grid after seeing results would tune it to the data.

