"""All 15 filter variants (+ baseline A) from the CSE 584 filter-v2 study, dataset-agnostic.

Every filter has the same signature:

    ranked_idx, n_candidates = FILTER(ctx, query, universe, params)

    ctx       : FilterContext, built once per dataset (embeddings, topic tree, BM25 index)
    query     : dict with "emb" (L2-normalized np.ndarray, shape (dim,)) and "text" (str)
    universe  : np.ndarray of chunk row indices the query is allowed to search
                (all chunks for corpus-wide search, or one document's chunks for per-document search)
    params    : dict of hyper-parameters (see GRIDS at the bottom)

    ranked_idx    : chunk row indices, best first (may be shorter than `universe` if the filter prunes)
    n_candidates  : how many chunks survived the filter (== len(universe) for filters that only re-rank)
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer

np.seterr(all="ignore")

# Question boilerplate words that carry no topic information. EDIT THIS LIST FOR YOUR DATASET.
EXTRA_STOPWORDS = {"company", "does", "report", "reports", "disclose", "provide",
                   "e", "g", "etc", "related", "refer", "set", "use"}


# ============================================================================ context
class FilterContext:
    """Everything the filters need, precomputed once.

    chunk_emb  : (n_chunks, dim) L2-normalized chunk embeddings
    chunk_text : list[str] of length n_chunks (used for BM25)
    leaf_emb   : (n_leaves, dim) L2-normalized embeddings of the leaf topic descriptions
    leaf_text  : list[str] leaf "name + description" text (used by hybrid_route)
    leaf_parent: list[int] index of each leaf's parent topic (pillar), or None if the tree is flat
    parent_emb : (n_parents, dim) L2-normalized parent-topic embeddings, or None
    """

    def __init__(self, chunk_emb, chunk_text, leaf_emb, leaf_text, leaf_parent=None, parent_emb=None,
                 bm25_k1=1.2, bm25_b=0.75, extra_stopwords=EXTRA_STOPWORDS):
        self.EMB = np.asarray(chunk_emb, dtype=np.float64)
        self.LEAF = np.asarray(leaf_emb, dtype=np.float64)
        self.LEAF_TEXT = list(leaf_text)
        self.PILLAR = None if parent_emb is None else np.asarray(parent_emb, dtype=np.float64)
        self.PILLAR_OF_LEAF = None if leaf_parent is None else np.asarray(leaf_parent, dtype=int)

        # chunk-to-topic similarity and its per-topic z-score ("topic profile" of each chunk)
        self.LEAF_SIM = self.EMB @ self.LEAF.T
        self.PROF = (self.LEAF_SIM - self.LEAF_SIM.mean(0)) / (self.LEAF_SIM.std(0) + 1e-9)

        # topic-assignment thresholds tau: p25/p50/p75 of each chunk's 2nd-highest topic similarity
        top2 = np.partition(self.LEAF_SIM, -2, axis=1)[:, -2:]
        second = np.min(top2, axis=1)
        taus = [float(np.quantile(second, q)) for q in (0.25, 0.5, 0.75)]
        for i in (1, 2):
            if taus[i] <= taus[i - 1]:
                taus[i] = min(0.999, taus[i - 1] + 0.01)
        self.TAUS = taus
        # MEM[tau][c, l] = chunk c belongs to leaf l (similarity >= tau, plus its top-1 leaf always)
        self.MEM = {}
        top1 = np.argmax(self.LEAF_SIM, axis=1)
        for t in taus:
            m = self.LEAF_SIM >= t
            m[np.arange(m.shape[0]), top1] = True
            self.MEM[t] = m

        # data-calibrated topic vectors: mix of the description vector and the mean of chunks
        # whose top-1 topic is that leaf
        self.CAL, self.CAL_PROF = {}, {}
        for mix in (0.5, 1.0):
            out = np.zeros_like(self.LEAF)
            for l in range(self.LEAF.shape[0]):
                cen = self.EMB[top1 == l].mean(0) if np.any(top1 == l) else self.LEAF[l].copy()
                cen /= np.linalg.norm(cen)
                v = (1 - mix) * self.LEAF[l] + mix * cen
                out[l] = v / np.linalg.norm(v)
            sim = self.EMB @ out.T
            self.CAL[mix] = out
            self.CAL_PROF[mix] = (sim - sim.mean(0)) / (sim.std(0) + 1e-9)

        # BM25 index over the chunk text (corpus statistics only, no labels)
        stop = set(ENGLISH_STOP_WORDS) | set(extra_stopwords)
        self.CV = CountVectorizer(lowercase=True, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9\-]+\b",
                                  stop_words=list(stop))
        tf = self.CV.fit_transform([str(t) for t in chunk_text]).tocsc().astype(np.float64)
        n = tf.shape[0]
        dfreq = np.diff(tf.indptr)
        idf = np.log(1 + (n - dfreq + 0.5) / (dfreq + 0.5))
        dl = np.asarray(tf.sum(1)).ravel()
        norm = bm25_k1 * (1 - bm25_b + bm25_b * dl / max(dl.mean(), 1e-9))
        tf = tf.tocoo()
        vals = tf.data * (bm25_k1 + 1) / (tf.data + norm[tf.row])
        self.BM = csr_matrix((vals * idf[tf.col], (tf.row, tf.col)), shape=tf.shape)

    def bm25(self, text, uni):
        """BM25 score of every chunk in `uni` for the query text."""
        q = (self.CV.transform([text]) > 0).astype(np.float64)
        return np.asarray(self.BM[uni] @ q.T.toarray()).ravel()


# ============================================================================ helpers
def softmax(x, t):
    z = (x - x.max()) / t
    e = np.exp(z)
    return e / e.sum()


def _rank(uni, score):
    return uni[np.argsort(-score, kind="stable")]


def _z(x):
    return (x - x.mean()) / (x.std() + 1e-9)


def _cos_rows(M, v):
    return (M @ v) / (np.linalg.norm(M, axis=1) * np.linalg.norm(v) + 1e-9)


# ============================================================================ baseline
def v_A(ctx, query, uni, p):
    """BASELINE A: rank every chunk by cosine similarity to the query. No filter."""
    s = ctx.EMB[uni] @ query["emb"]
    return uni[np.argsort(-s, kind="stable")], uni.size


# ============================================================================ family 1: hard topic filter
def v_B_leaf(ctx, query, uni, p):
    """Original hard topic filter: route the query to its top-`lam` leaf topics, DELETE chunks
    outside those topics, rank survivors by cosine.  params: tau, lam."""
    sel = np.argsort(-(ctx.LEAF @ query["emb"]))[: p["lam"]]
    keep = uni[ctx.MEM[p["tau"]][uni][:, sel].any(1)]
    return _rank(keep, ctx.EMB[keep] @ query["emb"]), keep.size


# ============================================================================ family 2: soft topic routing
def v_soft_route(ctx, query, uni, p):
    """score = cos(q,c) + alpha * sum_l p(l|q) * z(c,l); p(l|q) = softmax(query-topic cosine / T).
    Nothing deleted.  params: T, alpha."""
    q = query["emb"]
    w = softmax(ctx.LEAF @ q, p["T"])
    return _rank(uni, ctx.EMB[uni] @ q + p["alpha"] * (ctx.PROF[uni] @ w) / 10.0), uni.size


def v_soft_route_cal(ctx, query, uni, p):
    """Soft routing over data-calibrated topic vectors.  params: mix (0.5|1.0), T, alpha."""
    q = query["emb"]
    w = softmax(ctx.CAL[p["mix"]] @ q, p["T"])
    return _rank(uni, ctx.EMB[uni] @ q + p["alpha"] * (ctx.CAL_PROF[p["mix"]][uni] @ w) / 10.0), uni.size


def v_soft_route_2lvl(ctx, query, uni, p):
    """Two-level soft routing: leaf term + parent-topic term.  params: T, alpha, gamma.
    Needs a two-level topic tree (leaf_parent + parent_emb)."""
    q = query["emb"]
    wl = softmax(ctx.LEAF @ q, p["T"])
    wp = softmax(ctx.PILLAR @ q, p["T"])
    n_par = ctx.PILLAR.shape[0]
    pil = np.stack([ctx.PROF[:, ctx.PILLAR_OF_LEAF == k].max(1) for k in range(n_par)], 1)
    s = ctx.EMB[uni] @ q + p["alpha"] * (ctx.PROF[uni] @ wl) / 10.0 + p["gamma"] * (pil[uni] @ wp) / 10.0
    return _rank(uni, s), uni.size


# ============================================================================ family 3: feedback (PRF) routing
def v_prf_hard(ctx, query, uni, p):
    """Topics voted by the top-m first-pass results (share >= vote) are kept; other chunks
    DELETED; rank by cosine.  params: tau, m, vote."""
    s = ctx.EMB[uni] @ query["emb"]
    top = uni[np.argsort(-s)[: p["m"]]]
    mem = ctx.MEM[p["tau"]]
    share = mem[top].mean(0)
    sel = np.flatnonzero(share >= p["vote"])
    if sel.size == 0:
        sel = np.array([int(np.argmax(share))])
    keep_mask = mem[uni][:, sel].any(1)
    return _rank(uni[keep_mask], s[keep_mask]), int(keep_mask.sum())


def v_prf_soft(ctx, query, uni, p):
    """Boost chunks whose topic profile agrees with the mean profile of the top-m first-pass
    results.  params: m, alpha."""
    s = ctx.EMB[uni] @ query["emb"]
    top = uni[np.argsort(-s)[: p["m"]]]
    agree = _cos_rows(ctx.PROF[uni], ctx.PROF[top].mean(0))
    return _rank(uni, s + p["alpha"] * agree / 10.0), uni.size


def v_prf_gate(ctx, query, uni, p):
    """prf_soft + a bonus beta for chunks in topics voted by >= 50% of the top-m results.
    params: tau, m, alpha, beta."""
    s = ctx.EMB[uni] @ query["emb"]
    top = uni[np.argsort(-s)[: p["m"]]]
    agree = _cos_rows(ctx.PROF[uni], ctx.PROF[top].mean(0))
    mem = ctx.MEM[p["tau"]]
    share = mem[top].mean(0)
    sel = np.flatnonzero(share >= 0.5)
    if sel.size == 0:
        sel = np.array([int(np.argmax(share))])
    gate = mem[uni][:, sel].any(1).astype(float)
    return _rank(uni, s + (p["alpha"] * agree + p["beta"] * gate) / 10.0), uni.size


def v_centroid_soft(ctx, query, uni, p):
    """Boost by cosine to the centroid of the top-m first-pass results (no topic tree).
    params: m, alpha."""
    s = ctx.EMB[uni] @ query["emb"]
    top = uni[np.argsort(-s)[: p["m"]]]
    c = ctx.EMB[top].mean(0)
    c /= np.linalg.norm(c)
    return _rank(uni, s + p["alpha"] * (ctx.EMB[uni] @ c) / 10.0), uni.size


# ============================================================================ family 4: learned filter
def learned_features(ctx, query, uni):
    """6 features per (query, chunk), z-scored within the universe: cosine, soft routing at
    T=0.02/0.05/0.1, PRF agreement (m=10), calibrated soft routing (mix=1, T=0.05)."""
    q = query["emb"]
    s = ctx.EMB[uni] @ q
    f = [s]
    for T in (0.02, 0.05, 0.1):
        f.append(ctx.PROF[uni] @ softmax(ctx.LEAF @ q, T))
    top = uni[np.argsort(-s)[:10]]
    f.append(_cos_rows(ctx.PROF[uni], ctx.PROF[top].mean(0)))
    f.append(ctx.CAL_PROF[1.0][uni] @ softmax(ctx.CAL[1.0] @ q, 0.05))
    X = np.stack(f, 1)
    return (X - X.mean(0)) / (X.std(0) + 1e-9)


def fit_learned(ctx, units, C):
    """Fit logistic-regression weights on TRAINING units only. Returns the weight vector."""
    from sklearn.linear_model import LogisticRegression
    X = np.vstack([learned_features(ctx, u["query"], u["universe"]) for u in units])
    y = np.concatenate([np.isin(u["universe"], u["gold"]).astype(int) for u in units])
    clf = LogisticRegression(C=C, class_weight="balanced", max_iter=2000)
    clf.fit(X, y)
    return clf.coef_[0]


def v_learned(ctx, query, uni, p):
    """Rank by learned_features @ weights.  params: weights (from fit_learned)."""
    return _rank(uni, learned_features(ctx, query, uni) @ np.asarray(p["weights"])), uni.size


# ============================================================================ family 5: lexical + semantic hybrid
def v_hybrid_lex(ctx, query, uni, p):
    """*** WINNER in the CSE 584 study ***
    score = z(cosine) + w * z(BM25), z-scored within the universe. Nothing deleted.  params: w."""
    s = ctx.EMB[uni] @ query["emb"]
    return _rank(uni, _z(s) + p["w"] * _z(ctx.bm25(query["text"], uni))), uni.size


def v_hybrid_lex_topic(ctx, query, uni, p):
    """z(cos) + w*z(BM25) + a*z(soft topic routing).  params: w, a, T."""
    q = query["emb"]
    s = ctx.EMB[uni] @ q
    topic = ctx.PROF[uni] @ softmax(ctx.LEAF @ q, p["T"])
    return _rank(uni, _z(s) + p["w"] * _z(ctx.bm25(query["text"], uni)) + p["a"] * _z(topic)), uni.size


def v_lex_prefilter(ctx, query, uni, p):
    """Keep (cosine top-N) UNION (BM25 top-N), N = frac*|universe|; DELETE the rest; rank by the
    hybrid score.  params: frac, w."""
    s = ctx.EMB[uni] @ query["emb"]
    lx = ctx.bm25(query["text"], uni)
    n = max(1, int(np.ceil(p["frac"] * uni.size)))
    keep = np.zeros(uni.size, bool)
    keep[np.argsort(-s)[:n]] = True
    keep[np.argsort(-lx)[:n]] = True
    sc = _z(s) + p["w"] * _z(lx)
    k = uni[keep]
    return k[np.argsort(-sc[keep], kind="stable")], k.size


def v_hybrid_route(ctx, query, uni, p):
    """Hybrid where the BM25 query is expanded with the text of the top-`lam` routed topics at
    weight mu.  params: w, mu, lam."""
    q = query["emb"]
    s = ctx.EMB[uni] @ q
    lx = ctx.bm25(query["text"], uni)
    sel = np.argsort(-(ctx.LEAF @ q))[: p["lam"]]
    ex = sum(ctx.bm25(ctx.LEAF_TEXT[l], uni) for l in sel)
    return _rank(uni, _z(s) + p["w"] * _z(lx + p["mu"] * ex)), uni.size


def v_hybrid_route_prune(ctx, query, uni, p):
    """hybrid_route, then keep only the top `frac` of the universe.  params: w, mu, lam, frac."""
    ranked, _ = v_hybrid_route(ctx, query, uni, p)
    n = max(1, int(np.ceil(p["frac"] * uni.size)))
    return ranked[:n], n


# ============================================================================ registry + tuning grids
def grids(ctx):
    """Hyper-parameter grids searched on the tuning folds (same as the CSE 584 study)."""
    T = ctx.TAUS
    g = {
        "A": (v_A, [{}]),
        "B_leaf": (v_B_leaf, [{"tau": t, "lam": l} for t in T for l in (1, 2, 3)]),
        "soft_route": (v_soft_route, [{"T": t, "alpha": a} for t in (0.01, 0.02, 0.05, 0.1, 0.2, 1.0)
                                      for a in (0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 1.6)]),
        "soft_route_cal": (v_soft_route_cal, [{"mix": m, "T": t, "alpha": a} for m in (0.5, 1.0)
                                              for t in (0.02, 0.05, 0.1, 0.2) for a in (0.1, 0.2, 0.3, 0.5, 0.8, 1.2)]),
        "soft_route_2lvl": (v_soft_route_2lvl, [{"T": t, "alpha": a, "gamma": g_} for t in (0.05, 0.1, 0.2)
                                                for a in (0.2, 0.3, 0.5, 0.8) for g_ in (0.0, 0.1, 0.2, 0.4)]),
        "learned": (v_learned, "LEARNED"),  # special: fitted per fold, C in (0.01, 0.1, 1.0)
        "hybrid_lex": (v_hybrid_lex, [{"w": w} for w in (0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0)]),
        "hybrid_lex_topic": (v_hybrid_lex_topic, [{"w": w, "a": a, "T": t} for w in (0.1, 0.2, 0.3, 0.5, 0.7)
                                                  for a in (0.0, 0.1, 0.2, 0.3, 0.5) for t in (0.02, 0.05, 0.1)]),
        "lex_prefilter": (v_lex_prefilter, [{"frac": f, "w": w} for f in (0.1, 0.15, 0.25, 0.5, 0.75)
                                            for w in (0.1, 0.2, 0.3, 0.4, 0.5, 0.7)]),
        "hybrid_route": (v_hybrid_route, [{"w": w, "mu": mu, "lam": l} for w in (0.2, 0.3, 0.4, 0.5, 0.7)
                                          for mu in (0.0, 0.05, 0.1, 0.2, 0.4) for l in (1, 2)]),
        "hybrid_route_prune": (v_hybrid_route_prune, [{"w": w, "mu": mu, "lam": l, "frac": f}
                                                      for w in (0.3, 0.4, 0.5) for mu in (0.0, 0.1, 0.2)
                                                      for l in (1, 2) for f in (0.1, 0.25, 0.5)]),
        "prf_hard": (v_prf_hard, [{"tau": t, "m": m, "vote": v} for t in T for m in (5, 10, 20)
                                  for v in (0.2, 0.3, 0.5)]),
        "prf_soft": (v_prf_soft, [{"m": m, "alpha": a} for m in (5, 10, 20) for a in (0.1, 0.2, 0.3, 0.5, 0.8)]),
        "prf_gate": (v_prf_gate, [{"tau": t, "m": m, "alpha": a, "beta": b} for t in T for m in (5, 10, 20)
                                  for a in (0.0, 0.2, 0.3, 0.5) for b in (0.0, 0.1, 0.2, 0.3) if a + b > 0]),
        "centroid_soft": (v_centroid_soft, [{"m": m, "alpha": a} for m in (5, 10, 20)
                                            for a in (0.1, 0.2, 0.3, 0.5, 0.8)]),
    }
    if ctx.PILLAR is None:
        g.pop("soft_route_2lvl")  # needs a two-level topic tree
    return g
