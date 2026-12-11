"""Filter v2: improved filtering components, evaluated with the follow-up protocol.

Same data, folds (2-fold swap, seed 42), primary metric (capped Recall@50), tuning rule
(maximize mean primary metric on the tune fold), and paired question-cluster bootstrap
(2,000 resamples) as run_followup.py. Every variant is tuned on one fold and scored on the
other; pooled held-out numbers are reported.
"""
from __future__ import annotations

import itertools
import json
import sys

import numpy as np

from config import RESULTS, SEED
from followup_common import (
    N_BOOT_FOLLOWUP,
    capped_recall,
    cluster_bootstrap_mean,
    core_folds,
    miss_rate,
    paired_cluster_diff,
    tokens_until_recall,
)
from run_followup import _load_data, _units_g, _units_r
from taxonomy import assign_leaves, leaf_to_pillar_membership

np.seterr(all="ignore")
D = _load_data()
EMB = D["chunk_emb"].astype(np.float64)
LEAF = D["mats"]["leaf"].astype(np.float64)
PILLAR = D["mats"]["pillar"].astype(np.float64)
LEAF_SIM = EMB @ LEAF.T                      # (n_chunks, 14)
PILLAR_OF_LEAF = np.array([D["tax"].pillar_ids.index(D["tax"].leaf_to_pillar[l]) for l in D["tax"].leaf_ids])
from config import PROCESSED  # noqa: E402
COSTS = np.load(PROCESSED / "chunk_token_costs.npy")
assert COSTS.shape[0] == EMB.shape[0]
TAUS = D["taus"]
MEM = {t: assign_leaves(LEAF_SIM, t) for t in TAUS}
PMEM = {t: leaf_to_pillar_membership(MEM[t], D["tax"]) for t in TAUS}
# z-scored topic profile of every chunk (per-leaf standardization over the corpus)
LS_MU, LS_SD = LEAF_SIM.mean(0), LEAF_SIM.std(0) + 1e-9
PROF = (LEAF_SIM - LS_MU) / LS_SD


def softmax(x, t):
    z = (x - x.max()) / t
    e = np.exp(z)
    return e / e.sum()


# ---------------------------------------------------------------- variants
# Each returns (ranked_indices, candidate_set_size). q: query emb, uni: universe.

def v_A(q, uni, p):
    s = EMB[uni] @ q
    return uni[np.argsort(-s, kind="stable")], uni.size


def _rank(uni, score):
    return uni[np.argsort(-score, kind="stable")]


def v_B_leaf(q, uni, p):  # original hard filter (reference)
    sims = LEAF @ q
    sel = np.argsort(-sims)[: p["lam"]]
    keep = uni[MEM[p["tau"]][uni][:, sel].any(1)]
    return _rank(keep, EMB[keep] @ q), keep.size


def v_soft_route(q, uni, p):
    """Soft hierarchy routing: score = cos(q,c) + alpha * sum_l p(l|q) z(c,l).
    p(l|q) = softmax of query-leaf cosine at temperature T. Nothing is pruned."""
    w = softmax(LEAF @ q, p["T"])
    s = EMB[uni] @ q + p["alpha"] * (PROF[uni] @ w) / 10.0
    return _rank(uni, s), uni.size


def _prf_profile(q, uni, m):
    s = EMB[uni] @ q
    top = uni[np.argsort(-s)[:m]]
    return PROF[top].mean(0), s


def v_prf_soft(q, uni, p):
    """Feedback-routed soft filter: the query's topic profile is estimated from the
    top-m first-pass chunks (in leaf space), and each chunk is boosted by its topic
    agreement cos(profile_c, profile_q). Nothing is pruned."""
    prof_q, s = _prf_profile(q, uni, p["m"])
    pc = PROF[uni]
    agree = (pc @ prof_q) / (np.linalg.norm(pc, axis=1) * np.linalg.norm(prof_q) + 1e-9)
    return _rank(uni, s + p["alpha"] * agree / 10.0), uni.size


