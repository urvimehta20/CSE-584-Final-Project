# Hybrid Filters Kit: run 15 retrieval filters on your own dataset

Paper experiments and install: see the [root README](../README.md). This kit packages every filtering method tested in the CSE 584 study (ClimRetrieve, hierarchy-guided
vector retrieval) so you can run all of them on **your** dataset. It uses exactly the same tuning and
statistics as the study.

It contains:

- **`filters.py`**: the baseline plus 15 filters, in 5 families.
- **`evaluate.py`**: a single command that:
  - tunes every filter on half of your questions;
  - tests it on the other half (and the reverse);
  - reports each filter against the baseline with 95% confidence intervals.
- **`demo_data/`**: a tiny synthetic dataset, so you can check that everything runs before you use your own data.
- **`use_in_your_code.py`**: how to call a filter directly from your own code.

> **Correctness check:** run on the original ClimRetrieve data, this kit reproduces the study's published numbers
> exactly (Section 10).

---

## Contents
1. [Quick start (5 minutes)](#1-quick-start-5-minutes)
2. [What the filters are trying to do](#2-what-the-filters-are-trying-to-do)
3. [Preparing your dataset](#3-preparing-your-dataset)
4. [Running the evaluation](#4-running-the-evaluation)
5. [Reading the results](#5-reading-the-results)
6. [The 15 filters, one by one](#6-the-15-filters-one-by-one)
7. [How the evaluation works and why](#7-how-the-evaluation-works-and-why)
8. [Using a filter in your own code](#8-using-a-filter-in-your-own-code)
9. [Adapting to your data: settings that matter](#9-adapting-to-your-data-settings-that-matter)
10. [Reference results from the original study](#10-reference-results-from-the-original-study)
11. [Troubleshooting](#11-troubleshooting)
12. [File list](#12-file-list)

---

## 1. Quick start (5 minutes)

```bash
cd hybrid_filters_kit
python -m venv .venv && source .venv/bin/activate      # Python 3.9+
pip install -r requirements.txt

python evaluate.py --data demo_data                     # about 15 seconds; embeddings are already included
```

Results appear on screen and in `demo_data/results/summary.md`.

The demo is deliberately easy, so most filters tie at 1.000. It only proves that the pipeline runs. To see
differences on the demo, use a strict metric:

```bash
python evaluate.py --data demo_data --metric ndcg@3
```

To rebuild the demo from scratch, including computing embeddings with the model:

```bash
python make_demo_data.py && rm -rf demo_data/embeddings && python evaluate.py --data demo_data
```

---

## 2. What the filters are trying to do

**The task.** You have many text chunks (paragraphs, passages) and many questions. For each question, a
retriever ranks the chunks, and we measure how many of the correct chunks it puts near the top.

**Baseline A.** Embed the question and every chunk with a sentence-embedding model, then rank chunks by cosine
similarity. Every filter is compared against this.

**A "filter".** Anything that changes *which* chunks are considered or *how* they are ordered before the final
list is produced. There are two kinds:

| Kind | What it does | Risk |
|---|---|---|
| **Hard filter** (prunes) | Deletes chunks that fail a test, then ranks the survivors | A deleted correct chunk can never be found again (the "miss rate") |
| **Soft filter** (re-ranks) | Keeps every chunk but adds a bonus or penalty to its score | Never loses a chunk, but can reorder badly |

**The key lesson from the study.** A hard filter that ranks the survivors by the *same* cosine score as the baseline
can only help if it deletes wrong chunks that were ranked *above* correct ones. In practice it mostly deletes
chunks that were already near the bottom, so it rarely improves anything. To improve retrieval, a filter has
to bring in **information the baseline doesn't already have**.

**The winner in the study: `hybrid_lex`.**

```
score(chunk) = z(cosine(question, chunk)) + w * z(BM25(question, chunk))      (w = 0.4)
```

- **BM25** is classic keyword matching: it rewards chunks containing the question's rarer words.
- **z(.)** standardizes each score within the set being searched, so both scores are on the same scale.
- Cosine captures meaning but blurs exact terms; BM25 captures exact terms but misses paraphrases.
  Combined, each fixes some of the other's misses.

---

## 3. Preparing your dataset

Create one folder with these files:

```
my_dataset/
├── chunks.csv        required
├── queries.csv       required
├── qrels.csv         required  (relevance labels)
├── topics.json       required  (your topic tree; needed by the topic-based filters)
└── embeddings/       optional  (computed automatically if missing)
```

Open the files in `demo_data/` to see working examples of every format.

### 3.1 `chunks.csv`: the searchable text

| column | required | meaning |
|---|---|---|
| `chunk_id` | yes | unique id (string) |
| `doc_id` | yes* | the document the chunk comes from |
| `text` | yes | the chunk text |

\*If your data has no documents, put any constant value (e.g. `all`) in `doc_id`.

```csv
chunk_id,doc_id,text
c_00000,doc_00,"Acme Corp reports Scope 3 emissions from purchased goods ..."
```

### 3.2 `queries.csv`: the questions

| column | required | meaning |
|---|---|---|
| `query_id` | yes | unique id |
| `question` | yes | the question text. Rows with the **same question text** are the same question |
| `doc_id` | optional | if present on every row, the kit also runs a **per-document** setting, where this query searches only that document's chunks |
| `set` | optional | put `extra` to hold a question out of tuning entirely and score it only as a secondary check (see 7.4). Anything else, or empty, means a normal ("core") question |

```csv
query_id,question,doc_id,set
q_00_0,Does the company report Scope 3 greenhouse gas emissions?,doc_00,core
```

> **Note.** Questions are the unit of cross-validation and bootstrap, so you need **at least about 10 distinct
> questions**, ideally 30 or more. With fewer, confidence intervals will be very wide.

### 3.3 `qrels.csv`: which chunks are correct

| column | meaning |
|---|---|
| `query_id` | matches `queries.csv` |
| `chunk_id` | matches `chunks.csv` |
| `relevance` | number. Chunks with relevance **≥ `--gold-threshold`** (default **2**) count as correct |

- You only need rows for labeled chunks. Unlisted chunks count as not relevant.
- If your labels are binary (0/1), run with `--gold-threshold 1`.

### 3.4 `topics.json`: the topic tree (used by Families 1–4)

```json
{
  "parents": [
    {"id": "E", "name": "Environmental", "description": "Environmental topics: emissions, water, waste ..."}
  ],
  "leaves": [
    {"id": "e_water", "parent": "E", "name": "Water",
     "description": "Water consumption, withdrawal, scarcity and water-stressed regions."}
  ]
}
```

- **leaves** are the fine-grained topics. Write **one or two descriptive sentences** for each, because the
  description is embedded and used as the topic's vector. Aim for about 5–30 leaves.
- **parents** are optional. If you give parents *and* every leaf has a `parent`, you get a two-level tree and
  the `soft_route_2lvl` filter runs. With no parents (`"parents": []`), that one filter is skipped
  automatically.
- If your domain has no natural topic tree, write leaves for the main themes of your questions. The
  winning filter (`hybrid_lex`) and `centroid_soft` do **not** use topics at all.

### 3.5 `embeddings/` (optional)

If any of these is missing, `evaluate.py` computes all of them with `--model` (default
`BAAI/bge-small-en-v1.5`) and caches them here:

| file | shape | contents |
|---|---|---|
| `chunk_embeddings.npy` | (n_chunks, dim) | same row order as `chunks.csv` |
| `question_embeddings.npy` | (n_questions, dim) | one row per **distinct** question |
| `question_texts.json` | list | the question text for each row above |
| `leaf_embeddings.npy` | (n_leaves, dim) | same order as `leaves` in `topics.json` |
| `parent_embeddings.npy` | (n_parents, dim) | only if you have parents |

All vectors must be **L2-normalized** (unit length).

> **Important.** If you edit chunks, questions or topics, **delete `embeddings/`** so it is recomputed.
> Otherwise stale vectors are reused.

You can bring your own embeddings from any model: just save them in this format. If you do, make sure questions
were embedded the way your model expects (see `--query-prefix` in 4).

---

## 4. Running the evaluation

```bash
python evaluate.py --data my_dataset
```

All options:

| option | default | what it does |
|---|---|---|
| `--data` | (required) | your dataset folder |
| `--out` | `<data>/results` | where outputs go |
| `--model` | `BAAI/bge-small-en-v1.5` | sentence-transformers model, used only if embeddings are missing |
| `--query-prefix` | BGE instruction | text prepended to questions before embedding. The default is right for BGE models. **For other models, use `--query-prefix ""`** unless the model card says otherwise (e.g. `"query: "` for E5) |
| `--gold-threshold` | `2.0` | relevance ≥ this counts as correct |
| `--metric` | `capped_recall@50` | **primary** metric, used for tuning and the significance test. Options: `capped_recall@K`, `recall@K`, `ndcg@K`, `mrr` |
| `--folds` | `2` | number of question folds. 2 matches the study; 5 gives more tuning data per fold |
| `--seed` | `42` | controls the question split and the bootstrap |
| `--boot` | `2000` | bootstrap resamples (use 300–500 for quick runs) |
| `--variants` | all | run only some filters, e.g. `--variants hybrid_lex soft_route B_leaf` (A is always included) |

**Runtime.** ClimRetrieve (8,464 chunks, 26 questions, 172 queries) takes about **50 seconds** for all 15 filters
on a laptop. The cost grows with (number of queries) × (chunks searched per query) × (grid sizes).

For large corpora (100k+ chunks):
- start with `--variants hybrid_lex soft_route B_leaf`;
- reduce `--boot`.

---

## 5. Reading the results

`results/summary.md` has one table per setting:
- **`global`**: every question searches **all** chunks. Gold is the union of all its correct chunks.
- **`per_doc`**: each query searches only **its own document**. This setting appears only if `queries.csv` has `doc_id`.

| column | meaning |
|---|---|
| **filter** | the filter name (Section 6) |
| **\<metric\>** | held-out score, with a 95% confidence interval |
| **change vs A [95% CI]** | the filter's score minus the baseline's, paired per question, with its CI |
| **significant** | **YES** only if the whole CI is above 0. This is the pass/fail rule used in the study |
| **better/same/worse questions** | how many questions improved, tied or got worse vs A |
| **correct chunks deleted** | the miss rate: the share of correct chunks the filter threw away. Always 0% for soft filters |
| **chunks kept** | the share of the search space that survived the filter (100% = nothing deleted) |
| **extra-set change** | the same comparison on questions marked `set=extra`, which were never used for tuning |

The section also lists:
- **frozen parameters per fold** for `hybrid_lex` and `AUTO`. If both folds chose the same value, that is a sign of stability.
- **the hybrid_lex weight sweep**, which shows whether the gain is a broad plateau or depends on one lucky weight.

Other outputs:
- `results/results.json` holds every number, including CIs for all metrics and the tuned parameters.
- `results/per_unit.csv` has one row per (setting, filter, query), for your own analysis.

**How to decide:**
1. Look at the **change vs A** column. A positive mean with **significant = YES** is a real improvement on your data.
2. Check **better/same/worse**. A gain driven by one or two questions is fragile.
3. Prefer **simple filters with stable frozen parameters** over complex ones that won by a hair.
4. If a hard filter wins, check **correct chunks deleted**: those chunks are gone for good.

---

## 6. The 15 filters, one by one

Notation:
- `q` = question embedding, `c` = chunk embedding, `cos = c·q`.
- `z(x)` = standardize `x` over the chunks being searched.
- `p(l|q) = softmax(q·leaf_l / T)` = how strongly the question belongs to topic `l`.
- `z(c,l)` = the chunk's similarity to topic `l`, z-scored over the corpus (its "topic profile").
- **τ** (tau) = similarity threshold for assigning chunks to topics, chosen automatically as the 25th/50th/75th
  percentile of each chunk's 2nd-highest topic similarity. Every chunk always belongs to at least its best topic.

### Baseline
| name | what it does |
|---|---|
| **A** | rank all chunks by cosine. No filter |

### Family 1: Hard topic filter (the original idea)
| name | what it does | parameters tuned | deletes? |
|---|---|---|---|
| **B_leaf** | route the question to its top-λ topics; delete chunks outside them; rank the rest by cosine | τ, λ ∈ {1,2,3} | yes |

### Family 2: Soft topic routing (use topics as a bonus, not a gate)
| name | what it does | parameters | deletes? |
|---|---|---|---|
| **soft_route** | `cos + α·Σ_l p(l|q)·z(c,l)/10`: chunks on the question's topics get a bonus | T, α | no |
| **soft_route_cal** | same, but each topic vector is re-estimated from the chunks that belong to it (`mix` = share of data vs description) | mix, T, α | no |
| **soft_route_2lvl** | leaf bonus plus a parent-topic bonus (γ); needs a two-level tree | T, α, γ | no |

### Family 3: Feedback routing (learn the topic from the first search)
| name | what it does | parameters | deletes? |
|---|---|---|---|
| **prf_hard** | topics held by ≥ `vote` share of the top-m cosine results are kept; other chunks deleted | τ, m, vote | yes |
| **prf_soft** | bonus for chunks whose topic profile matches the average profile of the top-m results | m, α | no |
| **prf_gate** | prf_soft plus a bonus β for chunks in topics voted by ≥ 50% of the top-m | τ, m, α, β | no |
| **centroid_soft** | bonus by cosine to the average embedding of the top-m results (no topics needed) | m, α | no |

### Family 4: Learned filter
| name | what it does | parameters | deletes? |
|---|---|---|---|
| **learned** | logistic regression over 6 features (cosine, 3 soft-routing scores, PRF agreement, calibrated routing), trained only on the tuning-fold questions' labels | C ∈ {0.01, 0.1, 1} | no |

### Family 5: Lexical + semantic hybrid (adds keyword matching)
| name | what it does | parameters | deletes? |
|---|---|---|---|
| **hybrid_lex** ★ | `z(cos) + w·z(BM25)` | w | no |
| **hybrid_lex_topic** | `z(cos) + w·z(BM25) + a·z(soft topic routing)` | w, a, T | no |
| **lex_prefilter** | keep the cosine top-N ∪ BM25 top-N (N = frac × search size), delete the rest, rank by the hybrid score | frac, w | yes |
| **hybrid_route** | hybrid, but the BM25 query is expanded with the routed topics' descriptions (weight μ) | w, μ, λ | no |
| **hybrid_route_prune** | hybrid_route, then keep only the top `frac` | w, μ, λ, frac | yes |

### Meta
| name | what it does |
|---|---|
| **AUTO** | on each tuning fold, picks whichever filter scored best and applies it to the test fold. It shows how well "just pick the best filter" generalizes, and guards against cherry-picking. Ties go to the filter listed first |

The exact grids searched are in `grids()` at the bottom of `filters.py`. You can widen them there.

---

## 7. How the evaluation works and why

### 7.1 Cross-fitting by question (no peeking)
Distinct questions are shuffled (seed 42) and split into `--folds` groups. For each fold:
1. **Tune**: every parameter combination in a filter's grid is scored on the *tuning* questions, and the best is frozen.
2. **Test**: that frozen setting is scored on the *held-out* questions it never saw.

Every question is held out exactly once, and all held-out scores are pooled. The split is **by question**, not by
query, so the same question asked about different documents never sits on both sides.

### 7.2 Paired question-cluster bootstrap
Queries of the same question are correlated, so the bootstrap resamples **questions** (2,000 times by default).
- For the "change vs A" CI, baseline and filter are resampled **together** (a paired test).
- **Averaging:** `per_doc` averages over queries, and `global` averages over questions (one unit per question).

### 7.3 Significance rule
A filter **significantly beats A** if the 95% CI of (filter − A) on the primary metric lies entirely above 0. This
was the study's pre-registered rule.

### 7.4 The `extra` set
Questions marked `set=extra` are never used for tuning. They are scored with the parameters frozen on fold 0. This
is a secondary, out-of-sample check, and it is never pooled with the main result.

### 7.5 Primary metric
**`capped_recall@K`** = |correct ∩ top-K| / min(K, number correct). It is the share of correct chunks found in the top K,
capped so that questions with more than K correct chunks can still reach 1.0. The study used K = 50.

Choose a metric that matches how your system will be used:

| your situation | suggested `--metric` |
|---|---|
| many correct chunks per question; the results feed an LLM context | `capped_recall@50` (study default) or `capped_recall@20` |
| few correct chunks; the user reads the top results | `ndcg@10` or `recall@10` |
| exactly one correct answer per question | `mrr` |

---

## 8. Using a filter in your own code

See `use_in_your_code.py`. In short:

```python
import filters as F
ctx = F.FilterContext(chunk_emb, chunk_texts, leaf_emb, leaf_texts)      # build once
query = {"emb": question_embedding, "text": question_text}               # emb must be L2-normalized
ranked_ids, n_kept = F.v_hybrid_lex(ctx, query, universe, {"w": 0.4})   # universe = chunk row indices
```

- Every filter has the same signature: `filter(ctx, query, universe, params)` returns `(ranked_indices, n_kept)`.
- To add your own filter:
  1. write a function with that signature in `filters.py`;
  2. add it with a parameter grid to `grids()`.

  `evaluate.py` then tunes and tests it automatically.

---

## 9. Adapting to your data: settings that matter

1. **Stopwords for BM25.** `EXTRA_STOPWORDS` at the top of `filters.py` lists boilerplate words from the study's
   questions ("company", "report", "disclose", …). **Edit it for your domain.** Remove those words if they matter
   in your data, and add your own question boilerplate ("what", "which", product names that appear everywhere,
   etc.).
2. **The weight `w`.** 0.4 was best for ClimRetrieve with BGE-small. Don't hard-code it: let `evaluate.py` tune it,
   and look at the weight sweep. A stronger embedding model usually needs a smaller `w`.
3. **Query prefix.** Wrong prefixes quietly hurt every embedding-based filter (see Section 4).
4. **Gold threshold.** Graded labels (0–3) usually use ≥ 2, and binary labels use ≥ 1.
5. **Number of questions.** Below about 15 distinct questions, expect wide CIs. Use `--folds 5` if you have 30 or more questions.
6. **Topic descriptions.** Topic-based filters can only be as good as the topic descriptions. Write specific
   sentences using the vocabulary your chunks actually use.

---

## 10. Reference results from the original study

ClimRetrieve: 8,464 paragraphs from 32 corporate reports, 16 core and 10 extra questions, BGE-small-en-v1.5,
gold relevance ≥ 2, primary metric capped Recall@50, 2 folds, seed 42. This kit reproduces these numbers
exactly.

**per_doc setting** (each query searches one report; 123 queries; baseline A = 0.790):

| filter | Recall@50 | change vs A [95% CI] | significant | better/same/worse |
|---|---|---|---|---|
| B_leaf (original) | 0.762 | −0.028 [−0.056, −0.001] | no | 1/11/4 |
| soft_route | 0.818 | +0.028 [−0.005, +0.075] | no | 7/5/4 |
| soft_route_cal | 0.799 | +0.009 [−0.025, +0.032] | no | 9/3/4 |
| soft_route_2lvl | 0.818 | +0.028 [−0.005, +0.075] | no | 7/5/4 (the parent term was tuned to γ = 0, so it equals soft_route) |
| learned | 0.785 | −0.005 [−0.040, +0.027] | no | 7/4/5 |
| prf_hard | 0.780 | −0.010 [−0.031, +0.004] | no | 2/11/3 |
| prf_soft | 0.803 | +0.013 [−0.011, +0.042] | no | 6/7/3 |
| prf_gate | 0.799 | +0.010 [−0.003, +0.023] | no | 6/8/2 |
| centroid_soft | 0.793 | +0.004 [−0.015, +0.027] | no | 2/13/1 |
| **hybrid_lex** | **0.845** | **+0.056 [+0.017, +0.102]** | **YES** | **11/2/3** |
| hybrid_lex_topic | 0.828 | +0.038 [+0.007, +0.069] | YES | 9/3/4 |
| lex_prefilter | 0.829 | +0.039 [−0.006, +0.094] | no | 9/2/5 |
| hybrid_route | 0.822 | +0.032 [−0.010, +0.083] | no | 9/3/4 |
| hybrid_route_prune | 0.815 | +0.025 [−0.021, +0.084] | no | 7/3/6 |
| AUTO | 0.822 | +0.032 [−0.010, +0.083] | no | 9/3/4 |

**Other key numbers:**
- **hybrid_lex on the 10 extra questions:** +0.149 [+0.045, +0.264].
- **global setting (all 8,464 chunks):** hybrid_lex 0.103 → 0.146, +0.043 [−0.004, +0.111], not significant.
- **Weight:** both folds chose w = 0.4.

**Why hybrid_lex won (measured on all 517 correct paragraphs, per_doc setting):**
- **The topic filters (Families 1–4) add little new information.** Their topic scores are computed from the *same*
  embeddings as the baseline, and feedback routing even reuses the baseline's own top results.
- **BM25 is a different signal, and the two find different correct paragraphs.** In the top 50:
  - 297 were found by both;
  - 80 only by cosine;
  - **48 only by BM25**.

  BM25 alone is weaker (0.734), but complementary.
- **Fused at w = 0.4, the net effect is positive.** The hybrid moved 35 correct paragraphs into the top 50 and pushed
  19 out, a net +16. The median rank of a correct paragraph improved from 20th to 17th.
- **It deletes nothing**, so no correct paragraph is ever lost.

**Known limitations:**
- One dataset and one embedding model.
- It made 3 of 16 questions worse (the worst by −0.129).
- The global-setting gain is not significant.

**Re-test on your own data before relying on it.** That is the purpose of this kit.

---

## 11. Troubleshooting

| problem | fix |
|---|---|
| `Embeddings missing ... and no --model given` | pass `--model <name>`, or provide the `embeddings/` files |
| `chunk_embeddings.npy rows must match chunks.csv rows` | you changed `chunks.csv`; delete `embeddings/` and re-run |
| `questions have no embedding` | you added or edited questions; delete `embeddings/` and re-run |
| every filter ties with A | your metric is too easy (e.g. K is bigger than most search spaces); use a smaller K or `ndcg@10` |
| `per_doc` setting missing | add a `doc_id` value to every row of `queries.csv` |
| `soft_route_2lvl` missing | add `parents` to `topics.json` and a `parent` to every leaf |
| very slow | use `--variants` to run fewer filters, `--boot 300`, and fewer folds |
| huge CIs | too few distinct questions; add questions or report the result as preliminary |

---

## 12. File list

| file | purpose |
|---|---|
| `README.md` | this guide |
| `filters.py` | the baseline, the 15 filters, BM25, the topic machinery and the tuning grids |
| `evaluate.py` | data loading, embeddings, cross-fit tuning, bootstrap, reports |
| `use_in_your_code.py` | minimal example of calling a filter directly |
| `make_demo_data.py` | regenerates the synthetic demo dataset |
| `demo_data/` | the demo dataset (with precomputed BGE-small embeddings) |
| `requirements.txt` | Python dependencies |
