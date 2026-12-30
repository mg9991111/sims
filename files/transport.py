"""Aerosol particles on the GPU: emitted at the infector's mouth, carried by body plumes and eddy diffusion,
each one accumulating its own UV dose under every controller at once (same paths, different lamp levels).

Returns per-controller inhaled quanta for every susceptible person and the airborne infectious total,
for each susceptibility constant k (cm2/mJ, natural log).
"""
import numpy as np, torch

DX = 0.1


def plume_field(scn, wp=0.15, sp=0.25):
    """Vertical velocity [nz,ny,nx]: rising plume over each seat, slow compensating sink elsewhere, fading at the floor."""
    nx, ny, nz = round(scn['LX'] / DX), round(scn['LY'] / DX), round(scn['LZ'] / DX)
    X, Y, Z = np.meshgrid((np.arange(nx) + .5) * DX, (np.arange(ny) + .5) * DX, (np.arange(nz) + .5) * DX, indexing='ij')
    occ = [(s['x'], s['y']) for s in scn['seats']]
    if 'desk' in scn: occ.append((scn['desk']['x'], scn['desk']['y']))
    w = sum(wp * np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (2 * sp ** 2)) for x, y in occ)
    area = len(occ) * 2 * np.pi * sp ** 2
    w = w - wp * area / (scn['LX'] * scn['LY'] - area)
    w = w * np.clip(Z / 0.4, 0, 1) * np.clip((scn['LZ'] - Z) / 0.4, 0, 1)
    return w.transpose(2, 1, 0).astype(np.float32)


def flow_step(pos, Uf, Df, box, outlet, g):
    """One second of particle motion in a CFD air field (used by transport and by cfd/tracer_test.py, so the test
    exercises the production code). Uf [1,3,nz,ny,nx] m/s, Df [1,4,nz,ny,nx] = D and its gradient. Returns the moved
    positions (before wall reflection) and the mask of particles that reached the ceiling return."""
    grid = (pos / box * 2 - 1)[None, None, None]
    samp = lambda vol: torch.nn.functional.grid_sample(vol, grid, align_corners=False, padding_mode='border').reshape(vol.shape[1], -1)
    u = samp(Uf); dd = samp(Df)                                                 # [3,N], [4,N]
    pos = pos + ((u + dd[1:]).T + torch.sqrt(2 * dd[0].clamp_min(0))[:, None] * torch.randn(pos.shape[0], 3, device=pos.device, generator=g))
    ox0, oy0, ox1, oy1 = outlet
    gone = (pos[:, 2] > box[2] - 0.1) & (pos[:, 0] > ox0) & (pos[:, 0] < ox1) & (pos[:, 1] > oy0) & (pos[:, 1] < oy1)
    return pos, gone


def face_velocity(pos, uf, vf, wf, dx):
    """Velocity at the particles from face-normal velocities (uf [nx+1,ny,nz], vf [nx,ny+1,nz], wf [nx,ny,nz+1]):
    each component varies linearly along its own axis and is constant across the cell in the other two. This is
    exactly divergence-free where the face field is, and its normal component is exact at walls and openings."""
    if wf is None:                                                           # prepared table from prep_faces: one gather, not six
        cf, (nx, ny, nz) = uf, vf
        q = pos / dx; i = q.long(); i = torch.minimum(i.clamp_min(0), torch.tensor([nx - 1, ny - 1, nz - 1], device=pos.device))
        f = (q - i).clamp(0, 1); v = cf[(i[:, 0] * ny + i[:, 1]) * nz + i[:, 2]]                               # [N, 6]
        return v[:, 0::2] * (1 - f) + v[:, 1::2] * f
    nx, ny, nz = vf.shape[0], uf.shape[1], uf.shape[2]
    q = pos / dx; i = q.long()
    ix = i[:, 0].clamp(0, nx - 1); iy = i[:, 1].clamp(0, ny - 1); iz = i[:, 2].clamp(0, nz - 1)
    fx = (q[:, 0] - ix).clamp(0, 1); fy = (q[:, 1] - iy).clamp(0, 1); fz = (q[:, 2] - iz).clamp(0, 1)
    return torch.stack([uf[ix, iy, iz] * (1 - fx) + uf[ix + 1, iy, iz] * fx,
                        vf[ix, iy, iz] * (1 - fy) + vf[ix, iy + 1, iz] * fy,
                        wf[ix, iy, iz] * (1 - fz) + wf[ix, iy, iz + 1] * fz], 1)


