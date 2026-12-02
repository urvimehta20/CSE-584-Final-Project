"""Phase 5 (RQ2, cost): unfiltered ANN vs topic-routed search on arXiv-medium (100k x 4096) and CQADupStack
(457k x 384). Protocol: results/phase5_protocol.md.

For each corpus every index family is built on 99% of the documents, then the held-out 1% is added (the update
workload), and every query of a fixed sample is searched one at a time on one thread:
  flat                exact inner product (faiss IndexFlatIP)
  hnsw                IndexHNSWFlat, M = 32, efConstruction = 200; efSearch sweep
  ivf                 IndexIVFFlat, nlist = power of two nearest 4*sqrt(n); nprobe sweep
  routed_flat_<L>     one flat index per topic; the query is routed to its r best topics (cosine to the topic
                      centroid) and the per-topic top-10 lists are merged; r sweep
  routed_hnsw_<L>     the same with one HNSW index per topic; r x efSearch sweep
  L = human  (arXiv main categories, multi-label: a paper is stored in every one of its categories;
              CQADupStack forums)
  L = kmeans (spherical k-means with as many clusters as human topics, fitted on a 50k sample of the build set;
              one cluster per document)
Quality: neighbour retention@10 against the exact top-10 of the full corpus (both corpora) and, on CQADupStack,
nDCG@10 from the relevance judgments. Costs: CPU seconds (all threads) for building, labelling, clustering and
updating; single-thread wall time per query; index bytes on disk.

  python src/phase5_ann.py --corpus arxiv cqadupstack [--smoke] [--force]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

from config import DATA, SEED

OUT = DATA / "cache" / "phase5"
K = 10
N_Q, N_Q_SMOKE = 2000, 500
HNSW_M, HNSW_EFC = 32, 200
EF_SEARCH = (16, 32, 64, 128, 256)
NPROBE = (1, 2, 4, 8, 16, 32, 64)
R_FLAT = (1, 2, 3, 4, 5, 6, 8, 10, 12, 16)
R_HNSW = (1, 2, 3, 4)
EF_ROUTED = (32, 64, 128)
KM_SAMPLE, KM_NITER = 50_000, 20
UPDATE_SHARE = 0.01
WARMUP = 50                     # untimed queries before each setting (added after the first full run)
ADD_CHUNK = 20_000
FAMILIES = ("flat", "hnsw", "ivf", "routed_flat_human", "routed_flat_kmeans", "routed_hnsw_human",
            "routed_hnsw_kmeans")


# --------------------------------------------------------------------------- helpers
class Meter:
    """CPU seconds of the whole process (all threads) and wall seconds of a block."""

    def __enter__(self):
        self.c0, self.w0 = time.process_time(), time.perf_counter()
        return self

    def __exit__(self, *a):
        self.cpu = time.process_time() - self.c0
        self.wall = time.perf_counter() - self.w0

    def as_dict(self):
        return {"cpu_s": round(self.cpu, 4), "wall_s": round(self.wall, 4)}


def nlist_for(n: int) -> int:
    return int(max(1, min(n // 4 if n >= 4 else 1, 2 ** int(round(np.log2(4 * np.sqrt(n)))))))


def exact_topk(X, Q: np.ndarray, k: int = K, chunk: int = 20_000):
    """Exact top-k by inner product over a (memory-mapped) X, streaming over document chunks."""
    nq = Q.shape[0]
    best_i = np.full((nq, 0), -1, dtype=np.int64)
    best_s = np.full((nq, 0), -np.inf, dtype=np.float32)
    for s in range(0, X.shape[0], chunk):
        x = np.asarray(X[s:s + chunk], dtype=np.float32)
        S = Q @ x.T
        ids = np.broadcast_to(np.arange(s, s + x.shape[0]), S.shape)
        ci, cs = np.concatenate([best_i, ids], 1), np.concatenate([best_s, S], 1)
        kk = min(k, cs.shape[1])
        part = np.argpartition(-cs, kk - 1, axis=1)[:, :kk]
        ps = np.take_along_axis(cs, part, 1)
        pi = np.take_along_axis(ci, part, 1)
        o = np.lexsort((pi, -ps), axis=1)
        best_i, best_s = np.take_along_axis(pi, o, 1), np.take_along_axis(ps, o, 1)
    return best_i, best_s


def index_bytes(index) -> int:
    import faiss
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"_size_{os.getpid()}.index"
    faiss.write_index(index, str(path))
    n = path.stat().st_size
    path.unlink()
    return int(n)


def spread(gt_row: np.ndarray, topics_of) -> int:
    """Smallest number of topics covering the exact top-10 (greedy set cover; exact for single-label topics)."""
    sets = [set(topics_of(int(d)).tolist()) for d in gt_row if d >= 0]
    sets = [s for s in sets if s]
    left, used = set(range(len(sets))), 0
    while left:
        cnt: dict = {}
        for j in left:
            for t in sets[j]:
                cnt[t] = cnt.get(t, 0) + 1
        t = max(sorted(cnt), key=cnt.get)
        left = {j for j in left if t not in sets[j]}
        used += 1
    return used


# --------------------------------------------------------------------------- indexes
class Single:
    """One faiss index over all documents (flat / hnsw / ivf), with faiss id -> document id."""

    def __init__(self, kind: str, d: int, n_total: int):
        import faiss
        self.kind, self.gid = kind, np.zeros(0, dtype=np.int64)
        if kind == "flat":
            self.index = faiss.IndexFlatIP(d)
        elif kind == "hnsw":
            self.index = faiss.IndexHNSWFlat(d, HNSW_M, faiss.METRIC_INNER_PRODUCT)
            self.index.hnsw.efConstruction = HNSW_EFC
        elif kind == "ivf":
            self.nlist = nlist_for(n_total)
            self.quant = faiss.IndexFlatIP(d)
            self.index = faiss.IndexIVFFlat(self.quant, d, self.nlist, faiss.METRIC_INNER_PRODUCT)
        else:
            raise ValueError(kind)

    def train(self, X, ids, rng):
        if self.kind == "ivf":
            take = np.sort(rng.choice(ids, size=min(ids.size, 64 * self.nlist), replace=False))
            self.index.train(np.ascontiguousarray(X[take], dtype=np.float32))

    def add(self, X, ids, log=None):
        t0 = time.perf_counter()
        for s in range(0, ids.size, ADD_CHUNK):
            self.index.add(np.ascontiguousarray(X[ids[s:s + ADD_CHUNK]], dtype=np.float32))
            if log and ids.size > ADD_CHUNK:
                log(f"    added {min(ids.size, s + ADD_CHUNK)}/{ids.size} ({time.perf_counter() - t0:.0f}s)")
        self.gid = np.concatenate([self.gid, ids])

    def set(self, p):
        if self.kind == "hnsw":
            self.index.hnsw.efSearch = int(p)
        elif self.kind == "ivf":
            self.index.nprobe = int(p)

    def search(self, q):
        D, I = self.index.search(q[None], K)
        ok = I[0] >= 0
        return self.gid[I[0][ok]], 1.0

    def nbytes(self):
        return index_bytes(self.index) + self.gid.nbytes


class Routed:
    """One index per topic; queries go to the r topics with the most similar centroid."""

    def __init__(self, base: str, d: int, n_topics: int, indptr: np.ndarray, indices: np.ndarray):
        self.base, self.d, self.k = base, d, n_topics
        self.indptr, self.indices = indptr, indices    # topics of each document (CSR; labels already decided)
        self.sums = np.zeros((n_topics, d), dtype=np.float64)
        self.parts, self.gids = [None] * n_topics, [np.zeros(0, dtype=np.int64) for _ in range(n_topics)]
        self.sizes = np.zeros(n_topics, dtype=np.int64)
        self.n_docs = 0

    def _new(self):
        import faiss
        if self.base == "flat":
            return faiss.IndexFlatIP(self.d)
        idx = faiss.IndexHNSWFlat(self.d, HNSW_M, faiss.METRIC_INNER_PRODUCT)
        idx.hnsw.efConstruction = HNSW_EFC
        return idx

    def add(self, X, ids, log=None):
        t0 = time.perf_counter()
        lens = self.indptr[ids + 1] - self.indptr[ids]
        rows = np.repeat(ids, lens)
        pos = np.repeat(self.indptr[ids] - np.concatenate([[0], np.cumsum(lens)[:-1]]), lens) + np.arange(lens.sum())
        tops = self.indices[pos]
        for t in range(self.k):
            m = rows[tops == t].astype(np.int64)
            if m.size == 0:
                continue
            if self.parts[t] is None:
                self.parts[t] = self._new()
            for s in range(0, m.size, ADD_CHUNK):
                x = np.ascontiguousarray(X[m[s:s + ADD_CHUNK]], dtype=np.float32)
                self.parts[t].add(x)
                self.sums[t] += x.sum(0, dtype=np.float64)
            self.gids[t] = np.concatenate([self.gids[t], m])
            self.sizes[t] += m.size
            if log and ids.size > ADD_CHUNK:
                log(f"    topic {t + 1}/{self.k}: {m.size} docs ({time.perf_counter() - t0:.0f}s)")
        self.n_docs += ids.size
        nrm = np.linalg.norm(self.sums, axis=1, keepdims=True)
        self.C = np.divide(self.sums, nrm, out=np.zeros_like(self.sums), where=nrm > 0).astype(np.float32)

    def set(self, p):
        self.r, ef = p
        if self.base == "hnsw":
            for idx in self.parts:
                if idx is not None:
                    idx.hnsw.efSearch = int(ef)

    def search(self, q):
        sc = self.C @ q
        order = np.lexsort((np.arange(self.k), -sc))
        chosen = [t for t in order if self.parts[t] is not None][: self.r]
        ids, ds = [], []
        for t in chosen:
            D, I = self.parts[t].search(q[None], K)
            ok = I[0] >= 0
            ids.append(self.gids[t][I[0][ok]])
            ds.append(D[0][ok])
        ids, ds = np.concatenate(ids), np.concatenate(ds)
        o = np.lexsort((ids, -ds))
        ids = ids[o]
        _, first = np.unique(ids, return_index=True)
        keep = np.sort(first)[:K]
        return ids[keep], float(self.sizes[chosen].sum() / max(1, self.n_docs))

    def nbytes(self):
        b = sum(index_bytes(p) for p in self.parts if p is not None)
        return int(b + sum(g.nbytes for g in self.gids) + self.C.nbytes)


# --------------------------------------------------------------------------- preparation (shared per corpus)
def _paths(corpus_name: str):
    d = OUT / corpus_name
    d.mkdir(parents=True, exist_ok=True)
    return d


def prepare(c, smoke, log) -> dict:
    """Exact top-10, query mixes, build/update split and k-means labels (with their costs); cached."""
    d = _paths(c.name)
    pj, pz = d / "prep.json", d / "prep.npz"
    if pj.exists() and pz.exists():
        z = np.load(pz)
        return {**json.loads(pj.read_text(encoding="utf-8")), **{k: z[k] for k in z.files}}
    import faiss
    rng = np.random.default_rng(SEED)
    log(f"  exact top-{K} for {len(c.Q)} queries over {c.n} docs ...")
    with Meter() as m_gt:
        gt, _ = exact_topk(c.X, c.Q)
    checks = {}
    if c.gt_provided is not None:
        g = c.gt_provided[:, :K]
        checks["overlap_with_provided_gt"] = float(np.mean([len(set(a) & set(b)) / K for a, b in zip(gt, g)]))
    if c.units is not None:
        import phase2_baselines as p2
        runs = p2.RUNS / (("cqadupstack_smoke" if smoke else "cqadupstack")) / "dense.npy"
        if runs.exists():
            dense = np.load(runs)[np.array(c.info["unit_index"])]
            checks["overlap_with_phase2_dense"] = float(np.mean([len(set(a[:K]) & set(b)) / K
                                                                 for a, b in zip(dense, gt)]))
    sp = np.array([spread(row, c.doc_topics) for row in gt])
    hold = np.sort(rng.choice(c.n, size=max(1, int(round(UPDATE_SHARE * c.n))), replace=False))
    build = np.setdiff1d(np.arange(c.n), hold)
    # k-means labels: fit on a sample of the build set, assign build docs (build cost), assign held-out docs
    # (update cost)
    k = len(c.topic_names)
    take = np.sort(rng.choice(build, size=min(KM_SAMPLE, build.size), replace=False))
    with Meter() as m_fit:
        km = faiss.Kmeans(c.d, k, niter=KM_NITER, seed=SEED, spherical=True, verbose=False)
        km.train(np.ascontiguousarray(c.X[take], dtype=np.float32))
    C = km.centroids / np.linalg.norm(km.centroids, axis=1, keepdims=True)

    def assign(ids):
        out = np.empty(ids.size, dtype=np.int32)
        for s in range(0, ids.size, ADD_CHUNK):
            out[s:s + ADD_CHUNK] = np.argmax(np.asarray(c.X[ids[s:s + ADD_CHUNK]], dtype=np.float32) @ C.T, 1)
        return out
    km_lab = np.empty(c.n, dtype=np.int32)
    with Meter() as m_as_b:
        km_lab[build] = assign(build)
    with Meter() as m_as_h:
        km_lab[hold] = assign(hold)
    human_counts = np.bincount(c.topic_indices, minlength=k)
    meta = {
        "corpus": c.name, "n_docs": c.n, "dim": c.d, "n_queries": len(c.Q), "n_topics": k,
        "topic_names": c.topic_names, "n_build": int(build.size), "n_hold": int(hold.size),
        "human_topics_per_doc": float(np.diff(c.topic_indptr).mean()),
        "human_topic_share": (human_counts / c.n).round(5).tolist(),
        "kmeans_topic_share": (np.bincount(km_lab, minlength=k) / c.n).round(5).tolist(),
        "exact_gt_cost": m_gt.as_dict(), "kmeans_fit_cost": m_fit.as_dict(),
        "kmeans_assign_build_cost": m_as_b.as_dict(), "kmeans_assign_hold_cost": m_as_h.as_dict(),
        "kmeans_sample": int(take.size), "checks": checks,
        "mix_counts": {"narrow": int((sp == 1).sum()), "broad": int((sp >= 3).sum()), "mixed": int(sp.size)},
        "spread_mean": float(sp.mean()),
    }
    np.savez(pz, gt=gt, spread=sp, hold=hold, build=build, km_lab=km_lab)
    pj.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return {**meta, "gt": gt, "spread": sp, "hold": hold, "build": build, "km_lab": km_lab}


# --------------------------------------------------------------------------- one family
def _configs(fam: str, n_topics: int):
    if fam == "flat":
        return [None]
    if fam == "hnsw":
        return list(EF_SEARCH)
    if fam == "ivf":
        return list(NPROBE)
    if fam.startswith("routed_flat"):
        return [(r, 0) for r in R_FLAT if r < n_topics]
    return [(r, ef) for r in R_HNSW if r < n_topics for ef in EF_ROUTED]


def evaluate_index(index, c, prep, configs, log):
    import faiss
    import phase2_baselines as p2
    gt, nq = prep["gt"], len(c.Q)
    rows = []
    threads = faiss.omp_get_max_threads()
    faiss.omp_set_num_threads(1)
    try:
        for p in configs:
            index.set(p)
            for i in range(min(WARMUP, nq)):          # untimed: warm caches and the setting before timing
                index.search(c.Q[i])
            lat = np.empty(nq)
            res = np.full((nq, K), -1, dtype=np.int64)
            scan = np.empty(nq)
            for i in range(nq):
                q = c.Q[i]
                t0 = time.perf_counter()
                ids, sh = index.search(q)
                lat[i] = time.perf_counter() - t0
                res[i, :ids.size] = ids
                scan[i] = sh
            ret = np.array([len(set(res[i][res[i] >= 0]) & set(gt[i])) / K for i in range(nq)])
            row = {"param": p, "latency_ms": lat * 1000, "retention": ret, "scanned": scan}
            if c.units is not None:
                row["ndcg10"] = np.array([p2.metrics(res[i][res[i] >= 0], u)["ndcg10"] for i, u in enumerate(c.units)])
            rows.append(row)
            log(f"    {p}: {lat.mean() * 1000:.3f} ms, retention {ret.mean():.4f}")
    finally:
        faiss.omp_set_num_threads(threads)
    return rows


def run_family(c, fam: str, prep: dict, log) -> dict:
    build, hold = prep["build"], prep["hold"]
    rng = np.random.default_rng([SEED, 5])
    k = prep["n_topics"]
    extra = {"label_build_cpu_s": 0.0, "label_update_cpu_s": 0.0, "cluster_cpu_s": 0.0}
    if fam in ("flat", "hnsw", "ivf"):
        idx = Single(fam, c.d, c.n)
    else:
        base = "flat" if fam.startswith("routed_flat") else "hnsw"
        if fam.endswith("human"):
            indptr, indices = c.topic_indptr, c.topic_indices
        else:
            indptr, indices = np.arange(c.n + 1, dtype=np.int64), prep["km_lab"]
            extra = {"label_build_cpu_s": prep["kmeans_assign_build_cost"]["cpu_s"],
                     "label_update_cpu_s": prep["kmeans_assign_hold_cost"]["cpu_s"],
                     "cluster_cpu_s": prep["kmeans_fit_cost"]["cpu_s"]}
        idx = Routed(base, c.d, k, indptr, indices)
    with Meter() as mb:
        if isinstance(idx, Single):
            idx.train(c.X, build, rng)
        idx.add(c.X, build, log)
    with Meter() as mu:
        idx.add(c.X, hold)
    n_stored = int(idx.gid.size) if isinstance(idx, Single) else int(sum(g.size for g in idx.gids))
    log(f"  {fam}: build {mb.cpu:.1f} CPU s, update {mu.cpu:.2f} CPU s, {n_stored} stored vectors")
    nbytes = idx.nbytes()
    rows = evaluate_index(idx, c, prep, _configs(fam, k), log)
    del idx
    return {"family": fam, "warmup_queries": WARMUP, "build": mb.as_dict(), "update": mu.as_dict(), **extra,
            "storage_bytes": nbytes, "stored_vectors": n_stored,
            "nlist": nlist_for(c.n) if fam == "ivf" else None, "rows": rows}


# --------------------------------------------------------------------------- summaries and CLI
def summarize_rows(rows, spread_arr, has_ndcg):
    mixes = {"mixed": np.ones(spread_arr.size, bool), "narrow": spread_arr == 1, "broad": spread_arr >= 3}
    out = []
    for r in rows:
        s = {"param": r["param"]}
        for m, mask in mixes.items():
            if mask.sum() == 0:
                continue
            e = {"latency_ms": float(r["latency_ms"][mask].mean()),
                 "latency_p95_ms": float(np.percentile(r["latency_ms"][mask], 95)),
                 "retention": float(r["retention"][mask].mean()), "scanned": float(r["scanned"][mask].mean()),
                 "n": int(mask.sum())}
            if has_ndcg:
                e["ndcg10"] = float(r["ndcg10"][mask].mean())
            s[m] = e
        out.append(s)
    return out


def run(corpora, smoke, force, log=print, families=FAMILIES):
    from phase5_data import load_corpus
    for name in corpora:
        c = load_corpus(name, N_Q_SMOKE if smoke else N_Q, smoke, log)
        d = _paths(c.name)
        log(f"== {c.name}: {c.n} docs x {c.d}, {len(c.Q)} sampled queries, {len(c.topic_names)} human topics")
        prep = prepare(c, smoke, log)
        for fam in families:
            path = d / f"{fam}.json"
            if path.exists() and not force:
                log(f"  {fam}: cached")
                continue
            r = run_family(c, fam, prep, log)
            per_query = {f"{i}|{k}": v for i, row in enumerate(r["rows"]) for k, v in row.items()
                         if isinstance(v, np.ndarray)}
            np.savez_compressed(d / f"{fam}_per_query.npz", **per_query)
            r["configs"] = summarize_rows(r.pop("rows"), prep["spread"], c.units is not None)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(json.dumps(r, indent=2), encoding="utf-8")
            tmp.replace(path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", nargs="+", default=["arxiv", "cqadupstack"])
    ap.add_argument("--smoke", type=int, nargs="?", const=1000, default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--family", nargs="+", default=list(FAMILIES), choices=list(FAMILIES),
                    help="only these index families (with --force: recompute just these)")
    a = ap.parse_args(argv)
    run(a.corpus, a.smoke, a.force, families=a.family)


if __name__ == "__main__":
    main(sys.argv[1:])
