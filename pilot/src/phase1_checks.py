"""Phase 1 acceptance checks. Writes results/phase1_checks.txt and results/phase1_summary.json.

  python src/phase1_checks.py                 # full
  python src/phase1_checks.py --smoke 1000    # BEIR datasets on small subsets
  python src/phase1_checks.py --skip-beir     # ClimRetrieve only
  python src/phase1_checks.py --verify-import # also re-embed a sample to confirm imported ClimRetrieve embeddings

Exit code 0 if no FAIL.
"""
from __future__ import annotations

import argparse
import gc
import json
import platform
import sys
import time
from datetime import datetime, timezone

import numpy as np

from config import RESULTS
from data_beir import CQA_FORUMS, load
from embed_cache import embed_dataset, verify_import
from followup_common import capped_recall

EXPECTED = {  # from REPORT.md / today's reproduction (capped Recall@50, core questions, dense bge-small)
    "A_R": 0.790,
    "A_G_full": 0.103,
    "A_G_annotated": 0.238,
    "B_leaf_minus_A_R": -0.028,
}
TOL = 0.0015  # rounding tolerance on 3-decimal reported values


class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.n_fail = 0

    def add(self, status: str, name: str, detail: str = "") -> None:
        if status == "FAIL":
            self.n_fail += 1
        line = f"{status:<4}  {name}" + (f": {detail}" if detail else "")
        print(line, flush=True)
        self.lines.append(line)

    def check(self, ok: bool, name: str, detail: str = "", warn_only: bool = False) -> None:
        self.add("PASS" if ok else ("WARN" if warn_only else "FAIL"), name, detail)


# --------------------------------------------------------------------------- generic structure checks
def structure_checks(rep: Report, ds, emb: dict | None) -> None:
    n = ds.name
    missing = sum(1 for q in ds.query_ids for d in ds.qrels.get(q, {}) if d not in ds.doc_pos)
    rep.check(missing == 0, f"{n} qrel doc ids exist in corpus", f"{missing} missing")
    empty = sum(1 for t in ds.doc_texts if not t.strip())
    rep.check(empty == 0, f"{n} no empty doc texts", f"{empty} empty", warn_only=not n.startswith("climretrieve"))
    rep.check(len(set(ds.doc_ids)) == len(ds.doc_ids), f"{n} doc ids unique")
    rep.check(len(set(ds.query_ids)) == len(ds.query_ids), f"{n} query ids unique")
    el = ds.eligible_queries()
    rep.check(len(el) > 0, f"{n} has eligible queries", f"{len(el)} of {len(ds.query_ids)}")
    if emb is not None:
        ok = emb["docs"].shape[0] == len(ds.doc_ids) and emb["queries"].shape[0] == len(ds.query_ids)
        rep.check(ok, f"{n} embedding rows match", f"docs {emb['docs'].shape}, queries {emb['queries'].shape}")
        norms = np.linalg.norm(emb["docs"][: min(2000, len(ds.doc_ids))], axis=1)
        rep.check(bool(np.allclose(norms, 1.0, atol=1e-3)), f"{n} doc embeddings L2-normalized")


# --------------------------------------------------------------------------- ClimRetrieve
def dense_capped_r50(ds, emb, query_ids) -> list[float]:
    out = []
    for q in query_ids:
        uni = ds.universe(q)
        s = emb["docs"][uni] @ emb["queries"][ds.query_pos[q]]
        ranked = uni[np.argsort(-s, kind="stable")]
        v = capped_recall(ds.gold_idx(q), ranked, 50)
        if v is not None:
            out.append(v)
    return out


