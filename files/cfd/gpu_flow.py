"""Time-stepping buoyant air flow in a box room on the GPU (PyTorch, CUDA).

Incompressible Boussinesq equations on a uniform staggered grid: velocities on cell faces, temperature and pressure
at cell centres. Second-order central differences, Adams-Bashforth 2 in time, Smagorinsky eddy viscosity (Cs 0.17,
turbulent Prandtl number 0.7), projection each step with an exact cosine-transform Poisson solve (walls, inlets and
outlets all prescribe the normal velocity, so the pressure problem is pure Neumann).

    solver = Box(LX, LY, LZ, dx)                       # fields live on cuda
    solver.add_patch('zmax', x0, x1, y0, y1, vn, T)    # normal velocity INTO the room (negative = out), supply temperature
    solver.add_heat(x0, x1, y0, y1, z0, z1, watts)     # a person as a heat-releasing block of cells
    solver.wall_flux = W_per_m2                        # uniform heat flux from all surfaces into the air
    solver.run(seconds, dt)                            # advances; solver.u, v, w, T are torch tensors

Self-test (py gpu_flow.py --cavity): the differentially heated square cavity of de Vahl Davis (1983), air, Ra = 1e5
and 1e6, benchmark mean Nusselt numbers 4.519 and 8.800.
"""
import math, sys, time
import torch

DEV = 'cuda'
G, BETA, NU, PR, RHO, CP = 9.81, 3.36e-3, 1.57e-5, 0.71, 1.18, 1005.0
CS, PRT = 0.17, 0.7


def dct2(a, dim):
    """Orthonormal-free DCT-II along `dim` via an FFT of the mirrored signal."""
    n = a.shape[dim]
    b = torch.cat([a, a.flip(dim)], dim)
    B = torch.fft.rfft(b, dim=dim)
    k = torch.arange(n, device=a.device, dtype=a.dtype)
    ph = torch.exp(-1j * math.pi * k / (2 * n)).reshape([-1 if i == dim % a.ndim else 1 for i in range(a.ndim)])
    return (B.narrow(dim, 0, n) * ph).real / 2


def idct2(A, dim):
    """Inverse of dct2 above."""
    n = A.shape[dim]
    k = torch.arange(n, device=A.device, dtype=A.dtype)
    ph = torch.exp(1j * math.pi * k / (2 * n)).reshape([-1 if i == dim % A.ndim else 1 for i in range(A.ndim)])
    C = (A * 2).to(torch.complex128 if A.dtype == torch.float64 else torch.complex64) * ph
    pad = torch.zeros_like(C.narrow(dim, 0, 1))
    full = torch.cat([C, pad], dim)                                           # rfft layout of length 2n has n + 1 bins
    return torch.fft.irfft(full, n=2 * n, dim=dim).narrow(dim, 0, n)


