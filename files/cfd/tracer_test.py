"""Does the particle code keep a uniform tracer uniform, and does it ventilate at the right rate?

py tracer_test.py [ROOM VENT TAG [--replay]] ...   (no arguments: every air field in cache/gpuflow_*.npz, time-mean,
                                                    plus the replayed version where snapshots were saved)
Review finding 19 (2026-12-13): the time-mean velocity sampled by transport.flow_step does not go to zero at the walls,
so particles might pile up against the ceiling. The test: fill the room with evenly spread particles at concentration
c0, feed particles in at the supply at the same c0 (so the exact answer is "c0 everywhere, for ever"), let the
production step (transport.flow_step + transport.reflect) move them for an hour, and remove them at the return as
transport does. Reported, from the last 20 minutes:
  - particles in the room against the start (1.00 if removal balances supply);
  - the air-change rate the particle code actually delivers (removals per hour / particles) against the nominal one;
  - concentration relative to c0 by height layer and next to each wall, and its spread over 0.3 m blocks;
  - the mean lamp fluence rate the particles see against the room-mean fluence rate (1.00 if evenly spread).
No decay, no lamps acting on the particles, no people. Results: results/tracer_test.json, log logs/tracer_test.log.
"""
import os, sys, glob, json, time
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
from transport import flow_step, reflect
from fds_case import layout
DEV = 'cuda'; KEY = {'office': 'office_4L_T60', 'classroom': 'classroom_4L_T60', 'waiting': 'waiting_2L_T60'}


