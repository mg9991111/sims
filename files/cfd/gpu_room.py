"""Run one of the study rooms in the GPU time-stepping solver (gpu_flow.py) and save the air for the particle model.

py gpu_room.py ROOM VENT [spinup_s record_s]      ROOM: office | classroom | waiting      VENT: mix | disp
Same room, people, heat, air-change rate, supply temperature and openings as cfd/make_room_case.py (the OpenFOAM
cases), so the two solvers can be compared like for like. 0.1 m cells, time step 0.05 s.
Saves cache/gpuflow_<room>_<vent>.npz: time-mean U [nz, ny, nx, 3], mean sub-grid viscosity nut, mean T, velocity
variance, and U_seq [n, nz, ny, nx, 3] float16, one snapshot per second of the recording, for replay.
"""
import os, sys, time
import numpy as np
import torch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scenarios import SCENARIOS
from gpu_flow import Box, RHO, CP

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)


def build(room, vent, dx=0.1):
    S = SCENARIOS[{'office': 'office_4L_T60', 'classroom': 'classroom_4L_T60', 'waiting': 'waiting_2L_T60'}[room]]
    LX, LY, LZ = S['LX'], S['LY'], S['LZ']
    seated = [(s['x'], s['y']) for s in S['seats']]; standing = []
    if room == 'classroom':
        x0, x1, y0, y1 = S['teacher_zone']; standing = [((x0 + x1) / 2, (y0 + y1) / 2)]
    if room == 'waiting':
        seated = [seated[i] for i in (0, 2, 4, 7)] + [(S['desk']['x'], S['desk']['y'])]
    N = len(seated) + len(standing); Q = S['vent_ach'] * LX * LY * LZ / 3600.0
    area = 2 * (LX * LY + LX * LZ + LY * LZ)
    loss = max(0.0, N * 99 - RHO * Q * CP * (297.5 - 291.15))
    b = Box(LX, LY, LZ, dx)
    b.wall_flux = (N * 99 * 0.60 - loss) / area
    for x, y in seated: b.add_heat(x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0, 1.2, 39.6)
    for x, y in standing: b.add_heat(x - 0.2, x + 0.2, y - 0.2, y + 0.2, 0, 1.75, 39.6)
    if vent in ('mix', 'diff'):
        cx, cy = round(LX / 2, 1), round(LY / 4, 1); ox, oy = round(LX / 2, 1), round(3 * LY / 4, 1)
        a_in = b.add_patch('zmax', cx - 0.3, cx + 0.3, cy - 0.3, cy + 0.3, Q / 0.36, 291.15)
    else:
        ox, oy = round(LX / 2, 1), round(LY / 2, 1)
        a_in = b.add_patch('ymax', 0, LX, 0, 0.3, Q / (LX * 0.3), 291.15)
    b.add_patch('zmax', ox - 0.3, ox + 0.3, oy - 0.3, oy + 0.3, -Q / 0.36)
    return b, S, dict(N=N, Q=Q, outlet=(ox - 0.3, oy - 0.3, ox + 0.3, oy + 0.3), wall_flux=b.wall_flux)


