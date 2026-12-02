"""Embedding cache keyed by (dataset, model, kind, text hash) (Phase 1).

  data/cache/emb/<dataset_slug>/<model_slug>/<kind>_<hash12>.npy  + .json sidecar
  kind = "docs" | "queries"

- Embeddings are L2-normalized float32.
- Per-model prefixes: BGE uses its query instruction (docs unprefixed); e5 uses "query: " / "passage: ";
  gte and others use none.
- ClimRetrieve + bge-small: the existing data/processed/embeddings/ arrays are imported (not re-embedded)
  after checking that chunk texts / question texts and the model name match what produced them.
  `verify_import` re-embeds a small random sample and checks cosine agreement when the model is available.

CLI
  python src/embed_cache.py --dataset climretrieve/R --model bge-small
  python src/embed_cache.py --dataset scifact cqadupstack --model bge-small [--smoke 1000] [--batch 64]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np

from config import DATA, EMB_DIR, SEED

try:  # use the OS certificate store for model downloads (Windows: fixes CERTIFICATE_VERIFY_FAILED)
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

CACHE = DATA / "cache" / "emb"
SHARD = 10_000  # texts per resumable shard; an interrupted run restarts from the last finished shard

MODELS = {
    "bge-small": "BAAI/bge-small-en-v1.5",
    "bge-base": "BAAI/bge-base-en-v1.5",
    "e5-small": "intfloat/e5-small-v2",
    "e5-base": "intfloat/e5-base-v2",
    "gte-small": "thenlper/gte-small",
    "gte-base": "thenlper/gte-base",
}
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def resolve_model(model: str) -> str:
    return MODELS.get(model, model)


def prefixes(model_name: str) -> tuple[str, str]:
    """(query_prefix, doc_prefix) for a HF model name."""
    m = model_name.lower()
    if "bge" in m and "-en" in m:
        return BGE_QUERY_PREFIX, ""
    if "e5" in m:
        return "query: ", "passage: "
    return "", ""


def text_hash(texts: list[str], prefix: str) -> str:
    h = hashlib.sha1()
    h.update(prefix.encode())
    h.update(str(len(texts)).encode())
    for t in texts:
        h.update(b"\x00")
        h.update(t.encode("utf-8", "replace"))
    return h.hexdigest()[:12]


def _slug(s: str) -> str:
    return s.replace("/", "__")


def cache_path(dataset: str, model_name: str, kind: str, texts: list[str], prefix: str) -> Path:
    return CACHE / _slug(dataset) / _slug(model_name) / f"{kind}_{text_hash(texts, prefix)}.npy"


_MODEL_CACHE: dict[str, object] = {}


def _device() -> str:
    try:
        import torch
        if torch.backends.mps.is_available():
            return "mps"
        if torch.cuda.is_available():
            return "cuda"
    except Exception:  # noqa: BLE001
        pass
    return "cpu"


def get_model(model_name: str):
    if model_name not in _MODEL_CACHE:
        from sentence_transformers import SentenceTransformer
        _MODEL_CACHE[model_name] = SentenceTransformer(model_name, device=_device())
    return _MODEL_CACHE[model_name]


def encode(model_name: str, texts: list[str], prefix: str, batch: int = 64, progress: bool = True) -> np.ndarray:
    model = get_model(model_name)
    emb = model.encode([prefix + t for t in texts], batch_size=batch, show_progress_bar=progress,
                       convert_to_numpy=True, normalize_embeddings=True)
    emb = np.asarray(emb, dtype=np.float32)
    return emb / np.clip(np.linalg.norm(emb, axis=1, keepdims=True), 1e-12, None)


def get_or_embed(dataset: str, model: str, kind: str, texts, batch: int = 64,
                 allow_compute: bool = True) -> np.ndarray:
    """Return cached embeddings (memory-mapped, read-only), computing and saving them if missing.

    `texts` may be a list or a disk-backed LazyTexts; it is only streamed, never copied whole.
    """
    model_name = resolve_model(model)
    qp, dp = prefixes(model_name)
    prefix = qp if kind == "queries" else dp
    path = cache_path(dataset, model_name, kind, texts, prefix)
    n = len(texts)
    if path.exists():
        try:
            arr = np.load(path, mmap_mode="r")
            if arr.shape[0] == n:
                return arr
            del arr
        except Exception:  # noqa: BLE001  unreadable cache file: rebuild it
            pass
    if dataset.startswith("climretrieve") and model_name == MODELS["bge-small"]:
        arr = _import_climretrieve(kind, texts)
        if arr is not None:
            _save(path, arr, dataset, model_name, kind, prefix, n, source="imported:data/processed/embeddings")
            return np.load(path, mmap_mode="r")
    if not allow_compute:
        raise FileNotFoundError(f"No cache for {dataset}/{model_name}/{kind} and compute disabled")
    t0 = time.time()
    _encode_resumable(path, model_name, texts, prefix, batch, label=f"{dataset}/{kind}")
    meta = {"dataset": dataset, "model": model_name, "kind": kind, "prefix": prefix, "n": n,
            "normalized": True, "source": "computed", "seconds": round(time.time() - t0, 1), "device": _device()}
    arr = np.load(path, mmap_mode="r")
    meta["dim"] = int(arr.shape[1])
    path.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    shutil.rmtree(path.with_suffix(".parts"), ignore_errors=True)
    return arr


def _atomic_save(path: Path, arr: np.ndarray) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as fh:
        np.save(fh, arr)
    os.replace(tmp, path)


def _encode_resumable(path: Path, model_name: str, texts, prefix: str, batch: int, label: str) -> None:
    """Encode in shards saved under <cache>.parts/ so a long run can resume after an interruption, then
    assemble the shards into `path` on disk (memory-mapped), so peak RAM stays at about one shard."""
    parts = path.with_suffix(".parts")
    parts.mkdir(parents=True, exist_ok=True)
    n = len(texts)
    n_sh = max(1, -(-n // SHARD))
    print(f"embedding {label}: {n} texts, {n_sh} shard(s), model {model_name}, device {_device()}", flush=True)
    t_start, done_new = time.time(), 0
    for i in range(n_sh):
        s, e = i * SHARD, min(n, (i + 1) * SHARD)
        f = parts / f"{i:05d}.npy"
        if f.exists():
            try:
                ok = np.load(f, mmap_mode="r").shape[0] == e - s
            except Exception:  # noqa: BLE001  corrupt shard: recompute
                ok = False
            if ok:
                continue
        arr = encode(model_name, list(texts[s:e]), prefix, batch=batch, progress=False)
        _atomic_save(f, arr)
        del arr
        done_new += e - s
        rate = done_new / max(time.time() - t_start, 1e-9)
        eta_min = (n - e) / max(rate, 1e-9) / 60
        print(f"  shard {i + 1}/{n_sh}  ({e}/{n} texts)  {rate:.0f} texts/s  ETA {eta_min:.1f} min", flush=True)
    dim = int(np.load(parts / "00000.npy", mmap_mode="r").shape[1])
    tmp = path.with_name(path.name + ".tmp")
    path.parent.mkdir(parents=True, exist_ok=True)
    out = np.lib.format.open_memmap(tmp, mode="w+", dtype=np.float32, shape=(n, dim))
    for i in range(n_sh):
        s, e = i * SHARD, min(n, (i + 1) * SHARD)
        out[s:e] = np.load(parts / f"{i:05d}.npy")
    out.flush()
    del out  # release the file handle before renaming (required on Windows)
    os.replace(tmp, path)


def _save(path: Path, arr: np.ndarray, dataset, model_name, kind, prefix, n, **extra) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_save(path, arr.astype(np.float32))
    meta = {"dataset": dataset, "model": model_name, "kind": kind, "prefix": prefix, "n": n,
            "dim": int(arr.shape[1]), "normalized": True, **extra}
    path.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


# --------------------------------------------------------------------------- ClimRetrieve import
def _import_climretrieve(kind: str, texts: list[str]) -> np.ndarray | None:
    """Map the existing pilot arrays onto `texts` if they were produced from the same texts by bge-small."""
    meta_p = EMB_DIR / "meta.json"
    if not meta_p.exists():
        return None
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    if meta.get("model_name") != MODELS["bge-small"] or not meta.get("normalized", False):
        return None
    if kind == "docs":
        import pandas as pd
        from config import PROCESSED
        src_texts = pd.read_parquet(PROCESSED / "chunks.parquet")["text"].astype(str).tolist()
        if src_texts != list(texts):
            return None
        arr = np.load(EMB_DIR / "chunk_embeddings.npy")
        return arr.astype(np.float32) if arr.shape[0] == len(texts) else None
    qtexts = json.loads((EMB_DIR / "question_texts.json").read_text(encoding="utf-8"))
    pos = {q: i for i, q in enumerate(qtexts)}
    if not all(t in pos for t in texts):
        return None
    arr = np.load(EMB_DIR / "question_embeddings.npy")
    return arr[np.array([pos[t] for t in texts], dtype=int)].astype(np.float32)


def verify_import(dataset: str = "climretrieve/R", n: int = 32) -> dict:
    """Re-embed a random sample of ClimRetrieve docs and queries; compare with the imported cache."""
    from data_beir import load
    ds = load(dataset)
    name = MODELS["bge-small"]
    qp, dp = prefixes(name)
    rng = np.random.default_rng(SEED)
    out = {}
    for kind, texts, prefix in (("docs", ds.doc_texts, dp), ("queries", ds.query_texts, qp)):
        cached = get_or_embed(dataset, "bge-small", kind, texts, allow_compute=False)
        idx = rng.choice(len(texts), size=min(n, len(texts)), replace=False)
        fresh = encode(name, [texts[i] for i in idx], prefix, progress=False)
        cos = np.sum(fresh * cached[idx], axis=1)
        out[kind] = {"n": int(idx.size), "min_cos": float(cos.min()), "mean_cos": float(cos.mean())}
    return out


# --------------------------------------------------------------------------- dataset-level helper
def embed_dataset(ds, model: str = "bge-small", batch: int = 64, allow_compute: bool = True) -> dict:
    """Return {"docs": (n_docs, d), "queries": (n_queries, d)} for a RetrievalDataset."""
    key = ds.name
    return {
        "docs": get_or_embed(key, model, "docs", ds.doc_texts, batch, allow_compute),
        "queries": get_or_embed(key, model, "queries", ds.query_texts, batch, allow_compute),
    }


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", required=True)
    ap.add_argument("--model", default="bge-small")
    ap.add_argument("--smoke", type=int, default=None)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--verify-import", action="store_true")
    a = ap.parse_args(argv)
    from data_beir import load
    for name in a.dataset:
        ds = load(name, a.smoke)
        t0 = time.time()
        e = embed_dataset(ds, a.model, a.batch)
        print(f"{ds.name}: docs {e['docs'].shape}, queries {e['queries'].shape}, "
              f"{time.time() - t0:.1f}s", flush=True)
    if a.verify_import:
        print(json.dumps(verify_import(), indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
