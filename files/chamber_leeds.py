"""Reproduction of the Leeds bioaerosol chamber far-UVC test (Eadie et al. 2022, Sci Rep 12:4373) with our
particle model, to see what mixing our model needs to match measured reductions.

Inputs and where each comes from:
  room 3.36 (x) x 4.20 (y) x 2.26 m, 3 air changes per hour ............ Penaloza et al. 2026 (Photochem Photobiol)
  aerosol release point (0.5, 3.55, 1.7) m ............................ Penaloza et al. 2026
  sample point 0.5 m high, 20 cm from the outlet, 64 cm from the wall .. Eadie 2022 (taken as (3.16, 0.64, 0.5), by
                                                                        symmetry with the release point: ASSUMED)
  five ceiling lamps at 2.1 m pointing down, Lambertian with diffuser .. Penaloza 2026. Positions: centre plus the
                                                                        four quarter points (ASSUMED, papers give no
                                                                        coordinates)
  lamp strength: set so one lamp's room-average fluence rate is 0.56 uW/cm2, the value Penaloza's model gives
  (their model includes 10% wall reflection, ours has none). Cross-check printed: irradiance under the lamp at
  1.7 m and 1.0 m against Eadie's measured 14.4 and 1.93 uW/cm2.
  intensity settings: High 100%; Medium and Low either 13.75% / 0.85% (Penaloza) or 6.4% / 0.6% (ratio of the peak
  irradiances in Eadie's Table 1). The two papers disagree, so both are run.
  susceptibility k: 21.3 cm2/mJ (Penaloza, fitted to this chamber with the well-mixed equation) and 1.8 (bench value
  quoted there).

Model: particles released continuously at the release point, random walk with eddy diffusivity D inside the walls,
ventilation as uniform removal at 3 per hour, each particle carries its UV dose. Reduction = surviving share of the
particles found within 0.3 m of the sample point, lamps on against lamps off.

py chamber_leeds.py
"""
import math, time
import numpy as np
import torch

LX, LY, LZ = 3.36, 4.20, 2.26
ACH = 3.0
SRC = (0.5, 3.55, 1.7)
SMP = (3.16, 0.64, 0.5)
ZL = 2.10
LAMPS = [(LX / 2, LY / 2)] + [(LX * a, LY * b) for a in (0.25, 0.75) for b in (0.25, 0.75)]      # centre first
MEASURED = {('High', 1): 93.7, ('High', 5): 98.4, ('Medium', 1): 65.9, ('Medium', 5): 92.0, ('Low', 1): 12.8, ('Low', 5): 28.7}
PEN_FLUENCE = {('High', 5): 2.54, ('High', 1): 0.56}
SCALES = {'Penaloza filters': {'High': 1.0, 'Medium': 0.1375, 'Low': 0.0085}, 'Eadie Table 1 ratios': {'High': 1.0, 'Medium': 0.92 / 14.4, 'Low': 0.09 / 14.4}}
KS = [21.3, 1.8]
dev = 'cuda' if torch.cuda.is_available() else 'cpu'


def fluence(p, lamps, i0):
    """Lambertian point sources facing down. p [N,3] metres -> uW/cm2 (i0 in uW/sr)."""
    out = torch.zeros(p.shape[0], device=p.device)
    for lx, ly in lamps:
        dz = ZL - p[:, 2]; d2 = (p[:, 0] - lx) ** 2 + (p[:, 1] - ly) ** 2 + dz ** 2
        d2 = torch.clamp(d2, min=0.1 ** 2)
        out += torch.where(dz > 0, i0 * (dz / torch.sqrt(d2)) / (d2 * 1e4), torch.zeros_like(dz))
    return out


def room_average(lamps, i0, n=60):
    g = torch.stack(torch.meshgrid(*[(torch.arange(m, device=dev) + 0.5) * L / m for m, L in ((n, LX), (int(n * LY / LX), LY), (int(n * LZ / LX), LZ))], indexing='ij'), -1).reshape(-1, 3)
    return float(fluence(g, lamps, i0).mean())


