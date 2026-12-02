"""Unified loader for every dataset in the baseline evaluation (Phase 1).

Every dataset loads into the same `RetrievalDataset` structure:
  corpus (doc ids + texts), queries (ids + texts), graded qrels, bootstrap groups,
  per-document / per-query metadata, and per-query candidate universes.

Datasets
  climretrieve  settings R, G_annotated (main corpus-wide), G_full (secondary). Built from data/processed/.
  scifact       BEIR test split.
  cqadupstack   BEIR, 12 StackExchange forums merged into one corpus (forum-prefixed ids).
  arxiv         stub (Phase 5).

CLI
  python src/data_beir.py export-climretrieve      # write BEIR jsonl for R / G_annotated / G_full
  python src/data_beir.py download scifact cqadupstack
  python src/data_beir.py summary [--smoke N]
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import ssl
import sys
import urllib.request
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from config import DATA, GOLD_THRESHOLD, PROCESSED, SEED

BEIR_RAW = DATA / "beir_raw"          # downloaded BEIR zips / extracted folders (gitignored)
BEIR_EXPORT = DATA / "beir"           # our BEIR-format exports (gitignored, regenerable)
BEIR_URL = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/{name}.zip"

CQA_FORUMS = (
    "android", "english", "gaming", "gis", "mathematica", "physics",
    "programmers", "stats", "tex", "unix", "webmasters", "wordpress",
)
CLIM_SETTINGS = ("R", "G_annotated", "G_full")


# --------------------------------------------------------------------------- structure
@dataclass
class RetrievalDataset:
    name: str                       # e.g. "climretrieve/R", "scifact", "cqadupstack"
    doc_ids: list[str]
    doc_texts: list[str]
    query_ids: list[str]
    query_texts: list[str]
    qrels: dict[str, dict[str, float]]          # query_id -> {doc_id: graded relevance}; judged docs only
    gold_threshold: float                        # relevance >= threshold counts as gold
    groups: dict[str, str]                       # query_id -> bootstrap cluster id
    doc_meta: pd.DataFrame                       # one row per doc, column "doc_id" + metadata
    query_meta: pd.DataFrame                     # one row per query, column "query_id" + metadata
    universe_ids: dict[str, list[str]] | None = None   # query_id -> candidate doc ids; None = whole corpus
    notes: list[str] = field(default_factory=list)
    # BEIR convention (ignore_identical_ids): a doc whose id equals the query id is treated as the query
    # itself and never retrieved. Applied to CQADupStack as a safeguard; in the BEIR release used here no
    # query id occurs as a doc id (checked in phase1_checks), so it has no effect on results.
    exclude_identical_ids: bool = False

    def __post_init__(self) -> None:
        self.doc_pos = {d: i for i, d in enumerate(self.doc_ids)}
        self.query_pos = {q: i for i, q in enumerate(self.query_ids)}
        self._all = np.arange(len(self.doc_ids), dtype=int)
        self._uni_cache: dict[str, np.ndarray] = {}

    # index helpers -------------------------------------------------------
    def gold_idx(self, qid: str) -> np.ndarray:
        rel = self.qrels.get(qid, {})
        return np.array(sorted(self.doc_pos[d] for d, r in rel.items()
                               if r >= self.gold_threshold and d in self.doc_pos), dtype=int)

    def universe(self, qid: str) -> np.ndarray:
        if self.universe_ids is None:
            return self._all
        if qid not in self._uni_cache:
            self._uni_cache[qid] = np.array(sorted(self.doc_pos[d] for d in self.universe_ids[qid]), dtype=int)
        return self._uni_cache[qid]

    def excluded_idx(self, qid: str) -> int | None:
        """Corpus position that must be removed from this query's ranking, or None."""
        return self.doc_pos.get(qid) if self.exclude_identical_ids else None

    def mask_excluded(self, qid: str, universe: np.ndarray, scores: np.ndarray) -> np.ndarray:
        """Set the score of the query's own doc (if inside `universe`) to -inf. Returns `scores`."""
        x = self.excluded_idx(qid)
        if x is not None:
            scores[universe == x] = -np.inf
        return scores

    def n_identical_ids(self) -> int:
        """How many query ids also occur as doc ids (reported for every dataset)."""
        return sum(1 for q in self.query_ids if q in self.doc_pos)

    def eligible_queries(self) -> list[str]:
        """Queries with at least one gold doc inside their universe."""
        if self.universe_ids is None:  # whole corpus: gold_idx already keeps only docs in the corpus
            return [q for q in self.query_ids if self.gold_idx(q).size]
        out = []
        for q in self.query_ids:
            g = self.gold_idx(q)
            if g.size and np.isin(g, self.universe(q)).any():
                out.append(q)
        return out

    def summary(self) -> dict:
        el = self.eligible_queries()
        n_gold = [self.gold_idx(q).size for q in el]
        uni = [self.universe(q).size for q in el]
        return {
            "name": self.name,
            "n_docs": len(self.doc_ids),
            "n_queries": len(self.query_ids),
            "n_eligible_queries": len(el),
            "n_groups": len({self.groups[q] for q in el}),
            "gold_per_query_mean": float(np.mean(n_gold)) if n_gold else 0.0,
            "gold_per_query_median": float(np.median(n_gold)) if n_gold else 0.0,
            "universe_mean": float(np.mean(uni)) if uni else 0.0,
            "graded": len({r for rel in self.qrels.values() for r in rel.values()}) > 2,
            "exclude_identical_ids": self.exclude_identical_ids,
            "n_query_ids_also_doc_ids": self.n_identical_ids(),
            "notes": self.notes,
        }

    # export ---------------------------------------------------------------
    def to_beir(self, out_dir: Path) -> Path:
        """Write corpus.jsonl, queries.jsonl, qrels/test.tsv, plus universes.json and groups.json."""
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "qrels").mkdir(exist_ok=True)
        meta_cols = [c for c in self.doc_meta.columns if c != "doc_id"]
        dm = self.doc_meta.set_index("doc_id")
        with open(out_dir / "corpus.jsonl", "w", encoding="utf-8") as f:
            for d, t in zip(self.doc_ids, self.doc_texts):
                rec = {"_id": d, "title": "", "text": t}
                if meta_cols:
                    rec["metadata"] = {c: _plain(dm.at[d, c]) for c in meta_cols}
                f.write(json.dumps(rec) + "\n")
        qm = self.query_meta.set_index("query_id")
        qcols = [c for c in self.query_meta.columns if c != "query_id"]
        with open(out_dir / "queries.jsonl", "w", encoding="utf-8") as f:
            for q, t in zip(self.query_ids, self.query_texts):
                rec = {"_id": q, "text": t}
                if qcols:
                    rec["metadata"] = {c: _plain(qm.at[q, c]) for c in qcols}
                f.write(json.dumps(rec) + "\n")
        with open(out_dir / "qrels" / "test.tsv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["query-id", "corpus-id", "score"])
            for q in self.query_ids:
                for d, r in sorted(self.qrels.get(q, {}).items()):
                    w.writerow([q, d, int(round(r))])
        (out_dir / "groups.json").write_text(json.dumps(self.groups, indent=0), encoding="utf-8")
        if self.universe_ids is not None:
            (out_dir / "universes.json").write_text(json.dumps(self.universe_ids), encoding="utf-8")
        (out_dir / "dataset_info.json").write_text(json.dumps(
            {**self.summary(), "gold_threshold": self.gold_threshold}, indent=2), encoding="utf-8")
        return out_dir


def _plain(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, (list, tuple, np.ndarray)):
        return [_plain(x) for x in v]
    return v if v is None or isinstance(v, (str, int, float, bool)) else str(v)


# --------------------------------------------------------------------------- disk-backed texts
class LazyTexts(Sequence):
    """Read-only list of strings stored on disk (UTF-8 blob + int64 offsets).

    Only the texts actually requested are held in memory, so a corpus of several hundred thousand
    posts can be embedded on an 8 GB machine. Supports len(), t[i], t[a:b] (one contiguous read) and
    streaming iteration.
    """

    def __init__(self, blob: Path, offsets: Path) -> None:
        self.blob = Path(blob)
        self.off = np.load(offsets)

    def __len__(self) -> int:
        return len(self.off) - 1

    def _read(self, a: int, b: int) -> list[str]:
        if b <= a:
            return []
        lo, hi = int(self.off[a]), int(self.off[b])
        with open(self.blob, "rb") as f:
            f.seek(lo)
            buf = f.read(hi - lo)
        rel = self.off[a:b + 1] - lo
        return [buf[rel[i]:rel[i + 1]].decode("utf-8") for i in range(b - a)]

    def __getitem__(self, i):
        n = len(self)
        if isinstance(i, slice):
            start, stop, step = i.indices(n)
            if step == 1:
                return self._read(start, stop)
            return [self[j] for j in range(start, stop, step)]
        i = int(i)
        if i < 0:
            i += n
        if not 0 <= i < n:
            raise IndexError(i)
        return self._read(i, i + 1)[0]

    def __iter__(self):
        for a in range(0, len(self), 10_000):
            yield from self._read(a, min(len(self), a + 10_000))


def _write_text_store(out_dir: Path, texts_iter) -> int:
    """Stream texts to out_dir/texts.bin + offsets.npy; returns the number of texts."""
    out_dir.mkdir(parents=True, exist_ok=True)
    offsets = [0]
    with open(out_dir / "texts.bin", "wb") as f:
        for t in texts_iter:
            b = t.encode("utf-8")
            f.write(b)
            offsets.append(offsets[-1] + len(b))
    np.save(out_dir / "offsets.npy", np.asarray(offsets, dtype=np.int64))
    return len(offsets) - 1


# --------------------------------------------------------------------------- ClimRetrieve
def _clim_frames():
    chunks = pd.read_parquet(PROCESSED / "chunks.parquet")
    queries = pd.read_parquet(PROCESSED / "queries.parquet")
    qrels = pd.read_parquet(PROCESSED / "qrels.parquet")
    from evaluate import assign_question_split
    queries, _ = assign_question_split(queries, SEED)
    return chunks, queries, qrels


def question_id_map(queries: pd.DataFrame) -> dict[str, str]:
    """Stable id per unique question text (sorted order, matches question_texts.json ordering)."""
    return {q: f"cq_{i:02d}" for i, q in enumerate(sorted(queries["question"].astype(str).unique()))}


def load_climretrieve(setting: str = "R") -> RetrievalDataset:
    """ClimRetrieve report-level data.

    R            one query per (report, question); universe = that report's chunks; graded qrels as annotated.
    G_annotated  one query per question; universe = chunks of reports with a query for that question;
                 qrels = max relevance over reports.  Main corpus-wide setting (preregistration v2 §1).
    G_full       same queries/qrels as G_annotated; universe = all 8,464 chunks (secondary).
    """
    if setting not in CLIM_SETTINGS:
        raise ValueError(f"setting must be one of {CLIM_SETTINGS}")
    chunks, queries, qrels = _clim_frames()
    doc_ids = chunks["chunk_id"].astype(str).tolist()
    doc_texts = chunks["text"].astype(str).tolist()
    doc_meta = pd.DataFrame({"doc_id": doc_ids, "report": chunks["report"].astype(str).tolist()})
    report_docs = doc_meta.groupby("report", sort=False)["doc_id"].apply(list).to_dict()
    qid2question = dict(zip(queries["query_id"], queries["question"].astype(str)))
    qmeta_cols = ["set_type", "is_core16", "question_split"]

    if setting == "R":
        qids = queries["query_id"].astype(str).tolist()
        qtexts = queries["question"].astype(str).tolist()
        rel: dict[str, dict[str, float]] = {q: {} for q in qids}
        for q, c, r in zip(qrels["query_id"], qrels["chunk_id"], qrels["relevance"]):
            rel.setdefault(str(q), {})[str(c)] = float(r)
        groups = {q: qid2question[q] for q in qids}
        universes = {q: report_docs[r] for q, r in zip(qids, queries["report"].astype(str))}
        qmeta = queries[["query_id", "report", "question"] + qmeta_cols].copy()
        return RetrievalDataset(
            name="climretrieve/R", doc_ids=doc_ids, doc_texts=doc_texts, query_ids=qids, query_texts=qtexts,
            qrels=rel, gold_threshold=GOLD_THRESHOLD, groups=groups, doc_meta=doc_meta, query_meta=qmeta,
            universe_ids=universes,
            notes=["Per-report search; bootstrap clusters are questions."],
        )

    # G settings: one unit per unique question
    qmap = question_id_map(queries)
    qids = [qmap[q] for q in sorted(qmap)]
    qtexts = sorted(qmap)
    rel = {q: {} for q in qids}
    for q, c, r in zip(qrels["query_id"], qrels["chunk_id"], qrels["relevance"]):
        g = qmap[qid2question[str(q)]]
        rel[g][str(c)] = max(float(r), rel[g].get(str(c), 0.0))
    first = queries.drop_duplicates("question").set_index("question")
    qmeta = pd.DataFrame({"query_id": qids, "question": qtexts})
    for c in qmeta_cols:
        qmeta[c] = [first.at[t, c] for t in qtexts]
    qmeta["reports"] = [sorted(set(queries.loc[queries["question"] == t, "report"].astype(str))) for t in qtexts]
    groups = {q: t for q, t in zip(qids, qtexts)}
    if setting == "G_full":
        universes = None
        notes = ["Universe = all chunks. Most chunks are unjudged for any question: recall is a lower bound."]
    else:
        universes = {q: [d for r in reps for d in report_docs[r]] for q, reps in zip(qids, qmeta["reports"])}
        notes = ["Universe = chunks of reports annotated for the question (main corpus-wide setting)."]
    return RetrievalDataset(
        name=f"climretrieve/{setting}", doc_ids=doc_ids, doc_texts=doc_texts, query_ids=qids, query_texts=qtexts,
        qrels=rel, gold_threshold=GOLD_THRESHOLD, groups=groups, doc_meta=doc_meta, query_meta=qmeta,
        universe_ids=universes, notes=notes,
    )


def export_climretrieve() -> list[Path]:
    return [load_climretrieve(s).to_beir(BEIR_EXPORT / f"climretrieve-{s}") for s in CLIM_SETTINGS]


# --------------------------------------------------------------------------- BEIR download
def _ssl_context() -> ssl.SSLContext | None:
    """Verify certificates with the operating system's trust store when possible.

    On Windows, Python's default store often lacks the issuer used by university / company networks
    (CERTIFICATE_VERIFY_FAILED). `truststore` uses the Windows certificate store; `certifi` is the fallback.
    Verification is never disabled.
    """
    try:
        import truststore
        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except ImportError:
        pass
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return None


def _fetch(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "cse584-baseline-eval"})
    with urllib.request.urlopen(req, context=_ssl_context(), timeout=60) as resp, open(dest, "wb") as out:
        shutil.copyfileobj(resp, out, length=1 << 20)


