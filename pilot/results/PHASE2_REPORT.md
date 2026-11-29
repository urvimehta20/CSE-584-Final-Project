# Phase 2 report: strong unfiltered baselines

Generated 2026-11-29 16:44 UTC from `results/phase2_results.json`.
Protocol: `results/phase2_protocol.md`. All numbers are pooled held-out results of the 2-fold cross-fit.

## Best unfiltered ranker per dataset (used by Phase 3)

| Dataset | Primary | dense | bm25 | hybrid | rrf | Best |
|---|---|---|---|---|---|---|
| ClimRetrieve R (per report) | capped R@50 | 0.790 | 0.717 | 0.844 | 0.837 | **hybrid** |
| ClimRetrieve G_annotated (main corpus-wide) | capped R@50 | 0.238 | 0.254 | 0.343 | 0.327 | **hybrid** |
| ClimRetrieve G_full (secondary) | capped R@50 | 0.103 | 0.120 | 0.138 | 0.108 | **hybrid** |
| SciFact | nDCG@10 | 0.706 | 0.687 | 0.735 | 0.728 | **hybrid** |
| CQADupStack (12 forums merged) | nDCG@10 | 0.375 | 0.284 | 0.393 | 0.375 | **hybrid** |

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

16 units (16 bootstrap clusters), 8464 documents, fusion over the whole universe. Primary: capped R@50.

| Method | capped R@50 | R@10 | R@50 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|
| dense | **0.103** | 0.040 | 0.100 | 0.102 | 0.200 |
| bm25 | **0.120** | 0.042 | 0.119 | 0.098 | 0.269 |
| hybrid | **0.138** | 0.040 | 0.137 | 0.113 | 0.283 |
| rrf | **0.108** | 0.055 | 0.106 | 0.135 | 0.288 |
| bm25_default | **0.119** | 0.043 | 0.118 | 0.092 | 0.242 |
| rrf_default | **0.126** | 0.043 | 0.124 | 0.131 | 0.281 |

Chosen on each tune fold:

| Fold | BM25 (k1, b) | hybrid w | rrf k |
|---|---|---|---|
| 0 | (1.5, 0.4) | 2.0 | 80 |
| 1 | (1.2, 0.75) | 0.5 | 1 |

Paired differences in capped R@50 (95% cluster-bootstrap CI; Holm-corrected p):

| Comparison | Mean diff | 95% CI | p (Holm) |
|---|---|---|---|
| bm25 − dense | +0.017 | [-0.060, +0.129] | 1.000 |
| hybrid − dense | +0.035 | [-0.034, +0.141] | 1.000 |
| rrf − dense | +0.005 | [-0.023, +0.044] | 1.000 |
| hybrid − bm25 | +0.018 | [-0.000, +0.040] | 0.300 |
| hybrid − rrf | +0.031 | [-0.020, +0.101] | 1.000 |

Legacy filter-v2 harness (its own BM25 with a ClimRetrieve stoplist; capped R@50), for continuity with earlier reports:

| dense | bm25_fv2 | rrf_fv2 | hybrid_lex_fv2 |
|---|---|---|---|
| 0.103 | 0.158 | 0.153 | 0.146 |

## SciFact

300 units (300 bootstrap clusters), 5183 documents, fusion over the whole universe. Primary: nDCG@10.

| Method | capped R@50 | R@10 | R@50 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|
| dense | 0.928 | 0.830 | 0.928 | **0.706** | 0.673 |
| bm25 | 0.894 | 0.828 | 0.894 | **0.687** | 0.648 |
| hybrid | 0.960 | 0.865 | 0.960 | **0.735** | 0.697 |
| rrf | 0.950 | 0.861 | 0.950 | **0.728** | 0.692 |
| bm25_default | 0.890 | 0.816 | 0.890 | **0.681** | 0.642 |
| rrf_default | 0.943 | 0.855 | 0.943 | **0.722** | 0.688 |