def main():
    """Options: --dx 0.05 (cell size; time step scales with it), --tag NAME (suffix of the saved file), --noseq (no snapshots)."""
    opt = {sys.argv[i]: sys.argv[i + 1] for i in range(len(sys.argv) - 1) if sys.argv[i] in ('--dx', '--tag')}
    pos = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith('--') and sys.argv[i - 1] not in ('--dx', '--tag')]
    room, vent = pos[0], pos[1]
    spin = float(pos[2]) if len(pos) > 2 else 1200.0; rec = float(pos[3]) if len(pos) > 3 else 600.0
    dx = float(opt.get('--dx', 0.1)); tag = opt.get('--tag', ''); noseq = '--noseq' in sys.argv
    dt = 0.05 * dx / 0.1; b, S, info = build(room, vent, dx)
    log = open(os.path.join(ROOT, 'logs', 'gpu_room.log'), 'a')
    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} {room} {vent}: {b.nx}x{b.ny}x{b.nz} cells, {info['N']} people, {info['Q'] * 1000:.0f} L/s, spin-up {spin:.0f} s, record {rec:.0f} s, dt {dt}")
    t0 = time.time(); b.run(spin, dt, every=int(300 / dt), say=say)
    n = int(rec); per = int(round(1 / dt))
    Um = torch.zeros(b.nx, b.ny, b.nz, 3, device='cuda'); U2 = torch.zeros_like(Um); nm = torch.zeros(b.nx, b.ny, b.nz, device='cuda'); Tm = torch.zeros_like(nm)
    seq = None if noseq else torch.zeros(n, b.nz, b.ny, b.nx, 3, dtype=torch.float16, device='cuda')
    Tout = 0.0; om = (b.bw[1] > 0)                                           # outflow faces on the ceiling (w > 0 there leaves the room)
    for i in range(n):
        for _ in range(per): b.step(dt)
        U = torch.stack(b.centred(), -1); Um += U; U2 += U * U; nm += b.nut; Tm += b.T
        Tout += float(b.T[:, :, -1][om].mean()) / n
        if seq is not None: seq[i] = U.permute(2, 1, 0, 3).half()
    Um /= n; U2 /= n; nm /= n; Tm /= n; var = (U2 - Um * Um).clamp_min(0)
    sp = Um.norm(dim=-1); tke = 0.5 * var.sum(-1)
    say(f"  done in {time.time() - t0:.0f} s ({(spin + rec) / dt / (time.time() - t0):.0f} steps/s). Time-mean speed: mean {sp.mean():.3f}, 95th {sp.flatten().quantile(0.95):.3f} m/s; "
        f"rms fluctuation {torch.sqrt(2 * tke / 3).mean():.3f} m/s; sub-grid diffusivity mean {(1.57e-5 + nm / 0.7).mean():.5f} m2/s")
    say('  mean temperature by height, C: ' + ', '.join(f"{(k + 0.5) * dx:.2f} m {float(Tm[:, :, k].mean()) - 273.15:.1f}" for k in [round(h / dx) for h in (0.0, 0.5, 1.0, 1.5, 2.0)] + [b.nz - 1]))
    oz = slice(round(0.1 / dx), round(1.8 / dx)); spi = torch.stack(b.centred(), -1).norm(dim=-1)
    say(f"  time-mean, occupied zone: speed {sp[:, :, oz].mean():.4f} m/s, turbulent kinetic energy {tke[:, :, oz].mean():.2e} m2/s2, vertical velocity rms {torch.sqrt(var[:, :, oz, 2].mean()):.4f} m/s")
    say(f"  occupied zone (0.1 to 1.8 m): instantaneous speed mean {spi[:, :, oz].mean():.3f} m/s; under 0.05 m/s {100 * (spi[:, :, oz] < 0.05).float().mean():.0f}%, over 0.25 m/s {100 * (spi[:, :, oz] > 0.25).float().mean():.1f}%")
    # heat balance over the recording: people + surfaces in, ventilation out (supply 18 C, exhaust at the return's temperature)
    q_in = info['N'] * 39.6 + info['wall_flux'] * 2 * (S['LX'] * S['LY'] + S['LX'] * S['LZ'] + S['LY'] * S['LZ'])
    q_out = RHO * CP * info['Q'] * (Tout - 291.15)
    say(f"  heat balance: {q_in:.0f} W in, {q_out:.0f} W out with the exhaust at {Tout - 273.15:.1f} C; room mean {float(Tm.mean()) - 273.15:.2f} C")
    extra = {} if seq is None else dict(U_seq=seq.cpu().numpy())
    np.savez_compressed(os.path.join(ROOT, 'cache', f'gpuflow_{room}_{vent}{tag}.npz'), U=Um.permute(2, 1, 0, 3).cpu().numpy(), nut=nm.permute(2, 1, 0).cpu().numpy(),
                        T=Tm.permute(2, 1, 0).cpu().numpy(), var=var.permute(2, 1, 0, 3).cpu().numpy(), outlet=np.array(info['outlet']), dt_seq=1.0,
                        dx=dx, spin=spin, rec=rec, **extra)


if __name__ == '__main__':
    main()
