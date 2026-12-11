# Phase 4: label quality (RQ1), how to run

This file is the Phase 4 run notes.

Tests how much topic filtering depends on label quality:
1. human forum labels vs automatic labels on CQADupStack, with the true forum and a predicted forum as routers;
2. controlled label noise on CQADupStack, ClimRetrieve and SciFact;
3. whether labels from a second embedding model help more than the ranker's own labels (cross-model 2×2);
4. why each relevant document a filter removes was lost (routing, label or dispersion).

Rules: `results/phase4_protocol.md`.

Requires the Phase 2 and Phase 3 results (`pilot\data\cache\phase2\`, `pilot\data\cache\phase3\`). The first run
downloads a second embedding model, e5-small-v2 (about 130 MB), and embeds ClimRetrieve and SciFact with it.

## Files
| File | What it does |
|---|---|
| `results/phase4_protocol.md` | Labels, routing, noise, 2×2 test, attribution rules, expected directions. **Commit first.** |
| `results/cqadupstack_forum_descriptions.json` | One description per CQADupStack forum, for the automatic labels. **Commit with the protocol.** |
| `src/phase4_labels.py` | ClimRetrieve R, G_annotated, SciFact: label noise, failure attribution, cross-model 2×2 |
| `src/phase4_cqa.py` | CQADupStack: human vs automatic labels, routing, noise, attribution (memory-aware for 8 GB) |
| `src/phase4_report.py` | `PHASE4_REPORT.md`, `phase4_results.json`, `phase4_checks.txt` |
| `run_phase4.py` | Runs everything; each step in its own process; resumes after interruption |
| `tests/test_phase4.py` | Noise, attribution, matching, end-to-end runs on fake data, ClimRetrieve R against Phase 3 |

## Steps (PowerShell, repo root, venv active)

```powershell
# 1. Commit the protocol and forum descriptions BEFORE running anything
git add pilot/results/phase4_protocol.md pilot/results/cqadupstack_forum_descriptions.json
git commit -m "Phase 4 protocol and CQADupStack forum descriptions (written before Phase 4 results)"

# 2. Tests (about 1 minute)
python -m pytest -q pilot/tests/test_phase4.py

# 3. Smoke run (a few minutes; downloads e5-small-v2 on first use)
python pilot\run_phase4.py --smoke
Get-Content pilot\results\phase4_checks_smoke.txt

# 4. Full run (roughly 20-40 minutes; CQADupStack is the longest step)
python pilot\run_phase4.py
Get-Content pilot\results\phase4_checks.txt

# 5. Commit
git add pilot/src/phase4_labels.py pilot/src/phase4_cqa.py pilot/src/phase4_report.py pilot/run_phase4.py `
        pilot/tests/test_phase4.py pilot/README_PHASE4.md pilot/PLAN.md `
        pilot/results/PHASE4_REPORT.md pilot/results/phase4_results.json pilot/results/phase4_checks.txt `
        pilot/results/PHASE4_REPORT_smoke.md pilot/results/phase4_results_smoke.json pilot/results/phase4_checks_smoke.txt
git commit -m "Phase 4: label quality (human vs automatic labels, noise, cross-model, attribution)"
```

If the CQADupStack step runs out of memory, close other programs and rerun `python pilot\run_phase4.py`: finished
steps are cached and skipped. `--skip-cqa` runs everything else (the report then fails its CQADupStack checks).

## What the checks verify
- Unfiltered results equal Phase 2's held-out hybrid (CQADupStack with the same pool), and dense model A equals
  Phase 2's held-out dense.
- With clean labels, the noise rows reproduce the Phase 3 held-out values exactly.
- True-forum routing keeps every relevant document; oracle references never score below unfiltered.
- Every filter reaches its target share; attribution categories add up to the removed share.
- Unit counts: R 123, G_annotated 16, SciFact 300, CQADupStack 13,145. Short kept lists on CQADupStack (fewer than
  10 pooled documents) are at most 1% of queries (WARN otherwise).

If the last step prints "Step failed", the report was still written: look for FAIL lines in `phase4_checks.txt`.

## Send back
`pilot\results\phase4_checks.txt` and `pilot\results\PHASE4_REPORT.md`.