Chosen on each tune fold:

| Fold | BM25 (k1, b) | hybrid w | rrf k |
|---|---|---|---|
| 0 | (1.5, 1.0) | 0.3 | 10 |
| 1 | (1.5, 0.75) | 0.2 | 20 |

Paired differences in nDCG@10 (95% cluster-bootstrap CI; Holm-corrected p):

| Comparison | Mean diff | 95% CI | p (Holm) |
|---|---|---|---|
| bm25 − dense | -0.019 | [-0.051, +0.012] | 0.470 |
| hybrid − dense | +0.029 | [+0.008, +0.051] | 0.020 |
| rrf − dense | +0.022 | [+0.003, +0.042] | 0.081 |
| hybrid − bm25 | +0.048 | [+0.027, +0.070] | <0.001 |
| hybrid − rrf | +0.007 | [-0.006, +0.021] | 0.470 |

BEIR sanity check, untuned, whole corpus (BEIR) (nDCG@10):

| Method | Ours | Published | Difference | Source |
|---|---|---|---|---|
| dense | 0.706 | 0.713 | -0.007 | bge-small-en-v1.5 model card (MTEB SciFact) |
| bm25 | 0.681 | 0.665 | +0.016 | BEIR paper (Thakur et al., 2021) |

## CQADupStack (12 forums merged)

13145 units (13145 bootstrap clusters), 457199 documents, fusion over dense/BM25 top-1000 pool. Primary: nDCG@10.

| Method | capped R@50 | R@10 | R@50 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|
| dense | 0.644 | 0.483 | 0.644 | **0.375** | 0.366 |
| bm25 | 0.479 | 0.359 | 0.479 | **0.284** | 0.280 |
| hybrid | 0.655 | 0.500 | 0.655 | **0.393** | 0.385 |
| rrf | 0.636 | 0.485 | 0.636 | **0.375** | 0.365 |
| bm25_default | 0.455 | 0.336 | 0.455 | **0.263** | 0.258 |
| rrf_default | 0.629 | 0.449 | 0.629 | **0.347** | 0.339 |

Chosen on each tune fold:

| Fold | BM25 (k1, b) | hybrid w | rrf k |
|---|---|---|---|
| 0 | (0.9, 1.0) | 0.2 | 5 |
| 1 | (0.9, 1.0) | 0.2 | 1 |

Paired differences in nDCG@10 (95% cluster-bootstrap CI; Holm-corrected p):

| Comparison | Mean diff | 95% CI | p (Holm) |
|---|---|---|---|
| bm25 − dense | -0.091 | [-0.097, -0.086] | <0.001 |
| hybrid − dense | +0.018 | [+0.016, +0.020] | <0.001 |
| rrf − dense | -0.000 | [-0.003, +0.003] | 0.813 |
| hybrid − bm25 | +0.109 | [+0.104, +0.114] | <0.001 |
| hybrid − rrf | +0.018 | [+0.016, +0.021] | <0.001 |

BEIR sanity check, untuned, per-forum (BEIR) (nDCG@10):

| Method | Ours | Published | Difference | Source |
|---|---|---|---|---|
| dense | 0.391 | 0.391 | -0.000 | bge-small-en-v1.5 model card, mean of 12 MTEB CQADupStack forums |
| bm25 | 0.279 | 0.299 | -0.020 | BEIR paper, CQADupStack average (not re-verified here) |

## Notes

- ClimRetrieve R (per report), fold 0: rrf k = 200 is at the edge of its grid.
- ClimRetrieve R (per report), fold 1: rrf k = 200 is at the edge of its grid.
- ClimRetrieve G_full (secondary), fold 1: rrf k = 1 is at the edge of its grid.
- CQADupStack (12 forums merged), fold 1: rrf k = 1 is at the edge of its grid.
- Grid edges are reported, not acted on: changing a grid after seeing results would tune it to the data.