class Box:
    def __init__(s, LX, LY, LZ, dx, dtype=torch.float32, T0=297.5, nu=NU, pr=PR, les=True, g=G, beta=BETA):
        s.dx = dx; s.nx, s.ny, s.nz = round(LX / dx), round(LY / dx), round(LZ / dx); s.dt_ = dtype
        s.nu, s.alpha, s.les, s.g, s.beta, s.T0 = nu, nu / pr, les, g, beta, T0
        z = lambda *sh: torch.zeros(*sh, device=DEV, dtype=dtype)
        s.u, s.v, s.w = z(s.nx + 1, s.ny, s.nz), z(s.nx, s.ny + 1, s.nz), z(s.nx, s.ny, s.nz + 1)
        s.T = torch.full((s.nx, s.ny, s.nz), T0, device=DEV, dtype=dtype)
        s.bu = [z(s.ny, s.nz), z(s.ny, s.nz)]; s.bv = [z(s.nx, s.nz), z(s.nx, s.nz)]; s.bw = [z(s.nx, s.ny), z(s.nx, s.ny)]   # normal velocity on the six faces
        s.bT = {}                                                             # face -> (mask, supply temperature)
        s.wallT = {}                                                          # face -> fixed wall temperature (else flux)
        s.q = z(s.nx, s.ny, s.nz); s.wall_flux = 0.0
        kx = torch.arange(s.nx, device=DEV, dtype=dtype); ky = torch.arange(s.ny, device=DEV, dtype=dtype); kz = torch.arange(s.nz, device=DEV, dtype=dtype)
        lam = lambda k, n: (2 * torch.cos(math.pi * k / n) - 2) / dx ** 2
        s.eig = lam(kx, s.nx)[:, None, None] + lam(ky, s.ny)[None, :, None] + lam(kz, s.nz)[None, None, :]
        s.eig[0, 0, 0] = 1.0
        s.prev = None; s.t = 0.0

    # ---- set-up
    def add_patch(s, face, a0, a1, b0, b1, vn, T=None):
        """face in xmin xmax ymin ymax zmin zmax; a, b are the two in-plane ranges in metres; vn m/s into the room."""
        dx = s.dx; i0, i1, j0, j1 = round(a0 / dx), round(a1 / dx), round(b0 / dx), round(b1 / dx)
        arr = {'xmin': s.bu[0], 'xmax': s.bu[1], 'ymin': s.bv[0], 'ymax': s.bv[1], 'zmin': s.bw[0], 'zmax': s.bw[1]}[face]
        sign = 1.0 if face.endswith('min') else -1.0
        arr[i0:i1, j0:j1] = sign * vn
        if T is not None and vn > 0:
            m = torch.zeros_like(arr, dtype=torch.bool); m[i0:i1, j0:j1] = True; s.bT[face] = (m, T)
        return (i1 - i0) * (j1 - j0) * dx * dx

    def add_heat(s, x0, x1, y0, y1, z0, z1, watts):
        dx = s.dx; sl = (slice(round(x0 / dx), round(x1 / dx)), slice(round(y0 / dx), round(y1 / dx)), slice(round(z0 / dx), round(z1 / dx)))
        n = s.q[sl].numel(); s.q[sl] += watts / (n * dx ** 3) / (RHO * CP)     # K/s

    # ---- one step
    def _bc(s):
        s.u[0], s.u[-1] = s.bu[0], s.bu[1]; s.v[:, 0], s.v[:, -1] = s.bv[0], s.bv[1]; s.w[:, :, 0], s.w[:, :, -1] = s.bw[0], s.bw[1]

    def _pad(s, a, dims, axis=None):
        """Ghost cells for the tangential velocity component `axis` on the walls normal to each of `dims`:
        no-slip against a wall moving at s.wall_vel[(axis, d, side)] (default 0); free slip where s.slip has (d,)."""
        for d in dims:
            if d in getattr(s, 'slip', ()):
                lo = a.narrow(d, 0, 1); hi = a.narrow(d, a.shape[d] - 1, 1)
            else:
                wv = getattr(s, 'wall_vel', {})
                lo = 2 * wv.get((axis, d, 0), 0.0) - a.narrow(d, 0, 1); hi = 2 * wv.get((axis, d, 1), 0.0) - a.narrow(d, a.shape[d] - 1, 1)
            a = torch.cat([lo, a, hi], d)
        return a

    def _rhs(s):
        dx = s.dx; u, v, w, T = s.u, s.v, s.w, s.T
        # cell-centred velocities and strain-rate magnitude for the eddy viscosity
        uc = (u[1:] + u[:-1]) / 2; vc = (v[:, 1:] + v[:, :-1]) / 2; wc = (w[:, :, 1:] + w[:, :, :-1]) / 2
        nut = torch.zeros_like(T)
        if s.les:
            def grad(f):
                gx = torch.zeros_like(f); gy = torch.zeros_like(f); gz = torch.zeros_like(f)
                gx[1:-1] = (f[2:] - f[:-2]) / (2 * dx); gy[:, 1:-1] = (f[:, 2:] - f[:, :-2]) / (2 * dx); gz[:, :, 1:-1] = (f[:, :, 2:] - f[:, :, :-2]) / (2 * dx)
                return gx, gy, gz
            ux, uy, uz = grad(uc); vx, vy, vz = grad(vc); wx, wy, wz = grad(wc)
            ux = (u[1:] - u[:-1]) / dx; vy = (v[:, 1:] - v[:, :-1]) / dx; wz = (w[:, :, 1:] - w[:, :, :-1]) / dx
            S2 = 2 * (ux ** 2 + vy ** 2 + wz ** 2) + (uy + vx) ** 2 + (uz + wx) ** 2 + (vz + wy) ** 2
            nut = (CS * dx) ** 2 * torch.sqrt(S2)
        s.nut = nut
        ne = s.nu + nut
        P = torch.nn.functional.pad
        nep = P(ne[None, None], (1, 1, 1, 1, 1, 1), mode='replicate')[0, 0]      # [nx+2, ny+2, nz+2]

        def mom(f, axis):
            """Advection (divergence form, central) + diffusion with variable viscosity for the face field along `axis`."""
            others = [d for d in range(3) if d != axis]
            fp = s._pad(f, others, axis)                                         # ghost cells in the two tangential directions
            # viscosity at the face positions of f, then padded like fp
            nf = (nep.narrow(axis, 0, nep.shape[axis] - 1) + nep.narrow(axis, 1, nep.shape[axis] - 1)) / 2
            out = torch.zeros_like(f)
            inner = [slice(1, -1) if d in others else slice(None) for d in range(3)]
            core = fp[tuple(inner)]
            vel = [s.u, s.v, s.w]
            for d in range(3):
                if d == axis:
                    # flux through cell centres along the axis: average of f, squared
                    fc = (f.narrow(d, 1, f.shape[d] - 1) + f.narrow(d, 0, f.shape[d] - 1)) / 2          # at cell centres
                    nu_c = ne
                    flux = fc * fc - 2 * nu_c * (f.narrow(d, 1, f.shape[d] - 1) - f.narrow(d, 0, f.shape[d] - 1)) / dx
                    div = (flux.narrow(d, 1, flux.shape[d] - 1) - flux.narrow(d, 0, flux.shape[d] - 1)) / dx  # at interior faces
                    idx = [slice(None)] * 3; idx[d] = slice(1, -1); out[tuple(idx)] -= div
                else:
                    # flux through the edges shared by f-faces neighbouring in direction d
                    a = fp.narrow(d, 1, fp.shape[d] - 1); b = fp.narrow(d, 0, fp.shape[d] - 1)
                    sel = [slice(1, -1) if (dd in others and dd != d) else slice(None) for dd in range(3)]
                    a, b = a[tuple(sel)], b[tuple(sel)]
                    fe = (a + b) / 2; dfe = (a - b) / dx                          # at edges, size n_d + 1 along d
                    vt = vel[d]                                                   # transporting velocity lives on d-faces
                    vt_e = (vt.narrow(axis, 1, vt.shape[axis] - 1) + vt.narrow(axis, 0, vt.shape[axis] - 1)) / 2   # to the edges (interior faces of f)
                    nu_e = nf.narrow(d, 1, nf.shape[d] - 1) + nf.narrow(d, 0, nf.shape[d] - 1)
                    o = [dd for dd in others if dd != d][0]
                    nu_e = (nu_e.narrow(o, 1, nu_e.shape[o] - 2)) / 2             # drop the ghost layer in the third direction
                    fi = [slice(None)] * 3; fi[axis] = slice(1, -1)
                    # full symmetric stress nu (df/dd + dv_d/daxis): with the 2 nu df/daxis of the normal term the viscous force is
                    # nu lap(f) + nu d(div)/daxis. Before 2026-12-13 the transposed part was missing, which doubled diffusion along
                    # each component's own axis (lid cavity 14% weak against Ghia).
                    dvt = (vt.narrow(axis, 1, vt.shape[axis] - 1) - vt.narrow(axis, 0, vt.shape[axis] - 1)) / dx
                    flux = vt_e * fe[tuple(fi)] - nu_e[tuple(fi)] * (dfe[tuple(fi)] + dvt)
                    div = (flux.narrow(d, 1, flux.shape[d] - 1) - flux.narrow(d, 0, flux.shape[d] - 1)) / dx
                    out[tuple(fi)] -= div
            return out

        ru, rv, rw = mom(u, 0), mom(v, 1), mom(w, 2)
        Tf = (T[:, :, 1:] + T[:, :, :-1]) / 2
        rw[:, :, 1:-1] += s.g * s.beta * (Tf - s.T0)
        # temperature: advective + diffusive fluxes through faces; walls adiabatic apart from wall_flux / fixed wall T; inflow carries the supply temperature
        al = s.alpha + nut / PRT
        rT = torch.zeros_like(T)
        for d, vel in enumerate((u, v, w)):
            a = T.narrow(d, 1, T.shape[d] - 1); b = T.narrow(d, 0, T.shape[d] - 1)
            ald = (al.narrow(d, 1, al.shape[d] - 1) + al.narrow(d, 0, al.shape[d] - 1)) / 2
            vi = vel.narrow(d, 1, vel.shape[d] - 2)
            flux = vi * (a + b) / 2 - ald * (a - b) / dx                          # interior faces
            idx_hi = [slice(None)] * 3; idx_hi[d] = slice(0, -1); idx_lo = [slice(None)] * 3; idx_lo[d] = slice(1, None)
            rT[tuple(idx_hi)] -= flux / dx; rT[tuple(idx_lo)] += flux / dx
            for side, name in ((0, 'min'), (1, 'max')):
                face = 'xyz'[d] + name; vb = (s.bu, s.bv, s.bw)[d][side]
                cell = T.select(d, 0 if side == 0 else -1); Tin = cell
                if face in s.bT:
                    m, Ts = s.bT[face]; Tin = torch.where(m, torch.full_like(cell, Ts), cell)
                fl = vb * Tin                                                     # signed flux along +d through the boundary face
                tgt = rT.select(d, 0 if side == 0 else -1)
                tgt += (fl / dx) if side == 0 else (-fl / dx)
                if face in s.wallT:
                    tgt += 2 * s.alpha * (s.wallT[face] - cell) / dx ** 2
                elif s.wall_flux:
                    tgt += s.wall_flux / (RHO * CP) / dx
        return ru, rv, rw, rT + s.q

    def step(s, dt):
        s._bc(); r = s._rhs()
        if s.prev is None: s.prev = r
        us = s.u + dt * (1.5 * r[0] - 0.5 * s.prev[0]); vs = s.v + dt * (1.5 * r[1] - 0.5 * s.prev[1]); ws = s.w + dt * (1.5 * r[2] - 0.5 * s.prev[2])
        s.T = s.T + dt * (1.5 * r[3] - 0.5 * s.prev[3]); s.prev = r
        us[0], us[-1] = s.bu[0], s.bu[1]; vs[:, 0], vs[:, -1] = s.bv[0], s.bv[1]; ws[:, :, 0], ws[:, :, -1] = s.bw[0], s.bw[1]
        div = ((us[1:] - us[:-1]) + (vs[:, 1:] - vs[:, :-1]) + (ws[:, :, 1:] - ws[:, :, :-1])) / s.dx
        ph = dct2(dct2(dct2(div / dt, 0), 1), 2) / s.eig; ph[0, 0, 0] = 0
        p = idct2(idct2(idct2(ph, 2), 1), 0).to(s.dt_)
        us[1:-1] -= dt * (p[1:] - p[:-1]) / s.dx; vs[:, 1:-1] -= dt * (p[:, 1:] - p[:, :-1]) / s.dx; ws[:, :, 1:-1] -= dt * (p[:, :, 1:] - p[:, :, :-1]) / s.dx
        s.u, s.v, s.w = us, vs, ws; s.t += dt

    def divergence(s):
        return ((s.u[1:] - s.u[:-1]) + (s.v[:, 1:] - s.v[:, :-1]) + (s.w[:, :, 1:] - s.w[:, :, :-1])) / s.dx

    def centred(s):
        return (s.u[1:] + s.u[:-1]) / 2, (s.v[:, 1:] + s.v[:, :-1]) / 2, (s.w[:, :, 1:] + s.w[:, :, :-1]) / 2

    def run(s, seconds, dt, every=None, say=print):
        n = int(round(seconds / dt)); t0 = time.time()
        for i in range(n):
            s.step(dt)
            if every and (i + 1) % every == 0:
                uc, vc, wc = s.centred(); sp = torch.sqrt(uc ** 2 + vc ** 2 + wc ** 2)
                say(f"  t {s.t:7.1f} s: speed mean {sp.mean():.3f} max {sp.max():.2f} m/s, T {s.T.min() - 273.15:.1f} to {s.T.max() - 273.15:.1f} mean {s.T.mean() - 273.15:.2f} C, "
                    f"|div| max {s.divergence().abs().max():.1e}, {(i + 1) / (time.time() - t0):.0f} steps/s")
                if not torch.isfinite(sp).all(): raise RuntimeError('solver blew up')


