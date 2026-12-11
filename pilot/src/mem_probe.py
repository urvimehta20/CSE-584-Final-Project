"""Memory / speed probe for the Phase 1 embedding step (Windows-friendly, no extra packages).

  python pilot/src/mem_probe.py            # from the repo root, venv active

Measures this process's RAM and the whole system's memory use after each stage:
  1 start  2 import torch  3 CUDA init  4 load bge-small on the device  5 load CQADupStack (disk-backed)
  6 stream all texts once (cache fingerprint)  7 embed 2,000 posts (fp32)  8 same in fp16
Stops before the next stage if system memory use is >= 92%. Writes pilot/results/mem_probe.txt.
"""
from __future__ import annotations

import ctypes
import os
import platform
import sys
import time
from pathlib import Path

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
sys.path.insert(0, str(Path(__file__).resolve().parent))

LIMIT = 92.0
LINES: list[str] = []


# --------------------------------------------------------------------------- memory readers
def _win_proc_mb() -> float:
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                    ("PrivateUsage", ctypes.c_size_t)]
    c = PMC()
    c.cb = ctypes.sizeof(PMC)
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(k32.GetCurrentProcess()), ctypes.byref(c), c.cb)
    return c.WorkingSetSize / 2**20


def _win_sys() -> tuple[float, float, float]:
    class MS(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MS()
    m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    total, avail = m.ullTotalPhys / 2**30, m.ullAvailPhys / 2**30
    return 100.0 * (1 - avail / total), total, avail


def _posix_proc_mb() -> float:
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) / 1024
    except OSError:
        pass
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def _posix_sys() -> tuple[float, float, float]:
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":")
            info[k] = int(v.split()[0]) / 2**20
    total, avail = info["MemTotal"], info.get("MemAvailable", info["MemFree"])
    return 100.0 * (1 - avail / total), total, avail


WIN = platform.system() == "Windows"
proc_mb = _win_proc_mb if WIN else _posix_proc_mb
sys_mem = _win_sys if WIN else _posix_sys


def report(stage: str, extra: str = "") -> float:
    try:
        load, total, avail = sys_mem()
        sys_txt = f"system {load:5.1f}% used, {avail:4.1f} of {total:4.1f} GB free"
    except Exception as exc:  # noqa: BLE001
        load, sys_txt = 0.0, f"system n/a ({type(exc).__name__})"
    try:
        proc_txt = f"python {proc_mb():7.0f} MB"
    except Exception as exc:  # noqa: BLE001
        proc_txt = f"python n/a ({type(exc).__name__})"
    line = f"{stage:<38} {proc_txt} | {sys_txt}" + (f" | {extra}" if extra else "")
    print(line, flush=True)
    LINES.append(line)
    return load


def guard(load: float) -> None:
    if load >= LIMIT:
        msg = f"STOP: system memory at {load:.0f}% (>= {LIMIT:.0f}%). Not running the next stage."
        print(msg)
        LINES.append(msg)
        finish()
        sys.exit(2)


def finish() -> None:
    out = Path(__file__).resolve().parents[1] / "results" / "mem_probe.txt"
    out.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    print(f"wrote {out}")


def main() -> None:
    LINES.append(f"{time.strftime('%Y-%m-%d %H:%M:%S')} | {platform.platform()} | python {platform.python_version()}")
    guard(report("1 start"))

    import torch
    guard(report("2 import torch", f"torch {torch.__version__}"))

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if dev == "cuda":
        torch.zeros(1, device="cuda")
        guard(report("3 CUDA init", torch.cuda.get_device_name(0)))
    else:
        guard(report("3 CUDA not available", "using CPU"))

    from sentence_transformers import SentenceTransformer
    __import__("embed_cache")  # applies the certificate fix for the model download
    model = SentenceTransformer("BAAI/bge-small-en-v1.5", device=dev)
    gpu = f"GPU mem {torch.cuda.memory_allocated() / 2**20:.0f} MB" if dev == "cuda" else ""
    guard(report("4 model loaded", gpu))

    from data_beir import load
    t = time.time()
    ds = load("cqadupstack")
    guard(report("5 CQADupStack loaded", f"{len(ds.doc_ids)} posts, {time.time() - t:.0f}s"))

    t = time.time()
    n_chars = 0
    for txt in ds.doc_texts:
        n_chars += len(txt)
    guard(report("6 streamed all texts once", f"{n_chars / 1e6:.0f}M chars, {time.time() - t:.0f}s"))

    import numpy as np
    sample = list(ds.doc_texts[:2000])
    t = time.time()
    e32 = model.encode(sample, batch_size=64, convert_to_numpy=True, normalize_embeddings=True,
                       show_progress_bar=False)
    dt = time.time() - t
    gpu = f", GPU peak {torch.cuda.max_memory_allocated() / 2**20:.0f} MB" if dev == "cuda" else ""
    guard(report("7 embedded 2,000 posts (fp32)", f"{len(sample) / dt:.0f} texts/s{gpu}"))

    if dev == "cuda":
        model.half()
        torch.cuda.reset_peak_memory_stats()
        t = time.time()
        e16 = model.encode(sample, batch_size=64, convert_to_numpy=True, normalize_embeddings=True,
                           show_progress_bar=False).astype(np.float32)
        dt = time.time() - t
        e16 /= np.linalg.norm(e16, axis=1, keepdims=True)
        cos = float(np.min(np.sum(e16 * e32, axis=1)))
        report("8 embedded 2,000 posts (fp16)",
               f"{len(sample) / dt:.0f} texts/s, GPU peak {torch.cuda.max_memory_allocated() / 2**20:.0f} MB, "
               f"min cosine vs fp32 {cos:.4f}")
    finish()


if __name__ == "__main__":
    main()
