"""Phase 5 corpora: arXiv-for-FANNS (medium, 100k x 4096; small for smoke) and CQADupStack (457k x 384).

arXiv files come from Hugging Face (SPCL/arxiv-for-fanns-medium or -small) and are converted once into
  data/cache/arxiv/<variant>/docs.npy       float32 (n, 4096), L2-normalized (memory-mapped when loaded)
  data/cache/arxiv/<variant>/queries.npy    float32 (10000, 4096), L2-normalized
  data/cache/arxiv/<variant>/gt.npy         int32 (10000, k) provided exact unfiltered neighbours
  data/cache/arxiv/<variant>/topics.npz     main categories per paper (CSR) + names
  data/cache/arxiv/<variant>/info.json      sizes, norms before normalization, attribute keys
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from config import DATA, SEED

ARX = DATA / "cache" / "arxiv"
REPOS = {"medium": "SPCL/arxiv-for-fanns-medium", "small": "SPCL/arxiv-for-fanns-small"}
FILES = ("database_vectors.fvecs", "query_vectors.fvecs", "ground_truth.ivecs", "database_attributes.jsonl")
CHUNK = 10_000


# --------------------------------------------------------------------------- file formats
def read_fvecs(path: Path) -> np.ndarray:
    """Memory-mapped (n, d) float32 view of an .fvecs file (each row: int32 d, then d float32)."""
    raw = np.memmap(path, dtype=np.int32, mode="r")
    d = int(raw[0])
    if raw.size % (d + 1):
        raise ValueError(f"{path.name}: size is not a multiple of d + 1 = {d + 1}")
    rows = raw.reshape(-1, d + 1)
    if not (rows[:, 0] == d).all():
        raise ValueError(f"{path.name}: rows with a different dimension")
    return rows.view(np.float32)[:, 1:]


def read_ivecs(path: Path) -> np.ndarray:
    """(n, k) int32 array of an .ivecs file; rows shorter than the longest are padded with -1."""
    raw = np.fromfile(path, dtype=np.int32)
    k = int(raw[0])
    if raw.size % (k + 1) == 0 and (raw.reshape(-1, k + 1)[:, 0] == k).all():
        return raw.reshape(-1, k + 1)[:, 1:].copy()
    rows, i = [], 0
    while i < raw.size:
        n = int(raw[i])
        rows.append(raw[i + 1:i + 1 + n])
        i += n + 1
    out = np.full((len(rows), max(r.size for r in rows)), -1, dtype=np.int32)
    for j, r in enumerate(rows):
        out[j, :r.size] = r
    return out


def write_fvecs(path: Path, x: np.ndarray) -> None:
    """Test helper: write an .fvecs file."""
    x = np.asarray(x, dtype=np.float32)
    rows = np.empty((x.shape[0], x.shape[1] + 1), dtype=np.float32)
    rows[:, 0] = np.array([x.shape[1]], dtype=np.int32).view(np.float32)[0]
    rows[:, 1:] = x
    rows.tofile(path)


def write_ivecs(path: Path, x: np.ndarray) -> None:
    x = np.asarray(x, dtype=np.int32)
    np.concatenate([np.full((x.shape[0], 1), x.shape[1], dtype=np.int32), x], 1).tofile(path)


def category_key(obj: dict) -> str:
    key = "main_categories" if "main_categories" in obj else next(
        (k for k in obj if "main" in k.lower() and "categor" in k.lower()), None)
    if key is None:
        raise KeyError(f"no main-category attribute among {sorted(obj)}")
    return key


def _categories(obj: dict, key: str) -> list[str]:
    v = obj.get(key) or []
    if isinstance(v, str):
        v = [s for s in v.replace(",", " ").split() if s]
    return [str(s) for s in v]


# --------------------------------------------------------------------------- arXiv preparation
def download_arxiv(variant: str, log=print) -> Path:
    raw = ARX / variant / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    missing = [f for f in FILES if not (raw / f).exists()]
    if not missing:
        return raw
    try:
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass
    from huggingface_hub import hf_hub_download
    for f in missing:
        log(f"  downloading {REPOS[variant]}/{f} ...")
        hf_hub_download(REPOS[variant], filename=f, repo_type="dataset", local_dir=str(raw))
    return raw


def _normalized_copy(src: np.ndarray, dst: Path) -> dict:
    from numpy.lib.format import open_memmap
    out = open_memmap(dst.with_suffix(".tmp.npy"), mode="w+", dtype=np.float32, shape=src.shape)
    lo, hi = np.inf, 0.0
    for s in range(0, src.shape[0], CHUNK):
        x = np.asarray(src[s:s + CHUNK], dtype=np.float32)
        n = np.linalg.norm(x, axis=1)
        lo, hi = min(lo, float(n.min())), max(hi, float(n.max()))
        out[s:s + CHUNK] = x / np.maximum(n, 1e-12)[:, None]
    out.flush()
    del out
    dst.with_suffix(".tmp.npy").replace(dst)
    return {"norm_min": lo, "norm_max": hi}


def prepare_arxiv(variant: str, log=print) -> Path:
    out = ARX / variant
    if (out / "info.json").exists():
        return out
    raw = download_arxiv(variant, log)
    log(f"  converting arXiv-{variant} to .npy ...")
    docs = read_fvecs(raw / "database_vectors.fvecs")
    qs = read_fvecs(raw / "query_vectors.fvecs")
    nd = _normalized_copy(docs, out / "docs.npy")
    nq = _normalized_copy(qs, out / "queries.npy")
    gt = read_ivecs(raw / "ground_truth.ivecs")
    np.save(out / "gt.npy", gt)
    names: dict[str, int] = {}
    indptr, indices, keys = [0], [], None
    with open(raw / "database_attributes.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            obj = json.loads(line)
            if keys is None:
                keys, ckey = sorted(obj), category_key(obj)
            cats = sorted({names.setdefault(c, len(names)) for c in _categories(obj, ckey)})
            indices += cats
            indptr.append(len(indices))
    if len(indptr) - 1 != docs.shape[0]:
        raise ValueError(f"{len(indptr) - 1} attribute rows for {docs.shape[0]} vectors")
    order = sorted(names, key=names.get)
    np.savez(out / "topics.npz", indptr=np.array(indptr, dtype=np.int64), indices=np.array(indices, dtype=np.int32),
             names=np.array(order))
    info = {"variant": variant, "repo": REPOS[variant], "n_docs": int(docs.shape[0]), "dim": int(docs.shape[1]),
            "n_queries": int(qs.shape[0]), "gt_k": int(gt.shape[1]), "docs_norm": nd, "queries_norm": nq,
            "attribute_keys": keys, "n_main_categories": len(order),
            "docs_without_category": int((np.diff(indptr) == 0).sum())}
    (out / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    log(f"  arXiv-{variant}: {info['n_docs']} docs x {info['dim']}, {info['n_queries']} queries, "
        f"{len(order)} main categories")
    return out


# --------------------------------------------------------------------------- common corpus object
@dataclass
class Corpus:
    name: str
    X: np.ndarray                      # (n, d) float32, normalized (memmap)
    Q: np.ndarray                      # (n_sample, d) float32 query vectors of the evaluation sample
    topic_indptr: np.ndarray           # human topics per document (CSR)
    topic_indices: np.ndarray
    topic_names: list
    sample_ids: list                   # query ids of the sample
    units: list | None = None          # CQADupStack: Phase 2 units of the sample (relevance judgments)
    gt_provided: np.ndarray | None = None
    info: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return self.X.shape[0]

    @property
    def d(self) -> int:
        return self.X.shape[1]

    def doc_topics(self, i: int) -> np.ndarray:
        return self.topic_indices[self.topic_indptr[i]:self.topic_indptr[i + 1]]


def load_corpus(name: str, n_queries: int, smoke=None, log=print) -> Corpus:
    rng = np.random.default_rng(SEED)
    if name == "arxiv":
        variant = "small" if smoke else "medium"
        out = prepare_arxiv(variant, log)
        X = np.load(out / "docs.npy", mmap_mode="r")
        Qall = np.load(out / "queries.npy", mmap_mode="r")
        gt = np.load(out / "gt.npy")
        t = np.load(out / "topics.npz")
        pick = np.sort(rng.choice(Qall.shape[0], size=min(n_queries, Qall.shape[0]), replace=False))
        info = json.loads((out / "info.json").read_text(encoding="utf-8"))
        return Corpus(f"arxiv-{variant}", X, np.ascontiguousarray(Qall[pick], dtype=np.float32), t["indptr"],
                      t["indices"], [str(s) for s in t["names"]], pick.tolist(), None, gt[pick], info)
    if name == "cqadupstack":
        import pandas as pd
        import phase2_baselines as p2
        from data_beir import CQA_FORUMS, load
        from embed_cache import embed_dataset
        ds = load("cqadupstack", smoke)
        emb = embed_dataset(ds, "bge-small", allow_compute=False)
        units, _ = p2.build_units(ds, "cqadupstack")
        pick = np.sort(rng.choice(len(units), size=min(n_queries, len(units)), replace=False))
        us = [units[i] for i in pick]
        Qe = np.asarray(emb["queries"], dtype=np.float32)
        codes = pd.Categorical(ds.doc_meta["forum"].astype(str), categories=list(CQA_FORUMS)).codes
        if (codes < 0).any():
            raise ValueError("unknown forum in CQADupStack doc_meta")
        X = emb["docs"]
        return Corpus("cqadupstack" + ("-smoke" if smoke else ""), X, np.ascontiguousarray(Qe[[u.qpos for u in us]]),
                      np.arange(len(codes) + 1, dtype=np.int64), codes.astype(np.int32), list(CQA_FORUMS),
                      [u.uid for u in us], us, None,
                      {"n_docs": int(X.shape[0]), "dim": int(X.shape[1]), "n_queries_total": len(units),
                       "unit_index": pick.tolist()})
    raise ValueError(name)
