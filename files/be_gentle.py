"""Make this process gentle on Misha's machine: IDLE priority and a small number of cores, READ BACK after setting. If either did not take, stop.

Why this file exists (2026-12-15): every script since round 133 set these with untyped ctypes calls,
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
On 64-bit Python that passes the process pseudo-handle (-1) as a 32-bit int, Windows rejects it, the call returns 0 and nothing is set. So every run
I reported as "idle priority, one thread" ran at NORMAL priority on ALL cores, while he was running his own sims. He told me to stop crashing his
computer. Never report a setting I have not read back.

Use: the first lines of a script, BEFORE numpy, torch or manifold3d are imported (their thread pools size themselves from the cores allowed):
    import be_gentle; be_gentle.apply()
"""
import os
import ctypes

IDLE = 0x40


def apply(cores=14, quiet=False, idle=False, threads=None):
    """2026-12-15 11:52, Misha: "you don't need to run everything on one idle core stop overreacting". Default: 14 of the 20 cores at BELOW NORMAL priority
    (three fast cores stay his). idle=True and fewer cores only when he is running something heavy himself. threads: BLAS threads per process (1 in pool workers)."""
    IDLE = 0x40 if idle else 0x4000
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[k] = str(threads or cores)
    if os.name != "nt":
        os.nice(19)
        return dict(priority="nice 19", cores=None)
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]; k32.SetPriorityClass.restype = wintypes.BOOL
    k32.GetPriorityClass.argtypes = [wintypes.HANDLE]; k32.GetPriorityClass.restype = wintypes.DWORD
    k32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]; k32.SetProcessAffinityMask.restype = wintypes.BOOL
    k32.GetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
    k32.GetProcessAffinityMask.restype = wintypes.BOOL
    h = k32.GetCurrentProcess()
    n = os.cpu_count() or 1
    mask = sum(1 << (n - 1 - i) for i in range(max(1, min(cores, n))))        # the last cores (the small ones on this laptop's processor)
    k32.SetPriorityClass(h, IDLE)
    k32.SetProcessAffinityMask(h, mask)
    a, s = ctypes.c_size_t(), ctypes.c_size_t()
    k32.GetProcessAffinityMask(h, ctypes.byref(a), ctypes.byref(s))
    pr, got = int(k32.GetPriorityClass(h)), bin(a.value).count("1")
    if pr != IDLE or got != max(1, min(cores, n)):
        raise SystemExit("be_gentle: priority class is 0x%x and %d cores are allowed; wanted 0x%x and %d. Not running." % (pr, got, IDLE, cores))
    name = "idle" if idle else "below-normal"
    if not quiet:
        print("gentle: %s priority and %d of %d cores, read back from Windows" % (name, got, n), flush=True)
    return dict(priority=name, cores=got, of=n)


if __name__ == "__main__":
    apply()
