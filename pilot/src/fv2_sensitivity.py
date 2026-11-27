"""Robustness of the hybrid lexical-semantic filter: weight sweep + latency."""
import json
import time

import numpy as np

import fv2
from config import FIGURES, RESULTS
from followup_common import capped_recall, core_folds, recall_at_token_budget
from run_followup import _units_g, _units_r

D = fv2.D
folds = core_folds(D["queries"])
core = folds["original_core_dev"] + folds["original_core_test"]
extra = sorted(D["queries"].loc[D["queries"]["set_type"] == "extra", "question"].unique())
W = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5)
out = {}
for setting, fn in (("R", _units_r), ("G", _units_g)):
    for qset, qs in (("core", core), ("extra", extra)):
        units = fn(D, qs)
        curve = []
        for w in W:
            vals, budget = [], []
            for u in units:
                r, _ = fv2.v_hybrid(u["q_emb"].astype(np.float64), u["universe"], {"w": w})
                vals.append((u["question"], capped_recall(u["gold"], r, 50)))
                budget.append(recall_at_token_budget(r, u["gold"], fv2.COSTS, 4000))
            if setting == "G":
                m = np.mean([v for _, v in vals])
            else:
                m = np.mean([v for _, v in vals])
            curve.append({"w": w, "cr50": float(m), "recall@4000tok": float(np.mean(budget))})
        out[f"{setting}_{qset}"] = curve
        print(setting, qset, " ".join(f"w={c['w']}:{c['cr50']:.3f}" for c in curve))

# latency (median over all core units, 5 repeats)
lat = {}
for setting, fn in (("R", _units_r), ("G", _units_g)):
    units = fn(D, core)
    for name, f, p in (("A", fv2.v_A, {}), ("B_leaf", fv2.v_B_leaf, {"tau": D["taus"][0], "lam": 2}),
                       ("hybrid_lex", fv2.v_hybrid, {"w": 0.4})):
        ts = []
        for _ in range(5):
            for u in units:
                q = u["q_emb"].astype(np.float64)
                t0 = time.perf_counter()
                f(q, u["universe"], p)
                ts.append((time.perf_counter() - t0) * 1000)
        lat[f"{setting}_{name}"] = {"median_ms": float(np.median(ts)), "p95_ms": float(np.percentile(ts, 95))}
print(json.dumps(lat, indent=1))
out["latency"] = lat
(RESULTS / "filter_v2_sensitivity.json").write_text(json.dumps(out, indent=1))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
for i, setting in enumerate(("R", "G")):
    for qset, ls in (("core", "-"), ("extra", "--")):
        c = out[f"{setting}_{qset}"]
        ax[i].plot([x["w"] for x in c], [x["cr50"] for x in c], ls, marker="o", label=f"{qset} questions")
    ax[i].axvline(0.4, color="grey", lw=0.8, ls=":")
    ax[i].set_title(f"Setting {setting}: hybrid filter weight sweep")
    ax[i].set_xlabel("lexical weight w (w=0 is baseline A)")
    ax[i].set_ylabel("capped Recall@50")
    ax[i].legend(fontsize=8)
fig.tight_layout()
fig.savefig(FIGURES / "filter_v2_weight_sweep.png", dpi=150)