def run(D, i0, n=60000, tmax=4500.0, seed=0):
    """-> visits (lamps off weight), surv[config][scale-set][setting][k] weights, at the sample point"""
    gen = torch.Generator(device=dev).manual_seed(seed)
    dt = min(1.0, 0.0113 / D); steps = int(tmax / dt); sig = math.sqrt(2 * D * dt); lam = ACH / 3600.0
    p = torch.tensor(SRC, device=dev).repeat(n, 1) + 0.05 * torch.randn(n, 3, device=dev, generator=gen)
    hi = torch.tensor([LX, LY, LZ], device=dev); smp = torch.tensor(SMP, device=dev)
    dose = torch.zeros(2, n, device=dev)                                   # mJ/cm2 at High: one lamp, five lamps
    base = 0.0; acc = {}
    combos = [(ci, sname, setting, k, SCALES[sname][setting]) for ci in (0, 1) for sname in SCALES for setting in ('High', 'Medium', 'Low') for k in KS]
    kk = torch.tensor([c[3] * c[4] for c in combos], device=dev); cc = torch.tensor([c[0] for c in combos], device=dev)
    sums = torch.zeros(len(combos), device=dev, dtype=torch.float64)
    for s in range(steps):
        p = p + sig * torch.randn(n, 3, device=dev, generator=gen)
        p = torch.where(p < 0, -p, p); p = torch.where(p > hi, 2 * hi - p, p)                        # reflect at the walls
        dose[0] += fluence(p, LAMPS[:1], i0) * dt / 1000.0; dose[1] += fluence(p, LAMPS, i0) * dt / 1000.0
        if s % 4 == 0:
            m = ((p - smp) ** 2).sum(1) < 0.3 ** 2
            if m.any():
                w = math.exp(-lam * (s + 1) * dt) * dt * 4; base += float(m.sum()) * w
                d = dose[:, m]                                                                       # [2, nm]
                sums += w * torch.exp(-kk[:, None] * d[cc]).sum(1).double()
    return base, {c[:4]: float(v) for c, v in zip(combos, sums.cpu())}


if __name__ == '__main__':
    i0 = 1.0; i0 = PEN_FLUENCE[('High', 1)] / room_average(LAMPS[:1], 1.0)
    print(f"lamp peak set to {i0 / 1000:.1f} mW/sr (Lambertian, {math.pi * i0 / 1000:.0f} mW per lamp); room-average fluence rate one lamp "
          f"{room_average(LAMPS[:1], i0):.2f}, five lamps {room_average(LAMPS, i0):.2f} uW/cm2 (Penaloza's model: 0.56 and 2.54)")
    under = torch.tensor([[LAMPS[0][0], LAMPS[0][1], 1.7], [LAMPS[0][0], LAMPS[0][1], 1.0]], device=dev)
    e1 = fluence(under, LAMPS[:1], i0).cpu().numpy(); e5 = fluence(under, LAMPS, i0).cpu().numpy()
    print(f"under the centre lamp: one lamp {e1[0]:.1f} at 1.7 m, {e1[1]:.2f} at 1.0 m; five lamps {e5[0]:.1f}, {e5[1]:.2f} uW/cm2 "
          f"(Eadie measured peaks: 14.4 and 1.93 one lamp; 14.4 and 3.42 five lamps)")
    for sname, sc in SCALES.items():
        print(f"\nwell-mixed formula, {sname}: " + '; '.join(
            f"{st} {nl} lamp{'s' if nl > 1 else ''} k={k}: {100 * (1 - ACH / (ACH + 3.6 * k * sc[st] * room_average(LAMPS[:nl], i0))):.1f}% (measured {MEASURED[(st, nl)]})"
            for k in KS[:1] for st in ('High', 'Medium', 'Low') for nl in (1, 5)))
    print(f"\n{'mixing D m2/s':>13s} {'filters':22s} {'k':>5s} | " + ' | '.join(f"{st} {nl}L" for st in ('High', 'Medium', 'Low') for nl in (1, 5)) + ' | rms error, points')
    print(f"{'measured':>13s} {'':22s} {'':>5s} | " + ' | '.join(f"{MEASURED[(st, nl)]:6.1f}" for st in ('High', 'Medium', 'Low') for nl in (1, 5)))
    for D in (0.005, 0.02, 0.08, 0.3, 1.0):
        t0 = time.time(); base, surv = run(D, i0)
        for sname in SCALES:
            for k in KS:
                red = {(st, nl): 100 * (1 - surv[(0 if nl == 1 else 1, sname, st, k)] / base) for st in ('High', 'Medium', 'Low') for nl in (1, 5)}
                rms = math.sqrt(np.mean([(red[c] - MEASURED[c]) ** 2 for c in red]))
                print(f"{D:13.3f} {sname:22s} {k:5.1f} | " + ' | '.join(f"{red[(st, nl)]:6.1f}" for st in ('High', 'Medium', 'Low') for nl in (1, 5)) + f" | {rms:5.1f}")
        print(f"{'':13s} ({time.time() - t0:.0f} s)", flush=True)
