"""Has a steady OpenFOAM room case settled?  py of_monitor.py CASE_DIR [CASE_DIR ...]

Judged on monitored quantities, not on the pressure residual (which stays high in buoyant runs that have stopped
changing): room-mean temperature and turbulent kinetic energy through the run, and at the 24 probe points the
iteration-to-iteration variation of air speed over the last 2,000 iterations and its drift from the 2,000 before.
Prints a one-line verdict: settled if room-mean T moved under 0.02 C and k under 2% over the last 2,000 iterations
and the probes with a speed over 0.03 m/s vary by under 5% (rms) and drift by under 5%.
"""
import sys, re, glob
import numpy as np


def series(case, name, pattern):
    rows = {}
    for f in sorted(glob.glob(f"{case}/postProcessing/{name}/*/{pattern}")):
        for line in open(f):
            if not line.startswith('#'):
                p = line.split(None, 1); rows[int(float(p[0]))] = p[1]
    return rows


def report(case):
    ra = series(case, 'roomAvg', 'volFieldValue*.dat'); its = np.array(sorted(ra)); v = np.array([[float(x) for x in ra[i].split()[:2]] for i in its])
    n = its[-1]; at = lambda i: v[np.searchsorted(its, i)]
    marks = [m for m in (2000, 4000, 8000, 12000, 16000, 20000) if m < n] + [n]
    print(f"{case.rstrip('/').split('/')[-1]}: {n} iterations")
    print('   room mean T, C:  ' + '  '.join(f"{m}: {at(m)[0] - 273.15:.3f}" for m in marks))
    print('   room mean k:     ' + '  '.join(f"{m}: {at(m)[1]:.2e}" for m in marks))
    pr = series(case, 'probes', 'U'); pits = np.array(sorted(pr))
    U = np.array([re.findall(r'\(([-\d.eE+]+) ([-\d.eE+]+) ([-\d.eE+]+)\)', pr[i]) for i in pits], float); sp = np.linalg.norm(U, axis=-1)
    late = pits > n - 2000; mid = (pits > n - 4000) & (pits <= n - 2000); big = sp[late].mean(0) > 0.03
    rms = 100 * sp[late].std(0) / sp[late].mean(0); drift = 100 * (sp[late].mean(0) / sp[mid].mean(0) - 1)
    dT = at(n)[0] - at(n - 2000)[0]; dk = 100 * (at(n)[1] / at(n - 2000)[1] - 1)
    print(f"   last 2,000 iterations: T {dT:+.3f} C, k {dk:+.1f}%; {big.sum()} probes over 0.03 m/s: rms variation median {np.median(rms[big]):.1f}% max {rms[big].max():.1f}%, "
          f"drift median {np.median(np.abs(drift[big])):.1f}% max {np.abs(drift[big]).max():.1f}%")
    ok = abs(dT) < 0.02 and abs(dk) < 2 and rms[big].max() < 5 and np.abs(drift[big]).max() < 5
    why = [w for c, w in ((abs(dT) >= 0.02, 'temperature still moving'), (abs(dk) >= 2, 'turbulence still changing'), (rms[big].max() >= 5, 'speeds oscillate'), (np.abs(drift[big]).max() >= 5, 'speeds drifting')) if c]
    print('   verdict: ' + ('settled' if ok else 'NOT settled: ' + ', '.join(why)))
    return ok


if __name__ == '__main__':
    for c in sys.argv[1:]: report(c.replace('\\', '/'))
