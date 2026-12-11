# Phase 4B report: topics as a soft signal (RQ1)

Generated 2026-12-01 22:39 UTC from `results/phase4b_results.json`. Protocol: `results/phase4b_protocol.md`. Soft filters from the hybrid-filters kit add a topic (or feedback) bonus to the score and remove nothing. Settings are chosen on each tune fold and scored on the held-out fold. Primary family: bonuses on top of the Phase 2 hybrid ranker (grids include a = 0, so tuning can keep plain hybrid); secondary: the kit's bonuses on the dense ranker. Paired cluster bootstrap, Holm within each family per dataset.

## ClimRetrieve R (per report)

123 units (16 bootstrap clusters), 8,464 documents. Topics: ESG taxonomy (src/taxonomy.py) leaves; flat k-means (Phase 3 rule). Held-out capped R@50: hybrid **0.844**, dense 0.790.

| Variant | Base | capped R@50 | Change vs base [95% CI] | p Holm | Units better / same / worse | Chosen (fold 0 / fold 1) | Best setting in hindsight |
|---|---|---|---|---|---|---|---|
| hybrid + topic bonus (described topics) | hybrid 0.844 | **0.845** | +0.0017 [+0.0000, +0.0043] | 0.690 | 2 / 121 / 0 | a=0.0, T=0.02 / a=0.2, T=0.05 | a=0.2, T=0.02 → 0.847 |
| hybrid + topic bonus (k-means) | hybrid 0.844 | **0.844** | +0.0007 [+0.0000, +0.0022] | 1.000 | 1 / 122 / 0 | a=0.0, T=0.02 / a=0.2, T=0.02 | a=0.3, T=0.02 → 0.847 |
| hybrid + feedback-centroid bonus (no topics; control) | hybrid 0.844 | **0.847** | +0.0036 [-0.0067, +0.0142] | 1.000 | 8 / 110 / 5 | a=0.3, m=20 / a=0.5, m=10 | a=0.5, m=20 → 0.849 |
| dense + soft topic routing (kit soft_route) | dense 0.790 | **0.818** | +0.0283 [-0.0047, +0.0754] | 0.242 | 12 / 102 / 9 | T=0.05, alpha=0.5 / T=0.05, alpha=0.3 | T=0.05, alpha=0.5 → 0.823 |
| dense + feedback-centroid bonus (kit centroid_soft) | dense 0.790 | **0.793** | +0.0035 [-0.0146, +0.0270] | 0.775 | 4 / 117 / 2 | m=10, alpha=0.5 / m=5, alpha=0.8 | m=10, alpha=0.8 → 0.807 |

## ClimRetrieve G_annotated

16 units (16 bootstrap clusters), 8,464 documents. Topics: ESG taxonomy (src/taxonomy.py) leaves; flat k-means (Phase 3 rule). Held-out capped R@50: hybrid **0.343**, dense 0.238.

| Variant | Base | capped R@50 | Change vs base [95% CI] | p Holm | Units better / same / worse | Chosen (fold 0 / fold 1) | Best setting in hindsight |
|---|---|---|---|---|---|---|---|
| hybrid + topic bonus (described topics) | hybrid 0.343 | **0.341** | -0.0014 [-0.0192, +0.0157] | 1.000 | 4 / 8 / 4 | a=0.3, T=0.1 / a=0.5, T=0.05 | a=0.5, T=0.05 → 0.349 |
| hybrid + topic bonus (k-means) | hybrid 0.343 | **0.344** | +0.0011 [-0.0067, +0.0099] | 1.000 | 1 / 14 / 1 | a=0.0, T=0.02 / a=0.2, T=0.02 | a=0.0, T=0.02 → 0.343 |
| hybrid + feedback-centroid bonus (no topics; control) | hybrid 0.343 | **0.342** | -0.0002 [-0.0173, +0.0158] | 1.000 | 6 / 5 / 5 | a=0.5, m=5 / a=0.5, m=5 | a=0.0, m=5 → 0.343 |
| dense + soft topic routing (kit soft_route) | dense 0.238 | **0.222** | -0.0160 [-0.0572, +0.0231] | 0.430 | 4 / 6 / 6 | T=0.05, alpha=1.6 / T=0.02, alpha=0.1 | T=0.01, alpha=0.5 → 0.298 |
| dense + feedback-centroid bonus (kit centroid_soft) | dense 0.238 | **0.246** | +0.0074 [+0.0015, +0.0142] | 0.036 | 4 / 12 / 0 | m=5, alpha=0.8 / m=20, alpha=0.8 | m=20, alpha=0.8 → 0.247 |

## SciFact

300 units (300 bootstrap clusters), 5,183 documents. Topics: results/scifact_taxonomy.json leaves; flat k-means (Phase 3 rule). Held-out nDCG@10: hybrid **0.735**, dense 0.706.

| Variant | Base | nDCG@10 | Change vs base [95% CI] | p Holm | Units better / same / worse | Chosen (fold 0 / fold 1) | Best setting in hindsight |
|---|---|---|---|---|---|---|---|
| hybrid + topic bonus (described topics) | hybrid 0.735 | **0.738** | +0.0029 [-0.0016, +0.0080] | 0.444 | 8 / 283 / 9 | a=0.1, T=0.02 / a=0.1, T=0.02 | a=0.3, T=0.05 → 0.743 |
| hybrid + topic bonus (k-means) | hybrid 0.735 | **0.737** | +0.0022 [-0.0035, +0.0084] | 0.490 | 11 / 273 / 16 | a=0.1, T=0.1 / a=0.2, T=0.05 | a=0.2, T=0.1 → 0.742 |
| hybrid + feedback-centroid bonus (no topics; control) | hybrid 0.735 | **0.740** | +0.0050 [-0.0007, +0.0116] | 0.282 | 17 / 276 / 7 | a=0.5, m=5 / a=0.1, m=5 | a=0.5, m=5 → 0.742 |
| dense + soft topic routing (kit soft_route) | dense 0.706 | **0.707** | +0.0014 [-0.0060, +0.0091] | 1.000 | 20 / 261 / 19 | T=1.0, alpha=0.1 / T=0.01, alpha=0.1 | T=1.0, alpha=0.1 → 0.709 |
| dense + feedback-centroid bonus (kit centroid_soft) | dense 0.706 | **0.706** | +0.0007 [-0.0028, +0.0041] | 1.000 | 13 / 280 / 7 | m=5, alpha=0.5 / m=20, alpha=0.8 | m=5, alpha=0.8 → 0.709 |