def download_beir(name: str, force: bool = False) -> Path:
    """Download and extract a BEIR zip into data/beir_raw/<name>/. Returns the extracted folder."""
    BEIR_RAW.mkdir(parents=True, exist_ok=True)
    target = BEIR_RAW / name
    done = BEIR_RAW / f".{name}.complete"   # written only after a full extraction
    if target.exists() and done.exists() and not force:
        return target
    url = BEIR_URL.format(name=name)
    zpath = BEIR_RAW / f"{name}.zip"
    if not zpath.exists() or force:
        print(f"Downloading {url} ...", flush=True)
        part = zpath.with_suffix(".zip.part")
        try:
            _fetch(url, part)
            part.replace(zpath)  # only a complete download gets the .zip name
        except Exception as exc:  # noqa: BLE001
            part.unlink(missing_ok=True)
            raise RuntimeError(
                f"Could not download {url} ({exc}). Download it manually and place it at {zpath}"
            ) from exc
    try:
        with zipfile.ZipFile(zpath) as z:
            z.extractall(BEIR_RAW)
    except zipfile.BadZipFile as exc:
        raise RuntimeError(f"{zpath} is not a valid zip (incomplete download?). Delete it and rerun.") from exc
    if not target.exists():
        raise RuntimeError(f"Expected folder {target} after extracting {zpath}")
    done.write_text("ok", encoding="utf-8")
    return target


