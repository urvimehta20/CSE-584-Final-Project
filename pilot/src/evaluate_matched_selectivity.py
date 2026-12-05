
import json
import numpy as np
import pandas as pd

from config import RESULTS
from taxonomy import (
    assign_leaves,
    leaf_to_pillar_membership
)
from run_followup import (
    _load_data,
    _units_r,
    _units_g
)
from followup_retrieve import run_config

# Load existing data and embeddings
d = _load_data()
tax = d["tax"]
s = d["leaf_sim"]

# Load existing Qwen classifications
llm = np.zeros_like(s, dtype=bool)
seen = set()

with open(RESULTS / "llm_topics_7b_v1.jsonl") as f:
    for line in f:
        record = json.loads(line)
        cid = record["chunk_id"]

        if cid in seen or cid not in d["chunk_pos"]:
            raise ValueError(f"Invalid chunk ID: {cid}")

        seen.add(cid)
        i = d["chunk_pos"][cid]

        for topic in record["topics"]:
            j = tax.leaf_ids.index(topic)
            llm[i, j] = True

assert len(seen) == len(s), "Incomplete LLM labels"

# Thresholds determined from similarity distribution
thresholds = sorted(set([
    *d["taus"],
    0.6000,
    0.6050,
    0.6100,
    0.6150,
    0.6200,
    0.6250,
    0.6300,
    0.6347,
    0.6400,
    0.6450,
    0.6500,
    0.6654,
    0.6800,
    0.7000
]))

# Prepare classification configurations
methods = [
    ("llm", None, llm)
]

for tau in thresholds:
    methods.append((
        "forced_top1",
        tau,
        assign_leaves(s, tau)
    ))

    methods.append((
        "threshold_only",
        tau,
        s >= tau
    ))

# Same evaluation questions as original experiment
qs = sorted(
    d["queries"].loc[
        d["queries"].set_type == "core",
        "question"
    ].unique()
)

settings = [
    ("R", _units_r(d, qs)),
    ("G", _units_g(d, qs))
]

rows = []

for method, tau, mem in methods:

    pillar = leaf_to_pillar_membership(mem, tax)

    counts = mem.sum(axis=1)

    print(
        f"Evaluating {method}, "
        f"threshold={tau}",
        flush=True
    )

    for setting, units in settings:

        for u in units:

            r = run_config(
                u["q_emb"],
                d["chunk_emb"],
                u["universe"],
                u["gold"],
                "B_pillar",
                mem,
                pillar,
                d["mats"]["leaf"],
                d["mats"]["pillar"],
                2
            )

            rows.append({
                "setting": setting,
                "method": method,
                "threshold": tau,
                "question": u["question"],
                "unit_id": u["unit_id"],
                "avg_topics": counts.mean(),
                "assignment_coverage": (
                    counts > 0
                ).mean(),
                **{
                    k: v for k, v in r.items()
                    if k not in (
                        "ranked",
                        "routed_node_indices"
                    )
                }
            })

# Save detailed results
df = pd.DataFrame(rows)

df.to_csv(
    RESULTS / "topic_matched_selectivity_detail.csv",
    index=False
)

metrics = [
    "avg_topics",
    "assignment_coverage",
    "selectivity",
    "recall@20",
    "recall@50",
    "recall@100",
    "capped_recall@50",
    "miss_rate",
    "latency_ms"
]

summary = df.groupby(
    ["setting", "method", "threshold"],
    dropna=False
)[metrics].mean().reset_index()

summary.to_csv(
    RESULTS / "topic_matched_selectivity.csv",
    index=False
)

print("\n===== FULL THRESHOLD SWEEP =====\n")

print(summary.round(4).to_string(index=False))

# Find closest BGE configuration by candidate fraction
# Selection does not use retrieval recall.
matches = []

for setting in ["R", "G"]:

    subset = summary[summary.setting == setting]

    target = subset[
        subset.method == "llm"
    ].iloc[0]

    matches.append(target.to_dict())

    for policy in ["forced_top1", "threshold_only"]:

        candidates = subset[
            subset.method == policy
        ].copy()

        candidates["selectivity_gap"] = (
            candidates.selectivity
            - target.selectivity
        ).abs()

        best = candidates.sort_values(
            "selectivity_gap"
        ).iloc[0]

        matches.append(best.to_dict())

matched = pd.DataFrame(matches)

matched.to_csv(
    RESULTS / "topic_matched_comparison.csv",
    index=False
)

print("\n===== CLOSEST SELECTIVITY MATCHES =====\n")

print(matched.round(4).to_string(index=False))

