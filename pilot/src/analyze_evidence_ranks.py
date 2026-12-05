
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

# Load cached data
d = _load_data()
tax = d["tax"]

# Original BGE classification
base = assign_leaves(
    d["leaf_sim"],
    d["taus"][1]
)

# Load Qwen classification
llm = np.zeros_like(base)
seen = set()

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

        for topic in record["topics"]:
            j = tax.leaf_ids.index(topic)
            llm[i, j] = True

assert len(seen) == len(base), "Incomplete labels"

methods = {
    "embedding": base,
    "llm": llm
}

pillars = {
    name: leaf_to_pillar_membership(mem, tax)
    for name, mem in methods.items()
}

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

evidence_rows = []
change_rows = []

def rank_bucket(rank):
    if rank <= 20:
        return "1-20"
    if rank <= 50:
        return "21-50"
    if rank <= 100:
        return "51-100"
    return ">100"

for setting, units in settings:

    print(f"Evaluating setting {setting}")

    for u in units:

        gold = set(u["gold"].tolist())

        if not gold:
            continue

        # Original unfiltered ranking
        unfiltered = run_config(
            u["q_emb"],
            d["chunk_emb"],
            u["universe"],
            u["gold"],
            "A",
            base,
            pillars["embedding"],
            d["mats"]["leaf"],
            d["mats"]["pillar"],
            1
        )

        original = unfiltered["ranked"]

        original_ranks = {
            int(cid): rank
            for rank, cid in enumerate(
                original, start=1
            )
        }

        assert gold.issubset(original_ranks), (
            "Gold evidence outside search universe"
        )

        for method, mem in methods.items():

            filtered = run_config(
                u["q_emb"],
                d["chunk_emb"],
                u["universe"],
                u["gold"],
                "B_pillar",
                mem,
                pillars[method],
                d["mats"]["leaf"],
                d["mats"]["pillar"],
                2
            )

            ranked = filtered["ranked"]

            filtered_ranks = {
                int(cid): rank
                for rank, cid in enumerate(
                    ranked, start=1
                )
            }

            # Analyze every expert-relevant paragraph
            for cid in sorted(gold):

                original_rank = original_ranks[cid]
                filtered_rank = filtered_ranks.get(cid)

                evidence_rows.append({
                    "setting": setting,
                    "question": u["question"],
                    "unit_id": u["unit_id"],
                    "method": method,
                    "chunk_index": cid,
                    "original_rank": original_rank,
                    "filtered_rank": filtered_rank,
                    "rank_bucket": rank_bucket(
                        original_rank
                    ),
                    "excluded": (
                        filtered_rank is None
                    ),
                    "has_topic": bool(
                        mem[cid].any()
                    )
                })

            # Compare top-k relevant evidence
            for k in [20, 50, 100]:

                old_hits = (
                    set(original[:k].tolist()) & gold
                )

                new_hits = (
                    set(ranked[:k].tolist()) & gold
                )

                lost = old_hits - new_hits
                gained = new_hits - old_hits

                change_rows.append({
                    "setting": setting,
                    "question": u["question"],
                    "unit_id": u["unit_id"],
                    "method": method,
                    "k": k,
                    "n_gold": len(gold),
                    "original_hits": len(old_hits),
                    "filtered_hits": len(new_hits),
                    "lost_hits": len(lost),
                    "gained_hits": len(gained),
                    "net_change": (
                        len(new_hits) - len(old_hits)
                    )
                })

# Save individual evidence records
evidence = pd.DataFrame(evidence_rows)

evidence.to_csv(
    RESULTS / "topic_evidence_ranks.csv",
    index=False
)

# Summarize exclusion by original rank
summary = evidence.groupby([
    "setting",
    "method",
    "rank_bucket"
]).agg(
    total_gold=("excluded", "size"),
    excluded_gold=("excluded", "sum")
).reset_index()

summary["exclusion_rate"] = (
    summary["excluded_gold"]
    / summary["total_gold"]
)

summary.to_csv(
    RESULTS / "topic_evidence_ranks_summary.csv",
    index=False
)

print("\n===== EXCLUSION BY ORIGINAL RANK =====\n")

print(summary.round(4).to_string(index=False))

# Save top-k changes
changes = pd.DataFrame(change_rows)

changes.to_csv(
    RESULTS / "topic_topk_changes.csv",
    index=False
)

change_summary = changes.groupby([
    "setting",
    "method",
    "k"
])[
    [
        "original_hits",
        "filtered_hits",
        "lost_hits",
        "gained_hits",
        "net_change"
    ]
].sum().reset_index()

change_summary.to_csv(
    RESULTS / "topic_topk_changes_summary.csv",
    index=False
)

print("\n===== TOP-K EVIDENCE CHANGES =====\n")

print(change_summary.to_string(index=False))

