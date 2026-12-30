"""Face-normal velocity fields for the particle code (transport.flow_step_faces).

faces_from_centred(room, vent, Uc, dx): for air fields saved as cell-centre velocities (the 12-13 gpuflow files and
the FDS fields). Interior faces get the mean of the two neighbouring cells, boundary faces get the room's own
boundary values (zero at walls, the supply and return velocities at the openings), and one pressure projection
removes what divergence is left. Fields saved by gpu_room.py from 2026-12-13 on carry their face values directly
(keys uf, vf, wf) and do not need this.
"""
import os, sys
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gpu_flow import dct2, idct2
from gpu_room import build


def project(b):
    """Make b.u, b.v, b.w discretely divergence-free with the boundary values in b.bu, b.bv, b.bw."""
    b._bc(); dx = b.dx
    div = ((b.u[1:] - b.u[:-1]) + (b.v[:, 1:] - b.v[:, :-1]) + (b.w[:, :, 1:] - b.w[:, :, :-1])) / dx
    ph = dct2(dct2(dct2(div, 0), 1), 2) / b.eig; ph[0, 0, 0] = 0
    p = idct2(idct2(idct2(ph, 2), 1), 0).to(b.dt_)
    b.u[1:-1] -= (p[1:] - p[:-1]) / dx; b.v[:, 1:-1] -= (p[:, 1:] - p[:, :-1]) / dx; b.w[:, :, 1:-1] -= (p[:, :, 1:] - p[:, :, :-1]) / dx
    return float(div.abs().max()), float(b.divergence().abs().max())


def faces_from_centred(room, vent, Uc, dx=0.1, box=None):
    """Uc [nz, ny, nx, 3] (numpy or torch, as saved) -> (uf, vf, wf) torch arrays on cuda, and the divergence before/after."""
    b = box or build(room, vent, dx)[0]
    U = (Uc if torch.is_tensor(Uc) else torch.as_tensor(np.asarray(Uc, dtype=np.float32))).to('cuda', torch.float32).permute(2, 1, 0, 3)   # [nx, ny, nz, 3]
    b.u.zero_(); b.v.zero_(); b.w.zero_()
    b.u[1:-1] = (U[1:, :, :, 0] + U[:-1, :, :, 0]) / 2; b.v[:, 1:-1] = (U[:, 1:, :, 1] + U[:, :-1, :, 1]) / 2; b.w[:, :, 1:-1] = (U[:, :, 1:, 2] + U[:, :, :-1, 2]) / 2
    d0, d1 = project(b)
    return (b.u.clone(), b.v.clone(), b.w.clone()), (d0, d1)
