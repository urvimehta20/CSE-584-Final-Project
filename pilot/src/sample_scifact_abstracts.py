"""Draw the 200 SciFact abstracts used to propose the SciFact topic taxonomy (pre-registration v2 §8).

Rule: 200 abstracts drawn uniformly at random from the SciFact corpus with seed 42. The draw depends only on
the number of corpus documents and the seed; queries and relevance labels are never used (the shared loader
opens those files, but nothing from them enters the sample).

  python pilot/src/sample_scifact_abstracts.py
  -> pilot/results/scifact_taxonomy_sample.txt   (send this file to the LLM step; commit it)
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import RESULTS, SEED  # noqa: E402
from data_beir import load_scifact  # noqa: E402

N_SAMPLE = 200


def main() -> None:
    ds = load_scifact()
    rng = np.random.default_rng(SEED)
    idx = np.sort(rng.choice(len(ds.doc_ids), size=N_SAMPLE, replace=False))
    lines = [
        "# SciFact taxonomy sample (pre-registration v2 §8)",
        f"# {N_SAMPLE} of {len(ds.doc_ids)} corpus abstracts, uniform random, seed {SEED}. Queries and qrels not used.",
        "# Format: [doc_id] title. abstract",
        "",
    ]
    for i in idx:
        text = " ".join(ds.doc_texts[i].split())
        lines.append(f"[{ds.doc_ids[i]}] {text}")
        lines.append("")
    body = "\n".join(lines)
    out = RESULTS / "scifact_taxonomy_sample.txt"
    with open(out, "w", encoding="utf-8", newline="\n") as f:  # LF on every OS, so the hash matches the file
        f.write(body)
    sha = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
    print(f"wrote {out} ({N_SAMPLE} abstracts, {len(body) // 1024} KB, sha256 {sha})")


if __name__ == "__main__":
    main()
