"""Phase 3 report + acceptance checks.

Reads data/cache/phase3/<dataset>.json and writes
  results/phase3_results.json   all numbers
  results/PHASE3_REPORT.md      tables generated from those numbers
  results/phase3_curves.csv     primary measure vs achieved selectivity (for plots)
  results/phase3_checks.txt     PASS / WARN / FAIL lines (exit code 1 on any FAIL)

  python src/phase3_report.py [--smoke N]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone

from config import RESULTS
from phase3_filters import DATASETS, MATCHED, METRICS, OUT, TUNED, VIABILITY

TOL = 0.0015
EXPECT_UNITS = {"climretrieve/R": 123, "climretrieve/G_annotated": 16, "climretrieve/G_full": 16, "scifact": 300}
NAMES = {"climretrieve/R": "ClimRetrieve R (per report)", "climretrieve/G_annotated": "ClimRetrieve G_annotated (main corpus-wide)",
         "climretrieve/G_full": "ClimRetrieve G_full (secondary)", "scifact": "SciFact"}
LABEL = {"cr50": "capped R@50", "ndcg10": "nDCG@10"}
METH = {"tax_leaf": "taxonomy, leaves", "tax_pillar": "taxonomy, top level", "km_flat": "k-means, flat",
        "km_hier_leaf": "k-means, hierarchical leaves", "km_hier_top": "k-means, hierarchical top",
        "tax_tuned_leaf": "taxonomy top-λ leaves (tuned τ, λ)", "tax_tuned_pillar": "taxonomy top-λ top level (tuned τ, λ)"}


class Checks:
    def __init__(self):
        self.lines, self.n_fail = [], 0

    def add(self, status, name, detail=""):
        self.n_fail += status == "FAIL"
        line = f"{status:<4}  {name}" + (f": {detail}" if detail else "")
        print(line)
        self.lines.append(line)

    def check(self, ok, name, detail="", warn=False):
        self.add("PASS" if ok else ("WARN" if warn else "FAIL"), name, detail)


def _p(x):
    return "<0.001" if x < 0.001 else f"{x:.3f}"


def build(smoke):
    suf = "_smoke" if smoke else ""
    ck = Checks()
    ck.add("INFO", "run", f"{datetime.now(timezone.utc).isoformat()} | smoke={smoke}")
    res = {}
    for name in DATASETS:
        path = OUT / (name.replace("/", "__") + suf + ".json")
        if not path.exists():
            ck.add("FAIL", f"{name} result present", f"missing {path.name}")
            continue
        res[name] = json.loads(path.read_text(encoding="utf-8"))
        ck.add("PASS", f"{name} result present", f"{res[name]['n_units']} units, {res[name]['seconds']}s")

    for name, r in res.items():
        pm = r["primary"]
        if r.get("phase2_pooled"):
            ck.add("INFO", f"{name} unfiltered vs Phase 2 not comparable",
                   "Phase 2 used pooled fusion here (smoke subset); Phase 3 always ranks the whole universe")
        else:
            same = all(abs(r["unfiltered"][m] - r["phase2_hybrid_heldout"][m]) < 1e-9 for m in METRICS)
            ck.check(same, f"{name} unfiltered = Phase 2 held-out hybrid (same ranker)",
                     f"{r['unfiltered'][pm]:.4f} vs {r['phase2_hybrid_heldout'][pm]:.4f}")
        bad_orc = [f"{m}@{lev}" for m in MATCHED for lev, row in r["summary"][m + "@oracle"].items()
                   if row[pm] < r["unfiltered"][pm] - 1e-9]
        ck.check(not bad_orc, f"{name} oracle filter never below unfiltered", ", ".join(bad_orc) or "ok")
        bad_sel = [f"{m}@{lev}" for m in MATCHED for lev, row in r["summary"][m].items()
                   if row["selectivity"] < float(lev) - 1e-9]
        ck.check(not bad_sel, f"{name} matched filters reach their target selectivity", ", ".join(bad_sel) or "ok")
        t = r["topics"]
        dk = max(abs(t["km_flat"]["mean_leaves_per_doc"] - t["taxonomy"]["mean_leaves_per_doc"]),
                 abs(t["km_hier"]["mean_leaves_per_doc"] - t["taxonomy"]["mean_leaves_per_doc"]))
        ck.check(dk <= 0.05, f"{name} k-means memberships calibrated to the taxonomy",
                 f"taxonomy {t['taxonomy']['mean_leaves_per_doc']:.2f}, flat {t['km_flat']['mean_leaves_per_doc']:.2f}, "
                 f"hier {t['km_hier']['mean_leaves_per_doc']:.2f} topics/doc")
        if name == "scifact":
            ck.check(t["taxonomy"]["n_leaves"] == 14 and t["taxonomy"]["n_top"] == 3,
                     "scifact uses the committed taxonomy (3 fields, 14 subfields)", t["taxonomy"]["source"])
        if not smoke and name in EXPECT_UNITS:
            ck.check(r["n_units"] == EXPECT_UNITS[name], f"{name} unit count", str(r["n_units"]))
        if r.get("legacy_check"):
            v = r["legacy_check"]["b_leaf_minus_dense"]
            ck.check(abs(v - (-0.028)) <= TOL, f"{name} legacy B_leaf (dense ranking) reproduces filter v2",
                     f"{v:+.4f} (expected -0.028)")
        pc = r["primary_contrast"]
        ck.add("INFO", f"{name} primary contrast", f"best filter {pc['filtered']:.3f} vs unfiltered {pc['unfiltered']:.3f} "
               f"(ratio {pc['ratio']:.3f}, viable at 98%: {pc['viable']['0.98']})")

    # ---------------------------------------------------------------- markdown + csv
    md = ["# Phase 3 report: topic filters at matched selectivity (RQ1)", "",
          f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from `results/phase3_results{suf}.json`"
          + (" (**SMOKE run: not for reporting**)" if smoke else "") + ".",
          "Protocol: `results/phase3_protocol.md`. Every filter keeps a subset of the same hybrid ranking (Phase 2's "
          "per-fold parameters) and never re-ranks it, so differences come only from which documents are removed. "
          "Random and oracle references keep the same number of documents as the filter they are compared with "
          "(100 seeds).", ""]
    md += ["## Primary contrast (pre-registered)", "",
           "Best matched filter chosen on each tune fold (nested), held out, vs unfiltered hybrid:", "",
           "| Dataset | Selected (fold 0 / fold 1) | Filtered | Unfiltered | Ratio [95% CI] | Diff [95% CI] | p | Viable 95 / 98 / 100% |",
           "|---|---|---|---|---|---|---|---|"]
    for name, r in res.items():
        pc = r["primary_contrast"]
        sel = " / ".join(f"{v['method']}@{v['target']}" for _, v in sorted(pc["selection"].items()))
        via = " / ".join("yes" if pc["viable"][str(v)] else "no" for v in VIABILITY)
        md.append(f"| {NAMES[name]} | {sel} | {pc['filtered']:.3f} | {pc['unfiltered']:.3f} | {pc['ratio']:.3f} "
                  f"[{pc['ratio_ci95'][0]:.3f}, {pc['ratio_ci95'][1]:.3f}] | {pc['mean_diff']:+.3f} "
                  f"[{pc['diff_ci95'][0]:+.3f}, {pc['diff_ci95'][1]:+.3f}] | {_p(pc['p_boot'])} | {via} |")
    md.append("")
    curves = []
    for name, r in res.items():
        pm, S = r["primary"], r["summary"]
        md += [f"## {NAMES[name]}", "",
               f"{r['n_units']} units ({r['n_groups']} bootstrap clusters), {r['n_docs']} documents. Primary: "
               f"{LABEL[pm]}. Unfiltered hybrid: **{r['unfiltered'][pm]:.3f}**.", "",
               f"| Filter | Target | Achieved selectivity | {LABEL[pm]} | Random (same size) | Oracle (same size) | "
               "Ratio vs unfiltered | Relevant kept (filter / random) | Harmful misses | Viable 98% | p Holm vs unfiltered | p Holm vs random |",
               "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for m in MATCHED + TUNED:
            for lev, row in S[m].items():
                rr = S[m + "@random"][lev]
                oo = S.get(m + "@oracle", {}).get(lev)
                md.append(f"| {METH[m]} | {lev} | {row['selectivity']:.3f} | **{row[pm]:.3f}** | {rr[pm]:.3f} | "
                          f"{oo[pm]:.3f} | " if oo else
                          f"| {METH[m]} | {lev} | {row['selectivity']:.3f} | **{row[pm]:.3f}** | {rr[pm]:.3f} | – | ")
                md[-1] += (f"{row['vs_unfiltered']['ratio']:.3f} | {row['gold_retention']:.3f} / {rr['gold_retention']:.3f} | "
                           f"{row['harmful_miss']:.3f} | {'yes' if row['viable']['0.98'] else 'no'} | "
                           f"{_p(row['vs_unfiltered']['p_holm'])} | {_p(row['vs_random']['p_holm'])} |")
                curves.append([name, m, lev, row["selectivity"], row[pm], rr[pm], oo[pm] if oo else "",
                               row["gold_retention"], rr["gold_retention"], row["harmful_miss"]])
        for lev, row in S["random@target"].items():
            curves.append([name, "random@target", lev, row["selectivity"], row[pm], "", "", row["gold_retention"], "", ""])
        n_via = {str(v): sum(row["viable"][str(v)] for m in MATCHED for row in S[m].values()) for v in VIABILITY}
        n_tot = sum(len(S[m]) for m in MATCHED)
        t = r["topics"]
        md += ["", "Matched configurations meeting the quality requirement: " +
               ", ".join(f"{int(float(v) * 100)}%: {n_via[str(v)]}/{n_tot}" for v in VIABILITY) + ".",
               "Harmful misses = share of relevant documents that the unfiltered ranking had in its top 50 and the "
               "filter removed.", "",
               f"Topic structures: taxonomy {t['taxonomy']['n_leaves']} leaves / {t['taxonomy']['n_top']} top nodes "
               f"(τ = {t['taxonomy']['tau_used']:.4f}, the median of {', '.join(f'{x:.4f}' for x in t['taxonomy']['taus'])}), "
               f"{t['taxonomy']['mean_leaves_per_doc']:.2f} leaves per document; k-means flat k = {t['km_flat']['k']} "
               f"({t['km_flat']['mean_leaves_per_doc']:.2f}/doc); hierarchical {t['km_hier']['k_top']} → "
               f"{t['km_hier']['k_leaves']} ({t['km_hier']['leaves_per_top']}, {t['km_hier']['mean_leaves_per_doc']:.2f}/doc).",
               f"Tuned top-λ choices: {json.dumps(r['tuned_choices'])}."]
        if r.get("legacy_check"):
            md.append(f"Legacy check: filter v2's B_leaf with dense ranking gives {r['legacy_check']['b_leaf_minus_dense']:+.4f} "
                      f"vs dense (expected −0.028).")
        md.append("")

    combined = {"generated": datetime.now(timezone.utc).isoformat(), "smoke": smoke, "datasets": res}
    (RESULTS / f"phase3_results{suf}.json").write_text(json.dumps(combined, indent=2), encoding="utf-8")
    (RESULTS / f"PHASE3_REPORT{suf}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(RESULTS / f"phase3_curves{suf}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "filter", "target", "achieved_selectivity", "primary", "random_same_size",
                    "oracle_same_size", "relevant_kept", "relevant_kept_random", "harmful_miss"])
        w.writerows(curves)
    ck.add("INFO", "result", f"{ck.n_fail} FAIL")
    (RESULTS / f"phase3_checks{suf}.txt").write_text("\n".join(ck.lines) + "\n", encoding="utf-8")
    print(f"wrote results/phase3_results{suf}.json, PHASE3_REPORT{suf}.md, phase3_curves{suf}.csv, phase3_checks{suf}.txt")
    return 1 if ck.n_fail else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, default=None)
    a = ap.parse_args(argv)
    return build(a.smoke)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
