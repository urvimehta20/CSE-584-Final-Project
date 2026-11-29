"""Phase 3 figure: quality vs fraction of documents kept, for every matched filter.

Reads  results/phase3_curves.csv and results/phase3_results.json (written by phase3_report.py)
Writes results/figures/phase3_frontier.png

  python src/phase3_figure.py [--smoke]

Row a: full range, with random and oracle references at the same size.
Row b: zoom on 0.85-1.08 with the 98% quality requirement; points below 0.85 are marked by a
       downward triangle at the bottom edge (their values are in row a).
Scores are divided by the unfiltered hybrid score of the same dataset, so 1.0 = no change.
The tuned top-lambda variants are left out (no oracle reference, not matched to a target).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"

DATASETS = [("climretrieve/R", "R (per report)", "capped R@50"),
            ("climretrieve/G_annotated", "G_annotated", "capped R@50"),
            ("climretrieve/G_full", "G_full", "capped R@50"),
            ("scifact", "SciFact", "nDCG@10")]
STYLE = {"tax_leaf": ("taxonomy, leaves", "#D55E00", "o", "-"),
         "tax_pillar": ("taxonomy, top level", "#E69F00", "^", "--"),
         "km_flat": ("k-means, flat", "#0072B2", "s", "-"),
         "km_hier_leaf": ("k-means, hier. leaves", "#56B4E9", "o", "-"),
         "km_hier_top": ("k-means, hier. top", "#56B4E9", "^", "--")}
GREY, LGREY = "#7f7f7f", "#b0b0b0"
ZOOM = (0.85, 1.08)


def style():
    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 8, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
        "legend.fontsize": 7, "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False,
        "xtick.direction": "out", "ytick.direction": "out", "axes.titleweight": "normal",
        "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42, "ps.fonttype": 42})


def draw(curves: pd.DataFrame, unf: dict):
    fig, axes = plt.subplots(2, 4, figsize=(7.2, 4.6), gridspec_kw=dict(hspace=0.42, wspace=0.38))
    for j, (key, title, metric) in enumerate(DATASETS):
        d = curves[curves.dataset == key]
        u = unf[key]
        for i, ax in enumerate(axes[:, j]):
            if d.empty:
                ax.text(0.5, 0.5, "not run", ha="center", va="center", transform=ax.transAxes, color=GREY)
                continue
            if i == 0:
                ref = d.drop_duplicates("achieved_selectivity").sort_values("achieved_selectivity")
                ax.plot(ref.achieved_selectivity, ref.oracle_same_size / u, ls=":", color=LGREY, lw=1.2, zorder=1)
                ax.plot(ref.achieved_selectivity, ref.random_same_size / u, ls="-", color=GREY, lw=1.0, zorder=1)
            else:
                ax.axhspan(0.0, 0.98, color="#f2f2f2", zorder=0, lw=0)
                ax.axhline(0.98, color=GREY, lw=0.6, ls="--", zorder=1)
            ax.axhline(1.0, color="black", lw=0.8, zorder=1)
            for m, (_, col, mk, ls) in STYLE.items():
                s = d[d["filter"] == m].sort_values("achieved_selectivity")
                ax.plot(s.achieved_selectivity, s.primary / u, color=col, marker=mk, ls=ls, lw=1.0, ms=3.5, zorder=3)
                if i == 1:  # points below the zoom window: mark them at the bottom edge instead of hiding them
                    low = s[s.primary / u < ZOOM[0]]
                    ax.plot(low.achieved_selectivity, [ZOOM[0] + 0.006] * len(low), ls="none", marker="v", ms=4,
                            color=col, zorder=4, clip_on=False)
            ax.set_xlim(0, 1.03)
            ax.set_xticks([0, 0.5, 1])
            ax.set_xticklabels(["0", "50%", "100%"])
            if i == 1:
                ax.set_ylim(*ZOOM)
                ax.set_xlabel("Documents kept")
            else:
                ax.margins(y=0.06)
                ax.set_ylim(bottom=0)
                ax.set_title(f"{title}\n({metric})", loc="left")
    axes[0, 0].set_ylabel("Score ÷ unfiltered")
    axes[1, 0].set_ylabel("Score ÷ unfiltered\n(zoom)")
    for ax, letter in ((axes[0, 0], "a"), (axes[1, 0], "b")):
        ax.text(-0.45, 1.02, letter, transform=ax.transAxes, fontweight="bold", fontsize=10, va="bottom")
    x0, x1 = axes[0, 0].get_position().x0, axes[0, 2].get_position().x1
    ytop = axes[0, 0].get_position().y1
    fig.text((x0 + x1) / 2, ytop + 0.085, "ClimRetrieve", ha="center", va="bottom", fontsize=9)
    fig.add_artist(Line2D([x0, x1], [ytop + 0.08, ytop + 0.08], color="black", lw=0.6, transform=fig.transFigure))
    handles = [Line2D([], [], color=c, marker=mk, ls=ls, lw=1.0, ms=3.5, label=l) for l, c, mk, ls in STYLE.values()]
    handles += [Line2D([], [], color=GREY, lw=1.0, label="random, same size"),
                Line2D([], [], color=LGREY, ls=":", lw=1.2, label="oracle, same size"),
                Line2D([], [], color=GREY, ls="--", lw=0.6, label="98% of unfiltered"),
                Line2D([], [], color=GREY, ls="none", marker="v", ms=4, label="below zoom (row b)")]
    fig.legend(handles=handles, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 0.0), handlelength=2.0, columnspacing=1.2)
    return fig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true", help="read the _smoke result files")
    suf = "_smoke" if ap.parse_args().smoke else ""
    csv_path, res_path = RESULTS / f"phase3_curves{suf}.csv", RESULTS / f"phase3_results{suf}.json"
    for p in (csv_path, res_path):
        if not p.exists():
            sys.exit(f"missing {p.relative_to(ROOT)}: run src/phase3_report.py first")
    curves = pd.read_csv(csv_path, encoding="utf-8")
    curves = curves[curves["filter"].isin(list(STYLE))].copy()
    res = json.loads(res_path.read_text(encoding="utf-8"))["datasets"]
    unf = {k: r["unfiltered"][r["primary"]] for k, r in res.items()}
    for k, _, _ in DATASETS:
        unf.setdefault(k, 1.0)
    style()
    fig = draw(curves, unf)
    FIGURES.mkdir(parents=True, exist_ok=True)
    out = FIGURES / f"phase3_frontier{suf}.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