def cavity(Ra, n=64):
    """Differentially heated cavity, air (Pr 0.71): left wall hot, right cold, others adiabatic. 2D flow in x-z, thin in y."""
    Lc, dT = 1.0, 1.0; nu = math.sqrt(G * BETA * dT * Lc ** 3 * PR / Ra)
    s = Box(Lc, 4 * Lc / n, Lc, Lc / n, dtype=torch.float64, T0=300.0, nu=nu, pr=PR, les=False)
    s.wallT = {'xmin': 300.5, 'xmax': 299.5}
    s.slip = (1,)                                                             # free slip on the two y faces: the flow is two-dimensional
    u0 = math.sqrt(G * BETA * dT * Lc); dt = min(0.2 * s.dx / u0, 0.2 * s.dx ** 2 / (nu / PR))
    tconv = Lc / u0; last = None
    for k in range(600):
        s.run(2 * tconv, dt)
        q = s.alpha * (s.wallT['xmin'] - s.T[0]) / (s.dx / 2)                     # wall heat flux, hot wall
        Nu = float(q.mean() * Lc / (s.alpha * dT))
        if last is not None and abs(Nu - last) < 2e-4 * Nu and k > 20: break
        last = Nu
    return Nu, s.t / tconv


# Ghia, Ghia and Shin (1982), J Comput Phys 48:387, Table I, Re = 1000: u on the vertical line through the cavity centre
GHIA_Y = [1.0, 0.9766, 0.9688, 0.9609, 0.9531, 0.8516, 0.7344, 0.6172, 0.5, 0.4531, 0.2813, 0.1719, 0.1016, 0.0703, 0.0625, 0.0547, 0.0]
GHIA_U = [1.0, 0.65928, 0.57492, 0.51117, 0.46604, 0.33304, 0.18719, 0.05702, -0.06080, -0.10648, -0.27805, -0.38289, -0.29730, -0.22220, -0.20196, -0.18109, 0.0]