def climretrieve_checks(rep: Report, summary: dict) -> None:
    R = load("climretrieve/R")
    Ga = load("climretrieve/G_annotated")
    Gf = load("climretrieve/G_full")
    embs = {}
    for ds in (R, Ga, Gf):
        embs[ds.name] = embed_dataset(ds, "bge-small", allow_compute=False)
        structure_checks(rep, ds, embs[ds.name])
        summary[ds.name] = ds.summary()

    rep.check(len(R.doc_ids) == 8464, "climretrieve 8,464 chunks", str(len(R.doc_ids)))
    n_rep = R.doc_meta["report"].nunique()
    rep.check(n_rep == 32, "climretrieve 32 reports", str(n_rep))
    core_q = Ga.query_meta.loc[Ga.query_meta["set_type"] == "core", "query_id"].tolist()
    rep.check(len(core_q) == 16, "climretrieve 16 core questions", str(len(core_q)))
    in_uni = all(np.isin(R.gold_idx(q), R.universe(q)).all() for q in R.eligible_queries())
    rep.check(in_uni, "climretrieve R gold always inside its report universe")

    # Regression: dense A through the new loader + cache
    r_core = [q for q in R.eligible_queries() if R.query_meta.set_index("query_id").at[q, "set_type"] == "core"]
    a_r = float(np.mean(dense_capped_r50(R, embs[R.name], r_core)))
    g_core_f = [q for q in core_q if Gf.gold_idx(q).size]
    a_gf = float(np.mean(dense_capped_r50(Gf, embs[Gf.name], g_core_f)))
    a_ga = float(np.mean(dense_capped_r50(Ga, embs[Ga.name], g_core_f)))
    summary["regression"] = {"A_R": a_r, "A_G_full": a_gf, "A_G_annotated": a_ga,
                             "n_R_core_queries": len(r_core), "n_G_core_questions": len(g_core_f)}
    for key, val in (("A_R", a_r), ("A_G_full", a_gf), ("A_G_annotated", a_ga)):
        rep.check(abs(val - EXPECTED[key]) <= TOL, f"regression {key} capped R@50",
                  f"{val:.4f} (expected {EXPECTED[key]:.3f})")


def harness_check(rep: Report, summary: dict) -> None:
    """Existing filter-v2 harness still reproduces B_leaf - A = -0.028 in setting R."""
    import fv2
    from followup_common import core_folds
    folds = core_folds(fv2.D["queries"])["folds"]
    fn, grid = fv2.VARIANTS["B_leaf"]
    a_rows, b_rows = [], []
    for f in folds:
        p, _ = fv2.tune(fn, grid, fv2._units_r(fv2.D, f["tune"]))
        test = fv2._units_r(fv2.D, f["test"])
        b_rows += fv2.score_units(fn, p, test)
        a_rows += fv2.score_units(fv2.v_A, {}, test)
    d = float(np.mean([b["cr50"] - a["cr50"] for a, b in zip(a_rows, b_rows)]))
    summary["regression"]["B_leaf_minus_A_R"] = d
    rep.check(abs(d - EXPECTED["B_leaf_minus_A_R"]) <= TOL, "harness B_leaf - A (R) capped R@50",
              f"{d:+.4f} (expected {EXPECTED['B_leaf_minus_A_R']:+.3f})")


