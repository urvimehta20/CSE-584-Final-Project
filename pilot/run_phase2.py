"""Phase 2 runner (Windows, macOS, Linux): strong unfiltered baselines on every dataset.

  python pilot/run_phase2.py --smoke           # ClimRetrieve full + SciFact/CQADupStack smoke subsets, minutes
  python pilot/run_phase2.py                   # full run (CQADupStack is the long step, ~30-45 min)
  python pilot/run_phase2.py --force           # recompute datasets that already have results

Each dataset runs in its own process (memory is freed in between) and its result is saved as soon as it
finishes, so an interrupted run continues with the remaining datasets. Output also goes to
pilot/logs/phase2<_smoke>.log. Requires Phase 1 (embedding cache).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PILOT = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", nargs="?", const=1000, type=int, default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    smoke = ["--smoke", str(a.smoke)] if a.smoke else []
    tag = "_smoke" if a.smoke else ""
    (PILOT / "logs").mkdir(exist_ok=True)
    log_path = PILOT / "logs" / f"phase2{tag}.log"

    env = dict(os.environ)
    env["PYTHONPATH"] = str(PILOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONUNBUFFERED"] = "1"  # show each step's output as it happens
    env["TOKENIZERS_PARALLELISM"] = "false"
    py = sys.executable

    force = ["--force"] if a.force else []
    datasets = ["climretrieve/R", "climretrieve/G_annotated", "climretrieve/G_full", "scifact", "cqadupstack"]
    steps = [("[1/3] BM25 indexes (built once, then cached)",
              [py, "src/bm25_index.py", "--dataset", "climretrieve/R", "scifact", "cqadupstack", *smoke])]
    for i, d in enumerate(datasets, 1):
        steps.append((f"[2/3] Baselines {i}/{len(datasets)}: {d}",
                      [py, "src/phase2_baselines.py", "--dataset", d, *smoke, *force]))
    steps.append(("[3/3] Report and acceptance checks", [py, "src/phase2_report.py", *smoke]))
    with open(log_path, "a", encoding="utf-8") as log:
        log.write(f"\n===== {datetime.now().isoformat()}  smoke={a.smoke}\n")
        for title, cmd in steps:
            banner = f"== {title}"
            print(banner, flush=True)
            log.write(banner + "\n")
            proc = subprocess.Popen(cmd, cwd=PILOT, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            for line in proc.stdout:
                sys.stdout.write(line)
                log.write(line)
            rc = proc.wait()
            log.flush()
            if rc != 0:
                msg = f"!! Step failed (exit {rc}): {' '.join(cmd)}\n   See {log_path}"
                print(msg)
                log.write(msg + "\n")
                return rc
    print(f"Done. Send back pilot/results/phase2_checks{tag}.txt and pilot/results/PHASE2_REPORT{tag}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
