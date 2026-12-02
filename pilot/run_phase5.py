"""Phase 5 runner (Windows, macOS, Linux): cost of topic-routed search (RQ2, part A).

  python pilot/run_phase5.py --smoke        # arXiv-small (downloads ~200 MB) + CQADupStack smoke subset; minutes
  python pilot/run_phase5.py                # arXiv-medium (downloads ~1.9 GB once) + full CQADupStack
  python pilot/run_phase5.py --force        # recompute families that already have results

Needs faiss (pinned in requirements.txt): pip install faiss-cpu==1.9.0
Every index family is saved as soon as it finishes; an interrupted run continues with the remaining ones.
Output also goes to pilot/logs/phase5<_smoke>.log.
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
    ap.add_argument("--family", nargs="+", default=None,
                    help="recompute only these index families, e.g. --family flat ivf routed_flat_human")
    a = ap.parse_args()
    try:
        import faiss  # noqa: F401
    except ImportError:
        print("faiss is not installed in this environment. Run:  pip install faiss-cpu==1.9.0")
        return 1
    smoke = ["--smoke", str(a.smoke)] if a.smoke else []
    tag = "_smoke" if a.smoke else ""
    (PILOT / "logs").mkdir(exist_ok=True)
    log_path = PILOT / "logs" / f"phase5{tag}.log"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(PILOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    env.update({"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
                "TOKENIZERS_PARALLELISM": "false", "HF_HUB_DISABLE_SYMLINKS_WARNING": "1"})
    py = sys.executable
    force = ["--force"] if a.force else []
    if a.family:
        force = ["--force", "--family", *a.family]
    steps = [
        ("[1/3] arXiv: download/convert once, then build, update and search every index family",
         [py, "src/phase5_ann.py", "--corpus", "arxiv", *smoke, *force]),
        ("[2/3] CQADupStack: build, update and search every index family",
         [py, "src/phase5_ann.py", "--corpus", "cqadupstack", *smoke, *force]),
        ("[3/3] Report, figure and acceptance checks", [py, "src/phase5_report.py", *smoke]),
    ]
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
    print(f"Done. Send back pilot/results/phase5_checks{tag}.txt and pilot/results/PHASE5_REPORT{tag}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
