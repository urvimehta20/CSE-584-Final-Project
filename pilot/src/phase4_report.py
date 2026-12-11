"""Phase 4 report + acceptance checks (RQ1 label quality).

Reads data/cache/phase4/*.json and writes
  results/phase4_results.json   all numbers
  results/PHASE4_REPORT.md      tables generated from those numbers
  results/phase4_checks.txt     PASS / WARN / FAIL lines (exit code 1 on any FAIL)

  python src/phase4_report.py [--smoke N]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone

from config import RESULTS
from phase4_labels import CATS, DATASETS, MODEL_A, MODEL_B, OUT

EXPECT_UNITS = {"climretrieve/R": 123, "climretrieve/G_annotated": 16, "scifact": 300, "cqadupstack": 13145}
NAMES = {"climretrieve/R": "ClimRetrieve R (per report)", "climretrieve/G_annotated": "ClimRetrieve G_annotated",
         "scifact": "SciFact", "cqadupstack": "CQADupStack"}
LABEL = {"cr50": "capped R@50", "ndcg10": "nDCG@10"}
FILT = {"tax_leaf": "taxonomy, leaves", "tax_pillar": "taxonomy, top level", "km_flat": "k-means, flat",
        "km_hier_leaf": "k-means, hierarchical leaves", "km_hier_top": "k-means, hierarchical top"}
COND = {"human|true": "human labels, true forum first (oracle-like)", "human|centroid": "human labels, predicted forum",
        "auto_desc|centroid": "description labels, predicted", "kmeans|centroid": "k-means labels, predicted"}
EPS = 1e-6


class Checks:
    def __init__(self):
        self.lines, self.n_fail = [], 0

    def add(self, status, name, detail=""):
        self.lines.append(f"{status:5s} {name}" + (f": {detail}" if detail else ""))
        self.n_fail += status == "FAIL"

    def ok(self, cond, name, detail="", warn=False):
        self.add("PASS" if cond else ("WARN" if warn else "FAIL"), name, detail)


def _p(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    return "<0.001" if x < 0.001 else f"{x:.3f}"


def _ci(st):
    return f"{st['ratio']:.3f} [{st['ratio_ci95'][0]:.3f}, {st['ratio_ci95'][1]:.3f}]"


def _d(r):
    return f"{r['mean_diff']:+.3f} [{r['ci95_low']:+.3f}, {r['ci95_high']:+.3f}]"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _phase3(name, suf):
    import phase3_filters as p3
    return _load(p3.OUT / (name.replace("/", "__") + suf + ".json"))


# --------------------------------------------------------------------------- sections
def cqa_section(r, ck, smoke, md):
    pm = "ndcg10"
    lab = r["labels"]
    md += ["## 1. Human vs automatic labels (CQADupStack)", "",
           f"{r['n_units']} queries, {r['n_docs']} documents, 12 forums. Ranker: hybrid (Phase 2), "
           f"{'pooled top-' + str(r['pool']) + ' union' if r['pooled'] else 'whole corpus'}. "
           f"Unfiltered nDCG@10: **{r['unfiltered'][pm]:.3f}**.", "",
           f"Description labels match the forum for **{lab['auto_desc_accuracy']:.1%}** of documents; k-means "
           f"purity {lab['kmeans']['purity']:.3f}, NMI {lab['kmeans']['nmi']:.3f}; the predicted forum (centroid "
           f"routing) is the query's true forum for **{lab['query_routing_accuracy_human_centroid']:.1%}** of queries.",
           "", "| Labels and routing | Target | Achieved share | nDCG@10 | Ratio vs unfiltered [95% CI] | Random (same share) "
           "| Oracle (same share) | Relevant kept | Short lists | Viable 98% | p Holm |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    S = r["summary"]
    for c in COND:
        for t in map(str, r["targets"]):
            row, rn, orc = S[c][t], S[c + "@random"][t], S[c + "@oracle"][t]
            md.append(f"| {COND[c]} | {t} | {row['selectivity']:.3f} | **{row[pm]:.3f}** | {_ci(row['vs_unfiltered'])} | "
                      f"{rn[pm]:.3f} | {orc[pm]:.3f} | {row['gold_retention']:.3f} | {row['short']:.1%} | "
                      f"{'yes' if row['viable']['0.98'] else 'no'} | {_p(row['vs_unfiltered'].get('p_holm'))} |")
    md += ["", "Short lists = queries whose kept part of the pool has fewer than 10 documents (documents outside the pool "
           "count as ranked below it).", "", "**Contrasts** (nDCG@10, paired; Holm over the 12):", "",
           "| Target | Contrast | Difference [95% CI] | p Holm |", "|---|---|---|---|"]
    for c in r["contrasts"]:
        md.append(f"| {c['target']} | {c['what']} | {_d(c)} | {_p(c['p_holm'])} |")
    md.append("")
    # checks
    n_exp = EXPECT_UNITS["cqadupstack"]
    if smoke:
        ck.add("INFO", "cqadupstack unit count (smoke)", str(r["n_units"]))
    else:
        ck.ok(r["n_units"] == n_exp, "cqadupstack unit count", f"{r['n_units']} (expected {n_exp})")
    ph = r["phase2_hybrid_heldout"][pm]
    ck.ok(abs(r["unfiltered"][pm] - ph) < EPS, "cqadupstack unfiltered = Phase 2 held-out hybrid (same pool)",
          f"{r['unfiltered'][pm]:.4f} vs {ph:.4f}")
    ck.ok(all(abs(S["human|true"][t]["gold_retention"] - 1) < 1e-12 for t in S["human|true"]),
          "cqadupstack true-forum routing keeps every relevant document", "")
    bad = [(c, t) for c in COND for t in S[c] if S[c + "@oracle"][t][pm] < r["unfiltered"][pm] - 1e-9]
    ck.ok(not bad, "cqadupstack oracle reference never below unfiltered", str(bad[:3]) if bad else "ok")
    bad = [(c, t) for c in S if "@" not in c for t in S[c] if S[c][t]["selectivity"] < float(t) - 1e-9]
    ck.ok(not bad, "cqadupstack every filter reaches its target share", str(bad[:3]) if bad else "ok")
    worst = max(S[c][t]["short"] for c in COND for t in S[c])
    ck.ok(worst <= 0.01, "cqadupstack short kept lists (<10 pooled docs) at most 1% of queries",
          f"worst {worst:.2%}", warn=True)
    ck.add("INFO", "cqadupstack labels", f"description accuracy {lab['auto_desc_accuracy']:.3f}, k-means purity "
           f"{lab['kmeans']['purity']:.3f}, predicted-forum accuracy {lab['query_routing_accuracy_human_centroid']:.3f}")


def noise_sections(cqa, lab, ck, smoke, suf, md):
    md += ["## 2. Controlled label noise", ""]
    if cqa:
        pm = "ndcg10"
        S = cqa["summary"]
        md += ["### CQADupStack (human forum labels; a p share of posts moved to a random other forum, "
               f"{cqa['noise_seeds']} seeds)", "",
               "| Routing | Target | p | nDCG@10 | Ratio vs unfiltered | Difference vs clean [95% CI] | p Holm | Relevant kept |",
               "|---|---|---|---|---|---|---|---|"]
        for routing in ("true", "centroid"):
            for t in map(str, cqa["noise_targets"]):
                clean = S[f"human|{routing}"][t]
                md.append(f"| {routing} | {t} | 0 | {clean[pm]:.3f} | {clean['vs_unfiltered']['ratio']:.3f} | – | – | "
                          f"{clean['gold_retention']:.3f} |")
                for p in cqa["noise_p"]:
                    row = S[f"noise|{p}|{routing}"][t]
                    md.append(f"| {routing} | {t} | {p} | {row[pm]:.3f} | {row['vs_unfiltered']['ratio']:.3f} | "
                              f"{_d(row['vs_clean'])} | {_p(row['vs_clean'].get('p_holm'))} | {row['gold_retention']:.3f} |")
        md.append("")
        bad = [(k, t) for k in S if k.startswith("noise|") for t in S[k] if S[k][t]["selectivity"] < float(t) - 1e-9]
        ck.ok(not bad, "cqadupstack noisy filters reach their target share", str(bad[:3]) if bad else "ok")
    for name in DATASETS:
        r = lab.get(name)
        if r is None:
            continue
        pm = r["primary"]
        md += [f"### {NAMES[name]} (random leaf sets of the same size for a p share of documents; "
               f"{r['noise_seeds']} seeds; p = 1 is a fully random anchor)", "",
               f"Unfiltered hybrid {LABEL[pm]}: **{r['unfiltered'][pm]:.3f}**.", "",
               f"| Filter | Target | p | Achieved selectivity | {LABEL[pm]} | Ratio vs unfiltered | Difference vs clean [95% CI] "
               "| p Holm | Relevant kept |", "|---|---|---|---|---|---|---|---|---|"]
        for f, byt in r["noise"].items():
            for t, byp in byt.items():
                for p in map(str, r["noise_p"]):
                    row = byp[p]
                    vc = row.get("vs_clean")
                    md.append(f"| {FILT[f]} | {t} | {p} | {row['selectivity']:.3f} | **{row[pm]:.3f}** | "
                              f"{row['vs_unfiltered']['ratio']:.3f} | {_d(vc) if vc else '–'} | "
                              f"{_p(vc.get('p_holm')) if vc else '–'} | {row['gold_retention']:.3f} |")
                md.append(f"| {FILT[f]} | {t} | random pruning at the clean filter's size | | "
                          f"{byp['random_same_size_as_clean']:.3f} | | | | |")
        md.append("")
        # checks for the noise part
        p3 = _phase3(name, suf)
        if p3:
            diffs = [abs(r["noise"][f][t]["0.0"][pm] - p3["summary"][f][t][pm])
                     for f in r["noise"] for t in r["noise"][f] if f in p3["summary"] and t in p3["summary"][f]]
            ck.ok(bool(diffs) and max(diffs) < EPS, f"{name} clean-label rows = Phase 3 held-out values",
                  f"max |diff| {max(diffs):.2e}" if diffs else "no overlap")
        else:
            ck.add("INFO", f"{name} clean-label rows vs Phase 3", "Phase 3 result not found; skipped")
        bad = [(f, t) for f in r["noise"] for t in r["noise"][f] if r["noise"][f][t]["0.0"]["selectivity"] < float(t) - 1e-9]
        ck.ok(not bad, f"{name} clean filters reach their target selectivity", str(bad[:3]) if bad else "ok")
        chg = r["noise"]["tax_leaf"][str(r["targets"][0])]["0.3"]["rows_whose_labels_changed"]
        ck.add("INFO", f"{name} noise p=0.3: share of corrupted documents whose leaf set actually changed", f"{chg:.3f}")


def labels_unfiltered_checks(lab, ck, smoke):
    for name in DATASETS:
        r = lab.get(name)
        ck.ok(r is not None, f"{name} noise/attribution result present",
              f"{r['n_units']} units, {r['seconds']}s" if r else "missing")
        if r is None:
            continue
        pm = r["primary"]
        if smoke:
            ck.add("INFO", f"{name} unit count (smoke)", str(r["n_units"]))
        else:
            ck.ok(r["n_units"] == EXPECT_UNITS[name], f"{name} unit count", str(r["n_units"]))
        import phase2_baselines as p2
        p2r = _load(p2.OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + ".json"))
        if p2r and p2r.get("pooled"):
            ck.add("INFO", f"{name} unfiltered vs Phase 2 hybrid", "Phase 2 was pooled (smoke); not compared")
        else:
            ph = r["phase2_hybrid_heldout"][pm]
            ck.ok(abs(r["unfiltered"][pm] - ph) < EPS, f"{name} unfiltered = Phase 2 held-out hybrid",
                  f"{r['unfiltered'][pm]:.4f} vs {ph:.4f}")


def xmodel_section(xm, ck, smoke, md):
    md += ["## 3. Cross-model complementarity (dense rankers)", "",
           f"Model A = {MODEL_A}, model B = {MODEL_B}. Each cell keeps the documents chosen by the labels (and routing) "
           "of one model and ranks them with one model's dense similarity. DiD = (other model's labels − ranker's "
           "own labels), averaged over the two rankers; > 0 means labels from a different model help more.", ""]
    for name in DATASETS:
        r = xm.get(name)
        ck.ok(r is not None, f"{name} cross-model result present", f"{r['seconds']}s" if r else "missing")
        if r is None:
            continue
        pm = r["primary"]
        cells = r["cells"]
        unf = {c["ranker"]: c[pm] for c in cells if c["labels"] == "none"}
        la = r["label_agreement"]
        md += [f"### {NAMES[name]}", "",
               f"Unfiltered dense {LABEL[pm]}: A **{unf[MODEL_A]:.3f}**, B **{unf[MODEL_B]:.3f}**. Taxonomy labels "
               f"agree between models: mean Jaccard {la['tax_leaf_jaccard_mean']:.3f}, top-1 leaf "
               f"{la['tax_top1_leaf_agreement']:.1%}. τ: A {r['topics'][MODEL_A]['tau']:.4f}, "
               f"B {r['topics'][MODEL_B]['tau']:.4f}.", "",
               "| Filter | Target | Ranker | Labels from | " + LABEL[pm] + " | Ratio vs ranker's unfiltered [95% CI] | Viable 98% |",
               "|---|---|---|---|---|---|---|"]
        for c in sorted((c for c in cells if c["labels"] != "none"),
                        key=lambda c: (c["filter"], c["target"], c["ranker"], c["labels"])):
            md.append(f"| {FILT[c['filter']]} | {c['target']} | {c['ranker']} | {c['labels']} | {c[pm]:.3f} | "
                      f"{_ci(c['vs_unfiltered'])} | {'yes' if c['viable']['0.98'] else 'no'} |")
        md += ["", "| Filter | Target | DiD [95% CI] | p Holm | Other − own labels, ranker A / ranker B |",
               "|---|---|---|---|---|"]
        for d in r["did"]:
            pr = d["cross_minus_same_by_ranker"]
            md.append(f"| {FILT[d['filter']]} | {d['target']} | {_d(d)} | {_p(d['p_holm'])} | "
                      f"{pr[MODEL_A]:+.3f} / {pr[MODEL_B]:+.3f} |")
        md.append("")
        if r.get("phase2_dense_heldout"):
            ph = r["phase2_dense_heldout"][pm]
            ck.ok(abs(unf[MODEL_A] - ph) < EPS, f"{name} dense A unfiltered = Phase 2 held-out dense",
                  f"{unf[MODEL_A]:.4f} vs {ph:.4f}")
        else:
            ck.add("INFO", f"{name} dense A vs Phase 2", "Phase 2 result not found")
        ck.add("INFO", f"{name} unfiltered dense B ({MODEL_B})", f"{unf[MODEL_B]:.4f} (A {unf[MODEL_A]:.4f})")
        bad = [c for c in cells if c["labels"] != "none" and c["selectivity"] < c["target"] - 1e-9]
        ck.ok(not bad, f"{name} cross-model filters reach their target selectivity", "ok" if not bad else str(len(bad)))


def attribution_section(cqa, lab, ck, md):
    md += ["## 4. Failure attribution", "",
           "Each relevant document removed by a matched filter is attributed to *routing* (oracle routing with the same "
           "labels and budget keeps it), *label* (oracle routing also loses it and none of its nodes holds another "
           "relevant document) or *dispersion* (oracle routing loses it, but its node holds other relevant documents: "
           "the evidence spans more nodes than the budget). Removed / routing / label / dispersion: shares of the unit's "
           "relevant documents (inside its universe), averaged over units. Harmful columns: shares of the relevant "
           "documents that were in the unfiltered top 50, averaged over units that have any (Phase 3's harmful misses "
           "divide by all relevant documents instead). Units with one relevant document can only have routing "
           "losses.", ""]
    blocks = [(NAMES[n], lab[n]["attribution"], FILT) for n in DATASETS if lab.get(n)]
    if cqa:
        blocks.append((NAMES["cqadupstack"], cqa["attribution"], COND))
    for title, A, names in blocks:
        md += [f"### {title}", "", "| Filter | Target | Removed | Routing | Label | Dispersion | Harmful removed "
               "| Harmful: routing / label / dispersion |", "|---|---|---|---|---|---|---|---|"]
        worst = 0.0
        for f, byt in A.items():
            for t, a in byt.items():
                md.append(f"| {names.get(f, f)} | {t} | {a['lost']:.3f} | {a['routing']:.3f} | {a['label']:.3f} | "
                          f"{a['dispersion']:.3f} | {a['harmful_lost']:.3f} | {a['harmful_routing']:.3f} / "
                          f"{a['harmful_label']:.3f} / {a['harmful_dispersion']:.3f} |")
                worst = max(worst, abs(a["lost"] - sum(a[c] for c in CATS)))
        md.append("")
        ck.ok(worst < 1e-9, f"{title} attribution categories sum to the removed share", f"max gap {worst:.1e}")


# --------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, default=None)
    a = ap.parse_args(argv)
    smoke = a.smoke
    suf = "_smoke" if smoke else ""
    ck = Checks()
    ck.add("INFO", "run", f"{datetime.now(timezone.utc).isoformat()} | smoke={smoke}")
    cqa = _load(OUT / f"cqadupstack__cqa{suf}.json")
    lab = {n: _load(OUT / f"{n.replace('/', '__')}__noise_attr{suf}.json") for n in DATASETS}
    xm = {n: _load(OUT / f"{n.replace('/', '__')}__xmodel{suf}.json") for n in DATASETS}
    lab = {n: r for n, r in lab.items() if r}
    ck.ok(cqa is not None, "cqadupstack result present", f"{cqa['n_units']} queries, {cqa['seconds']}s" if cqa else "missing")

    md = ["# Phase 4 report: label quality (RQ1)", "",
          f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from `results/phase4_results{suf}.json`."
          " Protocol: `results/phase4_protocol.md`. Filters keep a subset of the hybrid ranking (Phase 2 parameters of "
          "each unit's held-out fold) and never re-rank it, except in section 3, which uses dense rankers.", ""]
    if smoke:
        md += ["**SMOKE RUN: small subsets, numbers are not results.**", ""]
    if cqa:
        cqa_section(cqa, ck, smoke, md)
    labels_unfiltered_checks(lab, ck, smoke)
    noise_sections(cqa, lab, ck, smoke, suf, md)
    xmodel_section(xm, ck, smoke, md)
    attribution_section(cqa, lab, ck, md)

    combined = {"generated": datetime.now(timezone.utc).isoformat(), "smoke": smoke, "cqadupstack": cqa,
                "noise_attr": lab, "xmodel": {n: r for n, r in xm.items() if r}}
    (RESULTS / f"phase4_results{suf}.json").write_text(json.dumps(combined, indent=2), encoding="utf-8")
    (RESULTS / f"PHASE4_REPORT{suf}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    ck.add("INFO", "result", f"{ck.n_fail} FAIL")
    (RESULTS / f"phase4_checks{suf}.txt").write_text("\n".join(ck.lines) + "\n", encoding="utf-8")
    print("\n".join(ck.lines))
    print(f"wrote results/phase4_results{suf}.json, PHASE4_REPORT{suf}.md, phase4_checks{suf}.txt")
    return 1 if ck.n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
