# Filter v2: hybrid lexical-semantic filter

To clone, install, and reproduce, start at the [root README](../README.md). This file documents the 15-variant filter survey (`hybrid_lex` vs dense A vs hard `B_leaf`).

## What it is

The original topic-tree filter (configs B/D) prunes chunks and then ranks the rest by the same
cosine score as baseline A. A filter that preserves A's order can only raise Recall@k by removing
non-gold chunks ranked above gold, and topic pruning mostly removes low-ranked chunks. That is why
B/D never beat A.

Filter v2 changes the ranking signal instead of only pruning:

```
score(chunk) = z(cos(q, chunk)) + w * z(BM25(q, chunk))      # z = standardized within the search universe
```

The default is `w = 0.4`, which both cross-fit folds selected independently in setting R. Nothing is pruned, so the miss rate is 0.

## Headline results (pooled held-out, same protocol as the follow-up study)

| | A | B_leaf | hybrid_lex |
|---|---|---|---|
| Setting R capped R@50 | 0.790 | 0.762 | **0.845** |
| Δ vs A [95% CI] | — | −0.028 [−0.056, −0.001] | **+0.056 [+0.017, +0.102]** (CI > 0) |
| Extra questions, R | 0.223 | 0.264 | **0.372** (+0.149 [+0.045, +0.264]) |
| Setting G capped R@50 | 0.103 | 0.100 | 0.146 (+0.043 [−0.004, +0.111], n.s.) |

Robustness (`results/filter_v2_stress.txt`):
- Gain is positive in 98% of 200 random 8/8 splits (setting R) and 92% (setting G).
- Leave-one-question-out in R: 10 better, 3 same, 3 worse.
- With gold restricted to relevance 3 only: 0.813 → 0.859.

Limitations:
- 3 of 16 questions get worse (worst −0.129).
- The G gain and the R@20 gain are not significant.
- There is no prompt-token saving at r = 0.8.
- When the variant itself is also chosen on the tune fold, the gain is +0.032 (n.s.).

Full tables are in `results/FILTER_V2_REPORT.md`.

## Files

| file | purpose |
|---|---|
| `src/fv2.py` | All 15 filter variants plus the cross-fit evaluation, which writes `results/filter_v2_results.json` |
| `src/fv2_sensitivity.py` | Weight sweep and latency, which write `results/filter_v2_sensitivity.json` and `figures/filter_v2_weight_sweep.png` |
| `src/fv2_stress.py` | 200 random splits, leave-one-question-out, and the stricter-gold check |
| `src/fv2_report.py` | Renders `results/FILTER_V2_REPORT.md` and `figures/filter_v2_delta_vs_A.png` from the JSON |
| `run_filter_v2.sh` | Runs everything (CPU, about 1 minute, uses the cached embeddings) |

## Run

```bash
cd pilot
PY=.venv/bin/python bash run_filter_v2.sh     # or PY=<any python with numpy pandas pyarrow scipy scikit-learn matplotlib tiktoken>
```

## Using it in the main pipeline

The filter is self-contained. To use it elsewhere, call `fv2.v_hybrid(q_emb, universe_idx, {"w": 0.4})`.
It returns `(ranked_chunk_indices, n_candidates)`, the same shape as the other configs.
New variants can be added to the `VARIANTS` dict in `src/fv2.py`, and they are tuned and evaluated automatically.
