"""Phase 4B report + acceptance checks (soft topic signals on top of the Phase 2 rankers).

Reads data/cache/phase4b/*.json and writes results/PHASE4B_REPORT.md, results/phase4b_results.json and
results/phase4b_checks.txt (suffix _smoke for smoke runs). Exit code 1 on any FAIL.

  python src/phase4b_report.py [--smoke]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from config import RESULTS
from phase4b_soft import DATASETS, OUT, PRIMARY_VARIANTS, SECONDARY_VARIANTS

EXPECT_UNITS = {"climretrieve/R": 123, "climretrieve/G_annotated": 16, "scifact": 300, "cqadupstack": 13145}
NAMES = {"climretrieve/R": "ClimRetrieve R (per report)", "climretrieve/G_annotated": "ClimRetrieve G_annotated",
         "scifact": "SciFact", "cqadupstack": "CQADupStack"}
LABEL = {"cr50": "capped R@50", "ndcg10": "nDCG@10"}
VAR = {"hyb_topic_desc": "hybrid + topic bonus (described topics)", "hyb_topic_km": "hybrid + topic bonus (k-means)",
       "hyb_centroid": "hybrid + feedback-centroid bonus (no topics; control)",
       "dense_soft_route": "dense + soft topic routing (kit soft_route)",
       "dense_centroid": "dense + feedback-centroid bonus (kit centroid_soft)"}
KIT_R = {"dense_soft_route": (0.818, 0.028), "dense_centroid": (0.793, 0.004)}   # kit README, per_doc setting


class Checks:
    def __init__(self):
        self.lines, self.n_fail = [], 0

    def add(self, status, name, detail=""):
        self.lines.append(f"{status:5s} {name}" + (f": {detail}" if detail else ""))
        self.n_fail += status == "FAIL"

    def ok(self, cond, name, detail="", warn=False):
        self.add("PASS" if cond else ("WARN" if warn else "FAIL"), name, detail)


def _p(x):
    return "–" if x is None else ("<0.001" if x < 0.001 else f"{x:.3f}")


def _params(p):
    return ", ".join(f"{k}={v}" for k, v in p.items())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, nargs="?", const=1000, default=None)
    a = ap.parse_args(argv)
    suf = "_smoke" if a.smoke else ""
    ck = Checks()
    ck.add("INFO", "run", f"{datetime.now(timezone.utc).isoformat()} | smoke={a.smoke}")
    md = ["# Phase 4B report: topics as a soft signal (RQ1)", "",
          f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from `results/phase4b_results{suf}.json`. "
          "Protocol: `results/phase4b_protocol.md`. Soft filters from the hybrid-filters kit add a topic (or feedback) "
          "bonus to the score and remove nothing. Settings are chosen on each tune fold and scored on the held-out "
          "fold. Primary family: bonuses on top of the Phase 2 hybrid ranker (grids include a = 0, so tuning can keep "
          "plain hybrid); secondary: the kit's bonuses on the dense ranker. Paired cluster bootstrap, Holm within each "
          "family per dataset.", ""]
    if a.smoke:
        md += ["**SMOKE RUN: numbers are not results.**", ""]
    res = {}
    summary_rows = []
    for name in DATASETS:
        path = OUT / f"{name.replace('/', '__')}{suf}.json"
        r = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        ck.ok(r is not None, f"{name} result present", f"{r['n_units']} units, {r['seconds']}s" if r else "missing")
        if r is None:
            continue
        res[name] = r
        pm = r["primary"]
        if a.smoke:
            ck.add("INFO", f"{name} unit count (smoke)", str(r["n_units"]))
        else:
            ck.ok(r["n_units"] == EXPECT_UNITS[name], f"{name} unit count", str(r["n_units"]))
        for base in ("hybrid", "dense"):
            ck.ok(abs(r[f"{base}_heldout"] - r["phase2_heldout"][base]) < 1e-9,
                  f"{name} base {base} = Phase 2 held-out {base}",
                  f"{r[f'{base}_heldout']:.4f} vs {r['phase2_heldout'][base]:.4f}")
        if name == "climretrieve/R" and not a.smoke:
            for v, (val, dif) in KIT_R.items():
                x = r["variants"][v]
                ck.ok(abs(x["heldout"] - val) < 0.0006 and abs(x["diff"]["mean_diff"] - dif) < 0.0006,
                      f"{name} {v} reproduces the kit's published result",
                      f"{x['heldout']:.3f} ({x['diff']['mean_diff']:+.3f}) vs kit {val:.3f} ({dif:+.3f})")
        md += [f"## {NAMES[name]}", "",
               f"{r['n_units']} units ({r['n_groups']} bootstrap clusters), {r['n_docs']:,} documents"
               + (f", pooled top-{r['pool']} candidates" if r["pooled"] else "") + f". Topics: {r['topics']['desc']}; "
               f"{r['topics']['km']}. Held-out {LABEL[pm]}: hybrid **{r['hybrid_heldout']:.3f}**, dense "
               f"{r['dense_heldout']:.3f}.", "",
               f"| Variant | Base | {LABEL[pm]} | Change vs base [95% CI] | p Holm | Units better / same / worse | "
               "Chosen (fold 0 / fold 1) | Best setting in hindsight |", "|---|---|---|---|---|---|---|---|"]
        for v in PRIMARY_VARIANTS + SECONDARY_VARIANTS:
            x = r["variants"][v]
            d = x["diff"]
            ch = " / ".join(_params(c["params"]) for c in x["chosen"].values())
            md.append(f"| {VAR[v]} | {x['base']} {x['base_heldout']:.3f} | **{x['heldout']:.3f}** | "
                      f"{d['mean_diff']:+.4f} [{d['ci95_low']:+.4f}, {d['ci95_high']:+.4f}] | {_p(d.get('p_holm'))} | "
                      f"{x['units_better']} / {x['units_same']} / {x['units_worse']} | {ch} | "
                      f"{_params(x['hindsight_best']['params'])} → {x['hindsight_best']['mean']:.3f} |")
            summary_rows.append((name, v, x, d))
        md.append("")
    if summary_rows:
        md += ["## Summary across datasets", "",
               "| Dataset | Variant | Change vs base [95% CI] | Significant (Holm < 0.05, CI above 0) |",
               "|---|---|---|---|"]
        for name, v, x, d in summary_rows:
            sig = d.get("p_holm") is not None and d["p_holm"] < 0.05 and d["ci95_low"] > 0
            md.append(f"| {NAMES[name]} | {VAR[v]} | {d['mean_diff']:+.4f} [{d['ci95_low']:+.4f}, {d['ci95_high']:+.4f}] | "
                      f"{'yes' if sig else 'no'} |")
        md += ["", "Best setting in hindsight = the single setting with the highest held-out mean over all units; it is "
               "chosen with the test units and is only an optimistic upper bound, not a result.", ""]
    out = {"generated": datetime.now(timezone.utc).isoformat(), "smoke": a.smoke, "datasets": res}
    (RESULTS / f"phase4b_results{suf}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    (RESULTS / f"PHASE4B_REPORT{suf}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    ck.add("INFO", "result", f"{ck.n_fail} FAIL")
    (RESULTS / f"phase4b_checks{suf}.txt").write_text("\n".join(ck.lines) + "\n", encoding="utf-8")
    print("\n".join(ck.lines))
    print(f"wrote results/phase4b_results{suf}.json, PHASE4B_REPORT{suf}.md, phase4b_checks{suf}.txt")
    return 1 if ck.n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