def run(room, vent, tag='', replay=False, n0=400_000, T=3600, avg=1200, seed=1, scheme='old', nsub=4, say=print):
    L = layout(room, vent); LX, LY, LZ = L['LX'], L['LY'], L['LZ']; V = LX * LY * LZ; Q = L['Q']
    g_ = np.load(os.path.join(ROOT, 'cache', f'gpuflow_{room}_{vent}{tag}.npz'))
    sct = float(g_['sct']) if 'sct' in g_.files else 0.7; fdx = float(g_['dx']) if 'dx' in g_.files else 0.1
    D = 1.57e-5 + g_['nut'] / sct; gz, gy, gx = np.gradient(D, fdx, fdx, fdx)
    Uf = torch.tensor(g_['U'], device=DEV, dtype=torch.float32).permute(3, 0, 1, 2)[None]
    Df = torch.tensor(np.stack([D, gx, gy, gz]), device=DEV, dtype=torch.float32)[None]
    Useq = torch.tensor(g_['U_seq'], device=DEV) if replay else None
    box = torch.tensor([LX, LY, LZ], device=DEV); g = torch.Generator(device=DEV); g.manual_seed(seed)
    pos = torch.rand(n0, 3, device=DEV, generator=g) * box
    c0 = n0 / V; feed = Q * c0; carry = 0.0                                    # particles per second at the supply
    x0, x1, y0, y1, z0, z1 = L['supply']; ceiling = (z0 == z1)
    vin = Q / ((x1 - x0) * (y1 - y0)) if ceiling else Q / ((x1 - x0) * (z1 - z0))
    nx, ny, nz = round(LX / 0.1), round(LY / 0.1), round(LZ / 0.1)
    hist = torch.zeros(nx * ny * nz, device=DEV, dtype=torch.float64); removed = 0; counts = []
    if scheme == 'faces':
        from flow_faces import faces_from_centred
        from gpu_room import build
        from transport import flow_step_faces
        bx = build(room, vent, fdx)[0]; Dc = torch.tensor(D, device=DEV, dtype=torch.float32)[None, None]
        if 'uf' in g_.files: faces = tuple(torch.tensor(g_[k], device=DEV) for k in ('uf', 'vf', 'wf'))
        else: faces, dv = faces_from_centred(room, vent, g_['U'], fdx, bx)
        from transport import prep_faces
        faces = prep_faces(faces)
    for t in range(T):
        if scheme == 'faces':
            if Useq is not None: faces, dv = faces_from_centred(room, vent, Useq[t % len(Useq)].float(), fdx, bx)
            pos, gone = flow_step_faces(pos, faces, Dc, box, L['outlet'], g, dx=fdx, nsub=nsub)
            if t >= T - avg: removed += int(gone.sum())
            pos = pos[~gone]
        else:
            if Useq is not None: Uf = Useq[t % len(Useq)].float().permute(3, 0, 1, 2)[None]
            pos, gone = flow_step(pos, Uf, Df, box, L['outlet'], g)
            if t >= T - avg: removed += int(gone.sum())
            pos = reflect(pos[~gone], box)
        carry += feed; n = int(carry); carry -= n                                 # new air comes in carrying c0
        if n:
            r = torch.rand(n, 3, device=DEV, generator=g)
            if ceiling: new = torch.stack([x0 + r[:, 0] * (x1 - x0), y0 + r[:, 1] * (y1 - y0), LZ - r[:, 2] * vin], 1)
            else: new = torch.stack([x0 + r[:, 0] * (x1 - x0), LY - r[:, 1] * vin, z0 + r[:, 2] * (z1 - z0)], 1)
            pos = torch.cat([pos, new])
        if t >= T - avg:
            i = (pos / 0.1).long(); i[:, 0].clamp_(0, nx - 1); i[:, 1].clamp_(0, ny - 1); i[:, 2].clamp_(0, nz - 1)
            hist.index_add_(0, (i[:, 0] * ny + i[:, 1]) * nz + i[:, 2], torch.ones(len(pos), device=DEV, dtype=torch.float64))
        if (t + 1) % 600 == 0: counts.append(len(pos) / n0)
    c = (hist.reshape(nx, ny, nz) / avg / (c0 * 1e-3)).cpu().numpy()            # concentration / c0 per 0.1 m cell
    F = np.load(os.path.join(ROOT, 'cache', f'fields_{KEY[room]}.npz'))['vols'].sum(0)   # full-output fluence rate [nx,ny,nz]
    blk = c[:nx // 3 * 3, :ny // 3 * 3, :nz // 3 * 3].reshape(nx // 3, 3, ny // 3, 3, nz // 3, 3).mean((1, 3, 5))
    ach = removed / avg * 3600 / (c.mean() * n0); nominal = Q * 3600 / V
    out = dict(room=room, vent=vent, tag=tag, replay=replay, scheme=scheme, nsub=nsub, in_room=counts, mean_c=float(c.mean()), ach_delivered=float(ach), ach_nominal=float(nominal),
               by_height={f'{(k + 0.5) * 0.1:.2f}': float(c[:, :, k].mean()) for k in (0, 1, 5, 10, 13, 17, 22, nz - 3, nz - 2, nz - 1)},
               walls=dict(xmin=float(c[0].mean()), xmax=float(c[-1].mean()), ymin=float(c[:, 0].mean()), ymax=float(c[:, -1].mean()), floor=float(c[:, :, 0].mean()), ceiling=float(c[:, :, -1].mean())),
               blocks=dict(zip(('p01', 'p05', 'p50', 'p95', 'p99'), [float(x) for x in np.quantile(blk, [.01, .05, .5, .95, .99])])),
               breathing_zone=float(c[:, :, 10:17].mean()), fluence_seen=float((c * F).sum() / c.sum() / F.mean()))
    say(f"{room} {vent}{tag}{' replay' if replay else ''} [{scheme}{'' if scheme == 'old' else f', {nsub} substeps'}]: in room after 10..60 min {' '.join(f'{x:.3f}' for x in counts)}; air changes delivered {ach:.2f}/h (nominal {nominal:.2f}); "
        f"c/c0 floor {out['walls']['floor']:.2f}, 1.0-1.7 m {out['breathing_zone']:.2f}, layer under ceiling {out['by_height'][f'{(nz - 2 + 0.5) * 0.1:.2f}']:.2f}, top layer {out['walls']['ceiling']:.2f}; "
        f"side walls {out['walls']['xmin']:.2f} {out['walls']['xmax']:.2f} {out['walls']['ymin']:.2f} {out['walls']['ymax']:.2f}; 0.3 m blocks 1st-99th pct {out['blocks']['p01']:.2f}-{out['blocks']['p99']:.2f}; "
        f"fluence seen / room mean {out['fluence_seen']:.3f}")
    return out


if __name__ == '__main__':
    log = open(os.path.join(ROOT, 'logs', 'tracer_test.log'), 'a')
    def say(s):
        print(s, flush=True); log.write(s + '\n'); log.flush()
    a = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith('--') and sys.argv[i - 1] != '--nsub']
    if a: cases = [(a[0], a[1], a[2] if len(a) > 2 else '', '--replay' in sys.argv)]
    else:
        cases = []
        for p in sorted(glob.glob(os.path.join(ROOT, 'cache', 'gpuflow_*.npz'))):
            room, vent, *rest = os.path.basename(p)[8:-4].split('_'); tag = ''.join('_' + r for r in rest)
            cases.append((room, vent, tag, False))
            if not tag: cases.append((room, vent, tag, True))
    say(f"\n=== {time.strftime('%Y-%m-%d %H:%M')} tracer test, {len(cases)} cases")
    fn = os.path.join(ROOT, 'results', 'tracer_test.json'); res = json.load(open(fn)) if os.path.exists(fn) else {}
    schemes = [s for s in ('old', 'faces') if f'--{s}' in sys.argv] or ['old', 'faces']
    nsub = int(sys.argv[sys.argv.index('--nsub') + 1]) if '--nsub' in sys.argv else 4
    for room, vent, tag, rp in cases:
        for sc in schemes:
            t0 = time.time(); r = run(room, vent, tag, rp, scheme=sc, nsub=nsub, say=say); r['seconds'] = time.time() - t0
            res[f"{room}_{vent}{tag}{'_replay' if rp else ''}_{sc}{'' if sc == 'old' or nsub == 4 else f'_n{nsub}'}"] = r
            json.dump(res, open(fn, 'w'), indent=1); torch.cuda.empty_cache()
