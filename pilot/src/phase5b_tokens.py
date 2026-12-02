"""Phase 5B (RQ2): recall-token frontier and lifecycle costs on ClimRetrieve R, G_annotated and SciFact.

Protocol: results/phase5b_protocol.md. For every unit, the held-out hybrid ranking (Phase 2 parameters of the unit's
held-out fold, as in Phases 3-4) is read top-down as an LLM prompt: each chunk costs its tiktoken length + 8 tokens
(the original project's rule, src/followup_common.py). Unfiltered vs every Phase 3 matched filter (taxonomy leaves /
top level, k-means flat / hierarchical leaves / top, targets 10/25/50/75%):
  tokens to reach 50 / 80 / 100% recall of the unit's relevant chunks (unreachable if the filter removed too many)
  recall within 500 / 1k / 2k / 4k / 8k prompt tokens
Lifecycle: CPU time to label the corpus (taxonomy, k-means), to label a 1% update, to route a query, and to score a
query on the whole universe vs only the kept chunks.

  python src/phase5b_tokens.py [--dataset ...] [--smoke] [--force]
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np

from config import DATA, SEED

OUT = DATA / "cache" / "phase5b"
DATASETS = ("climretrieve/R", "climretrieve/G_annotated", "scifact")
FILTERS = ("tax_leaf", "tax_pillar", "km_flat", "km_hier_leaf", "km_hier_top")
TARGETS = (0.10, 0.25, 0.50, 0.75)
PRIMARY_BUDGET = 4000
PRIMARY_R = 0.8


# --------------------------------------------------------------------------- vectorized token curves
def token_curve(ranked: np.ndarray, gold: np.ndarray, costs: np.ndarray, recall_targets, budgets) -> dict:
    """Same rules as followup_common.tokens_until_recall / recall_at_token_budget, vectorized."""
    n_gold = gold.size
    c = np.cumsum(costs[ranked], dtype=np.int64)
    cg = np.cumsum(np.isin(ranked, gold))
    out = {}
    for r in recall_targets:
        need = r * n_gold
        hit = np.nonzero(cg + 1e-12 >= need)[0]
        reach = bool(hit.size) and n_gold > 0
        out[f"tokens_r{r}"] = int(c[hit[0]]) if reach else (int(c[-1]) if c.size else 0)
        out[f"reachable_r{r}"] = reach
    for b in budgets:
        k = int(np.searchsorted(c, b, side="right"))        # chunks whose cumulative cost fits in the budget
        out[f"recall_budget_{b}"] = float(cg[k - 1] / n_gold) if (k and n_gold) else 0.0
    return out


class Meter:
    def __enter__(self):
        self.c0, self.w0 = time.process_time(), time.perf_counter()
        return self

    def __exit__(self, *a):
        self.cpu, self.wall = time.process_time() - self.c0, time.perf_counter() - self.w0


def evaluate(name: str, smoke=None, log=print) -> dict:
    import phase2_baselines as p2
    import phase3_filters as p3
    from followup_common import (RECALL_TARGETS, TOKEN_BUDGETS, TOKEN_OVERHEAD, chunk_token_costs, load_tokenizer,
                                 recall_at_token_budget, tokens_until_recall)
    from topic_structures import MODEL_A, heldout_context, model_topics
    from taxonomy import choose_taus
    t0 = time.time()
    try:                                       # tiktoken downloads its encoding over HTTPS on first use
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass
    ctx = heldout_context(name, smoke, log)
    ds, units, ranked, cand_of, pm = ctx["ds"], ctx["units"], ctx["ranked"], ctx["cand_of"], ctx["primary"]
    D = np.asarray(ctx["emb"]["docs"], dtype=np.float64)
    Q = np.asarray(ctx["emb"]["queries"], dtype=np.float64)
    enc, enc_name = load_tokenizer()
    with Meter() as m_tok:
        costs = chunk_token_costs(list(ds.doc_texts), enc)
    log(f"  {len(costs)} chunks, median {int(np.median(costs))} tokens (+{TOKEN_OVERHEAD} each), {enc_name}")
    topics = model_topics(name, MODEL_A, D)
    S = topics["structures"]

    # ---- token curves for unfiltered and every matched filter
    configs = [("unfiltered", 1.0)] + [(f, t) for f in FILTERS for t in TARGETS]
    rows = {cfg: [] for cfg in configs}
    evals = {cfg: [] for cfg in configs}
    check_diff = 0
    rng = np.random.default_rng(SEED)
    spot = set(rng.choice(len(units), size=min(20, len(units)), replace=False).tolist())
    for i, (u, ru) in enumerate(zip(units, ranked)):
        cand = cand_of[i]
        masks = {("unfiltered", 1.0): np.ones(ru.n, dtype=bool)}
        for f in FILTERS:
            mem, vec = S[f]
            q = vec @ Q[u.qpos]
            for t in TARGETS:
                keep, _ = p3.matched_keep(mem[cand], q, t)
                masks[(f, t)] = ru.to_rank(keep)
        for cfg, K in masks.items():
            order = ru.order[K]
            tc = token_curve(order, u.gold, costs, RECALL_TARGETS, TOKEN_BUDGETS)
            rows[cfg].append(tc)
            evals[cfg].append(ru.evaluate(K)[pm][0])
            if i in spot and cfg[1] in (1.0, 0.25):                      # spot check against the original code
                for r in RECALL_TARGETS:
                    ref = tokens_until_recall(order, u.gold, costs, r)
                    check_diff = max(check_diff, abs(ref["tokens"] - tc[f"tokens_r{r}"]),
                                     int(ref["reachable"] != tc[f"reachable_r{r}"]))
                for b in TOKEN_BUDGETS:
                    check_diff = max(check_diff, abs(recall_at_token_budget(order, u.gold, costs, b)
                                                     - tc[f"recall_budget_{b}"]))
    log(f"  token curves done ({time.time() - t0:.0f}s)")
    groups = [u.group for u in units]
    base = rows[("unfiltered", 1.0)]
    summary, tests = {}, []
    for cfg in configs:
        R = rows[cfg]
        e = {"primary_metric_mean": float(np.mean(evals[cfg]))}
        for r in RECALL_TARGETS:
            reach = np.array([x[f"reachable_r{r}"] for x in R], dtype=float)
            toks = np.array([x[f"tokens_r{r}"] if x[f"reachable_r{r}"] else np.inf for x in R], dtype=float)
            e[f"reach_r{r}"] = float(reach.mean())
            med = float(np.median(toks))                                 # inf if half or more are unreachable
            e[f"median_tokens_r{r}"] = med if np.isfinite(med) else None
            fin = toks[np.isfinite(toks)]
            e[f"mean_tokens_r{r}_reachable"] = float(fin.mean()) if fin.size else None
        for b in TOKEN_BUDGETS:
            e[f"recall_budget_{b}"] = float(np.mean([x[f"recall_budget_{b}"] for x in R]))
        if cfg != ("unfiltered", 1.0):
            d = np.array([x[f"recall_budget_{PRIMARY_BUDGET}"] for x in R]) - \
                np.array([x[f"recall_budget_{PRIMARY_BUDGET}"] for x in base])
            e["recall_4k_vs_unfiltered"] = p2.boot_diff(groups, d)
            tests.append((cfg, e["recall_4k_vs_unfiltered"]["p_boot"]))
            dr = np.array([x[f"reachable_r{PRIMARY_R}"] for x in R], float) - \
                np.array([x[f"reachable_r{PRIMARY_R}"] for x in base], float)
            e["reach_r0.8_vs_unfiltered"] = p2.boot_diff(groups, dr)
            both = [(a[f"tokens_r{PRIMARY_R}"], x[f"tokens_r{PRIMARY_R}"]) for a, x in zip(base, R)
                    if a[f"reachable_r{PRIMARY_R}"] and x[f"reachable_r{PRIMARY_R}"] and a[f"tokens_r{PRIMARY_R}"] > 0]
            idx = [k for k, (a, x) in enumerate(zip(base, R))
                   if a[f"reachable_r{PRIMARY_R}"] and x[f"reachable_r{PRIMARY_R}"] and a[f"tokens_r{PRIMARY_R}"] > 0]
            if both:
                rel = np.array([(a - b) / a for a, b in both])
                e["token_saving_r0.8_both_reach"] = {**p2.boot_diff([groups[k] for k in idx], rel),
                                                    "n_units": len(both)}
        summary.setdefault(cfg[0], {})[str(cfg[1])] = e
    for (cfg, _), q in zip(tests, p2.holm([x[1] for x in tests])):
        summary[cfg[0]][str(cfg[1])]["recall_4k_vs_unfiltered"]["p_holm"] = q

    # ---- lifecycle costs
    spec_leaf_vec = S["tax_leaf"][1]
    with Meter() as m_lab:
        taus, _ = choose_taus(np.asarray(D, dtype=np.float32) @ spec_leaf_vec.astype(np.float32).T)
        lm = p3._assign(D @ spec_leaf_vec.T, taus[1])
    hold = np.sort(rng.choice(D.shape[0], size=max(1, int(round(0.01 * D.shape[0]))), replace=False))
    with Meter() as m_upd:
        p3._assign(D[hold] @ spec_leaf_vec.T, taus[1])
    with Meter() as m_km:
        p3.kmeans_topics(D, topics["info"]["n_leaves"], topics["info"]["n_top"], float(lm.sum(1).mean()))
    km_vec = S["km_flat"][1]
    with Meter() as m_km_upd:
        np.argmax(D[hold] @ km_vec.T, 1)
    route, score_full, score_kept = [], [], []
    mem, vec = S["tax_leaf"]
    for i, u in enumerate(units):
        cand, q = cand_of[i], Q[u.qpos]
        a = time.perf_counter()
        keep, _ = p3.matched_keep(mem[cand], vec @ q, 0.5)
        b = time.perf_counter()
        D[cand] @ q
        c = time.perf_counter()
        D[cand[keep]] @ q
        d = time.perf_counter()
        route.append(b - a)
        score_full.append(c - b)
        score_kept.append(d - c)
    life = {"tokenize_corpus_cpu_s": m_tok.cpu, "taxonomy_label_corpus_cpu_s": m_lab.cpu,
            "taxonomy_label_1pct_cpu_s": m_upd.cpu, "kmeans_fit_and_label_cpu_s": m_km.cpu,
            "kmeans_label_1pct_cpu_s": m_km_upd.cpu, "route_ms_per_query_tax_leaf_50": 1000 * float(np.mean(route)),
            "dense_score_ms_per_query_full": 1000 * float(np.mean(score_full)),
            "dense_score_ms_per_query_kept_tax_leaf_50": 1000 * float(np.mean(score_kept)),
            "n_docs": int(D.shape[0]), "n_hold": int(hold.size)}
    p3ref = p3.OUT / (name.replace("/", "__") + ("_smoke" if smoke else "") + ".json")
    p3sum = json.loads(p3ref.read_text(encoding="utf-8"))["summary"] if p3ref.exists() else None
    return {
        "dataset": name, "smoke": smoke, "primary": pm, "n_units": len(units), "n_groups": len(set(groups)),
        "tokenizer": enc_name, "token_overhead": TOKEN_OVERHEAD, "recall_targets": list(RECALL_TARGETS),
        "budgets": list(TOKEN_BUDGETS), "chunk_tokens": {"median": float(np.median(costs)), "mean": float(costs.mean()),
                                                          "p95": float(np.percentile(costs, 95))},
        "summary": summary, "lifecycle": life, "spot_check_max_diff": float(check_diff),
        "phase2_hybrid_heldout": ctx["p2res"]["heldout"]["hybrid"], "phase3_summary": p3sum,
        "seconds": round(time.time() - t0, 1),
    }


def run(names, smoke, force, log=print):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = OUT / f"{name.replace('/', '__')}{'_smoke' if smoke else ''}.json"
        if path.exists() and not force:
            log(f"== {name}: cached result {path.name} (use --force to recompute)")
            continue
        log(f"== {name} [token frontier + lifecycle]")
        r = evaluate(name, smoke, log)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(r, indent=2), encoding="utf-8")
        tmp.replace(path)
        log(f"  saved {path.name} ({r['seconds']}s)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", nargs="+", default=list(DATASETS))
    ap.add_argument("--smoke", type=int, nargs="?", const=1000, default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(a.dataset, a.smoke, a.force)


if __name__ == "__main__":
    main(sys.argv[1:])
