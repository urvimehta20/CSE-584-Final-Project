"""Memory-light BM25 index shared by every dataset (Phase 2).

Design (see results/phase2_protocol.md):
  tokenizer   lowercase, sklearn default token pattern (2+ word chars), sklearn English stopwords,
              Snowball English stemmer (if installed; recorded in the index metadata)
  terms       exact vocabulary (no hashing, so no collisions), built by streaming over the texts
  index       term-frequency matrix in CSC form (one posting list per term) + the vocabulary, built from any
              sequence of texts (lists or disk-backed LazyTexts), cached under data/cache/bm25/
  scoring     Lucene BM25: idf = ln(1 + (N - df + 0.5) / (df + 0.5)),
              score = sum over unique query terms of idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))
              k1 and b are applied at query time, so tuning needs no re-indexing.

CLI (build / inspect):
  python src/bm25_index.py --dataset climretrieve/R scifact cqadupstack
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from config import DATA

CACHE = DATA / "cache" / "bm25"
CHUNK = 20_000  # progress reporting interval
_TOKEN_RE = re.compile(r"(?u)\b\w\w+\b")  # sklearn's default token pattern


def _stemmer():
    try:
        import snowballstemmer
        return snowballstemmer.stemmer("english"), "snowball-english"
    except ImportError:
        return None, "none"


class Analyzer:
    """Callable text -> list of terms. Picklable-free, deterministic, with a bounded stem cache."""

    def __init__(self) -> None:
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
        self.stop = frozenset(ENGLISH_STOP_WORDS)
        self.stem, self.stem_name = _stemmer()
        self._memo: dict[str, str] = {}

    @property
    def version(self) -> str:
        return f"v2|pattern=sklearn-default|stop=sklearn-english|stem={self.stem_name}|vocab=exact"

    def __call__(self, text: str) -> list[str]:
        toks = [t for t in _TOKEN_RE.findall(text.lower()) if t not in self.stop]
        if self.stem is None:
            return toks
        memo = self._memo
        if len(memo) > 500_000:  # bound memory on very large vocabularies
            memo.clear()
        out = []
        for t in toks:
            s = memo.get(t)
            if s is None:
                s = self.stem.stemWord(t)
                memo[t] = s
            out.append(s)
        return out


class BM25Index:
    """Posting lists (CSC) + document lengths; scores any (k1, b) at query time."""

    def __init__(self, indptr: np.ndarray, indices: np.ndarray, data: np.ndarray, dl: np.ndarray,
                 meta: dict, vocabulary: dict[str, int]) -> None:
        self.indptr = indptr
        self.indices = indices
        self.data = data
        self.dl = dl.astype(np.float32)
        self.meta = meta
        self.n_docs = int(dl.shape[0])
        self.avgdl = float(self.dl.mean()) if self.n_docs else 1.0
        df = np.diff(indptr).astype(np.float64)
        self.idf = np.log(1.0 + (self.n_docs - df + 0.5) / (df + 0.5)).astype(np.float32)
        self.analyzer = Analyzer()
        self.vocabulary = vocabulary
        self._norm_cache: dict[tuple[float, float], np.ndarray] = {}

    # ------------------------------------------------------------------ query side
    def query_terms(self, text: str) -> np.ndarray:
        """Unique term ids of a query that occur in the corpus (binary query vector, as in the existing harness)."""
        v = self.vocabulary
        return np.array(sorted({v[t] for t in self.analyzer(text) if t in v}), dtype=np.int64)

    def postings(self, terms: np.ndarray) -> list[tuple[int, np.ndarray, np.ndarray]]:
        """[(term, doc rows, tf)] for the query terms that occur in the corpus."""
        out = []
        for t in terms:
            a, b = int(self.indptr[t]), int(self.indptr[t + 1])
            if b > a:
                out.append((int(t), np.asarray(self.indices[a:b]), np.asarray(self.data[a:b])))
        return out

    def _norm(self, k1: float, b: float) -> np.ndarray:
        key = (float(k1), float(b))
        if key not in self._norm_cache:
            if len(self._norm_cache) > 16:
                self._norm_cache.clear()
            self._norm_cache[key] = (k1 * (1.0 - b + b * self.dl / self.avgdl)).astype(np.float32)
        return self._norm_cache[key]

    def score_postings(self, posts, k1: float, b: float) -> np.ndarray:
        """Full-corpus BM25 scores (float32, length n_docs) from precomputed postings."""
        s = np.zeros(self.n_docs, dtype=np.float32)
        norm = self._norm(k1, b)
        for t, rows, tf in posts:
            s[rows] += self.idf[t] * tf * (k1 + 1.0) / (tf + norm[rows])
        return s

    def score(self, text: str, k1: float = 0.9, b: float = 0.4) -> np.ndarray:
        return self.score_postings(self.postings(self.query_terms(text)), k1, b)


# ---------------------------------------------------------------------- build / cache
def _index_dir(dataset: str, texts) -> Path:
    from embed_cache import text_hash
    a = Analyzer()
    key = text_hash(texts, a.version)
    return CACHE / dataset.split("/")[0] / key  # ClimRetrieve settings share one index (same texts)


def build_or_load(dataset: str, texts, verbose: bool = True) -> BM25Index:
    """Load the cached index for these exact texts, or build it in chunks (low memory) and cache it."""
    d = _index_dir(dataset, texts)
    done = d / ".complete"
    if not done.exists():
        _build(d, texts, verbose)
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    with open(d / "vocab.txt", encoding="utf-8") as f:
        terms = f.read().split("\n")
    if terms and terms[-1] == "":
        terms.pop()
    return BM25Index(
        indptr=np.load(d / "indptr.npy"),
        indices=np.load(d / "indices.npy", mmap_mode="r"),
        data=np.load(d / "data.npy", mmap_mode="r"),
        dl=np.load(d / "dl.npy"),
        meta=meta,
        vocabulary={t: i for i, t in enumerate(terms)},
    )


def _build(d: Path, texts, verbose: bool) -> None:
    """Stream the texts once: exact vocabulary, term counts converted to compact arrays every CHUNK docs."""
    d.mkdir(parents=True, exist_ok=True)
    analyzer = Analyzer()
    n = len(texts)
    t0 = time.time()
    vocab: dict[str, int] = {}
    col_parts, val_parts = [], []
    doc_nnz = np.zeros(n, dtype=np.int64)
    dl = np.zeros(n, dtype=np.float32)
    cols: list[int] = []
    vals: list[int] = []
    for i, text in enumerate(texts):
        counts: dict[int, int] = {}
        for term in analyzer(text):
            j = vocab.get(term)
            if j is None:
                j = len(vocab)
                vocab[term] = j
            counts[j] = counts.get(j, 0) + 1
        cols.extend(counts.keys())
        vals.extend(counts.values())
        doc_nnz[i] = len(counts)
        dl[i] = sum(counts.values())
        if (i + 1) % CHUNK == 0 or i + 1 == n:
            col_parts.append(np.asarray(cols, dtype=np.int32))
            val_parts.append(np.asarray(vals, dtype=np.float32))
            cols, vals = [], []
            if verbose and n > CHUNK:
                print(f"  bm25 index: {i + 1}/{n} docs tokenized ({time.time() - t0:.0f}s)", flush=True)
    indptr = np.zeros(n + 1, dtype=np.int64)
    np.cumsum(doc_nnz, out=indptr[1:])
    X = sp.csr_matrix((np.concatenate(val_parts) if val_parts else np.zeros(0, np.float32),
                       np.concatenate(col_parts) if col_parts else np.zeros(0, np.int32), indptr),
                      shape=(n, max(1, len(vocab))))
    del col_parts, val_parts
    C = X.tocsc()
    del X
    C.sort_indices()
    terms = [""] * len(vocab)
    for t, j in vocab.items():
        terms[j] = t
    del vocab
    for name, arr in (("indptr", C.indptr.astype(np.int64)), ("indices", C.indices.astype(np.int32)),
                      ("data", C.data.astype(np.float32)), ("dl", dl)):
        tmp = d / f"{name}.npy.tmp"
        with open(tmp, "wb") as fh:
            np.save(fh, arr)
        os.replace(tmp, d / f"{name}.npy")
    if any("\n" in t for t in terms):
        raise RuntimeError("a vocabulary term contains a newline")  # cannot happen with the token pattern
    tmp = d / "vocab.txt.tmp"
    tmp.write_text("\n".join(terms) + "\n", encoding="utf-8")
    os.replace(tmp, d / "vocab.txt")
    meta = {"analyzer": analyzer.version, "n_docs": int(n), "vocab_size": len(terms), "nnz": int(C.nnz),
            "avgdl": float(dl.mean()) if n else 0.0, "build_seconds": round(time.time() - t0, 1)}
    (d / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (d / ".complete").write_text("ok", encoding="utf-8")
    if verbose:
        print(f"  bm25 index built: {n} docs, {len(terms)} terms, {C.nnz} postings, {meta['build_seconds']}s",
              flush=True)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", required=True)
    ap.add_argument("--smoke", type=int, default=None)
    a = ap.parse_args(argv)
    from data_beir import load
    for name in a.dataset:
        ds = load(name, a.smoke)
        idx = build_or_load(ds.name, ds.doc_texts)
        print(f"{ds.name}: {idx.n_docs} docs, avgdl {idx.avgdl:.1f}, {idx.meta['analyzer']}")


if __name__ == "__main__":
    main(sys.argv[1:])
