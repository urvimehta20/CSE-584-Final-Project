"""Phase 5 report + acceptance checks (RQ2: cost of topic-routed search vs unfiltered ANN).

Reads data/cache/phase5/<corpus>/*.json and writes
  results/phase5_results.json, results/PHASE5_REPORT.md, results/phase5_checks.txt,
  results/figures/phase5_pareto.png
(suffix _smoke for smoke runs). Exit code 1 on any FAIL.

  python src/phase5_report.py [--smoke]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from config import RESULTS
from phase5_ann import FAMILIES, OUT

BASELINES = ("flat", "hnsw", "ivf")
ROUTED = tuple(f for f in FAMILIES if f.startswith("routed"))
FAM = {"flat": "exact (flat)", "hnsw": "HNSW", "ivf": "IVF-Flat", "routed_flat_human": "routed exact, human topics",
       "routed_flat_kmeans": "routed exact, k-means", "routed_hnsw_human": "routed HNSW, human topics",
       "routed_hnsw_kmeans": "routed HNSW, k-means"}
CORPORA = {False: ("arxiv-medium", "cqadupstack"), True: ("arxiv-small", "cqadupstack-smoke")}
RET_T = (0.90, 0.95)
NDCG_T = (0.95, 0.98, 1.00)
MIXES = ("mixed", "narrow", "broad")
N_UPDATES = 10


class Checks:
    def __init__(self):
        self.lines, self.n_fail = [], 0

    def add(self, status, name, detail=""):
        self.lines.append(f"{status:5s} {name}" + (f": {detail}" if detail else ""))
        self.n_fail += status == "FAIL"

    def ok(self, cond, name, detail="", warn=False):
        self.add("PASS" if cond else ("WARN" if warn else "FAIL"), name, detail)


def _load(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def fixed_cost(f):
    return f["build"]["cpu_s"] + f.get("cluster_cpu_s", 0.0) + f.get("label_build_cpu_s", 0.0)


def update_cost(f):
    return f["update"]["cpu_s"] + f.get("label_update_cpu_s", 0.0)


def quality(cfg, mix, kind, flat_cfg):
    e = cfg.get(mix)
    if e is None:
        return None
    if kind == "retention":
        return e["retention"]
    base = flat_cfg[mix]["ndcg10"]
    return e["ndcg10"] / base if base > 0 else None


def select(fams, mix, kind, thr):
    """Cheapest (mean latency) configuration of each family meeting the quality threshold on the mix."""
    flat_cfg = fams["flat"]["configs"][0]
    out = {}
    for name, f in fams.items():
        best = None
        for cfg in f["configs"]:
            q = quality(cfg, mix, kind, flat_cfg)
            if q is None or q < thr - 1e-12:
                continue
            if best is None or cfg[mix]["latency_ms"] < best[mix]["latency_ms"]:
                best = cfg
        out[name] = best
    return out


def regime(F: float, s: float) -> dict:
    """When is the routed index cheaper in total compute than the baseline?

    Total cost after Q queries: routed F_R + Q t_R, baseline F_B + Q t_B; F = F_R - F_B, s = t_B - t_R.
    """
    if s > 0:
        return {"kind": "always", "q": 0.0} if F <= 0 else {"kind": "after", "q": F / s}
    if s < 0:
        return {"kind": "below", "q": F / s} if F < 0 else {"kind": "never", "q": None}
    return {"kind": "always", "q": 0.0} if F < 0 else {"kind": "never", "q": None}


def break_even(fams, sel, mix):
    rows = []
    for r in ROUTED:
        if sel.get(r) is None:
            continue
        for b in BASELINES:
            if sel.get(b) is None:
                continue
            s = (sel[b][mix]["latency_ms"] - sel[r][mix]["latency_ms"]) / 1000.0
            F = fixed_cost(fams[r]) - fixed_cost(fams[b])
            U = update_cost(fams[r]) - update_cost(fams[b])
            g0, g10 = regime(F, s), regime(F + N_UPDATES * U, s)
            rows.append({"routed": r, "baseline": b, "saving_ms": s * 1000, "extra_fixed_cpu_s": F,
                         "extra_update_cpu_s": U, "regime": g0, "regime_10_updates": g10,
                         "q_star": g0["q"] if g0["kind"] in ("after", "always") else None,
                         "q_star_10_updates": g10["q"] if g10["kind"] in ("after", "always") else None,
                         "storage_ratio": fams[r]["storage_bytes"] / fams[b]["storage_bytes"]})
    return rows


def _fmt_regime(g):
    if g["kind"] == "always":
        return "always"
    if g["kind"] == "never":
        return "never"
    q = g["q"]
    n = f"{q:,.0f}" if q < 1e9 else f"{q:.2e}"
    return f"after {n} queries" if g["kind"] == "after" else f"below {n} queries"


def _pareto(points):
    pts = sorted(points, key=lambda p: (p[0], -p[1]))
    front, best = [], -1.0
    for p in pts:
        if p[1] > best + 1e-12:
            front.append(p)
            best = p[1]
    return front


def figure(corpora, suf):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"flat": "#000000", "hnsw": "#0072B2", "ivf": "#56B4E9", "routed_flat_human": "#D55E00",
              "routed_flat_kmeans": "#E69F00", "routed_hnsw_human": "#CC79A7", "routed_hnsw_kmeans": "#009E73"}
    markers = {"flat": "*", "hnsw": "o", "ivf": "s", "routed_flat_human": "D", "routed_flat_kmeans": "d",
               "routed_hnsw_human": "^", "routed_hnsw_kmeans": "v"}
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight"})
    names = [n for n in corpora if corpora[n]]
    fig, axes = plt.subplots(1, len(names), figsize=(7.2, 3.0), squeeze=False)
    fig.subplots_adjust(bottom=0.2, wspace=0.25)
    for ax, n in zip(axes[0], names):
        for fam, f in corpora[n]["families"].items():
            xs = [c["mixed"]["latency_ms"] for c in f["configs"]]
            ys = [c["mixed"]["retention"] for c in f["configs"]]
            if fam.startswith("routed_hnsw"):          # two-parameter sweep (r x efSearch): points only
                ax.plot(xs, ys, marker=markers[fam], color=colors[fam], ls="none", ms=4, label=FAM[fam])
                continue
            o = sorted(range(len(xs)), key=lambda i: xs[i])
            ax.plot([xs[i] for i in o], [ys[i] for i in o], marker=markers[fam], color=colors[fam], lw=0.8, ms=4,
                    ls="-" if fam in BASELINES else "--", label=FAM[fam])
        for t in RET_T:
            ax.axhline(t, color="#7f7f7f", lw=0.5, ls=":")
        ax.set_xscale("log")
        ax.set_xlabel("Latency per query (ms, one thread, log scale)")
        ax.set_title(n, loc="left", fontsize=9)
        ax.set_ylim(0, 1.02)
    axes[0][0].set_ylabel("Neighbour retention@10")
    h, lab = axes[0][0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=4, bbox_to_anchor=(0.5, -0.04), fontsize=7)
    out = RESULTS / "figures" / f"phase5_pareto{suf}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", type=int, nargs="?", const=1000, default=None)
    a = ap.parse_args(argv)
    smoke = bool(a.smoke)
    suf = "_smoke" if smoke else ""
    ck = Checks()
    ck.add("INFO", "run", f"{datetime.now(timezone.utc).isoformat()} | smoke={a.smoke}")
    md = ["# Phase 5 report: cost of topic-routed search (RQ2)", "",
          f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from `results/phase5_results{suf}.json`. "
          "Protocol: `results/phase5_protocol.md`, amended by `results/phase5_protocol_amendment.md`. Every index is built on 99% of the corpus, then the held-out 1% is "
          "added (update workload). Queries run one at a time on one thread. Build and update costs are CPU seconds "
          "(all threads). Break-even Q* = extra fixed cost / per-query saving, in compute seconds; storage is reported "
          "separately. The Windows CPU timer ticks about every 16 ms, so update costs below about 0.05 s are "
          "approximate (wall times are kept in the results JSON).", ""]
    if smoke:
        md += ["**SMOKE RUN: small corpora, numbers are not results.**", ""]
    results = {}
    for cname in CORPORA[smoke]:
        d = OUT / cname
        prep = _load(d / "prep.json")
        fams = {f: _load(d / f"{f}.json") for f in FAMILIES}
        missing = [f for f, v in fams.items() if v is None]
        ck.ok(prep is not None and not missing, f"{cname} results present",
              "all families" if prep and not missing else f"missing {missing or 'prep'}")
        if prep is None or missing:
            results[cname] = None
            continue
        results[cname] = {"prep": prep, "families": fams}
        is_cqa = cname.startswith("cqadupstack")
        n = prep["n_docs"]
        if not smoke:
            exp = {"arxiv-medium": (100_000, 4096), "cqadupstack": (457_199, 384)}[cname]
            ck.ok((n, prep["dim"]) == exp, f"{cname} corpus size", f"{n} x {prep['dim']} (expected {exp[0]} x {exp[1]})")
            ck.ok(prep["n_queries"] == 2000, f"{cname} query sample", str(prep["n_queries"]))
        chk = prep["checks"]
        if "overlap_with_provided_gt" in chk:
            ck.ok(chk["overlap_with_provided_gt"] >= 0.99, f"{cname} exact top-10 matches the provided ground truth",
                  f"mean overlap {chk['overlap_with_provided_gt']:.4f}", warn=True)
        if is_cqa:
            if "overlap_with_phase2_dense" in chk:
                ck.ok(chk["overlap_with_phase2_dense"] >= 0.99, f"{cname} exact top-10 matches Phase 2 dense",
                      f"mean overlap {chk['overlap_with_phase2_dense']:.4f}", warn=True)
            else:
                ck.add("INFO", f"{cname} Phase 2 dense run not found; overlap not checked")
        fr = fams["flat"]["configs"][0]["mixed"]["retention"]
        ck.ok(fr >= 0.999, f"{cname} exact index retention", f"{fr:.4f}")
        exp_h = round(prep["human_topics_per_doc"] * n)
        bad = [f for f in FAMILIES if fams[f]["stored_vectors"] != (exp_h if f.endswith("human") else n)]
        ck.ok(not bad, f"{cname} every document stored after the update (human topics: once per topic)",
              "ok" if not bad else str(bad))
        for f in ("routed_flat_human", "routed_flat_kmeans"):
            rs = [c["mixed"]["retention"] for c in fams[f]["configs"]]
            ck.ok(all(b >= a - 1e-9 for a, b in zip(rs, rs[1:])), f"{cname} {f}: retention grows with r",
                  str([round(x, 3) for x in rs]), warn=True)
        ck.add("INFO", f"{cname} topics", f"{prep['n_topics']} human topics, {prep['human_topics_per_doc']:.2f} per doc; "
               f"mixes narrow {prep['mix_counts']['narrow']}, broad {prep['mix_counts']['broad']} of {prep['n_queries']}")

        # ---- report section
        md += [f"## {cname}", "",
               f"{n:,} documents x {prep['dim']}, {prep['n_queries']} sampled queries, {prep['n_topics']} human topics "
               f"({prep['human_topics_per_doc']:.2f} per document); k-means with the same number of clusters "
               f"(fit {prep['kmeans_fit_cost']['cpu_s']:.1f} CPU s on {prep['kmeans_sample']:,} documents). Query mixes "
               f"by how many human topics the exact top-10 spans: narrow (1 topic) {prep['mix_counts']['narrow']}, "
               f"broad (3+) {prep['mix_counts']['broad']}.", "",
               "### Build, update and storage", "",
               "| Family | Build CPU s | + clustering / labelling CPU s | Update (1%) CPU s | Stored vectors | Index MB "
               "| Warm-up before timing |", "|---|---|---|---|---|---|---|"]
        for f in FAMILIES:
            x = fams[f]
            md.append(f"| {FAM[f]} | {x['build']['cpu_s']:.1f} | {x.get('cluster_cpu_s', 0) + x.get('label_build_cpu_s', 0):.1f} | "
                      f"{update_cost(x):.2f} | {x['stored_vectors']:,} | {x['storage_bytes'] / 1e6:.0f} | "
                      f"{x.get('warmup_queries', 0)} queries |")
        cold = [f for f in FAMILIES if not fams[f].get("warmup_queries")]
        if cold:
            md += ["", f"Measured without warm-up (first run): {', '.join(FAM[f] for f in cold)}. Their first setting "
                   "can be slower than it should be (cold caches); a selected setting marked † is such a first setting."]
        md += ["", "### All configurations (mixed queries)", "",
               "| Family | Setting | Latency ms | p95 ms | Retention@10 | " + ("nDCG@10 | " if is_cqa else "") + "Scanned share |",
               "|---|---|---|---|---|" + ("---|" if is_cqa else "") + "---|"]
        for f in FAMILIES:
            for c in fams[f]["configs"]:
                e = c["mixed"]
                p = c["param"]
                ptxt = "–" if p is None else (f"r={p[0]}" + (f", ef={p[1]}" if p[1] else "") if isinstance(p, list) else
                                              ("ef=" if f == "hnsw" else "nprobe=") + str(p))
                md.append(f"| {FAM[f]} | {ptxt} | {e['latency_ms']:.3f} | {e['latency_p95_ms']:.3f} | {e['retention']:.3f} | "
                          + (f"{e['ndcg10']:.4f} | " if is_cqa else "")
                          + (f"{e['scanned']:.3f} |" if f.startswith("routed") else "– |"))
        md.append("")
        kinds = [("retention", RET_T)] + ([("ndcg_ratio", NDCG_T)] if is_cqa else [])
        results[cname]["selection"] = {}
        for kind, thrs in kinds:
            label = "neighbour retention@10" if kind == "retention" else "nDCG@10 / exact nDCG@10"
            md += [f"### Cheapest configuration per family and break-even ({label})", "",
                   "Routed cheaper overall = when the routed index uses less total compute (build + queries) than the "
                   "baseline: *after Q* queries* (faster queries repay a dearer build; Q* = pre-registered break-even), "
                   "*below N queries* (cheaper build but slower queries: the baseline catches up after N queries), "
                   f"*always* or *never*; also with {N_UPDATES} update batches of 1%.", ""]
            for thr in thrs:
                for mix in MIXES:
                    if prep["mix_counts"][mix] == 0:
                        continue
                    sel = select(fams, mix, kind, thr)
                    be = break_even(fams, sel, mix)
                    results[cname]["selection"][f"{kind}|{thr}|{mix}"] = {
                        "selected": {f: (None if c is None else {"param": c["param"], **c[mix]}) for f, c in sel.items()},
                        "break_even": be}
                    if mix != "mixed" and kind != "retention":
                        continue
                    def _cold_first(f):
                        return (not fams[f].get("warmup_queries") and sel[f] is not None
                                and sel[f]["param"] == fams[f]["configs"][0]["param"] and f != "flat")
                    sl = ", ".join((f"{FAM[f]} {sel[f][mix]['latency_ms']:.2f} ms" + (" †" if _cold_first(f) else ""))
                                   if sel[f] else f"{FAM[f]} none" for f in FAMILIES)
                    md += [f"**{label} ≥ {thr}, {mix} queries** (n = {prep['mix_counts'][mix]}). Cheapest: {sl}.", ""]
                    if be:
                        md += ["| Routed | vs baseline | Saving ms/query | Extra build CPU s | Extra update CPU s | "
                               f"Routed cheaper overall | … with {N_UPDATES} updates | Storage × |",
                               "|---|---|---|---|---|---|---|---|"]
                        for r in be:
                            md.append(f"| {FAM[r['routed']]} | {FAM[r['baseline']]} | {r['saving_ms']:+.3f} | "
                                      f"{r['extra_fixed_cpu_s']:+.1f} | {r['extra_update_cpu_s']:+.2f} | "
                                      f"{_fmt_regime(r['regime'])} | {_fmt_regime(r['regime_10_updates'])} | "
                                      f"{r['storage_ratio']:.2f} |")
                        md.append("")
                    else:
                        md += ["No routed configuration meets this requirement.", ""]
        pts = [(c["mixed"]["latency_ms"], c["mixed"]["retention"], f, c["param"])
               for f in FAMILIES for c in fams[f]["configs"]]
        front = _pareto(pts)
        results[cname]["pareto_mixed_retention"] = [{"latency_ms": p[0], "retention": p[1], "family": p[2], "param": p[3]}
                                                    for p in front]
        md += ["### Latency–retention Pareto front (mixed queries)", "",
               "| Latency ms | Retention@10 | Family | Setting |", "|---|---|---|---|"]
        for p in front:
            md.append(f"| {p[0]:.3f} | {p[1]:.3f} | {FAM[p[2]]} | {p[3]} |")
        md.append("")

    if any(results.values()):
        fig = figure({k: v for k, v in results.items() if v}, suf)
        md += [f"![Latency vs neighbour retention](figures/{fig.name})", "",
               "Latency per query (one thread, log scale) against neighbour retention@10 for every configuration; "
               "dotted lines at 0.90 and 0.95.", ""]
    out = {"generated": datetime.now(timezone.utc).isoformat(), "smoke": a.smoke, "corpora": results}
    (RESULTS / f"phase5_results{suf}.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    (RESULTS / f"PHASE5_REPORT{suf}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    ck.add("INFO", "result", f"{ck.n_fail} FAIL")
    (RESULTS / f"phase5_checks{suf}.txt").write_text("\n".join(ck.lines) + "\n", encoding="utf-8")
    print("\n".join(ck.lines))
    print(f"wrote results/phase5_results{suf}.json, PHASE5_REPORT{suf}.md, phase5_checks{suf}.txt")
    return 1 if ck.n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
