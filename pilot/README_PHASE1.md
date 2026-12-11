# Phase 1: foundation (how to run)

Builds the shared foundation for the baseline evaluation (see `PLAN.md`): pre-registration v2, one loader for all
datasets, an embedding cache, and acceptance checks. **No new experiments.**

## Files in this bundle
| File | What it does |
|---|---|
| `results/preregistration_addendum_v2.md` | Quality requirements, primary contrast, known biases, SciFact taxonomy rule. **Commit first, alone.** |
| `src/data_beir.py` | Unified loader: ClimRetrieve (R, G_annotated, G_full), SciFact, CQADupStack (12 forums merged); BEIR export |
| `src/embed_cache.py` | Embedding cache keyed by dataset / model / text hash; imports existing ClimRetrieve bge-small arrays |
| `src/phase1_checks.py` | PASS / FAIL acceptance checks → `results/phase1_checks*.txt`, `results/phase1_summary*.json` |
| `tests/test_phase1.py` | Same checks under pytest |
| `run_phase1.py` | Runs everything in order on Windows / macOS / Linux; `--smoke` for a quick pass |
| `run_phase1.sh` | Same, for macOS / Linux shells |
| `PLAN.md` | Final plan + phase status + decisions log |
| `requirements.txt`, `../.gitignore` | `pytest` added; downloaded data, caches and logs ignored |

## Steps on Windows (PowerShell, from the repo root)

```powershell
# 0. Branch from filter-v2-hybrid and bring the processed ClimRetrieve data from main
git switch filter-v2-hybrid
git switch -c baseline-eval
git checkout main -- pilot/data/processed
# (use origin/main if you have no local main; if it isn't tracked, copy pilot\data\processed from your main checkout)
git commit -m "Bring processed ClimRetrieve data and embeddings from main"

# 1. Unzip the bundle over the repo root (recommended on Windows; phase1.patch also works), then commit the
#    pre-registration ALONE, before running anything
git add pilot/results/preregistration_addendum_v2.md pilot/PLAN.md
git commit -m "Pre-registration addendum v2 (written before any Phase 2-5 results)"

# 2. Install (inside your virtual environment)
python -m pip install -r pilot/requirements.txt

# 3. Smoke run (minutes): downloads SciFact + CQADupStack, embeds ~1,000 docs each
python pilot/run_phase1.py --smoke
Get-Content pilot/results/phase1_checks_smoke.txt      # expect 0 FAIL

# 4. Full run. CQADupStack embedding is the long step: leave this window open
#    (or start it in a second PowerShell window and keep working)
python pilot/run_phase1.py
Get-Content pilot/results/phase1_checks.txt            # expect 0 FAIL
# To watch progress from another window:  Get-Content pilot/logs/phase1.log -Wait -Tail 20

# 5. Commit and push
git add .gitignore pilot/src/data_beir.py pilot/src/embed_cache.py pilot/src/phase1_checks.py `
        pilot/tests/test_phase1.py pilot/run_phase1.py pilot/run_phase1.sh pilot/README_PHASE1.md `
        pilot/requirements.txt pilot/results/phase1_checks*.txt pilot/results/phase1_summary*.json
git commit -m "Phase 1: unified loader, embedding cache, acceptance checks"
git push -u origin baseline-eval
```

Tests under pytest (optional): `cd pilot; $env:PYTHONPATH="src"; python -m pytest -q tests/test_phase1.py`

## Steps on macOS / Linux
Same git steps. Run `bash pilot/run_phase1.sh --smoke` and `bash pilot/run_phase1.sh`
(or `python pilot/run_phase1.py`, which works everywhere).

## Windows notes
- `run_phase1.py` sets `PYTHONPATH` and forces UTF-8, so nothing needs configuring. All new code opens files as
  UTF-8 explicitly (Windows otherwise defaults to cp1252, which breaks reading the BEIR files).
- **GPU:** the pinned `torch==2.6.0` installs a CPU build on Windows by default. With an NVIDIA GPU, install the
  CUDA build of torch first (see pytorch.org) and the cache will use it automatically. Check with
  `python -c "import torch; print(torch.cuda.is_available())"`.
- **On CPU, CQADupStack embedding can take a few hours.** Do the smoke run first, then start the full run when the
  laptop can stay awake (plugged in, sleep disabled). Embedding is saved in shards of 10,000 texts with a progress
  line and ETA after each one; if the run is interrupted, rerun the same command and it resumes from the last
  finished shard.
- `CERTIFICATE_VERIFY_FAILED`: run `python -m pip install truststore` (now in requirements); downloads then use the
  Windows certificate store. For the model download, `python -m pip install pip-system-certs` does the same.
- If the download from the BEIR server fails, download `scifact.zip` and `cqadupstack.zip` in a browser from
  `https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/` and put them in `pilot\data\beir_raw\`.

## What the checks verify
- ClimRetrieve: 8,464 chunks, 32 reports, 16 core questions; qrels exist in corpus; no empty texts; embeddings
  match and are normalized.
- **Regression through the new loader:** dense A capped Recall@50 = **0.790 (R), 0.103 (G_full), 0.238 (G_annotated)**.
- **Existing harness unchanged:** B_leaf − A in R = **−0.028**.
- **Imported embeddings:** a random sample re-embedded with bge-small matches the cached vectors (cosine > 0.999).
- SciFact: 300 test queries, 5,183 docs (full run). CQADupStack: 12 forums merged, unique ids, and the share of
  relevant posts in the query's own forum (reported; expected 1.000, the bias noted in pre-registration §7).
- BEIR's ignore-identical-ids rule is applied to CQADupStack as a safeguard; the number of query ids that also
  occur as doc ids is reported for every dataset (0 in the release used).
- Dense bge-small Recall@10 on SciFact / CQADupStack is printed as a sanity value only. Phase 2 does the proper
  comparison with published BEIR numbers.

Already verified in the sandbox: all ClimRetrieve checks and the harness check pass. SciFact and CQADupStack
parsing was tested on fake BEIR-format fixtures only; the first real download and embedding happen on your machine.

## Send back after running
- `pilot/results/phase1_checks_smoke.txt` and `pilot/results/phase1_checks.txt`
- `pilot/results/phase1_summary.json`
- If anything failed: the last ~40 lines of `pilot/logs/phase1.log` (or `phase1_smoke.log`)
- First time only: `python -m pip freeze > freeze.txt`

## Memory
Works on 8 GB RAM: CQADupStack post texts stay on disk and are read in batches; the first load converts
the corpus once into `pilot/data/beir_raw/cqadupstack_prepared/` (streaming, about a minute). Close browser tabs
during the full run anyway.

## Expected time (bge-small)
ClimRetrieve steps: seconds. SciFact: about a minute. CQADupStack: several hundred thousand posts, so expect tens of
minutes on a GPU or Apple silicon and possibly a few hours on a laptop CPU.