def _read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _read_query_texts(path: Path, wanted: set[str] | None = None) -> dict[str, str]:
    """Stream a BEIR queries.jsonl, keeping only `_id -> text` for the wanted ids (all if None).

    Reads one line at a time, so a large queries file (CQADupStack's carry extra metadata) never sits in
    memory as a whole.
    """
    out: dict[str, str] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            qid = str(r["_id"])
            if wanted is None or qid in wanted:
                out[qid] = r.get("text") or ""
    return out


def _read_qrels(path: Path) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    with open(path, encoding="utf-8") as f:
        r = csv.reader(f, delimiter="\t")
        next(r)
        for row in r:
            if len(row) < 3:
                continue
            out.setdefault(row[0], {})[row[1]] = float(row[2])
    return out


def _doc_text(rec: dict) -> str:
    title = (rec.get("title") or "").strip()
    text = (rec.get("text") or "").strip()
    return f"{title}. {text}" if title and text else (title or text)


def _smoke_subset(doc_ids, doc_texts, qids, qtexts, qrels, n_docs, rng, meta_docs=None, meta_queries=None):
    """Keep up to n_docs docs: gold of a sample of queries first, then random fill."""
    qs = [q for q in qids if qrels.get(q)]
    rng.shuffle(qs)
    keep_docs: set[str] = set()
    keep_q = []
    for q in qs:
        g = {d for d, r in qrels[q].items() if r > 0}
        if len(keep_docs | g) > n_docs // 2:
            continue
        keep_docs |= g
        keep_q.append(q)
    rest = [d for d in doc_ids if d not in keep_docs]
    fill = rng.choice(len(rest), size=max(0, min(len(rest), n_docs - len(keep_docs))), replace=False)
    keep_docs |= {rest[i] for i in fill}
    di = [i for i, d in enumerate(doc_ids) if d in keep_docs]
    keep_q_set = set(keep_q)
    qi = [i for i, q in enumerate(qids) if q in keep_q_set]
    out = (
        [doc_ids[i] for i in di], [doc_texts[i] for i in di],
        [qids[i] for i in qi], [qtexts[i] for i in qi],
        {q: {d: r for d, r in qrels[q].items() if d in keep_docs} for q in keep_q},
    )
    md = meta_docs.iloc[di].reset_index(drop=True) if meta_docs is not None else None
    mq = meta_queries.iloc[qi].reset_index(drop=True) if meta_queries is not None else None
    return out, md, mq


