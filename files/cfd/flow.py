"""Read a reconstructed room case (uniform 0.1 m blockMesh, x fastest, then y, then z) and summarise the flow.

py flow.py CASE_DIR [TIME]       prints speed and temperature statistics and the solver's last residuals
load_flow(case, t=None) -> t, U [nz, ny, nx, 3] m/s, nut [nz, ny, nx] m2/s, T [nz, ny, nx] K
Reader taken from park2025_illuminate_rerun/cfd_lagr.py.
"""
import os, re, sys
import numpy as np


def read_internal(path, vector=False):
    s = open(path).read()
    m = re.search(r"internalField\s+nonuniform\s+List<\w+>\s*\n?(\d+)\s*\n?\(", s)
    n = int(m.group(1)); body = s[m.end():]
    if vector:
        a = np.array(re.findall(r"\(([-\d.eE+]+) ([-\d.eE+]+) ([-\d.eE+]+)\)", body[: n * 60])[:n], float)
    else:
        a = np.fromstring(body[: body.index(')')], sep=' ')
    assert len(a) == n, (path, len(a), n)
    return a


def dims(case):
    s = open(f"{case}/system/blockMeshDict").read()
    v = re.search(r"vertices \(\(0 0 0\) \(([\d.]+) 0 0\) \([\d.]+ ([\d.]+) 0\).*?\(0 0 ([\d.]+)\)", s)
    n = re.search(r"\((\d+) (\d+) (\d+)\) simpleGrading", s)
    return tuple(float(x) for x in v.groups()), tuple(int(x) for x in n.groups())


def load_flow(case, t=None):
    times = [d for d in os.listdir(case) if re.fullmatch(r"\d+", d) and d != '0']
    t = str(t) if t else max(times, key=int)
    (LX, LY, LZ), (nx, ny, nz) = dims(case)
    m = 'Mean' if os.path.exists(f"{case}/{t}/UMean") else ''              # time-stepping cases carry time means (make_urans.py)
    U = read_internal(f"{case}/{t}/U{m}", True).reshape(nz, ny, nx, 3)
    nut = read_internal(f"{case}/{t}/nut{m}").reshape(nz, ny, nx)
    T = read_internal(f"{case}/{t}/T{m}").reshape(nz, ny, nx)
    return t, U, nut, T


if __name__ == '__main__':
    case = sys.argv[1]; t, U, nut, T = load_flow(case, sys.argv[2] if len(sys.argv) > 2 else None)
    sp = np.linalg.norm(U, axis=-1); nz = sp.shape[0]
    print(f"{os.path.basename(case)} at iteration {t}: speed mean {sp.mean():.3f}, median {np.median(sp):.3f}, 95th {np.percentile(sp, 95):.3f}, max {sp.max():.2f} m/s")
    print(f"   eddy diffusivity (nu + nut / 0.7): mean {(1.57e-5 + nut / 0.7).mean():.4f}, median {np.median(1.57e-5 + nut / 0.7):.4f}, max {(1.57e-5 + nut / 0.7).max():.3f} m2/s")
    print('   mean temperature by height, C: ' + ', '.join(f"{(k + 0.5) / 10:.1f} m {T[k].mean() - 273.15:.1f}" for k in (0, 5, 10, 15, 20, nz - 1)))
    print(f"   occupied zone (0.1 to 1.8 m): speed mean {sp[1:18].mean():.3f} m/s; share of cells under 0.05 m/s {100 * (sp[1:18] < 0.05).mean():.0f}%, over 0.25 m/s {100 * (sp[1:18] > 0.25).mean():.1f}%")
