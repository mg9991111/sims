"""Is the lid-driven cavity result short of Ghia's because the run stopped early, or because of the scheme?
py lid_check.py [n] [time units]   runs on the CPU (the GPU may be busy), prints the centreline minimum as time goes on.
"""
import sys, time, torch
import gpu_flow
gpu_flow.DEV = 'cpu'; torch.set_num_threads(4)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 64; T = float(sys.argv[2]) if len(sys.argv) > 2 else 400.0; Re = 1000.0
s = gpu_flow.Box(1.0, 4.0 / n, 1.0, 1.0 / n, dtype=torch.float64, nu=1.0 / Re, les=False, g=0.0)
s.slip = (1,); s.wall_vel = {(0, 2, 1): 1.0}
dt = min(0.25 * s.dx, 0.2 * s.dx ** 2 * Re); t0 = time.time(); last = None
while s.t < T:
    s.run(10.0, dt)
    prof = s.u[n // 2, 0, :].clone(); ch = float((prof - last).abs().max()) if last is not None else float('nan'); last = prof
    k = int(prof.argmin())
    print(f"t {s.t:6.1f}: minimum u {float(prof.min()):.4f} at z {(k + 0.5) / n:.3f} (Ghia -0.38289 at 0.172), change in 10 units {ch:.2e}, "
          f"u just under the lid {float(prof[-1]):.3f}, {time.time() - t0:.0f} s", flush=True)
