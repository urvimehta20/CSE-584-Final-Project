"""Phase 5B report + acceptance checks (recall-token frontier and lifecycle costs).

Reads data/cache/phase5b/*.json and writes results/PHASE5B_REPORT.md, results/phase5b_results.json and
results/phase5b_checks.txt (suffix _smoke for smoke runs). Exit code 1 on any FAIL.

  python src/phase5b_report.py [--smoke]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from config import RESULTS
from phase5b_tokens import DATASETS, FILTERS, OUT, PRIMARY_BUDGET, TARGETS

EXPECT_UNITS = {"climretrieve/R": 123, "climretrieve/G_annotated": 16, "scifact": 300}
NAMES = {"climretrieve/R": "ClimRetrieve R (per report)", "climretrieve/G_annotated": "ClimRetrieve G_annotated",
         "scifact": "SciFact"}
FILT = {"unfiltered": "unfiltered", "tax_leaf": "taxonomy, leaves", "tax_pillar": "taxonomy, top level",
        "km_flat": "k-means, flat", "km_hier_leaf": "k-means, hierarchical leaves", "km_hier_top": "k-means, hierarchical top"}
LABEL = {"cr50": "capped R@50", "ndcg10": "nDCG@10"}
EPS = 1e-9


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


def _tok(x):
    return "unreachable" if x is None else f"{x:,.0f}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, nargs="?", const=1000, default=None)
    a = ap.parse_args(argv)
    suf = "_smoke" if a.smoke else ""
    ck = Checks()
    ck.add("INFO", "run", f"{datetime.now(timezone.utc).isoformat()} | smoke={a.smoke}")
    md = ["# Phase 5B report: recall–token frontier and lifecycle costs (RQ2)", "",
          f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from `results/phase5b_results{suf}.json`. "
          "Protocol: `results/phase5b_protocol.md`. Each ranking (held-out hybrid, Phase 2 parameters; filters keep a "
          "subset and never re-rank) is read top-down as a prompt; a chunk costs its token length + 8. Recall counts "
          "the unit's relevant chunks. Δ recall@4k: paired cluster bootstrap vs unfiltered, Holm over the 20 filters of "
          "a dataset. Token saving: among units that reach 80% recall both unfiltered and filtered (conditional on "
          "reaching, so it favours aggressive filters; read it with the reach column).", ""]
    if a.smoke:
        md += ["**SMOKE RUN: numbers are not results.**", ""]
    res = {}
    for name in DATASETS:
        r = json.loads((OUT / f"{name.replace('/', '__')}{suf}.json").read_text(encoding="utf-8")) \
            if (OUT / f"{name.replace('/', '__')}{suf}.json").exists() else None
        ck.ok(r is not None, f"{name} result present", f"{r['n_units']} units, {r['seconds']}s" if r else "missing")
        if r is None:
            continue
        res[name] = r
        pm, S = r["primary"], r["summary"]
        if a.smoke:
            ck.add("INFO", f"{name} unit count (smoke)", str(r["n_units"]))
        else:
            ck.ok(r["n_units"] == EXPECT_UNITS[name], f"{name} unit count", str(r["n_units"]))
        unf = S["unfiltered"]["1.0"]
        import phase2_baselines as p2
        p2p = p2.OUT / (name.replace("/", "__") + suf + ".json")
        p2r = json.loads(p2p.read_text(encoding="utf-8")) if p2p.exists() else None
        if p2r and p2r.get("pooled"):
            ck.add("INFO", f"{name} unfiltered vs Phase 2", "Phase 2 was pooled (smoke); not compared")
        else:
            ph = r["phase2_hybrid_heldout"][pm]
            ck.ok(abs(unf["primary_metric_mean"] - ph) < 1e-6, f"{name} unfiltered = Phase 2 held-out hybrid",
                  f"{unf['primary_metric_mean']:.4f} vs {ph:.4f}")
        if r.get("phase3_summary"):
            diffs = [abs(S[f][str(t)]["primary_metric_mean"] - r["phase3_summary"][f][str(t)][pm])
                     for f in FILTERS for t in TARGETS]
            ck.ok(max(diffs) < EPS, f"{name} filtered rankings = Phase 3 held-out values", f"max |diff| {max(diffs):.1e}")
        else:
            ck.add("INFO", f"{name} Phase 3 result not found; filtered rankings not compared")
        ck.ok(r["spot_check_max_diff"] == 0, f"{name} vectorized token curves = original project's functions",
              f"max diff {r['spot_check_max_diff']}")
        bad = []
        for f in S:
            for t, e in S[f].items():
                rec = [e[f"recall_budget_{b}"] for b in r["budgets"]]
                if any(y < x - EPS for x, y in zip(rec, rec[1:])):
                    bad.append((f, t))
        ck.ok(not bad, f"{name} recall grows with the token budget", "ok" if not bad else str(bad[:3]))
        ck.add("INFO", f"{name} tokenizer", f"{r['tokenizer']}, median chunk {r['chunk_tokens']['median']:.0f} tokens")

        md += [f"## {NAMES[name]}", "",
               f"{r['n_units']} units ({r['n_groups']} bootstrap clusters). Tokenizer {r['tokenizer']}; chunks: median "
               f"{r['chunk_tokens']['median']:.0f}, mean {r['chunk_tokens']['mean']:.0f}, 95th percentile "
               f"{r['chunk_tokens']['p95']:.0f} tokens (+{r['token_overhead']} per chunk).", "",
               f"| Filter | Target | {LABEL[pm]} | Reach 80% | Median tokens to 80% | Recall @1k | @2k | @4k | @8k "
               "| Δ recall@4k [95% CI] | p Holm | Δ reach 80% | Token saving to 80% (both reach, n) |",
               "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for f in ["unfiltered"] + list(FILTERS):
            for t, e in S[f].items():
                d = e.get("recall_4k_vs_unfiltered")
                dr = e.get("reach_r0.8_vs_unfiltered")
                sv = e.get("token_saving_r0.8_both_reach")
                md.append(
                    f"| {FILT[f]} | {'–' if f == 'unfiltered' else t} | {e['primary_metric_mean']:.3f} | {e['reach_r0.8']:.3f} | "
                    f"{_tok(e['median_tokens_r0.8'])} | {e['recall_budget_1000']:.3f} | {e['recall_budget_2000']:.3f} | "
                    f"**{e['recall_budget_4000']:.3f}** | {e['recall_budget_8000']:.3f} | "
                    + (f"{d['mean_diff']:+.3f} [{d['ci95_low']:+.3f}, {d['ci95_high']:+.3f}] | {_p(d.get('p_holm'))} | "
                       f"{dr['mean_diff']:+.3f} | " if d else "– | – | – | ")
                    + (f"{sv['mean_diff']:+.1%} ({sv['n_units']}) |" if sv else "– |"))
        L = r["lifecycle"]
        md += ["", "**Lifecycle costs** (CPU seconds; the Windows CPU timer ticks about every 16 ms, so values below "
               "0.05 s are approximate):", "",
               "| Step | Cost |", "|---|---|",
               f"| Count tokens of the corpus ({L['n_docs']:,} chunks) | {L['tokenize_corpus_cpu_s']:.2f} s |",
               f"| Taxonomy labels for the corpus (τ choice + assignment) | {L['taxonomy_label_corpus_cpu_s']:.3f} s |",
               f"| Taxonomy labels for a 1% update ({L['n_hold']} chunks) | {L['taxonomy_label_1pct_cpu_s']:.4f} s |",
               f"| k-means fit + labels (flat and hierarchical) | {L['kmeans_fit_and_label_cpu_s']:.2f} s |",
               f"| k-means labels for a 1% update | {L['kmeans_label_1pct_cpu_s']:.4f} s |",
               f"| Route a query (taxonomy leaves, 50%) | {L['route_ms_per_query_tax_leaf_50']:.3f} ms |",
               f"| Dense scoring per query: whole universe vs kept chunks (taxonomy leaves, 50%) | "
               f"{L['dense_score_ms_per_query_full']:.3f} ms vs {L['dense_score_ms_per_query_kept_tax_leaf_50']:.3f} ms |",
               ""]
    out = {"generated": datetime.now(timezone.utc).isoformat(), "smoke": a.smoke, "datasets": res,
           "primary_budget": PRIMARY_BUDGET}
    (RESULTS / f"phase5b_results{suf}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    (RESULTS / f"PHASE5B_REPORT{suf}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    ck.add("INFO", "result", f"{ck.n_fail} FAIL")
    (RESULTS / f"phase5b_checks{suf}.txt").write_text("\n".join(ck.lines) + "\n", encoding="utf-8")
    print("\n".join(ck.lines))
    print(f"wrote results/phase5b_results{suf}.json, PHASE5B_REPORT{suf}.md, phase5b_checks{suf}.txt")
    return 1 if ck.n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