def lid(n=128, Re=1000.0):
    """Lid-driven square cavity: lid (top wall) moves at 1 m/s in x. Returns rms and largest error against Ghia's table."""
    import numpy as np
    s = Box(1.0, 4.0 / n, 1.0, 1.0 / n, dtype=torch.float64, nu=1.0 / Re, les=False, g=0.0)
    s.slip = (1,); s.wall_vel = {(0, 2, 1): 1.0}
    dt = min(0.25 * s.dx, 0.2 * s.dx ** 2 * Re); last = None
    for k in range(400):
        s.run(2.0, dt)
        prof = s.u[n // 2, 0, :].clone()
        if last is not None and float((prof - last).abs().max()) < 5e-6 and k > 50: break
        last = prof
    z = (np.arange(n) + 0.5) / n; ours = np.interp(GHIA_Y[1:-1], z, prof.cpu().numpy()); ref = np.array(GHIA_U[1:-1])
    return float(np.sqrt(np.mean((ours - ref) ** 2))), float(np.abs(ours - ref).max()), float(prof.min()), s.t


if __name__ == '__main__':
    arg = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--cavity' in sys.argv:
        n = int(arg[0]) if arg else 64
        for Ra, ref in ((1e5, 4.519), (1e6, 8.800)):
            t0 = time.time(); Nu, tt = cavity(Ra, n)
            print(f"heated cavity, {n} cells, Ra {Ra:.0e}: mean Nusselt number {Nu:.3f} (benchmark {ref}), {100 * (Nu / ref - 1):+.1f}%; {tt:.0f} convective times, {time.time() - t0:.0f} s", flush=True)
    if '--lid' in sys.argv:
        n = int(arg[0]) if arg else 128
        t0 = time.time(); rms, mx, umin, tt = lid(n)
        print(f"lid-driven cavity, {n} cells, Re 1000: u on the vertical centreline against Ghia et al. 1982 (15 points): rms error {rms:.4f}, largest {mx:.4f} (lid speed 1); "
              f"minimum u {umin:.4f} (Ghia -0.38289); {tt:.0f} time units, {time.time() - t0:.0f} s", flush=True)