# --------------------------------------------------------------------------- SciFact
def load_scifact(smoke: int | None = None) -> RetrievalDataset:
    root = download_beir("scifact")
    corpus = _read_jsonl(root / "corpus.jsonl")
    qrels = _read_qrels(root / "qrels" / "test.tsv")
    queries = _read_query_texts(root / "queries.jsonl", set(qrels))
    doc_ids = [str(r["_id"]) for r in corpus]
    doc_texts = [_doc_text(r) for r in corpus]
    qids = [q for q in queries if q in qrels]
    qtexts = [queries[q] for q in qids]
    notes = ["BEIR test split; doc text = title + '. ' + abstract; binary qrels."]
    if smoke:
        (doc_ids, doc_texts, qids, qtexts, qrels), _, _ = _smoke_subset(
            doc_ids, doc_texts, qids, qtexts, qrels, smoke, np.random.default_rng(SEED))
        notes.append(f"SMOKE subset: {len(doc_ids)} docs, {len(qids)} queries.")
    return RetrievalDataset(
        name="scifact", doc_ids=doc_ids, doc_texts=doc_texts, query_ids=qids, query_texts=qtexts,
        qrels={q: qrels[q] for q in qids}, gold_threshold=1.0, groups={q: q for q in qids},
        doc_meta=pd.DataFrame({"doc_id": doc_ids}), query_meta=pd.DataFrame({"query_id": qids}),
        universe_ids=None, notes=notes,
    )