def prep_faces(faces):
    """(uf, vf, wf) -> (table [cells, 6] of each cell's low and high face velocity in x, y, z; (nx, ny, nz); None),
    the form face_velocity reads fastest (profiling 12-13: six separate gathers took 1.75 ms per call)."""
    uf, vf, wf = faces; nx, ny, nz = vf.shape[0], uf.shape[1], uf.shape[2]
    cf = torch.stack([uf[:-1], uf[1:], vf[:, :-1], vf[:, 1:], wf[:, :, :-1], wf[:, :, 1:]], -1).reshape(-1, 6).contiguous()
    return cf, (nx, ny, nz), None


def flow_step_faces(pos, faces, Dc, box, outlet, g, dx=0.1, nsub=4, dt=1.0):
    """One step of length dt in a CFD air field, written after the tracer test of 2026-12-13 showed that flow_step
    lets particles collect at walls. Differences from flow_step:
      - velocity from face-normal values (face_velocity), so walls are impermeable and the field is divergence-free;
      - nsub substeps, so a particle in the supply jet moves about a cell per substep, not several;
      - diffusion by the two-stage scheme of LaBolle et al. (2000): the step is sized with D sampled at a trial
        displacement, which needs no grad(D) term and keeps a uniform tracer uniform where D varies or jumps;
      - a particle leaves when it is carried through the ceiling inside the return opening.
    faces = (uf, vf, wf) torch arrays; Dc [1,1,nz,ny,nx] diffusivity at cell centres. Returns positions (already
    reflected at the walls) and the mask of particles that left; those keep their last position."""
    h = dt / nsub; ox0, oy0, ox1, oy1 = outlet
    if len(faces) == 3 and faces[2] is not None: faces = prep_faces(faces)
    sampD = lambda p: torch.nn.functional.grid_sample(Dc, (p / box * 2 - 1)[None, None, None], align_corners=False, padding_mode='border').reshape(-1).clamp_min(0)
    gone = torch.zeros(pos.shape[0], dtype=torch.bool, device=pos.device)
    for _ in range(nsub):
        xi = torch.randn(pos.shape[0], 3, device=pos.device, generator=g)
        trial = reflect(pos + torch.sqrt(2 * sampD(pos) * h)[:, None] * xi, box)
        # midpoint rule for the advection: plain Euler steps squeeze particles toward a wall the air blows against
        # (tracer test 12-13: 4 to 17% excess in the wall layer with Euler)
        mid = reflect(pos + face_velocity(pos, *faces, dx) * (h / 2), box)
        new = pos + face_velocity(mid, *faces, dx) * h + torch.sqrt(2 * sampD(trial) * h)[:, None] * xi
        out = (new[:, 2] > box[2]) & (new[:, 0] > ox0) & (new[:, 0] < ox1) & (new[:, 1] > oy0) & (new[:, 1] < oy1) & ~gone
        gone |= out
        pos = torch.where(gone[:, None], pos, reflect(new, box))
    return pos, gone


def reflect(pos, box):
    """Mirror particles that crossed a wall back into the room."""
    pos = torch.where(pos > box, 2 * box - pos, pos.abs())     # same values as the two-step form, fewer operations
    return torch.minimum(pos.clamp_min(0), box)


