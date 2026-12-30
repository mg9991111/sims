"""The same room in NIST's Fire Dynamics Simulator (FDS 6.11.2, CPU), as an independent check on cfd/gpu_flow.py.

py fds_case.py ROOM VENT [--run] [--spin 1200] [--rec 600] [--tag _fds]
  writes C:/Users/dreth/FDS_cases/abm_<room>_<vent>/abm_<room>_<vent>.fds; with --run also runs it (one MPI process
  per mesh, low priority) and saves cache/gpuflow_<room>_<vent><tag>.npz in the format cfd/effect_batch.py reads.

Same set-up as gpu_room.build: room size, people as 39.6 W columns of cells, the rest of their heat as a uniform flux
from all surfaces, 18 C supply through a 0.6 m ceiling opening (or a 0.3 m floor-level wall strip), ceiling return,
start at 24.35 C. Left to FDS: its own low-Mach equations (not Boussinesq), Deardorff sub-grid model, wall model,
turbulent Schmidt number 0.5. FDS conserves mass, so a sealed room with equal volume flows in and out would slowly
pressurise as the air warms: the room is a pressure zone with a 0.01 m2 leak to outside spread over the surfaces
(a one-cell OPEN gap was tried first and went unstable).
FDS is installed per user in C:/Users/dreth/firemodels (unpacked from NIST's installer; nothing added to PATH).
"""
import os, sys, glob, time, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
from scenarios import SCENARIOS
FDS = r'C:\Users\dreth\firemodels\FDS6\bin'; CASES = r'C:\Users\dreth\FDS_cases'
RHO, CP, NU, DX = 1.18, 1005.0, 1.57e-5, 0.1


def layout(room, vent):
    """The numbers of gpu_room.build, without building a solver."""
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
    flux = (N * 99 * 0.60 - loss) / area
    if vent in ('mix', 'diff'):                                               # diff: same openings, diffuser momentum added in OpenFOAM
        cx, cy = round(LX / 2, 1), round(LY / 4, 1); ox, oy = round(LX / 2, 1), round(3 * LY / 4, 1)
        supply = (cx - 0.3, cx + 0.3, cy - 0.3, cy + 0.3, LZ, LZ)
    else:
        ox, oy = round(LX / 2, 1), round(LY / 2, 1); supply = (0, LX, LY, LY, 0, 0.3)
    ret = (ox - 0.3, ox + 0.3, oy - 0.3, oy + 0.3, LZ, LZ)
    return dict(LX=LX, LY=LY, LZ=LZ, seated=seated, standing=standing, N=N, Q=Q, flux=flux, supply=supply, ret=ret, outlet=(ret[0], ret[2], ret[1], ret[3]))


