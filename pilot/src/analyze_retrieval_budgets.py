
import pandas as pd
from config import RESULTS

df = pd.read_csv(RESULTS / "topic_retrieval_metrics.csv")

df = df[df.method.isin(["embedding", "llm"])].copy()

metrics = [
    "recall@20",
    "recall@50",
    "recall@100",
    "capped_recall@20",
    "capped_recall@50",
    "capped_recall@100",
    "miss_rate",
    "selectivity"
]

summary = df.groupby([
    "setting",
    "method",
    "config",
    "lambda"
])[metrics].mean().reset_index()

summary.to_csv(
    RESULTS / "topic_retrieval_multi_k.csv",
    index=False
)

print(summary.round(4).to_string(index=False))