# --------------------------------------------------------------------------- CQADupStack
def _prepare_cqadupstack(root: Path) -> Path:
    """One-time streaming conversion of the 12 forum corpora into a disk-backed store.

    Writes beir_raw/cqadupstack_prepared/{texts.bin, offsets.npy, doc_ids.txt, doc_forum.npy}. Reads one
    line at a time, so memory stays small regardless of corpus size.
    """
    out = BEIR_RAW / "cqadupstack_prepared"
    done = out / ".complete"
    if done.exists():
        return out
    out.mkdir(parents=True, exist_ok=True)
    forum_codes: list[int] = []

    def gen(id_file):
        for code, forum in enumerate(CQA_FORUMS):
            fdir = root / forum
            if not fdir.exists():
                raise RuntimeError(f"Missing forum folder {fdir}")
            with open(fdir / "corpus.jsonl", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    r = json.loads(line)
                    id_file.write(f"{forum}/{r['_id']}\n")
                    forum_codes.append(code)
                    yield _doc_text(r)

    print("Preparing CQADupStack text store (one time, streaming) ...", flush=True)
    with open(out / "doc_ids.txt", "w", encoding="utf-8", newline="\n") as id_file:
        n = _write_text_store(out, gen(id_file))
    np.save(out / "doc_forum.npy", np.asarray(forum_codes, dtype=np.int8))
    done.write_text(str(n), encoding="utf-8")
    print(f"  {n} posts stored", flush=True)
    return out


def _cqa_queries(root: Path, store: Path):
    """Test queries + qrels for all forums. Parsed once from the (large) queries.jsonl files, then cached
    in the prepared store as queries.json, so later loads take a second instead of minutes."""
    cache = store / "queries.json"
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf-8"))
        return d["qids"], d["qtexts"], d["q_forum"], d["qrels"]
    print("Caching CQADupStack test queries (one time) ...", flush=True)
    qids, qtexts, q_forum = [], [], []
    qrels: dict[str, dict[str, float]] = {}
    for forum in CQA_FORUMS:
        fdir = root / forum
        frel = _read_qrels(fdir / "qrels" / "test.tsv")
        fq = _read_query_texts(fdir / "queries.jsonl", set(frel))
        for q, rel in frel.items():
            if q not in fq:
                continue
            qid = f"{forum}/{q}"
            qids.append(qid)
            qtexts.append(fq[q])
            q_forum.append(forum)
            qrels[qid] = {f"{forum}/{d}": s for d, s in rel.items()}
    tmp = cache.with_name(cache.name + ".tmp")
    tmp.write_text(json.dumps({"qids": qids, "qtexts": qtexts, "q_forum": q_forum, "qrels": qrels}),
                   encoding="utf-8")
    tmp.replace(cache)
    return qids, qtexts, q_forum, qrels


def load_cqadupstack(smoke: int | None = None) -> RetrievalDataset:
    """12 forums merged into one corpus. Ids are prefixed '<forum>/' so they cannot collide.

    Memory-light: post texts stay on disk (LazyTexts) and are read only when needed (embedding shards,
    smoke subsets). Note (preregistration v2 §7): every qrel links a query to a post in its own forum, so the
    query's true forum is an oracle-like filter. Route queries with a predicted forum in filtering experiments.
    """
    root = download_beir("cqadupstack")
    store = _prepare_cqadupstack(root)
    with open(store / "doc_ids.txt", encoding="utf-8") as f:
        doc_ids = f.read().splitlines()
    codes = np.load(store / "doc_forum.npy")
    doc_texts = LazyTexts(store / "texts.bin", store / "offsets.npy")
    if len(doc_texts) != len(doc_ids) or len(codes) != len(doc_ids):
        raise RuntimeError(f"Inconsistent CQADupStack store in {store}; delete that folder and rerun")
    qids, qtexts, q_forum, qrels = _cqa_queries(root, store)
    forum_cat = pd.Categorical.from_codes(codes.astype(int), categories=list(CQA_FORUMS))
    doc_meta = pd.DataFrame({"doc_id": doc_ids, "forum": forum_cat})
    query_meta = pd.DataFrame({"query_id": qids, "forum": q_forum})
    notes = ["BEIR CQADupStack, 12 forums merged; doc text = title + '. ' + body; binary qrels.",
             "Relevant posts are always in the query's forum (true-forum filter is oracle-like).",
             "BEIR ignore-identical-ids rule applied as a safeguard (0 query ids occur as doc ids in this release).",
             "Doc texts are disk-backed (LazyTexts) to fit in 8 GB RAM."]
    if smoke:
        (doc_ids, doc_texts, qids, qtexts, qrels), doc_meta, query_meta = _smoke_subset(
            doc_ids, doc_texts, qids, qtexts, qrels, smoke, np.random.default_rng(SEED), doc_meta, query_meta)
        doc_meta["forum"] = doc_meta["forum"].astype(str)
        notes.append(f"SMOKE subset: {len(doc_ids)} docs, {len(qids)} queries.")
    return RetrievalDataset(
        name="cqadupstack", doc_ids=doc_ids, doc_texts=doc_texts, query_ids=qids, query_texts=qtexts,
        qrels=qrels, gold_threshold=1.0, groups={q: q for q in qids},
        doc_meta=doc_meta, query_meta=query_meta, universe_ids=None, notes=notes,
        exclude_identical_ids=True,
    )


# --------------------------------------------------------------------------- arXiv (Phase 5)
def load_arxiv(*_, **__) -> RetrievalDataset:
    raise NotImplementedError(
        "arXiv (Iff et al. 2025, SPCL/arxiv-for-fanns-*) is built in Phase 5. Check first whether the release "
        "includes text and queries or only stella embeddings."
    )


# --------------------------------------------------------------------------- registry
def load(name: str, smoke: int | None = None) -> RetrievalDataset:
    """name: 'climretrieve/R' | 'climretrieve/G_annotated' | 'climretrieve/G_full' | 'scifact' | 'cqadupstack'."""
    if name.startswith("climretrieve"):
        setting = name.split("/", 1)[1] if "/" in name else "R"
        return load_climretrieve(setting)  # small; smoke ignored
    if name == "scifact":
        return load_scifact(smoke)
    if name == "cqadupstack":
        return load_cqadupstack(smoke)
    if name == "arxiv":
        return load_arxiv()
    raise ValueError(f"unknown dataset {name}")


ALL_PHASE1 = ("climretrieve/R", "climretrieve/G_annotated", "climretrieve/G_full", "scifact", "cqadupstack")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("export-climretrieve")
    d = sub.add_parser("download")
    d.add_argument("names", nargs="+")
    s = sub.add_parser("summary")
    s.add_argument("--smoke", type=int, default=None)
    s.add_argument("--datasets", nargs="*", default=list(ALL_PHASE1))
    a = ap.parse_args(argv)
    if a.cmd == "export-climretrieve":
        for p in export_climretrieve():
            print("wrote", p)
    elif a.cmd == "download":
        for n in a.names:
            print("ready:", download_beir(n))
    elif a.cmd == "summary":
        for n in a.datasets:
            print(json.dumps(load(n, a.smoke).summary(), indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