def v_prf_hard(q, uni, p):
    """Feedback-routed hard filter: route to leaves voted by the top-m first-pass
    chunks (share >= vote), prune chunks outside them, rank by cosine."""
    s = EMB[uni] @ q
    top = uni[np.argsort(-s)[: p["m"]]]
    mem = MEM[p["tau"]]
    share = mem[top].mean(0)
    sel = np.flatnonzero(share >= p["vote"])
    if sel.size == 0:
        sel = np.array([int(np.argmax(share))])
    keep_mask = mem[uni][:, sel].any(1)
    keep = uni[keep_mask]
    return _rank(keep, s[keep_mask]), keep.size


def v_prf_gate(q, uni, p):
    """Hybrid (recommended form): feedback-routed topic gate applied softly. Chunks
    in the routed leaves get +beta, and every chunk gets the continuous topic
    agreement term. Nothing is pruned, so miss rate is 0 by construction."""
    s = EMB[uni] @ q
    top = uni[np.argsort(-s)[: p["m"]]]
    prof_q = PROF[top].mean(0)
    pc = PROF[uni]
    agree = (pc @ prof_q) / (np.linalg.norm(pc, axis=1) * np.linalg.norm(prof_q) + 1e-9)
    mem = MEM[p["tau"]]
    share = mem[top].mean(0)
    sel = np.flatnonzero(share >= 0.5)
    if sel.size == 0:
        sel = np.array([int(np.argmax(share))])
    gate = mem[uni][:, sel].any(1).astype(float)
    return _rank(uni, s + (p["alpha"] * agree + p["beta"] * gate) / 10.0), uni.size


def v_centroid_soft(q, uni, p):
    """Topic-centroid soft filter in embedding space (no taxonomy): boost by cosine to
    the centroid of the top-m first-pass chunks."""
    s = EMB[uni] @ q
    top = uni[np.argsort(-s)[: p["m"]]]
    c = EMB[top].mean(0)
    c /= np.linalg.norm(c)
    return _rank(uni, s + p["alpha"] * (EMB[uni] @ c) / 10.0), uni.size


# ---- data-calibrated topic nodes: leaf vector = normalize(desc + mean of chunks whose top-1 leaf is l)
def _calibrated_leaf(mix):
    top1 = np.argmax(LEAF_SIM, 1)
    out = np.zeros_like(LEAF)
    for l in range(LEAF.shape[0]):
        cen = EMB[top1 == l].mean(0) if np.any(top1 == l) else LEAF[l]
        cen /= np.linalg.norm(cen)
        v = (1 - mix) * LEAF[l] + mix * cen
        out[l] = v / np.linalg.norm(v)
    return out


CAL = {m: _calibrated_leaf(m) for m in (0.5, 1.0)}
CAL_SIM = {m: EMB @ CAL[m].T for m in CAL}
CAL_PROF = {m: (CAL_SIM[m] - CAL_SIM[m].mean(0)) / (CAL_SIM[m].std(0) + 1e-9) for m in CAL}


def v_soft_route_cal(q, uni, p):
    """Soft routing over data-calibrated topic nodes."""
    w = softmax(CAL[p["mix"]] @ q, p["T"])
    s = EMB[uni] @ q + p["alpha"] * (CAL_PROF[p["mix"]][uni] @ w) / 10.0
    return _rank(uni, s), uni.size


def v_soft_route_pillar(q, uni, p):
    """Two-level soft routing: leaf term + pillar term (the hierarchy is used)."""
    wl = softmax(LEAF @ q, p["T"])
    wp = softmax(PILLAR @ q, p["T"])
    pil = np.stack([PROF[:, PILLAR_OF_LEAF == k].max(1) for k in range(3)], 1)
    s = EMB[uni] @ q + p["alpha"] * (PROF[uni] @ wl) / 10.0 + p["gamma"] * (pil[uni] @ wp) / 10.0
    return _rank(uni, s), uni.size


