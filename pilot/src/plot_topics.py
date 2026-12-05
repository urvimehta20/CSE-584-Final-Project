
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from config import RESULTS

OUT = RESULTS / "topic_plots"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 120
})

NAMES = {
    "embedding": "BGE",
    "llm": "Qwen 7B",
    "BGE_original": "Original BGE",
    "BGE_threshold_R": "BGE τ=0.6300",
    "BGE_threshold_G": "BGE τ=0.6347",
    "Qwen_7B": "Qwen 7B"
}

SETTINGS = {
    "R": "Within-report retrieval",
    "G": "Global retrieval"
}

def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png",
                dpi=300, bbox_inches="tight")
    fig.savefig(OUT / f"{name}.pdf",
                bbox_inches="tight")
    plt.close(fig)


# ==========================================
# 1. Classification coverage
# ==========================================

stats = pd.read_csv(
    RESULTS / "topic_assignment_statistics.csv"
)

data = stats.set_index("method")[
    ["assignment_coverage", "gold_coverage"]
].mul(100)

data.index = data.index.map(NAMES)
data.columns = ["Entire corpus", "Expert-relevant"]

ax = data.plot(
    kind="bar",
    figsize=(9, 5),
    rot=15
)

ax.set_ylabel("Assignment coverage (%)")
ax.set_ylim(0, 110)
ax.set_title("Topic Assignment Coverage")
ax.grid(axis="y", alpha=0.2)

for container in ax.containers:
    ax.bar_label(container, fmt="%.1f",
                 fontsize=9)

save(ax.figure, "01_assignment_coverage")


# ==========================================
# 2. Topic distribution
# ==========================================

dist = pd.read_csv(
    RESULTS / "topic_label_distribution.csv"
)

dist = dist[
    dist.method.isin([
        "BGE_threshold_G", "Qwen_7B"
    ])
]

table = dist.pivot(
    index="topic_name",
    columns="method",
    values="assigned_count"
)

table = table.rename(columns=NAMES)
table = table.sort_values("Qwen 7B")

ax = table.plot(
    kind="barh",
    figsize=(9, 7)
)

ax.set_xlabel("Number of assigned paragraphs")
ax.set_ylabel("")
ax.set_title("Topic Distribution at Similar Coverage")
ax.grid(axis="x", alpha=0.2)

save(ax.figure, "02_topic_distribution")


# ==========================================
# 3. Recall vs candidate fraction
# ==========================================

summary = pd.read_csv(
    RESULTS / "topic_retrieval_summary.csv"
)

main = summary[
    summary.method.isin(["embedding", "llm"])
]

for setting in ["R", "G"]:

    data = main[main.setting == setting]

    fig, ax = plt.subplots(figsize=(8, 5))

    baseline = data[data.config == "A"]

    ax.scatter(
        baseline.selectivity * 100,
        baseline["capped_recall@50"] * 100,
        marker="*",
        s=160,
        label="Unfiltered"
    )

    for method in ["embedding", "llm"]:

        for cfg, level, style in [
            ("B_leaf", "Leaf", "--"),
            ("B_pillar", "Pillar", "-")
        ]:

            g = data[
                (data.method == method) &
                (data.config == cfg)
            ].sort_values("lambda")

            ax.plot(
                g.selectivity * 100,
                g["capped_recall@50"] * 100,
                linestyle=style,
                marker="o",
                label=f"{NAMES[method]} - {level}"
            )

            for _, row in g.iterrows():

                ax.annotate(
                    f"λ={int(row['lambda'])}",
                    (
                        row.selectivity * 100,
                        row["capped_recall@50"] * 100
                    ),
                    xytext=(3, 5),
                    textcoords="offset points",
                    fontsize=8
                )

    ax.set_xlabel("Search space examined (%)")
    ax.set_ylabel("Capped Recall@50 (%)")
    ax.set_title(SETTINGS[setting])
    ax.grid(alpha=0.2)
    ax.legend(fontsize=9)

    save(fig, f"03_retrieval_tradeoff_{setting}")


# ==========================================
# 4. Recall at different retrieval budgets
# ==========================================

multi = pd.read_csv(
    RESULTS / "topic_retrieval_multi_k.csv"
)

for setting in ["R", "G"]:

    data = multi[multi.setting == setting]

    fig, ax = plt.subplots(figsize=(7, 5))

    for method, config, name in [
        ("embedding", "A", "Unfiltered"),
        ("embedding", "B_pillar", "BGE"),
        ("llm", "B_pillar", "Qwen 7B")
    ]:

        g = data[
            (data.method == method) &
            (data.config == config)
        ]

        if config != "A":
            g = g[g["lambda"] == 2]

        row = g.iloc[0]

        ks = [20, 50, 100]

        values = [
            row[f"recall@{k}"] * 100
            for k in ks
        ]

        ax.plot(
            ks, values,
            marker="o",
            label=name
        )

    ax.set_xticks([20, 50, 100])
    ax.set_xlabel("Retrieval budget (k)")
    ax.set_ylabel("Recall@k (%)")
    ax.set_title(SETTINGS[setting])
    ax.legend()
    ax.grid(alpha=0.2)

    save(fig, f"04_retrieval_budget_{setting}")


# ==========================================
# 5. Matched-selectivity threshold sweep
# ==========================================

sweep = pd.read_csv(
    RESULTS / "topic_matched_selectivity.csv"
)

