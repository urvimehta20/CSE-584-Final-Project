"""Phase 1 runner that works on Windows, macOS and Linux (same steps as run_phase1.sh).

  python pilot/run_phase1.py --smoke           # ~1,000 docs per BEIR dataset, minutes
  python pilot/run_phase1.py --smoke 2000      # custom smoke size
  python pilot/run_phase1.py                   # full run (CQADupStack embedding is the long step)

Every step's output is shown on screen and also appended to pilot/logs/phase1<_smoke>.log.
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
    a = ap.parse_args()
    smoke = ["--smoke", str(a.smoke)] if a.smoke else []
    tag = "_smoke" if a.smoke else ""
    (PILOT / "logs").mkdir(exist_ok=True)
    log_path = PILOT / "logs" / f"phase1{tag}.log"

    env = dict(os.environ)
    env["PYTHONPATH"] = str(PILOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONUNBUFFERED"] = "1"  # show each step's output as it happens
    env["TOKENIZERS_PARALLELISM"] = "false"
    py = sys.executable

    steps = [
        ("[1/5] Export ClimRetrieve to BEIR format (R, G_annotated, G_full)",
         [py, "src/data_beir.py", "export-climretrieve"]),
        ("[2/5] Download BEIR datasets (skipped if already present)",
         [py, "src/data_beir.py", "download", "scifact", "cqadupstack"]),
        ("[3/5] ClimRetrieve embeddings: import existing bge-small arrays into the cache",
         [py, "src/embed_cache.py", "--dataset", "climretrieve/R", "climretrieve/G_annotated",
          "climretrieve/G_full"]),
        ("[4/5] Embed SciFact and CQADupStack with bge-small",
         [py, "src/embed_cache.py", "--dataset", "scifact", "cqadupstack", "--model", "bge-small", *smoke]),
        ("[5/5] Acceptance checks",
         [py, "src/phase1_checks.py", *smoke, "--verify-import"]),
    ]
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
    print(f"Done. Send back pilot/results/phase1_checks{tag}.txt and pilot/results/phase1_summary{tag}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
