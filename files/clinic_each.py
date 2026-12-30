"""End-to-end check of the disinfection arithmetic against a measured room: the dental clinic of Welch et al. (2026).

py clinic_each.py
Measured (their Figure 5): 39.5% fewer airborne bacteria with the far-UVC fixtures on, at 10 air changes per hour,
which the authors express as 6.5 equivalent air changes per hour from the lamps. We predict the same quantity as
equivalent air changes = 3.6 x k x room-mean fluence rate (k in cm2/mJ, fluence rate in uW/cm2), with:
  - the clinic rebuilt from the published fixture positions (paper/welch2026_figs/poles.json) and the fixture model
    fitted to PNNL's measurements under one unit (vive_model.py), 16 poles x 3 bulbs at 2.9 m, clinic 3.05 m high,
    no partitions, no reflection; fluence rate averaged over the whole room volume;
  - both as fitted to the aged PNNL unit and scaled to the peak the authors measured in the clinic (3.98 uW/cm2);
  - published 222 nm rate constants for airborne staphylococci, the nearest organisms in the guv-calcs table to the
    human-shed bacteria the clinic sampled: S. epidermidis 6.3 (Zhang and Lai 2022), S. aureus 20.8 (Eadie 2022,
    marked preliminary). The authors' own fit to their data was 3.6 to 5.9.
Printed: predicted equivalent air changes and percentage reduction for each case, and the rate constant the
measurement implies for our field. This checks the chain lamp field -> fluence -> equivalent air changes in a real
room; it cannot be sharper than the rate constant, which is not known for the clinic's mixed flora.
"""
import os, json
import numpy as np
import vive_model as V

HERE = os.path.dirname(os.path.abspath(__file__)); H_ROOM, ACH, MEASURED = 3.05, 10.0, 6.5
P = json.load(open(os.path.join(HERE, 'paper', 'welch2026_figs', 'poles.json'))); LX, LY = P['LX'], P['LY']


def fluence(p, step=0.1):
    """Room-mean fluence rate (uW/cm2) and the peak horizontal irradiance at 1.8 m for fixture parameters p."""
    I0, h, az0, tilt, wf = p; zb = 2.9 - (2.6 - h)
    xs = np.arange(step / 2, LX, step); ys = np.arange(step / 2, LY, step); zs = np.arange(step / 2, H_ROOM, step)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij'); F = np.zeros_like(X); X2, Y2 = np.meshgrid(xs, ys, indexing='ij'); E18 = np.zeros_like(X2)
    ax = lambda a: np.array([np.sin(np.radians(tilt)) * np.cos(np.radians(a)), np.sin(np.radians(tilt)) * np.sin(np.radians(a)), -np.cos(np.radians(tilt))])
    for q in P['poles']:
        for a in q['arms']:
            bx, by = q['x'] + 0.10 * np.cos(np.radians(a)), q['y'] + 0.10 * np.sin(np.radians(a)); u = ax(a)
            dx, dy, dz = X - bx, Y - by, Z - zb; d = np.sqrt(dx ** 2 + dy ** 2 + dz ** 2).clip(0.05)
            alpha = np.degrees(np.arccos(np.clip((dx * u[0] + dy * u[1] + dz * u[2]) / d, -1, 1)))
            F += I0 * 1e3 * np.interp(alpha / wf, V.OFF, V.PROF, right=0.0) / (d * 100) ** 2
            E18 += V.bulb_E(X2, Y2, 1.8, bx, by, zb, a, tilt, I0 * 1e3, wf)
    return float(F.mean()), float(E18.max()), float(E18.mean())


if __name__ == '__main__':
    out = {}
    for name, p in (('fixture shape from the IES file, output fitted', V.fit(free_width=False, free_tilt=False)), ('fixture width and tilt also fitted', V.fit())):
        Fm, pk, Em = fluence(p)
        for lab, s in (('as the aged PNNL unit', 1.0), ('scaled to the clinic\'s measured peak', 3.98 / pk)):
            f = Fm * s; implied = MEASURED / (3.6 * f)
            print(f"{name}, {lab}: room-mean fluence rate {f:.2f} uW/cm2 (horizontal irradiance at 1.8 m: mean {Em * s:.2f}, peak {pk * s:.2f}; authors' model 0.20 and 2.81)")
            for org, k in (('authors\' fit, low', 3.6), ('authors\' fit, high', 5.9), ('S. epidermidis', 6.3), ('S. aureus', 20.8)):
                e = 3.6 * k * f; print(f"     k {k:5.1f} ({org:18s}): {e:5.1f} equivalent air changes per hour, {100 * e / (ACH + e):.0f}% reduction   [measured: 6.5 and 39.5%]")
            print(f"     rate constant implied by the measurement with this field: {implied:.1f} cm2/mJ")
            out[f'{name}; {lab}'] = dict(fluence=f, implied_k=implied)
    json.dump(out, open(os.path.join(HERE, 'results', 'clinic_each.json'), 'w'), indent=1)