def write(room, vent, spin, rec):
    L = layout(room, vent); nx, ny, nz = round(L['LX'] / DX), round(L['LY'] / DX), round(L['LZ'] / DX)
    # split into meshes along the longer side, sizes the FFT pressure solver likes (factors 2, 3, 5)
    ax, n = (1, ny) if ny >= nx else (0, nx)
    def smooth(v):
        for p in (2, 3, 5):
            while v % p == 0: v //= p
        return v == 1
    nm = next(m for m in (5, 6, 4, 3) if n % m == 0 and smooth(n // m))
    per = n // nm; chid = f'abm_{room}_{vent}'; d = os.path.join(CASES, chid); os.makedirs(d, exist_ok=True)
    f = lambda *v: ','.join(f'{x:.3f}' for x in v)
    g = lambda v: round(v / DX) * DX                                           # snap to the grid as the GPU solver does
    o = [f"&HEAD CHID='{chid}', TITLE='{room}, {vent} ventilation: check of cfd/gpu_flow.py' /"]
    if ax == 1:
        o += [f"&MULT ID='m', DY={per * DX:.3f}, J_UPPER={nm - 1} /", f"&MESH IJK={nx},{per},{nz}, XB={f(0, L['LX'], 0, per * DX, 0, L['LZ'])}, MULT_ID='m' /"]
    else:
        o += [f"&MULT ID='m', DX={per * DX:.3f}, I_UPPER={nm - 1} /", f"&MESH IJK={per},{ny},{nz}, XB={f(0, per * DX, 0, L['LY'], 0, L['LZ'])}, MULT_ID='m' /"]
    o += [f"&TIME T_END={spin + rec:.1f} /", "&MISC TMPA=24.35, SIMULATION_MODE='LES' /", "&RADI RADIATION=F /",
          "&DUMP RAMP_PL3D='dumps', PLOT3D_QUANTITY(1:5)='TEMPERATURE','U-VELOCITY','V-VELOCITY','W-VELOCITY','VISCOSITY', SMOKE3D=F, DT_DEVC=30., DT_HRR=30. /"]
    o += [f"&RAMP ID='dumps', T={t:.1f} /" for t in np.arange(spin, spin + rec + 0.1, 5.0)]
    o += [f"&ZONE XYZ={f(L['LX'] / 2, L['LY'] / 2, 1.0)}, LEAK_AREA(0)=0.01 /",
          f"&SURF ID='SHELL', DEFAULT=T, CONVECTIVE_HEAT_FLUX={L['flux'] / 1000:.6f}, EMISSIVITY=0., LEAK_PATH=1,0, COLOR='GRAY 80' /",
          f"&SURF ID='SUPPLY', VOLUME_FLOW={-L['Q']:.5f}, TMP_FRONT=18., COLOR='BLUE' /", f"&SURF ID='RETURN', VOLUME_FLOW={L['Q']:.5f}, COLOR='RED' /",
          f"&VENT XB={f(*L['supply'])}, SURF_ID='SUPPLY' /", f"&VENT XB={f(*L['ret'])}, SURF_ID='RETURN' /"]
    for (x, y), top in [(p, 1.2) for p in L['seated']] + [(p, 1.75) for p in L['standing']]:
        x0, x1, y0, y1, z1 = g(x - 0.2), g(x + 0.2), g(y - 0.2), g(y + 0.2), g(top)
        o.append(f"&INIT XB={f(x0, x1, y0, y1, 0, z1)}, HRRPUV={39.6 / ((x1 - x0) * (y1 - y0) * z1) / 1000:.5f} /")
    zs = [0.05, 0.55, 1.05, 1.55, 2.05, L['LZ'] - 0.05]
    o += [f"&DEVC ID='T_{z:.2f}', XB={f(0, L['LX'], 0, L['LY'], z, z)}, QUANTITY='TEMPERATURE', SPATIAL_STATISTIC='MEAN' /" for z in zs]
    o += [f"&DEVC ID='T_room', XB={f(0, L['LX'], 0, L['LY'], 0, L['LZ'])}, QUANTITY='TEMPERATURE', SPATIAL_STATISTIC='VOLUME MEAN' /",
          f"&DEVC ID='p_room', XYZ={f(L['LX'] / 2, L['LY'] / 2, 1.0)}, QUANTITY='PRESSURE' /", "&TAIL /"]
    open(os.path.join(d, chid + '.fds'), 'w').write('\n'.join(o) + '\n')
    return d, chid, L, (nx, ny, nz), ax, nm, per


def read_q(fn):
    """One Plot3D file: node values [5, nx+1, ny+1, nz+1] (temperature C, u, v, w, viscosity)."""
    b = np.fromfile(fn, np.uint8); i4 = lambda o: int(np.frombuffer(b, '<i4', 1, o)[0])
    assert i4(0) == 12; n = np.frombuffer(b, '<i4', 3, 4); o = 4 + 12 + 4
    assert i4(o) == 16; o += 4 + 16 + 4
    m = i4(o); cnt = int(n.prod()) * 5; assert m == cnt * 4, (m, cnt)
    return np.frombuffer(b, '<f4', cnt, o + 4).reshape((5, n[2], n[1], n[0])).transpose(0, 3, 2, 1)


def collect(d, chid, L, dims, ax, nm, per, spin, tag, room, vent):
    nx, ny, nz = dims; acc = None; k = 0
    times = sorted({os.path.basename(p).split('_')[-1] for p in glob.glob(os.path.join(d, chid + '_1_*.q'))})
    for ts in times:
        parts = []
        for m in range(1, nm + 1):
            q = read_q(os.path.join(d, f'{chid}_{m}_{ts}')).astype(np.float64)
            c = sum(q[:, i:q.shape[1] - 1 + i, j:q.shape[2] - 1 + j, kk:q.shape[3] - 1 + kk] for i in (0, 1) for j in (0, 1) for kk in (0, 1)) / 8   # nodes -> cell centres
            parts.append(c)
        full = np.concatenate(parts, axis=1 + ax)                               # [5, nx, ny, nz]
        st = np.concatenate([full, full[1:4] ** 2]); acc = st if acc is None else acc + st; k += 1
    acc /= k; T, U, mu, U2 = acc[0], acc[1:4], acc[4], acc[5:8]
    rho = 1.18 * 297.5 / (T + 273.15); nut = np.clip(mu / rho - NU, 0, None); var = np.clip(U2 - U ** 2, 0, None)
    sp = np.sqrt((U ** 2).sum(0)); oz = slice(1, 18)
    print(f"  FDS field from {k} dumps: time-mean speed mean {sp.mean():.3f}, 95th {np.quantile(sp, 0.95):.3f} m/s; occupied zone {sp[:, :, oz].mean():.4f} m/s; "
          f"rms fluctuation {np.sqrt(var.sum(0) / 3).mean():.3f} m/s; sub-grid diffusivity mean {(NU + nut / 0.5).mean():.5f} m2/s", flush=True)
    print('  mean temperature by height, C: ' + ', '.join(f"{(kk + 0.5) * DX:.2f} m {T[:, :, kk].mean():.1f}" for kk in (0, 5, 10, 15, 20, nz - 1)) + f"; room mean {T.mean():.2f}", flush=True)
    np.savez_compressed(os.path.join(ROOT, 'cache', f'gpuflow_{room}_{vent}{tag}.npz'), U=U.transpose(3, 2, 1, 0).astype(np.float32), nut=nut.transpose(2, 1, 0).astype(np.float32),
                        T=(T + 273.15).transpose(2, 1, 0).astype(np.float32), var=var.transpose(3, 2, 1, 0).astype(np.float32), outlet=np.array(L['outlet']), dx=DX,
                        spin=spin, rec=k * 5.0, sct=0.5, source='FDS 6.11.2')
    for p in glob.glob(os.path.join(d, chid + '_*.q')): os.remove(p)             # the dumps are large; the mean is kept


if __name__ == '__main__':
    pos = [a for a in sys.argv[1:] if not a.startswith('--')]; opt = {sys.argv[i]: sys.argv[i + 1] for i in range(len(sys.argv) - 1) if sys.argv[i] in ('--spin', '--rec', '--tag')}
    pos = [a for a in pos if a not in opt.values()]
    room, vent = pos[0], pos[1]; spin, rec, tag = float(opt.get('--spin', 1200)), float(opt.get('--rec', 600)), opt.get('--tag', '_fds')
    d, chid, L, dims, ax, nm, per = write(room, vent, spin, rec)
    print(f"{chid}: {dims[0]}x{dims[1]}x{dims[2]} cells in {nm} meshes, {L['N']} people, {L['Q'] * 1000:.0f} L/s, surface flux {L['flux']:.2f} W/m2 -> {d}", flush=True)
    if '--run' in sys.argv:
        for p in glob.glob(os.path.join(d, chid + '*')):
            if not p.endswith('.fds'): os.remove(p)
        env = dict(os.environ, I_MPI_ROOT=FDS + r'\mpi', PATH=FDS + r'\mpi;' + FDS + ';' + os.environ['PATH'], OMP_NUM_THREADS='1')
        t0 = time.time(); log = open(os.path.join(d, 'run.log'), 'w')
        # full paths: Windows would otherwise find the MS-MPI mpiexec that OpenFOAM uses
        rc = subprocess.run([FDS + r'\mpi\mpiexec.exe', '-localonly', '-n', str(nm), FDS + r'\fds.exe', chid + '.fds'], cwd=d, env=env, stdout=log, stderr=subprocess.STDOUT,
                            creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS).returncode
        print(f"  FDS finished with code {rc} in {(time.time() - t0) / 60:.1f} min", flush=True)
        out = open(os.path.join(d, chid + '.out'), errors='replace').read()
        if 'STOP: FDS completed successfully' not in out: print('  *** FDS did not report a successful finish'); sys.exit(1)
        collect(d, chid, L, dims, ax, nm, per, spin, tag, room, vent)
