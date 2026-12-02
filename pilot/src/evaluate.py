"""Question-fold split used by every ClimRetrieve experiment."""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import SEED


def assign_question_split(queries: pd.DataFrame, seed: int = SEED) -> tuple[pd.DataFrame, dict]:
    """8/8 split of the 16 core questions (seed 42). Extra questions are never mixed in."""
    out = queries.copy()
    core_qs = sorted(out.loc[out["set_type"] == "core", "question"].unique())
    rng = np.random.default_rng(seed)
    core_qs = list(core_qs)
    rng.shuffle(core_qs)
    if len(core_qs) != 16:
        print(
            f"WARNING: expected 16 core questions for the 8/8 split; found {len(core_qs)}. "
            "Splitting the first half as dev and the rest as test."
        )
    n_dev = len(core_qs) // 2
    dev = set(core_qs[:n_dev])
    test = set(core_qs[n_dev:])

    def _split(row: pd.Series) -> str:
        if row["set_type"] == "extra":
            return "extra"
        if row["question"] in dev:
            return "core_dev"
        if row["question"] in test:
            return "core_test"
        return "unassigned"

    out["question_split"] = out.apply(_split, axis=1)
    return out, {"core_dev": sorted(dev), "core_test": sorted(test), "seed": seed}