def _feats(q, uni):
    """Per-(query, chunk) topic-filter features, z-scored within the query's universe."""
    s = EMB[uni] @ q
    f = [s]
    for T in (0.02, 0.05, 0.1):
        f.append(PROF[uni] @ softmax(LEAF @ q, T))
    top = uni[np.argsort(-s)[:10]]
    pq = PROF[top].mean(0)
    pc = PROF[uni]
    f.append((pc @ pq) / (np.linalg.norm(pc, axis=1) * np.linalg.norm(pq) + 1e-9))
    f.append(CAL_PROF[1.0][uni] @ softmax(CAL[1.0] @ q, 0.05))
    X = np.stack(f, 1)
    X = (X - X.mean(0)) / (X.std(0) + 1e-9)
    return X


LEARNED = {}


def fit_learned(units, C):
    from sklearn.linear_model import LogisticRegression
    Xs, ys = [], []
    for u in units:
        X = _feats(u["q_emb"].astype(np.float64), u["universe"])
        y = np.isin(u["universe"], u["gold"]).astype(int)
        Xs.append(X); ys.append(y)
    clf = LogisticRegression(C=C, class_weight="balanced", max_iter=2000)
    clf.fit(np.vstack(Xs), np.concatenate(ys))
    return clf.coef_[0]


def v_learned(q, uni, p):
    """Learned soft topic filter: logistic weights over cosine + topic-agreement
    features, fit on the tune fold's gold labels only (different questions)."""
    w = LEARNED[p["key"]]
    return _rank(uni, _feats(q, uni) @ w), uni.size


# ---- lexical (BM25) signal, corpus statistics only (no labels)
def _build_bm25(k1=1.2, b=0.75):
    from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS
    stop = set(ENGLISH_STOP_WORDS) | {"company", "does", "report", "reports", "disclose", "provide",
                                      "e", "g", "etc", "related", "refer", "set", "use"}
    cv = CountVectorizer(lowercase=True, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9\-]+\b", stop_words=list(stop))
    tf = cv.fit_transform(D["chunks"]["text"].astype(str).tolist()).tocsc().astype(np.float64)
    n = tf.shape[0]
    dfreq = np.diff(tf.indptr)
    idf = np.log(1 + (n - dfreq + 0.5) / (dfreq + 0.5))
    dl = np.asarray(tf.sum(1)).ravel()
    norm = k1 * (1 - b + b * dl / dl.mean())
    tf = tf.tocoo()
    vals = tf.data * (k1 + 1) / (tf.data + norm[tf.row])
    from scipy.sparse import csr_matrix
    W = csr_matrix((vals * idf[tf.col], (tf.row, tf.col)), shape=tf.shape)
    return cv, W


CV, BM = _build_bm25()
_QTXT = {i: t for t, i in D["qmap"].items()}


def bm25(qtext, uni):
    q = (CV.transform([qtext]) > 0).astype(np.float64)
    return np.asarray(BM[uni] @ q.T.toarray()).ravel()


def _z(x):
    return (x - x.mean()) / (x.std() + 1e-9)


def _qtext(q):
    # recover question text from its embedding row
    i = int(np.argmax(D["question_emb"] @ q.astype(np.float32)))
    return _QTXT[i]


def v_hybrid(q, uni, p):
    """Lexical soft filter: z(cos) + w * z(BM25) within the universe."""
    s = EMB[uni] @ q
    return _rank(uni, _z(s) + p["w"] * _z(bm25(_qtext(q), uni))), uni.size


def v_hybrid_topic(q, uni, p):
    """Full hybrid filter: z(cos) + w*z(BM25) + a*z(soft topic routing)."""
    s = EMB[uni] @ q
    topic = PROF[uni] @ softmax(LEAF @ q, p["T"])
    return _rank(uni, _z(s) + p["w"] * _z(bm25(_qtext(q), uni)) + p["a"] * _z(topic)), uni.size


def v_lex_prefilter(q, uni, p):
    """Hard lexical-topic pre-filter: keep chunks in the dense top-N OR BM25 top-N, rank by fused score."""
    s = EMB[uni] @ q
    lx = bm25(_qtext(q), uni)
    n = max(1, int(np.ceil(p["frac"] * uni.size)))
    keep = np.zeros(uni.size, bool)
    keep[np.argsort(-s)[:n]] = True
    keep[np.argsort(-lx)[:n]] = True
    sc = _z(s) + p["w"] * _z(lx)
    k = uni[keep]
    return k[np.argsort(-sc[keep], kind="stable")], k.size


