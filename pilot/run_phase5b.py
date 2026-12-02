"""Phase 5B runner (Windows, macOS, Linux): recall-token frontier and lifecycle costs (RQ2, part B).

  python pilot/run_phase5b.py --smoke       # uses the Phase 2-4 smoke results
  python pilot/run_phase5b.py               # full run (a few minutes)
  python pilot/run_phase5b.py --force       # recompute datasets that already have results

Needs tiktoken (in requirements.txt); its first use downloads the o200k_base encoding (a few MB).
Output also goes to pilot/logs/phase5b<_smoke>.log.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PILOT = Path(__file__).resolve().parent
DATASETS = ["climretrieve/R", "climretrieve/G_annotated", "scifact"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", nargs="?", const=1000, type=int, default=None)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    smoke = ["--smoke", str(a.smoke)] if a.smoke else []
    tag = "_smoke" if a.smoke else ""
    (PILOT / "logs").mkdir(exist_ok=True)
    log_path = PILOT / "logs" / f"phase5b{tag}.log"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(PILOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env.update({"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
                "TOKENIZERS_PARALLELISM": "false", "TIKTOKEN_CACHE_DIR": str(PILOT / "data" / "cache" / "tiktoken")})
    py = sys.executable
    force = ["--force"] if a.force else []
    steps = [(f"[1/2] Token frontier + lifecycle {i}/{len(DATASETS)}: {d}",
              [py, "src/phase5b_tokens.py", "--dataset", d, *smoke, *force]) for i, d in enumerate(DATASETS, 1)]
    steps.append(("[2/2] Report and acceptance checks", [py, "src/phase5b_report.py", *smoke]))
    with open(log_path, "a", encoding="utf-8") as log:
        log.write(f"\n===== {datetime.now().isoformat()}  smoke={a.smoke}\n")
        for title, cmd in steps:
            print(f"== {title}", flush=True)
            log.write(f"== {title}\n")
            proc = subprocess.Popen(cmd, cwd=PILOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace")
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
    print(f"Done. Send back pilot/results/phase5b_checks{tag}.txt and pilot/results/PHASE5B_REPORT{tag}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