def transport(scn, vols, S, day, ks, lam0_h, D_eddy=0.02, emit=16, seed=0, read_every=5, tcap=7200, r_k=0.4,
              breath_m3h=0.5, dev='cuda', tbin=None, flow=None):
    """tbin (12-10, optional): int array [T], time bin of each second (-1 = not counted); inh then gets a last axis
    of bins, for per-lesson doses. Without it, inh is the whole day as before.
    flow (12-12, optional): dict(U [nz,ny,nx,3] m/s, D [nz,ny,nx] m2/s, outlet (x0, y0, x1, y1)) from a CFD case
    (cfd/flow.py). Particles then follow U with a random walk of local diffusivity D plus the grad(D) drift, and
    are removed when they reach the ceiling outlet; pass lam0_h WITHOUT the ventilation rate in that case."""
    g = torch.Generator(device=dev); g.manual_seed(seed)
    nb = 1 if tbin is None else int(tbin.max()) + 1
    tb = np.zeros(S.shape[1], int) if tbin is None else np.asarray(tbin)
    C, T, L = S.shape
    LX, LY, LZ = scn['LX'], scn['LY'], scn['LZ']
    box = torch.tensor([LX, LY, LZ], device=dev)
    volsT = torch.tensor(vols, device=dev).permute(0, 3, 2, 1)[None]                 # [1,L,nz,ny,nx]
    Wz = torch.tensor(plume_field(scn), device=dev)[None, None]
    if flow is not None:
        Uf = torch.tensor(flow['U'], device=dev, dtype=torch.float32).permute(3, 0, 1, 2)[None]            # [1,3,nz,ny,nx]
        fdx = float(flow.get('dx', DX))                                       # the flow grid may be finer than the lamp-field grid
        gz_, gy_, gx_ = np.gradient(flow['D'], fdx, fdx, fdx)
        Df = torch.tensor(np.stack([flow['D'], gx_, gy_, gz_]), device=dev, dtype=torch.float32)[None]    # D and its gradient
        ox0, oy0, ox1, oy1 = flow['outlet']
        # optional replay of moving air: U_seq [n, nz, ny, nx, 3], one snapshot per second, looped
        Useq = torch.tensor(flow['U_seq'], device=dev) if flow.get('U_seq') is not None else None
        # corrected particle step (12-13): flow['faces'] = (uf, vf, wf) face-normal velocities; optional
        # flow['faces_at'](t) returns the faces for second t (replayed air); flow['nsub'] substeps per second
        faces = prep_faces(tuple(torch.as_tensor(a, device=dev) for a in flow['faces'])) if flow.get('faces') is not None else None
        faces_at = flow.get('faces_at'); Dc = torch.tensor(flow['D'], device=dev, dtype=torch.float32)[None, None]
    St = torch.tensor(S, device=dev)
    xy = torch.tensor(day['xy'], device=dev); zh = torch.tensor(day['z'], device=dev)
    present = torch.tensor(day['present'], device=dev)
    inf = torch.tensor(day['infector'], device=dev)
    kt = torch.tensor(ks, device=dev, dtype=torch.float32)
    lam0 = lam0_h / 3600.0
    n_inf_peak = int((day['present'] & day['infector'][None]).sum(1).max())
    N = emit * tcap * max(1, n_inf_peak)
    pos = torch.zeros(N, 3, device=dev); birth = torch.full((N,), -1e9, device=dev)
    uvd = torch.zeros(C, N, device=dev)
    ptr = 0
    J = present.shape[1]; K = len(ks)
    inh = torch.zeros(K, C, J, nb, device=dev, dtype=torch.float64)
    air = torch.zeros(K, C, T // read_every, device=dev)
    sig = float(np.sqrt(2 * D_eddy))
    pq = 1.0 / 3600.0 / emit                       # quanta per particle for an emitter of 1 quantum per hour
    Vk = 4 / 3 * np.pi * r_k ** 3

    def samp(vol, p):
        grid = (p / box * 2 - 1)[None, None, None]
        return torch.nn.functional.grid_sample(vol, grid, align_corners=False, padding_mode='border').reshape(vol.shape[1], -1)

    for t in range(T):
        src = torch.nonzero(present[t] & inf).flatten()
        if len(src):
            n = emit * len(src)
            sl = (ptr + torch.arange(n, device=dev)) % N; ptr = (ptr + n) % N
            j = src.repeat_interleave(emit)
            p0 = torch.cat([xy[t, j], (zh[t, j] - 0.15)[:, None]], 1) + 0.1 * torch.randn(n, 3, device=dev, generator=g)
            pos[sl] = p0; birth[sl] = float(t); uvd[:, sl] = 0
        if flow is None:
            w = samp(Wz, pos)[0]
            pos += sig * torch.randn(N, 3, device=dev, generator=g)
            pos[:, 2] += w
        elif faces is not None or faces_at is not None:
            if faces_at is not None: faces = faces_at(t)
            pos, gone = flow_step_faces(pos, faces, Dc, box, (ox0, oy0, ox1, oy1), g, dx=fdx, nsub=int(flow.get('nsub', 4)))
            birth[gone] = -1e9
        else:
            if Useq is not None:
                Uf = Useq[t % len(Useq)].float().permute(3, 0, 1, 2)[None]
            pos, gone = flow_step(pos, Uf, Df, box, (ox0, oy0, ox1, oy1), g)
            birth[gone] = -1e9                                                      # left through the return opening
        pos = reflect(pos, box)
        Fp = samp(volsT, pos)                                                       # [L,N] uW/cm2 at full
        uvd += (St[:, t] @ Fp) * 1e-3                                               # mJ/cm2
        if t % read_every == 0:
            base = torch.exp(-lam0 * (t - birth))                                   # 0 for unused slots
            W = base[None, None] * torch.exp(-kt[:, None, None] * uvd[None])        # [K,C,N]
            air[:, :, t // read_every] = W.sum(-1) * pq
            sus = torch.nonzero(present[t] & ~inf).flatten()
            if len(sus) and tb[t] >= 0:
                mouth = torch.cat([xy[t, sus], (zh[t, sus] - 0.15)[:, None]], 1)
                m = ((pos[None] - mouth[:, None]) ** 2).sum(-1) < r_k ** 2          # [Jp,N]
                conc = (W.reshape(K * C, N) @ m.float().T).reshape(K, C, -1) * (pq / Vk)   # quanta/m3
                inh[:, :, sus, tb[t]] += (conc * (breath_m3h * read_every / 3600.0)).double()
    inh = inh.cpu().numpy()
    return (inh[..., 0] if tbin is None else inh), air.cpu().numpy()


def transport_days(scn, vols, S, days, ks, lam0_h, flow, emit=16, seed=0, read_every=5, tcap=7200, r_k=0.4, breath_m3h=0.5, dev='cuda'):
    """Several simulated days at once in one CFD air field, with the corrected particle step (flow_step_faces).
    Same model as transport(); the days share nothing but the air and lamp fields. Written 2026-12-13 because the
    corrected step is limited by the number of small GPU operations per second of room time, not by particle count,
    so 20 days side by side cost little more than one. flow = dict(faces=(uf, vf, wf), D, outlet, dx[, nsub]).
    Returns a list of inhaled-dose arrays [K, C, people of that day] and the day-mean airborne quanta [days, K, C]."""
    g = torch.Generator(device=dev); g.manual_seed(seed)
    ND = len(days); K = len(ks)
    C, T, L = S.shape if S is not None else (len(vols), days[0]['present'].shape[0], len(vols))
    box = torch.tensor([scn['LX'], scn['LY'], scn['LZ']], device=dev)
    volsT = torch.tensor(vols, device=dev).permute(0, 3, 2, 1)[None]
    faces = prep_faces(tuple(torch.as_tensor(a, device=dev) for a in flow['faces'])); Dc = torch.tensor(flow['D'], device=dev, dtype=torch.float32)[None, None]
    fdx = float(flow.get('dx', DX)); outlet = tuple(flow['outlet']); nsub = int(flow.get('nsub', 4))
    St = torch.tensor(S, device=dev) if S is not None else None; kt = torch.tensor(ks, device=dev, dtype=torch.float32)
    Jd = [d['present'].shape[1] for d in days]; joff = np.concatenate([[0], np.cumsum(Jd)]).astype(int)
    xy = torch.tensor(np.concatenate([d['xy'] for d in days], 1), device=dev)              # [T, all people, 2]
    zh = torch.tensor(np.concatenate([d['z'] for d in days], 1), device=dev)
    present = torch.tensor(np.concatenate([d['present'] for d in days], 1), device=dev)
    inf = torch.tensor(np.concatenate([d['infector'] for d in days]), device=dev)
    pday = torch.tensor(np.repeat(np.arange(ND), Jd), device=dev)
    Nd = [emit * tcap * max(1, int((d['present'] & d['infector'][None]).sum(1).max())) for d in days]
    noff = np.concatenate([[0], np.cumsum(Nd)]).astype(int); N = int(noff[-1])
    Ndt = torch.tensor(Nd, device=dev); nofft = torch.tensor(noff[:-1], device=dev); ptr = torch.zeros(ND, dtype=torch.long, device=dev)
    pos = torch.zeros(N, 3, device=dev); birth = torch.full((N,), -1e9, device=dev); uvd = torch.zeros(C, N, device=dev)
    inh = torch.zeros(K, C, int(joff[-1]), device=dev, dtype=torch.float64); air = torch.zeros(ND, K, C, device=dev)
    lam0 = lam0_h / 3600.0; pq = 1.0 / 3600.0 / emit; Vk = 4 / 3 * np.pi * r_k ** 3; ar = torch.arange(emit, device=dev)
    emitting = present & inf[None]; healthy = present & ~inf[None]
    samp = lambda vol, p: torch.nn.functional.grid_sample(vol, (p / box * 2 - 1)[None, None, None], align_corners=False, padding_mode='border').reshape(vol.shape[1], -1)
    for t in range(T):
        src = torch.nonzero(emitting[t]).flatten()
        if len(src):
            d = pday[src]; cnt = torch.bincount(d, minlength=ND); rank = torch.arange(len(src), device=dev) - (torch.cumsum(cnt, 0) - cnt)[d]
            sl = (nofft[d][:, None] + (ptr[d][:, None] + rank[:, None] * emit + ar[None]) % Ndt[d][:, None]).flatten()   # each day's own ring of slots
            ptr = (ptr + cnt * emit) % Ndt
            j = src.repeat_interleave(emit)
            pos[sl] = torch.cat([xy[t, j], (zh[t, j] - 0.15)[:, None]], 1) + 0.1 * torch.randn(len(j), 3, device=dev, generator=g)
            birth[sl] = float(t); uvd[:, sl] = 0
        pos, gone = flow_step_faces(pos, faces, Dc, box, outlet, g, dx=fdx, nsub=nsub)
        birth[gone] = -1e9
        if St is None: uvd += samp(volsT, pos) * 1e-3                                      # S=None: vols already holds one field per condition
        else: uvd += (St[:, t] @ samp(volsT, pos)) * 1e-3                                  # mJ/cm2
        if t % read_every == 0:
            base = torch.exp(-lam0 * (t - birth))
            for di in range(ND):
                a, b = int(noff[di]), int(noff[di + 1])
                W = base[None, None, a:b] * torch.exp(-kt[:, None, None] * uvd[None, :, a:b])   # [K, C, particles of this day]
                air[di] += W.sum(-1) * pq
                sus = torch.nonzero(healthy[t, joff[di]:joff[di + 1]]).flatten() + int(joff[di])
                if len(sus):
                    mouth = torch.cat([xy[t, sus], (zh[t, sus] - 0.15)[:, None]], 1)
                    m = ((pos[None, a:b] - mouth[:, None]) ** 2).sum(-1) < r_k ** 2
                    conc = (W.reshape(K * C, -1) @ m.float().T).reshape(K, C, -1) * (pq / Vk)
                    inh[:, :, sus] += (conc * (breath_m3h * read_every / 3600.0)).double()
    inh = inh.cpu().numpy()
    return [inh[:, :, joff[i]:joff[i + 1]] for i in range(ND)], (air / (T // read_every)).cpu().numpy()


def well_mixed(S, V, day, ks, lam0_h, vol_m3, breath_m3h=0.5):
    """Same day in a perfectly mixed room: -> mean inhaled quanta per susceptible-hour basis and airborne series."""
    C, T, L = S.shape
    Fbar = S.astype(np.float64) @ V                                                 # [C,T]
    on = (day['present'] & day['infector'][None]).sum(1).astype(np.float64)        # infectors present
    nsus = (day['present'] & ~day['infector'][None]).sum(1).astype(np.float64)
    out = np.zeros((len(ks), C)); air = np.zeros((len(ks), C))
    for ki, k in enumerate(ks):
        n = np.zeros(C); tot = np.zeros(C); a = np.zeros(C)
        for t in range(T):
            lam = lam0_h / 3600.0 + k * Fbar[:, t] * 1e-3
            n = n * np.exp(-lam) + on[t] / 3600.0 * (1 - np.exp(-lam)) / lam
            tot += n / vol_m3 * breath_m3h / 3600.0 * nsus[t]; a += n
        out[ki] = tot; air[ki] = a / T
    return out, air
