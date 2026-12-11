"""Phase 4 runner (Windows, macOS, Linux): label quality (RQ1).

  python pilot/run_phase4.py --smoke           # needs the Phase 2 and Phase 3 smoke results; minutes
  python pilot/run_phase4.py                   # full run (needs the full Phase 2 and Phase 3 results)
  python pilot/run_phase4.py --force           # recompute parts that already have results

Each step runs in its own process and is saved as soon as it finishes; an interrupted run continues with the
remaining steps. The first run downloads the second embedding model (e5-small-v2, about 130 MB) and embeds
ClimRetrieve and SciFact with it. Output also goes to pilot/logs/phase4<_smoke>.log.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PILOT = Path(__file__).resolve().parent
LABEL_DATASETS = ["climretrieve/R", "climretrieve/G_annotated", "scifact"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", nargs="?", const=1000, type=int, default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--skip-cqa", action="store_true", help="leave out the CQADupStack step (longest)")
    a = ap.parse_args()
    smoke = ["--smoke", str(a.smoke)] if a.smoke else []
    tag = "_smoke" if a.smoke else ""
    (PILOT / "logs").mkdir(exist_ok=True)
    log_path = PILOT / "logs" / f"phase4{tag}.log"

    env = dict(os.environ)
    env["PYTHONPATH"] = str(PILOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env["TOKENIZERS_PARALLELISM"] = "false"
    py = sys.executable
    force = ["--force"] if a.force else []

    steps = []
    n = len(LABEL_DATASETS)
    for i, d in enumerate(LABEL_DATASETS, 1):
        steps.append((f"[1/5] Label noise + attribution {i}/{n}: {d}",
                      [py, "src/phase4_labels.py", "--part", "noise_attr", "--dataset", d, *smoke, *force]))
    steps.append(("[2/5] Embed with the second model (e5-small-v2; cached after the first run)",
                  [py, "src/embed_cache.py", "--dataset", *LABEL_DATASETS, "--model", "e5-small", *smoke]))
    for i, d in enumerate(LABEL_DATASETS, 1):
        steps.append((f"[3/5] Cross-model 2x2 {i}/{n}: {d}",
                      [py, "src/phase4_labels.py", "--part", "xmodel", "--dataset", d, *smoke, *force]))
    if not a.skip_cqa:
        steps.append(("[4/5] CQADupStack: human vs automatic labels, noise, attribution (longest step)",
                      [py, "src/phase4_cqa.py", *smoke, *force]))
    steps.append(("[5/5] Report and acceptance checks", [py, "src/phase4_report.py", *smoke]))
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
    print(f"Done. Send back pilot/results/phase4_checks{tag}.txt and pilot/results/PHASE4_REPORT{tag}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