LEAF_DESC = [x["description"] + " " + x["name"] for x in __import__("taxonomy").TAXONOMY_LEAVES]


def v_hybrid_route(q, uni, p):
    """Hierarchy-routed hybrid filter: route the query to its top-lam leaves (tree),
    expand the lexical query with those leaves' descriptions at weight mu, fuse with cosine."""
    s = EMB[uni] @ q
    lx = bm25(_qtext(q), uni)
    sel = np.argsort(-(LEAF @ q))[: p["lam"]]
    ex = sum(bm25(LEAF_DESC[l], uni) for l in sel)
    return _rank(uni, _z(s) + p["w"] * _z(lx + p["mu"] * ex)), uni.size


def v_hybrid_route_prune(q, uni, p):
    """Hard version: hierarchy-routed hybrid score, then keep only the top `frac` of the universe."""
    ranked, _ = v_hybrid_route(q, uni, p)
    n = max(1, int(np.ceil(p["frac"] * uni.size)))
    return ranked[:n], n


VARIANTS = {
    "A": (v_A, [{}]),
    "B_leaf": (v_B_leaf, [{"tau": t, "lam": l} for t in TAUS for l in (1, 2, 3)]),
    "soft_route": (v_soft_route, [{"T": T, "alpha": a} for T in (0.01, 0.02, 0.05, 0.1, 0.2, 1.0)
                                  for a in (0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 1.6)]),
    "soft_route_cal": (v_soft_route_cal, [{"mix": m, "T": T, "alpha": a} for m in (0.5, 1.0)
                                          for T in (0.02, 0.05, 0.1, 0.2) for a in (0.1, 0.2, 0.3, 0.5, 0.8, 1.2)]),
    "soft_route_2lvl": (v_soft_route_pillar, [{"T": T, "alpha": a, "gamma": g} for T in (0.05, 0.1, 0.2)
                                              for a in (0.2, 0.3, 0.5, 0.8) for g in (0.0, 0.1, 0.2, 0.4)]),
    "learned": (v_learned, "LEARNED"),
    "hybrid_lex": (v_hybrid, [{"w": w} for w in (0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0)]),
    "hybrid_lex_topic": (v_hybrid_topic, [{"w": w, "a": a, "T": T} for w in (0.1, 0.2, 0.3, 0.5, 0.7)
                                          for a in (0.0, 0.1, 0.2, 0.3, 0.5) for T in (0.02, 0.05, 0.1)]),
    "lex_prefilter": (v_lex_prefilter, [{"frac": f, "w": w} for f in (0.1, 0.15, 0.25, 0.5, 0.75)
                                        for w in (0.1, 0.2, 0.3, 0.4, 0.5, 0.7)]),
    "hybrid_route": (v_hybrid_route, [{"w": w, "mu": mu, "lam": l} for w in (0.2, 0.3, 0.4, 0.5, 0.7)
                                      for mu in (0.0, 0.05, 0.1, 0.2, 0.4) for l in (1, 2)]),
    "hybrid_route_prune": (v_hybrid_route_prune, [{"w": w, "mu": mu, "lam": l, "frac": f}
                                                  for w in (0.3, 0.4, 0.5) for mu in (0.0, 0.1, 0.2)
                                                  for l in (1, 2) for f in (0.1, 0.25, 0.5)]),
    "prf_hard": (v_prf_hard, [{"tau": t, "m": m, "vote": v} for t in TAUS for m in (5, 10, 20) for v in (0.2, 0.3, 0.5)]),
    "prf_soft": (v_prf_soft, [{"m": m, "alpha": a} for m in (5, 10, 20) for a in (0.1, 0.2, 0.3, 0.5, 0.8)]),
    "prf_gate": (v_prf_gate, [{"tau": t, "m": m, "alpha": a, "beta": b} for t in TAUS for m in (5, 10, 20)
                              for a in (0.0, 0.2, 0.3, 0.5) for b in (0.0, 0.1, 0.2, 0.3) if a + b > 0]),
    "centroid_soft": (v_centroid_soft, [{"m": m, "alpha": a} for m in (5, 10, 20) for a in (0.1, 0.2, 0.3, 0.5, 0.8)]),
}