# --------------------------------------------------------------------------- BEIR datasets
def beir_checks(rep: Report, summary: dict, smoke: int | None, compute: bool) -> None:
    for name in ("scifact", "cqadupstack"):
        try:
            t0 = time.time()
            ds = load(name, smoke)
            rep.add("PASS", f"{name} loaded", f"{len(ds.doc_ids)} docs, {len(ds.query_ids)} queries, "
                                              f"{time.time() - t0:.1f}s")
        except Exception as exc:  # noqa: BLE001
            rep.add("FAIL", f"{name} loaded", f"{type(exc).__name__}: {exc}")
            continue
        emb = None
        try:
            emb = embed_dataset(ds, "bge-small", allow_compute=compute)
        except Exception as exc:  # noqa: BLE001
            rep.add("FAIL", f"{name} embeddings", f"{type(exc).__name__}: {exc}")
        structure_checks(rep, ds, emb)
        summary[name] = ds.summary()
        rep.add("INFO", f"{name} query ids that also occur as doc ids",
                f"{ds.n_identical_ids()} (excluded from rankings: {ds.exclude_identical_ids})")
        if name == "scifact" and not smoke:
            rep.check(len(ds.query_ids) == 300, "scifact 300 test queries", str(len(ds.query_ids)))
            rep.check(len(ds.doc_ids) == 5183, "scifact 5,183 docs", str(len(ds.doc_ids)))
        if name == "cqadupstack":
            forums = sorted(ds.doc_meta["forum"].unique())
            rep.check(smoke is not None or forums == sorted(CQA_FORUMS), "cqadupstack 12 forums merged",
                      f"{len(forums)} forums")
            dforum = dict(zip(ds.doc_meta["doc_id"], ds.doc_meta["forum"]))
            qforum = dict(zip(ds.query_meta["query_id"], ds.query_meta["forum"]))
            pairs = [(q, d) for q in ds.query_ids for d, r in ds.qrels[q].items() if r > 0 and d in dforum]
            same = float(np.mean([dforum[d] == qforum[q] for q, d in pairs])) if pairs else float("nan")
            summary["cqadupstack_same_forum_share"] = same
            rep.add("INFO", "cqadupstack share of relevant posts in the query's forum",
                    f"{same:.3f} (expected 1.000 by construction; true-forum filter is oracle-like, prereg v2 §7)")
        if emb is not None:
            qs = ds.eligible_queries()
            if len(qs) > 2000:  # sanity value only: a fixed random sample keeps it fast on a laptop
                rng = np.random.default_rng(0)
                qs = [qs[i] for i in sorted(rng.choice(len(qs), size=2000, replace=False))]
            r10 = []
            qi = np.array([ds.query_pos[q] for q in qs], dtype=int)
            for start in range(0, len(qs), 64):  # batched: CQADupStack has ~10^5 docs
                block = emb["queries"][qi[start:start + 64]] @ emb["docs"].T
                for r_i, q in enumerate(qs[start:start + 64]):  # BEIR: never retrieve the query itself
                    x = ds.excluded_idx(q)
                    if x is not None:
                        block[r_i, x] = -np.inf
                top = np.argpartition(-block, 10, axis=1)[:, :10] if block.shape[1] > 10 else \
                    np.argsort(-block, axis=1)
                for row, q in zip(top, qs[start:start + 64]):
                    g = ds.gold_idx(q)
                    r10.append(len(np.intersect1d(row, g)) / len(g))
            summary.setdefault("dense_recall@10_sanity", {})[name] = float(np.mean(r10))
            rep.add("INFO", f"{name} dense bge-small Recall@10 (sanity only; Phase 2 validates properly)",
                    f"{np.mean(r10):.3f} over {len(qs)} queries")
        del ds, emb
        gc.collect()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, default=None)
    ap.add_argument("--skip-beir", action="store_true")
    ap.add_argument("--skip-harness", action="store_true")
    ap.add_argument("--no-compute", action="store_true", help="fail instead of embedding missing caches")
    ap.add_argument("--verify-import", action="store_true")
    a = ap.parse_args(argv)
    rep, summary = Report(), {}
    rep.add("INFO", "run", f"{datetime.now(timezone.utc).isoformat()} | python {platform.python_version()} | "
                           f"{platform.platform()} | smoke={a.smoke}")
    climretrieve_checks(rep, summary)
    if not a.skip_harness:
        harness_check(rep, summary)
    if a.verify_import:
        try:
            v = verify_import()
            summary["verify_import"] = v
            m = min(v["docs"]["min_cos"], v["queries"]["min_cos"])
            # > 0.999: identical up to float noise; 0.99-0.999: different torch/device, usable; < 0.99: mismatch
            rep.add("PASS" if m > 0.999 else ("WARN" if m > 0.99 else "FAIL"),
                    "imported ClimRetrieve embeddings match fresh bge-small", json.dumps(v))
        except Exception as exc:  # noqa: BLE001
            rep.add("WARN", "verify-import skipped", f"{type(exc).__name__}: {exc}")
        import embed_cache
        embed_cache._MODEL_CACHE.clear()  # release the model before loading the BEIR datasets
        gc.collect()
    if not a.skip_beir:
        beir_checks(rep, summary, a.smoke, compute=not a.no_compute)
    else:
        rep.add("SKIP", "BEIR datasets", "--skip-beir")
    rep.add("INFO", "result", f"{rep.n_fail} FAIL")
    suffix = "_smoke" if a.smoke else ""
    (RESULTS / f"phase1_checks{suffix}.txt").write_text("\n".join(rep.lines) + "\n", encoding="utf-8")
    (RESULTS / f"phase1_summary{suffix}.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print(f"wrote results/phase1_checks{suffix}.txt and results/phase1_summary{suffix}.json")
    return 1 if rep.n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
