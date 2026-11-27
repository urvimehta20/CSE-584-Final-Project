"""Stress tests for hybrid_lex: many random splits + leave-one-question-out + gold threshold."""
import numpy as np

import fv2
from followup_common import capped_recall, core_folds, gold_chunk_indices
from run_followup import _units_r, _units_g

D = fv2.D
f = core_folds(D["queries"])
core = sorted(f["original_core_dev"] + f["original_core_test"])
W = (0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0)

for setting, fn in (("R", _units_r), ("G", _units_g)):
    units = fn(D, core)
    # cache per-unit cR@50 for A and each w
    A = np.array([capped_recall(u["gold"], fv2.v_A(u["q_emb"].astype(float), u["universe"], {})[0], 50) for u in units])
    H = {w: np.array([capped_recall(u["gold"], fv2.v_hybrid(u["q_emb"].astype(float), u["universe"], {"w": w})[0], 50)
                      for u in units]) for w in W}
    qs = np.array([u["question"] for u in units])

    def qmean(x, mask):  # mean over units (R) or over questions (G)
        if setting == "R":
            return x[mask].mean()
        return np.mean([x[mask & (qs == q)].mean() for q in np.unique(qs[mask])])

    # 1) 200 random 8/8 splits: tune w on one half, measure gain on the other
    rng = np.random.default_rng(0)
    gains = []
    for _ in range(200):
        perm = rng.permutation(core)
        tune, test = set(perm[:8]), set(perm[8:])
        mt, me = np.isin(qs, list(tune)), np.isin(qs, list(test))
        w = max(W, key=lambda w: qmean(H[w], mt))
        gains.append(qmean(H[w], me) - qmean(A, me))
    gains = np.array(gains)
    # 2) leave-one-question-out
    loo = []
    for q in core:
        mt, me = qs != q, qs == q
        w = max(W, key=lambda w: qmean(H[w], mt))
        loo.append(qmean(H[w], me) - qmean(A, me))
    loo = np.array(loo)
    print(f"\n[{setting}] 200 random splits: mean gain {gains.mean():+.3f}, positive in {np.mean(gains > 0):.0%}, "
          f"worst {gains.min():+.3f}, 5th pct {np.percentile(gains, 5):+.3f}")
    print(f"[{setting}] leave-one-question-out: {np.sum(loo > 1e-9)} better / {np.sum(np.abs(loo) <= 1e-9)} same / "
          f"{np.sum(loo < -1e-9)} worse, mean {loo.mean():+.3f}")
    worst = sorted(zip(loo, core))[:3]
    print(f"[{setting}] questions it hurts most:", [(round(float(a), 3), q[:70]) for a, q in worst if a < 0])

# 3) stricter gold: only relevance == 3 (setting R, w=0.4 fixed)
g3 = gold_chunk_indices(D["queries"], D["qrels"], D["chunk_pos"], threshold=3.0)["by_query"]
units = _units_r(D, core)
a, h = [], []
for u in units:
    g = g3[u["unit_id"]]
    if g.size == 0:
        continue
    q = u["q_emb"].astype(float)
    a.append(capped_recall(g, fv2.v_A(q, u["universe"], {})[0], 50))
    h.append(capped_recall(g, fv2.v_hybrid(q, u["universe"], {"w": 0.4})[0], 50))
print(f"\n[R, gold = relevance 3 only] A {np.mean(a):.3f} -> hybrid {np.mean(h):.3f} ({np.mean(h)-np.mean(a):+.3f}), n={len(a)}")
