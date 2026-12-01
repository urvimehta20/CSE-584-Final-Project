"""Minimal example: use the winning hybrid filter inside your own retrieval code.

    python use_in_your_code.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import filters as F

data = Path(__file__).parent / "demo_data"          # <- point this at your dataset folder
emb = data / "embeddings"
chunks = pd.read_csv(data / "chunks.csv")
topics = json.loads((data / "topics.json").read_text())

# 1) Build the context ONCE (embeddings, topic tree, BM25 index).
ctx = F.FilterContext(
    chunk_emb=np.load(emb / "chunk_embeddings.npy"),
    chunk_text=chunks["text"].tolist(),
    leaf_emb=np.load(emb / "leaf_embeddings.npy"),
    leaf_text=[f"{x['name']}. {x['description']}" for x in topics["leaves"]],
)

# 2) Make a query: its L2-normalized embedding + its raw text (the text feeds BM25).
questions = json.loads((emb / "question_texts.json").read_text())
q_emb = np.load(emb / "question_embeddings.npy")
query = {"emb": q_emb[0].astype(np.float64), "text": questions[0]}

# 3) Choose where to search: all chunks, or one document's chunks.
universe = np.arange(len(chunks))

# 4) Rank with the hybrid filter (w = 0.4 was best in the CSE 584 study; re-tune on your data).
ranked, n_kept = F.v_hybrid_lex(ctx, query, universe, {"w": 0.4})
print("Question:", questions[0])
for i in ranked[:5]:
    print(" ", chunks.loc[i, "chunk_id"], chunks.loc[i, "text"][:100])

# Any other filter works the same way, e.g.:
ranked_base, _ = F.v_A(ctx, query, universe, {})
ranked_soft, _ = F.v_soft_route(ctx, query, universe, {"T": 0.05, "alpha": 0.5})
