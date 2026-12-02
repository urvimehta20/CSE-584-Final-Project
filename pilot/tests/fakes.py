"""Tiny synthetic BEIR zips for tests that must not download SciFact / CQADupStack."""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import data_beir as db  # noqa: E402

_n = lambda x: (x / np.linalg.norm(x, axis=1, keepdims=True)).astype(np.float32)  # noqa: E731


def fake_cqa(tmp: Path) -> None:
    rng = np.random.default_rng(1)
    vocab = [f"w{i}" for i in range(3000)]
    folders = {}
    for f in db.CQA_FORUMS:
        docs = [{"_id": str(i), "title": "t", "text": " ".join(rng.choice(vocab, 30))} for i in range(150)]
        qs, qrels = [], []
        for i in range(10):
            g1, g2 = i * 5, i * 5 + 1
            words = docs[g1]["text"].split()[:3] + list(rng.choice(vocab, 4))
            qs.append({"_id": f"x{i}", "text": " ".join(words)})
            qrels += [(f"x{i}", str(g1), 1), (f"x{i}", str(g2), 1)]
        folders[f] = (docs, qs, qrels)
    with zipfile.ZipFile(tmp / "cqadupstack.zip", "w") as z:
        for sub, (docs, qs, qrels) in folders.items():
            base = f"cqadupstack/{sub}/"
            z.writestr(base + "corpus.jsonl", "\n".join(json.dumps(d) for d in docs))
            z.writestr(base + "queries.jsonl", "\n".join(json.dumps(q) for q in qs))
            z.writestr(
                base + "qrels/test.tsv",
                "query-id\tcorpus-id\tscore\n" + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in qrels),
            )


def fake_scifact(tmp: Path) -> None:
    rng = np.random.default_rng(4)
    vocab = [f"w{i}" for i in range(800)]
    docs = [{"_id": str(i), "title": "", "text": " ".join(rng.choice(vocab, 25))} for i in range(400)]
    qs = [{"_id": f"q{i}", "text": " ".join(docs[i * 3]["text"].split()[:5])} for i in range(60)]
    with zipfile.ZipFile(tmp / "scifact.zip", "w") as z:
        z.writestr("scifact/corpus.jsonl", "\n".join(json.dumps(d) for d in docs))
        z.writestr("scifact/queries.jsonl", "\n".join(json.dumps(q) for q in qs))
        z.writestr(
            "scifact/qrels/test.tsv",
            "query-id\tcorpus-id\tscore\n"
            + "".join(f"q{i}\t{i * 3}\t1\nq{i}\t{i * 3 + 1}\t1\n" for i in range(60)),
        )