def score_units(fn, params, units):
    out = []
    for u in units:
        ranked, ncand = fn(u["q_emb"].astype(np.float64), u["universe"], params)
        t = tokens_until_recall(ranked, u["gold"], COSTS, 0.8)
        out.append({
            "question": u["question"], "unit_id": u["unit_id"],
            "cr50": capped_recall(u["gold"], ranked, 50),
            "cr20": capped_recall(u["gold"], ranked, 20),
            "cr100": capped_recall(u["gold"], ranked, 100),
            "miss": miss_rate(u["gold"], ranked),
            "sel": ncand / u["universe"].size,
            "tok80": t["tokens"] if t["reachable"] else np.nan,
        })
    return out


def tune(fn, grid, units):
    best = None
    for p in grid:
        m = np.mean([r["cr50"] for r in score_units(fn, p, units)])
        key = (round(m, 10),)
        if best is None or key > best[0]:
            best = (key, p, m)
    return best[1], best[2]


def main():
    folds = core_folds(D["queries"])
    extra_q = sorted(D["queries"].loc[D["queries"]["set_type"] == "extra", "question"].unique())
    global EXTRA
    EXTRA = {"R": _units_r(D, extra_q), "G": _units_g(D, extra_q)}
    results = {}
    for setting, unit_fn in (("R", _units_r), ("G", _units_g)):
        avg = "unit" if setting == "R" else "question"
        names = list(VARIANTS) + ["AUTO"]
        held = {k: [] for k in names}
        frozen = {k: [] for k in names}
        extra_rows = {k: [] for k in names}
        for fold in folds["folds"]:
            tu, te = unit_fn(D, fold["tune"]), unit_fn(D, fold["test"])
            for name, (fn, grid) in VARIANTS.items():
                if grid == "LEARNED":
                    grid = []
                    for C in (0.01, 0.1, 1.0):
                        key = f"{setting}{fold['fold_id']}C{C}"
                        LEARNED[key] = fit_learned(tu, C)
                        grid.append({"key": key})
                p, tscore = tune(fn, grid, tu)
                if name == "learned":
                    p = {**p, "w": LEARNED[p["key"]].round(3).tolist()}
                frozen[name].append({"fold": fold["fold_id"], "params": p, "tune_cr50": tscore})
                held[name] += score_units(fn, p, te)
                if fold["fold_id"] == 0:
                    extra_rows[name] = score_units(fn, p, EXTRA[setting])
            # nested selection: the variant itself is chosen on the tune fold
            cand = [n for n in VARIANTS if n != "A"]
            pick = max(cand, key=lambda n: frozen[n][-1]["tune_cr50"])
            frozen["AUTO"].append({"fold": fold["fold_id"], "picked": pick, "params": frozen[pick][-1]["params"]})
            fn = VARIANTS[pick][0]
            held["AUTO"] += score_units(fn, frozen[pick][-1]["params"], te)
            if fold["fold_id"] == 0:
                extra_rows["AUTO"] = score_units(fn, frozen[pick][-1]["params"], EXTRA[setting])
            print(f"{setting} fold {fold['fold_id']} done", file=sys.stderr)
        base = sorted(held["A"], key=lambda r: r["unit_id"])
        res = {}
        for name in names:
            rows = sorted(held[name], key=lambda r: r["unit_id"])
            qs = [r["question"] for r in rows]
            blk = {"frozen": frozen[name]}
            for key in ("cr20", "cr50", "cr100", "miss", "sel"):
                v = np.array([np.nan if r[key] is None else r[key] for r in rows], float)
                blk[key] = cluster_bootstrap_mean(qs, v, N_BOOT_FOLLOWUP, SEED, avg)
            blk["diff_cr50"] = paired_cluster_diff(qs, np.array([r["cr50"] for r in base], float),
                                                   np.array([r["cr50"] for r in rows], float), N_BOOT_FOLLOWUP, SEED, avg)
            blk["diff_cr20"] = paired_cluster_diff(qs, np.array([r["cr20"] for r in base], float),
                                                   np.array([r["cr20"] for r in rows], float), N_BOOT_FOLLOWUP, SEED, avg)
            ta = np.array([r["tok80"] for r in base], float)
            tb = np.array([r["tok80"] for r in rows], float)
            sav = (ta - tb) / ta
            blk["tok_saving80"] = cluster_bootstrap_mean(qs, sav, N_BOOT_FOLLOWUP, SEED, avg)
            blk["per_question_cr50"] = {}
            for q in sorted(set(qs)):
                a = np.mean([r["cr50"] for r in base if r["question"] == q])
                b = np.mean([r["cr50"] for r in rows if r["question"] == q])
                blk["per_question_cr50"][q] = [a, b]
            ex = sorted(extra_rows[name], key=lambda r: r["unit_id"])
            exa = sorted(extra_rows["A"], key=lambda r: r["unit_id"])
            blk["extra_cr50"] = cluster_bootstrap_mean([r["question"] for r in ex], np.array([r["cr50"] for r in ex], float), N_BOOT_FOLLOWUP, SEED, avg)
            blk["extra_diff_cr50"] = paired_cluster_diff([r["question"] for r in ex], np.array([r["cr50"] for r in exa], float),
                                                         np.array([r["cr50"] for r in ex], float), N_BOOT_FOLLOWUP, SEED, avg)
            blk["n_q_win_tie_loss"] = [int(sum(b > a + 1e-9 for a, b in blk["per_question_cr50"].values())),
                                       int(sum(abs(b - a) <= 1e-9 for a, b in blk["per_question_cr50"].values())),
                                       int(sum(b < a - 1e-9 for a, b in blk["per_question_cr50"].values()))]
            res[name] = blk
        results[setting] = res
        print(f"\n=== Setting {setting} (pooled held-out, {len(base)} units) ===")
        print(f"{'variant':14s} {'cR@50':>22s} {'dR@50 vs A':>26s} {'cR@20':>7s} {'dR@20':>22s} {'miss':>6s} {'sel':>5s} {'tok save@0.8':>22s}")
        for name, b in res.items():
            f = lambda d: f"{d['mean']:.3f} [{d['ci95_low']:.3f},{d['ci95_high']:.3f}]"
            dd = b["diff_cr50"]; d2 = b["diff_cr20"]
            print(f"{name:14s} {f(b['cr50']):>22s} {dd['mean_diff']:+.3f} [{dd['ci95_low']:+.3f},{dd['ci95_high']:+.3f}]{'*' if dd['ci_entirely_above_0'] else ' '} "
                  f"{b['cr20']['mean']:.3f} {d2['mean_diff']:+.3f} [{d2['ci95_low']:+.3f},{d2['ci95_high']:+.3f}]{'*' if d2['ci_entirely_above_0'] else ' '} "
                  f"{b['miss']['mean']:.3f} {b['sel']['mean']:.2f} {f(b['tok_saving80']):>22s}")
            ed = b["extra_diff_cr50"]
            print(f"{'':14s} frozen: {[x.get('picked', '') or x['params'] for x in b['frozen']]}")
            print(f"{'':14s} q win/tie/loss {b['n_q_win_tie_loss']}  EXTRA cR@50 {b['extra_cr50']['mean']:.3f} d {ed['mean_diff']:+.3f} [{ed['ci95_low']:+.3f},{ed['ci95_high']:+.3f}]")
    def conv(o):
        if isinstance(o, dict):
            return {k: conv(v) for k, v in o.items()}
        if isinstance(o, list):
            return [conv(v) for v in o]
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        return o
    (RESULTS / "filter_v2_results.json").write_text(json.dumps(conv(results), indent=1))


if __name__ == "__main__":
    main()