for setting in ["R", "G"]:

    data = sweep[sweep.setting == setting]

    fig, ax = plt.subplots(figsize=(8, 5))

    for policy, name in [
        ("forced_top1", "BGE forced top-1"),
        ("threshold_only", "BGE threshold-only")
    ]:

        g = data[
            data.method == policy
        ].sort_values("selectivity")

        ax.plot(
            g.selectivity * 100,
            g["capped_recall@50"] * 100,
            marker="o",
            markersize=3,
            label=name
        )

    llm = data[data.method == "llm"]

    ax.scatter(
        llm.selectivity * 100,
        llm["capped_recall@50"] * 100,
        marker="*",
        s=180,
        label="Qwen 7B",
        zorder=5
    )

    baseline = main[
        (main.setting == setting) &
        (main.config == "A")
    ]["capped_recall@50"].iloc[0]

    ax.axhline(
        baseline * 100,
        linestyle="--",
        alpha=0.5,
        label="Unfiltered recall"
    )

    ax.set_xlabel("Search space examined (%)")
    ax.set_ylabel("Capped Recall@50 (%)")
    ax.set_title(
        f"Matched Selectivity - {SETTINGS[setting]}"
    )
    ax.legend()
    ax.grid(alpha=0.2)

    save(fig, f"05_matched_selectivity_{setting}")


# ==========================================
# 6. Evidence exclusion by original rank
# ==========================================

ranks = pd.read_csv(
    RESULTS / "topic_evidence_ranks_summary.csv"
)

for setting in ["R", "G"]:

    data = ranks[ranks.setting == setting]

    table = data.pivot(
        index="rank_bucket",
        columns="method",
        values="exclusion_rate"
    )

    table = table.reindex([
        "1-20", "21-50", "51-100", ">100"
    ])

    table = table.rename(columns=NAMES)

    ax = table.mul(100).plot(
        kind="bar",
        figsize=(8, 5),
        rot=0
    )

    ax.set_xlabel("Original unfiltered rank")
    ax.set_ylabel("Relevant evidence excluded (%)")
    ax.set_title(SETTINGS[setting])
    ax.grid(axis="y", alpha=0.2)

    save(ax.figure, f"06_evidence_exclusion_{setting}")


# ==========================================
# 7. Lost and gained top-k evidence
# ==========================================

changes = pd.read_csv(
    RESULTS / "topic_topk_changes_summary.csv"
)

for setting in ["R", "G"]:

    g = changes[
        (changes.setting == setting) &
        (changes.method == "llm")
    ].set_index("k")

    table = g[
        ["lost_hits", "gained_hits"]
    ].rename(columns={
        "lost_hits": "Lost relevant hits",
        "gained_hits": "Gained relevant hits"
    })

    ax = table.plot(
        kind="bar",
        figsize=(7, 5),
        rot=0
    )

    ax.set_xlabel("Retrieval budget (k)")
    ax.set_ylabel("Query–paragraph occurrences")
    ax.set_title(SETTINGS[setting])
    ax.grid(axis="y", alpha=0.2)

    save(ax.figure, f"07_evidence_changes_{setting}")


# ==========================================
# 8. Label corruption
# ==========================================

stress = summary[
    (summary.method == "llm") |
    summary.method.str.startswith("llm_corrupt_")
].copy()

stress["rate"] = (
    stress.method
    .str.extract(r"llm_corrupt_([0-9.]+)_")[0]
    .fillna("0")
    .astype(float)
)

for setting in ["R", "G"]:

    fig, ax = plt.subplots(figsize=(8, 5))

    for cfg, lam in [
        ("B_leaf", 1),
        ("B_leaf", 2),
        ("B_leaf", 3),
        ("B_pillar", 1),
        ("B_pillar", 2)
    ]:

        g = stress[
            (stress.setting == setting) &
            (stress.config == cfg) &
            (stress["lambda"] == lam)
        ]

        values = g.groupby("rate")[
            "capped_recall@50"
        ].agg(["mean", "std"])

        name = (
            "Leaf" if cfg == "B_leaf"
            else "Pillar"
        )

        ax.errorbar(
            values.index * 100,
            values["mean"] * 100,
            yerr=values["std"].fillna(0) * 100,
            marker="o",
            capsize=3,
            label=f"{name} λ={lam}"
        )

    ax.set_xlabel("Eligible paragraphs corrupted (%)")
    ax.set_ylabel("Capped Recall@50 (%)")
    ax.set_title(SETTINGS[setting])
    ax.legend()
    ax.grid(alpha=0.2)

    save(fig, f"08_label_corruption_{setting}")


# ==========================================
# 9. Matched-selectivity confidence intervals
# ==========================================

sig = pd.read_csv(
    RESULTS / "topic_matched_significance.csv"
)

metrics = [
    "recall@20",
    "recall@50",
    "recall@100",
    "miss_rate",
    "selectivity"
]

labels = [
    "Recall@20",
    "Recall@50",
    "Recall@100",
    "Evidence exclusion",
    "Candidate fraction"
]

for setting in ["R", "G"]:

    g = (
        sig[sig.setting == setting]
        .set_index("metric")
        .loc[metrics]
    )

    means = g.mean_diff.to_numpy() * 100
    low = g.ci95_low.to_numpy() * 100
    high = g.ci95_high.to_numpy() * 100

    y = np.arange(len(metrics))

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.errorbar(
        means,
        y,
        xerr=np.array([
            means - low,
            high - means
        ]),
        fmt="o",
        capsize=4
    )

    ax.axvline(0, linestyle="--", alpha=0.6)

    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()

    ax.set_xlabel(
        "Qwen − BGE (percentage points)"
    )
    ax.set_title(
        f"Matched Comparison - {SETTINGS[setting]}"
    )

    ax.grid(axis="x", alpha=0.2)

    save(fig, f"09_matched_confidence_intervals_{setting}")


print("\nAll plots saved to:", OUT)

for file in sorted(OUT.glob("*.png")):
    print(file.name)
