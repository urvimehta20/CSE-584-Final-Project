"""Phase 2 report + acceptance checks.

Reads data/cache/phase2/<dataset>.json and writes
  results/phase2_results.json   all numbers
  results/PHASE2_REPORT.md      tables generated from those numbers
  results/phase2_checks.txt     PASS / WARN / FAIL lines (exit code 1 on any FAIL)

  python src/phase2_report.py [--smoke N]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

import numpy as np

from config import RESULTS
from phase2_baselines import ALL, BM25_GRID, HYBRID_GRID, METHODS, METRICS, OUT, REFERENCES, RRF_GRID

TOL = 0.0015
EXPECT_DENSE = {"climretrieve/R": 0.790, "climretrieve/G_annotated": 0.238, "climretrieve/G_full": 0.103}
EXPECT_LEGACY = {
    "climretrieve/R": {"dense": 0.790, "bm25_fv2": 0.749, "rrf_fv2": 0.817, "hybrid_lex_fv2": 0.845},
    "climretrieve/G_full": {"dense": 0.103, "bm25_fv2": 0.158, "rrf_fv2": 0.153, "hybrid_lex_fv2": 0.146},
}
EXPECT_UNITS = {"scifact": 300, "cqadupstack": 13145, "climretrieve/G_annotated": 16, "climretrieve/G_full": 16}
NAMES = {"climretrieve/R": "ClimRetrieve R (per report)", "climretrieve/G_annotated": "ClimRetrieve G_annotated (main corpus-wide)",
         "climretrieve/G_full": "ClimRetrieve G_full (secondary)", "scifact": "SciFact", "cqadupstack": "CQADupStack (12 forums merged)"}
LABEL = {"cr50": "capped R@50", "r10": "R@10", "r50": "R@50", "ndcg10": "nDCG@10", "mrr10": "MRR@10"}


class Checks:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.n_fail = 0

    def add(self, status: str, name: str, detail: str = "") -> None:
        self.n_fail += status == "FAIL"
        line = f"{status:<4}  {name}" + (f": {detail}" if detail else "")
        print(line)
        self.lines.append(line)

    def check(self, ok: bool, name: str, detail: str = "", warn: bool = False) -> None:
        self.add("PASS" if ok else ("WARN" if warn else "FAIL"), name, detail)


def _f(x: float) -> str:
    return f"{x:.3f}"


def _edge(value, grid) -> bool:
    return value in (grid[0], grid[-1])


def build(smoke: int | None) -> int:
    suf = "_smoke" if smoke else ""
    ck = Checks()
    ck.add("INFO", "run", f"{datetime.now(timezone.utc).isoformat()} | smoke={smoke}")
    res = {}
    for name in ALL:
        p = OUT / (name.replace("/", "__") + suf + ".json")
        if not p.exists():
            ck.add("FAIL", f"{name} result present", f"missing {p.name}")
            continue
        res[name] = json.loads(p.read_text(encoding="utf-8"))
        ck.add("PASS", f"{name} result present", f"{res[name]['n_units']} units, {res[name]['seconds']}s")

    for name, r in res.items():
        h = r["heldout"]
        ok = all(m in h for m in METHODS + REFERENCES) and all(
            0.0 <= h[m][met] <= 1.0 for m in h for met in METRICS)
        ck.check(ok, f"{name} all methods have metrics in [0, 1]")
        ck.check(all(r["runs_consistent"].values()), f"{name} saved rankings reproduce held-out metrics",
                 json.dumps(r["runs_consistent"]))
        an = r.get("bm25_index", {}).get("analyzer", "")
        ck.check("stem=snowball-english" in an, f"{name} BM25 uses Snowball stemming (protocol)",
                 an or "analyzer missing" + ("" if "stem=snowball-english" in an else
                                             " -> run: python -m pip install snowballstemmer, then rerun with --force"))
        for f in r["folds"]:
            c = f["chosen"]
            okg = (c["bm25"]["k1"], c["bm25"]["b"]) in BM25_GRID and c["hybrid_w"] in HYBRID_GRID \
                and c["rrf_k"] in RRF_GRID
            ck.check(okg, f"{name} fold {f['fold_id']} choices inside grids", json.dumps(c))
        if name in EXPECT_DENSE:
            v = h["dense"]["cr50"]
            ck.check(abs(v - EXPECT_DENSE[name]) <= TOL, f"{name} dense regression (capped R@50)",
                     f"{v:.4f} (expected {EXPECT_DENSE[name]:.3f})")
        if name in EXPECT_LEGACY and "legacy_fv2" in r:
            for m, e in EXPECT_LEGACY[name].items():
                v = r["legacy_fv2"][m]
                ck.check(abs(v - e) <= TOL, f"{name} legacy filter-v2 {m}", f"{v:.4f} (expected {e:.3f})")
        if not smoke and name in EXPECT_UNITS:
            ck.check(r["n_units"] == EXPECT_UNITS[name], f"{name} unit count", str(r["n_units"]))
        if "beir_sanity" in r:
            for m, s in r["beir_sanity"]["methods"].items():
                ck.check(abs(s["diff"]) <= 0.05, f"{name} BEIR sanity {m} nDCG@10",
                         f"ours {s['ours_ndcg10']:.3f} vs published {s['published_ndcg10']:.3f} ({s['source']})",
                         warn=True)
        ck.add("INFO", f"{name} best unfiltered ranker", r["best_unfiltered"])

    # ---------------------------------------------------------------- markdown
    md = ["# Phase 2 report: strong unfiltered baselines", "",
          f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from `results/phase2_results{suf}.json`"
          + (f" (**SMOKE run, {smoke} docs per BEIR dataset: not for reporting**)" if smoke else "") + ".",
          "Protocol: `results/phase2_protocol.md`. All numbers are pooled held-out results of the 2-fold cross-fit.", ""]
    md += ["## Best unfiltered ranker per dataset (used by Phase 3)", "",
           "| Dataset | Primary | dense | bm25 | hybrid | rrf | Best |", "|---|---|---|---|---|---|---|"]
    for name, r in res.items():
        h, pm = r["heldout"], r["primary"]
        md.append(f"| {NAMES[name]} | {LABEL[pm]} | " + " | ".join(_f(h[m][pm]) for m in METHODS)
                  + f" | **{r['best_unfiltered']}** |")
    md.append("")
    notes = []
    for name, r in res.items():
        h, pm = r["heldout"], r["primary"]
        md += [f"## {NAMES[name]}", "",
               f"{r['n_units']} units ({r['n_groups']} bootstrap clusters), {r['n_docs']} documents"
               + (f", fusion over dense/BM25 top-{r['pool']} pool" if r["pooled"] else ", fusion over the whole universe")
               + f". Primary: {LABEL[pm]}.", "",
               "| Method | " + " | ".join(LABEL[m] for m in METRICS) + " |",
               "|---|" + "---|" * len(METRICS)]
        for m in METHODS + REFERENCES:
            md.append(f"| {m} | " + " | ".join(("**" + _f(h[m][x]) + "**") if x == pm else _f(h[m][x])
                                                for x in METRICS) + " |")
        md += ["", "Chosen on each tune fold:", "", "| Fold | BM25 (k1, b) | hybrid w | rrf k |", "|---|---|---|---|"]
        for f in r["folds"]:
            c = f["chosen"]
            md.append(f"| {f['fold_id']} | ({c['bm25']['k1']}, {c['bm25']['b']}) | {c['hybrid_w']} | {c['rrf_k']} |")
            for key, grid, val in (("hybrid w", HYBRID_GRID, c["hybrid_w"]), ("rrf k", RRF_GRID, c["rrf_k"])):
                if _edge(val, grid):
                    notes.append(f"{NAMES[name]}, fold {f['fold_id']}: {key} = {val} is at the edge of its grid.")
        md += ["", f"Paired differences in {LABEL[pm]} (95% cluster-bootstrap CI; Holm-corrected p):", "",
               "| Comparison | Mean diff | 95% CI | p (Holm) |", "|---|---|---|---|"]
        for c in r["comparisons"]:
            md.append(f"| {c['b']} − {c['a']} | {c['mean_diff']:+.3f} | [{c['ci95_low']:+.3f}, {c['ci95_high']:+.3f}] "
                      f"| {'<0.001' if c['p_holm'] < 0.001 else format(c['p_holm'], '.3f')} |")
        if "legacy_fv2" in r:
            lg = r["legacy_fv2"]
            md += ["", "Legacy filter-v2 harness (its own BM25 with a ClimRetrieve stoplist; capped R@50), for continuity "
                   "with earlier reports:", "", "| dense | bm25_fv2 | rrf_fv2 | hybrid_lex_fv2 |", "|---|---|---|---|",
                   "| " + " | ".join(_f(lg[m]) for m in ("dense", "bm25_fv2", "rrf_fv2", "hybrid_lex_fv2")) + " |"]
        if "beir_sanity" in r:
            s = r["beir_sanity"]
            md += ["", f"BEIR sanity check, untuned, {s['setting']} (nDCG@10):", "",
                   "| Method | Ours | Published | Difference | Source |", "|---|---|---|---|---|"]
            for m, v in s["methods"].items():
                md.append(f"| {m} | {_f(v['ours_ndcg10'])} | {_f(v['published_ndcg10'])} | {v['diff']:+.3f} | {v['source']} |")
        md.append("")
    if notes:
        md += ["## Notes", ""] + [f"- {n}" for n in notes] + [
            "- Grid edges are reported, not acted on: changing a grid after seeing results would tune it to the data.", ""]

    combined = {"generated": datetime.now(timezone.utc).isoformat(), "smoke": smoke, "datasets": res}
    (RESULTS / f"phase2_results{suf}.json").write_text(json.dumps(combined, indent=2), encoding="utf-8")
    (RESULTS / f"PHASE2_REPORT{suf}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    ck.add("INFO", "result", f"{ck.n_fail} FAIL")
    (RESULTS / f"phase2_checks{suf}.txt").write_text("\n".join(ck.lines) + "\n", encoding="utf-8")
    print(f"wrote results/phase2_results{suf}.json, PHASE2_REPORT{suf}.md, phase2_checks{suf}.txt")
    return 1 if ck.n_fail else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, default=None)
    a = ap.parse_args(argv)
    return build(a.smoke)


if __name__ == "__main__":
    np.seterr(all="ignore")
    sys.exit(main(sys.argv[1:]))
