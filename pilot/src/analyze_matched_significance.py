
import pandas as pd

from config import RESULTS
from followup_common import paired_cluster_diff

detail = pd.read_csv(
    RESULTS / "topic_matched_selectivity_detail.csv"
)

matches = pd.read_csv(
    RESULTS / "topic_matched_comparison.csv"
)

metrics = [
    "recall@20",
    "recall@50",
    "recall@100",
    "capped_recall@50",
    "miss_rate",
    "selectivity"
]

rows = []

for setting in ["R", "G"]:

    # Select threshold using candidate fraction only
    matched = matches[
        (matches.setting == setting) &
        (matches.method == "threshold_only")
    ].iloc[0]

    tau = matched["threshold"]

    bge = detail[
        (detail.setting == setting) &
        (detail.method == "threshold_only") &
        ((detail.threshold - tau).abs() < 1e-8)
    ]

    llm = detail[
        (detail.setting == setting) &
        (detail.method == "llm")
    ]

    pairs = bge.merge(
        llm,
        on=["setting", "question", "unit_id"],
        suffixes=("_bge", "_llm"),
        validate="one_to_one"
    )

    assert len(pairs) == len(bge) == len(llm)

    for metric in metrics:

        result = paired_cluster_diff(
            pairs.question.tolist(),
            pairs[metric + "_bge"].to_numpy(),
            pairs[metric + "_llm"].to_numpy(),
            average=(
                "question" if setting == "G"
                else "unit"
            )
        )

        rows.append({
            "setting": setting,
            "threshold": tau,
            "metric": metric,
            **result
        })

out = pd.DataFrame(rows)

out.to_csv(
    RESULTS / "topic_matched_significance.csv",
    index=False
)

print("\n===== MATCHED-SELECTIVITY STATISTICS =====\n")

print(out.round(6).to_string(index=False))