## CQADupStack

13145 units (13145 bootstrap clusters), 457,199 documents, pooled top-1000 candidates. Topics: forum descriptions (Phase 4); k-means k=12 on a 50000-document sample (seed 42). Held-out nDCG@10: hybrid **0.393**, dense 0.375.

| Variant | Base | nDCG@10 | Change vs base [95% CI] | p Holm | Units better / same / worse | Chosen (fold 0 / fold 1) | Best setting in hindsight |
|---|---|---|---|---|---|---|---|
| hybrid + topic bonus (described topics) | hybrid 0.393 | **0.393** | +0.0000 [+0.0000, +0.0000] | 1.000 | 0 / 13145 / 0 | a=0.0, T=0.02 / a=0.0, T=0.02 | a=0.0, T=0.02 → 0.393 |
| hybrid + topic bonus (k-means) | hybrid 0.393 | **0.393** | +0.0000 [+0.0000, +0.0000] | 1.000 | 0 / 13145 / 0 | a=0.0, T=0.02 / a=0.0, T=0.02 | a=0.0, T=0.02 → 0.393 |
| hybrid + feedback-centroid bonus (no topics; control) | hybrid 0.393 | **0.395** | +0.0017 [+0.0007, +0.0028] | 0.006 | 1109 / 11294 / 742 | a=0.2, m=5 / a=0.3, m=5 | a=0.2, m=5 → 0.395 |
| dense + soft topic routing (kit soft_route) | dense 0.375 | **0.371** | -0.0046 [-0.0057, -0.0034] | <0.001 | 896 / 11017 / 1232 | T=0.05, alpha=0.1 / T=1.0, alpha=0.1 | T=0.2, alpha=0.1 → 0.371 |
| dense + feedback-centroid bonus (kit centroid_soft) | dense 0.375 | **0.376** | +0.0008 [+0.0002, +0.0015] | 0.008 | 600 / 12163 / 382 | m=5, alpha=0.8 / m=5, alpha=0.5 | m=5, alpha=0.8 → 0.376 |

## Summary across datasets

| Dataset | Variant | Change vs base [95% CI] | Significant (Holm < 0.05, CI above 0) |
|---|---|---|---|
| ClimRetrieve R (per report) | hybrid + topic bonus (described topics) | +0.0017 [+0.0000, +0.0043] | no |
| ClimRetrieve R (per report) | hybrid + topic bonus (k-means) | +0.0007 [+0.0000, +0.0022] | no |
| ClimRetrieve R (per report) | hybrid + feedback-centroid bonus (no topics; control) | +0.0036 [-0.0067, +0.0142] | no |
| ClimRetrieve R (per report) | dense + soft topic routing (kit soft_route) | +0.0283 [-0.0047, +0.0754] | no |
| ClimRetrieve R (per report) | dense + feedback-centroid bonus (kit centroid_soft) | +0.0035 [-0.0146, +0.0270] | no |
| ClimRetrieve G_annotated | hybrid + topic bonus (described topics) | -0.0014 [-0.0192, +0.0157] | no |
| ClimRetrieve G_annotated | hybrid + topic bonus (k-means) | +0.0011 [-0.0067, +0.0099] | no |
| ClimRetrieve G_annotated | hybrid + feedback-centroid bonus (no topics; control) | -0.0002 [-0.0173, +0.0158] | no |
| ClimRetrieve G_annotated | dense + soft topic routing (kit soft_route) | -0.0160 [-0.0572, +0.0231] | no |
| ClimRetrieve G_annotated | dense + feedback-centroid bonus (kit centroid_soft) | +0.0074 [+0.0015, +0.0142] | yes |
| SciFact | hybrid + topic bonus (described topics) | +0.0029 [-0.0016, +0.0080] | no |
| SciFact | hybrid + topic bonus (k-means) | +0.0022 [-0.0035, +0.0084] | no |
| SciFact | hybrid + feedback-centroid bonus (no topics; control) | +0.0050 [-0.0007, +0.0116] | no |
| SciFact | dense + soft topic routing (kit soft_route) | +0.0014 [-0.0060, +0.0091] | no |
| SciFact | dense + feedback-centroid bonus (kit centroid_soft) | +0.0007 [-0.0028, +0.0041] | no |
| CQADupStack | hybrid + topic bonus (described topics) | +0.0000 [+0.0000, +0.0000] | no |
| CQADupStack | hybrid + topic bonus (k-means) | +0.0000 [+0.0000, +0.0000] | no |
| CQADupStack | hybrid + feedback-centroid bonus (no topics; control) | +0.0017 [+0.0007, +0.0028] | yes |
| CQADupStack | dense + soft topic routing (kit soft_route) | -0.0046 [-0.0057, -0.0034] | no |
| CQADupStack | dense + feedback-centroid bonus (kit centroid_soft) | +0.0008 [+0.0002, +0.0015] | yes |

Best setting in hindsight = the single setting with the highest held-out mean over all units; it is chosen with the test units and is only an optimistic upper bound, not a result.

