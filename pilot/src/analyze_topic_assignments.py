
import json
import numpy as np
import pandas as pd

from config import RESULTS, PROCESSED, GOLD_THRESHOLD
from taxonomy import assign_leaves
from run_followup import _load_data

# Load cached data
d = _load_data()
tax = d["tax"]

# Original BGE assignments
base = assign_leaves(
    d["leaf_sim"],
    d["taus"][1]
)

# Threshold-only BGE at matched thresholds
bge_r = d["leaf_sim"] >= 0.6300
bge_g = d["leaf_sim"] >= 0.6347

# Load existing LLM assignments
llm = np.zeros_like(base)
seen = set()
inference_times = []

with open(
    RESULTS / "llm_topics_7b_v1.jsonl"
) as f:

    for line in f:
        record = json.loads(line)
        cid = record["chunk_id"]

        if cid in seen or cid not in d["chunk_pos"]:
            raise ValueError(f"Invalid chunk ID: {cid}")

        seen.add(cid)
        i = d["chunk_pos"][cid]

        inference_times.append(record["seconds"])

        for topic in record["topics"]:
            j = tax.leaf_ids.index(topic)
            llm[i, j] = True

assert len(seen) == len(base)

# Expert-relevant paragraph IDs
qrels = pd.read_parquet(
    PROCESSED / "qrels.parquet"
)

gold_ids = set(
    qrels.loc[
        qrels.relevance >= GOLD_THRESHOLD,
        "chunk_id"
    ]
)

gold_indices = np.array([
    d["chunk_pos"][cid]
    for cid in sorted(gold_ids)
    if cid in d["chunk_pos"]
])

assert len(gold_indices) == len(gold_ids)

methods = {
    "BGE_original": base,
    "BGE_threshold_R": bge_r,
    "BGE_threshold_G": bge_g,
    "Qwen_7B": llm
}

stats = []
distribution = []
count_distribution = []

for name, mem in methods.items():

    counts = mem.sum(axis=1)
    gold_counts = counts[gold_indices]
    assigned = counts > 0

    stats.append({
        "method": name,
        "total_paragraphs": len(mem),
        "total_topic_assignments": int(counts.sum()),
        "avg_topics": counts.mean(),
        "avg_topics_if_assigned": (
            counts[assigned].mean()
            if assigned.any()
            else 0
        ),
        "assigned_paragraphs": int(assigned.sum()),
        "unassigned_paragraphs": int((~assigned).sum()),
        "assignment_coverage": assigned.mean(),
        "gold_paragraphs": len(gold_indices),
        "assigned_gold": int((gold_counts > 0).sum()),
        "unassigned_gold": int((gold_counts == 0).sum()),
        "gold_coverage": (gold_counts > 0).mean()
    })

    for j, topic in enumerate(tax.leaf_ids):

        distribution.append({
            "method": name,
            "topic": topic,
            "topic_name": tax.node_names[topic],
            "pillar": tax.leaf_to_pillar[topic],
            "assigned_count": int(mem[:, j].sum()),
            "assigned_fraction": mem[:, j].mean(),
            "gold_assigned_count": int(
                mem[gold_indices, j].sum()
            )
        })

    for n in range(len(tax.leaf_ids) + 1):

        count_distribution.append({
            "method": name,
            "number_of_topics": n,
            "paragraph_count": int((counts == n).sum()),
            "paragraph_fraction": (counts == n).mean()
        })

stats = pd.DataFrame(stats)
distribution = pd.DataFrame(distribution)
count_distribution = pd.DataFrame(count_distribution)

stats.to_csv(
    RESULTS / "topic_assignment_statistics.csv",
    index=False
)

distribution.to_csv(
    RESULTS / "topic_label_distribution.csv",
    index=False
)

count_distribution.to_csv(
    RESULTS / "topic_count_distribution.csv",
    index=False
)

# Compare BGE and LLM assignment overlap
overlap_rows = []

for name in [
    "BGE_original",
    "BGE_threshold_R",
    "BGE_threshold_G"
]:

    mem = methods[name]

    intersection = (mem & llm).sum(axis=1)
    union = (mem | llm).sum(axis=1)

    valid = union > 0

    jaccard = np.divide(
        intersection,
        union,
        out=np.zeros(len(union), dtype=float),
        where=valid
    )

    overlap_rows.append({
        "comparison": name + "_vs_Qwen",
        "mean_jaccard_nonempty_union": (
            jaccard[valid].mean()
        ),
        "exact_match": (mem == llm).all(axis=1).mean(),
        "both_unassigned": int((~valid).sum()),
        "both_assigned": int(
            (mem.any(axis=1) & llm.any(axis=1)).sum()
        )
    })

overlap = pd.DataFrame(overlap_rows)

overlap.to_csv(
    RESULTS / "topic_assignment_overlap.csv",
    index=False
)

cost = pd.DataFrame([{
    "model": "qwen2.5-7b-instruct-mlx",
    "prompt_version": "v1",
    "paragraphs": len(inference_times),
    "mean_inference_seconds": np.mean(inference_times),
    "median_inference_seconds": np.median(inference_times),
    "total_inference_seconds": np.sum(inference_times),
    "total_inference_hours": np.sum(inference_times) / 3600
}])

cost.to_csv(
    RESULTS / "topic_classification_cost.csv",
    index=False
)

print("\n===== CLASSIFICATION BEHAVIOR =====\n")
print(stats.round(4).to_string(index=False))

print("\n===== TOPIC ASSIGNMENT OVERLAP =====\n")
print(overlap.round(4).to_string(index=False))

print("\n===== TOPIC DISTRIBUTION =====\n")

print(
    distribution.pivot(
        index="topic",
        columns="method",
        values="assigned_count"
    ).to_string()
)

print("\n===== CLASSIFICATION COST =====\n")
print(cost.round(4).to_string(index=False))

