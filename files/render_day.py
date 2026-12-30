"""A short video of one simulated day in a room: plan view, UV field, people moving, each person's dose filling up.

py render_day.py [scenario_key[:seed] ...]      default: office_4L_T60 classroom_4L_T60 waiting_2L_T60, fresh random seeds
Writes video/<key>_s<seed>.mp4 (1280 x 720, 30 fps, about a minute: one frame = 15 s of the 8 h day) and a still.

Shown: horizontal irradiance at 1.8 m (the plane the room check uses), lamps at full output, a varied day
(agents_var), and each person's running 8 h dose on the top-of-head plane as % of the ICNIRP limit.
Field map and upscaling on the GPU (torch); marks and text drawn with PIL; encoded with NVENC (h264_nvenc).
"""
import os, sys, subprocess, random
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scenarios import SCENARIOS, ICNIRP_MJ, DAY_S
from agents_var import make_day_var
from control import head_metrics, sample, static_level

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'video'); os.makedirs(OUT, exist_ok=True)
W, H, FPS, STEP = 1280, 720, 30, 15
INK, INK2, GRID, SURF = (25, 25, 25), (102, 102, 102), (231, 231, 231), (255, 255, 255)
ORANGE, RED, BLUE = (244, 114, 48), (220, 60, 61), (37, 125, 224)
RAMP = np.array([[255, 255, 255], [204, 227, 253], [157, 200, 247], [106, 171, 241], [51, 140, 237], [35, 112, 205], [15, 74, 150], [14, 61, 126]], float)
LO, HI = 0.05, 10.0                                         # uW/cm2, log scale, the same in every room
F = lambda n, b=False: ImageFont.truetype('segoeuib.ttf' if b else 'segoeui.ttf', n)


def field_image(scn, vols, box):
    """Horizontal irradiance at 1.8 m as an RGB picture filling `box` (x0, y0, x1, y1), on the GPU."""
    x0, y0, x1, y1 = box; wpx, hpx = x1 - x0, y1 - y0
    xs = (np.arange(wpx) + 0.5) / wpx * scn['LX']; ys = (1 - (np.arange(hpx) + 0.5) / hpx) * scn['LY']
    X, Y = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
    Fv = sample(vols, np.stack([X, Y], -1), np.full(X.shape, 1.8, np.float32))
    lp = np.array([[l['x'], l['y'], l['z']] for l in scn['lamps']], np.float32)
    dz = lp[:, None, None, 2] - 1.8
    d = np.sqrt((lp[:, None, None, 0] - X) ** 2 + (lp[:, None, None, 1] - Y) ** 2 + dz ** 2)
    E = torch.tensor((Fv * dz / d).sum(0), device='cuda')
    t = ((torch.log10(E.clamp(LO, HI)) - np.log10(LO)) / (np.log10(HI) - np.log10(LO))).clamp(0, 1) * (len(RAMP) - 1)
    ramp = torch.tensor(RAMP, device='cuda', dtype=torch.float32); i0 = t.floor().long().clamp(0, len(RAMP) - 2); f = (t - i0)[..., None]
    rgb = ramp[i0] * (1 - f) + ramp[i0 + 1] * f
    return rgb.round().byte().cpu().numpy(), float(E.max())


def render(key, seed):
    scn = SCENARIOS[key]; f = np.load(os.path.join(HERE, 'cache', f'fields_{key}.npz')); vols = f['vols'].astype(np.float32)
    day = make_day_var(scn, seed); pr = day['present']; T, J = pr.shape
    E = head_metrics(scn, vols, day['xy'], day['z'], day['gaze'], pr).sum(2)            # [4, T, J] uW/cm2 at full output
    cum = np.cumsum(E[1], 0) / 1000.0 / ICNIRP_MJ * 100                                 # top-of-head plane, % of the 8 h limit
    _, worst8h = static_level(f); check = 100 * worst8h / ICNIRP_MJ
    # layout: plan view on the left, panel on the right
    PW, PH = 800, 610; s = min(PW / scn['LX'], PH / scn['LY']); wpx, hpx = int(scn['LX'] * s), int(scn['LY'] * s)
    bx0, by0 = 30 + (PW - wpx) // 2, 70 + (PH - hpx) // 2; box = (bx0, by0, bx0 + wpx, by0 + hpx)
    to_px = lambda x, y: (bx0 + x * s, by0 + (scn['LY'] - y) * s)
    base = Image.new('RGB', (W, H), SURF); fld, peak = field_image(scn, vols, box)
    base.paste(Image.fromarray(fld), (bx0, by0)); d = ImageDraw.Draw(base)
    d.rectangle(box, outline=(120, 120, 120), width=2)
    for st in scn['seats'] + ([scn['desk']] if 'desk' in scn else []):
        px, py = to_px(st['x'], st['y']); d.rectangle((px - 7, py - 7, px + 7, py + 7), outline=(150, 150, 150), width=1)
    for l in scn['lamps']:
        px, py = to_px(l['x'], l['y']); ax, ay = l['aimx'] - l['x'], l['aimy'] - l['y']; n = max(np.hypot(ax, ay), 1e-6)
        d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=INK, outline=SURF, width=2)
        if n > 1e-3: d.line((px, py, px + 26 * ax / n, py - 26 * ay / n), fill=INK, width=3)
    dx_, dy_ = to_px(*scn['door'])                                           # door tag just outside the wall it is in
    if scn['door'][0] < 0.5: d.text((max(2, bx0 - 30), dy_ - 8), 'door', font=F(13), fill=INK2)
    elif scn['door'][1] < 0.5:                                               # bottom wall: tag inside the room, clear of the scale below
        d.rectangle((dx_ - 18, by0 + hpx - 22, dx_ + 18, by0 + hpx - 4), fill=SURF, outline=(190, 190, 190)); d.text((dx_ - 14, by0 + hpx - 22), 'door', font=F(13), fill=INK2)
    else: d.text((dx_ - 14, by0 - 18), 'door', font=F(13), fill=INK2)
    d.text((30, 18), scn['title'].split(',')[0], font=F(24, True), fill=INK)
    d.text((30, 48), f"{len(scn['lamps'])} lamps at full output, corners, aimed across the room. One simulated 8 h day, seed {seed}.", font=F(14), fill=INK2)
    # colour scale
    cx0, cy0 = 30, 692
    for i in range(300):
        t = i / 299 * (len(RAMP) - 1); a = int(min(t, len(RAMP) - 2)); c = RAMP[a] * (1 - (t - a)) + RAMP[a + 1] * (t - a)
        d.line((cx0 + i, cy0, cx0 + i, cy0 + 10), fill=tuple(int(v) for v in c))
    d.rectangle((cx0, cy0, cx0 + 300, cy0 + 10), outline=(160, 160, 160))
    for v in (0.05, 0.2, 1, 5, 10):
        xx = cx0 + 300 * (np.log10(v) - np.log10(LO)) / (np.log10(HI) - np.log10(LO)); d.text((xx - 8, cy0 - 17), f'{v:g}', font=F(12), fill=INK2)
    d.text((cx0 + 310, cy0 - 5), 'irradiance on a level surface at 1.8 m, µW/cm²', font=F(13), fill=INK2)
    # panel statics
    X0 = 870
    d.text((X0, 70), 'Room check', font=F(15, True), fill=INK); d.text((X0, 92), f'{check:.0f}% of the 8 h limit', font=F(26, True), fill=RED)
    d.text((X0, 126), 'a person standing at the hottest point all day', font=F(13), fill=INK2)
    d.text((X0, 250), 'Running dose per person, % of limit', font=F(15, True), fill=INK)
    d.text((X0, 272), 'top of the head; people in the room now, highest first', font=F(13), fill=INK2)
    d.text((X0, 650), 'square = seated   circle = standing', font=F(13), fill=INK2)
    d.text((X0, 670), 'ring fills orange with dose, red when over the limit', font=F(13), fill=INK2)
    name = os.path.join(OUT, f'{key}_s{seed}')
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'h264_nvenc', '-preset', 'p5', '-cq', '23', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', name + '.mp4'], stdin=subprocess.PIPE)
    ever = np.zeros(J, bool); frames = list(range(0, T, STEP)) + [T - 1] * (2 * FPS)
    for fi, t in enumerate(frames):
        im = base.copy(); d = ImageDraw.Draw(im); now = pr[t]; ever |= now
        for j in np.flatnonzero(now):
            x, y = day['xy'][t, j]; px, py = to_px(x, y)
            if t >= STEP and pr[t - STEP, j]:
                qx, qy = to_px(*day['xy'][t - STEP, j])
                if abs(qx - px) + abs(qy - py) > 3: d.line((qx, qy, px, py), fill=(90, 90, 90), width=2)
            c = cum[t, j]; col = RED if c >= 100 else ORANGE; r = 11
            d.ellipse((px - r, py - r, px + r, py + r), fill=SURF, outline=(190, 190, 190), width=1)
            if c > 0.5: d.pieslice((px - r, py - r, px + r, py + r), -90, -90 + 360 * min(c, 100) / 100, fill=col)
            if day['seated'][t, j]: d.rectangle((px - 5, py - 5, px + 5, py + 5), fill=INK, outline=SURF)
            else: d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=INK, outline=SURF)
        hh = 9 + t / 3600.0
        d.text((X0, 160), f'{int(hh):02d}:{int(hh % 1 * 60):02d}', font=F(34, True), fill=INK)
        d.rectangle((X0 + 110, 178, X0 + 370, 186), fill=GRID); d.rectangle((X0 + 110, 178, X0 + 110 + 260 * t / (T - 1), 186), fill=BLUE)
        hi = cum[t][ever].max() if ever.any() else 0.0
        d.text((X0, 208), f'in the room: {int(now.sum())}    highest person so far: {hi:.0f}%', font=F(15), fill=INK)
        order = sorted(np.flatnonzero(now), key=lambda j: -cum[t, j])[:14]
        for k, j in enumerate(order):
            yy = 300 + k * 24; c = cum[t, j]
            lab = str(day['label'][j]).replace('visitor, standing', 'visitor, stands').replace('worker, standing desk', 'worker, stands')
            d.text((X0, yy - 3), lab[:16], font=F(13), fill=INK2)
            d.rectangle((X0 + 110, yy, X0 + 330, yy + 12), fill=(244, 244, 244))
            d.rectangle((X0 + 110, yy, X0 + 110 + 220 * min(c, 150) / 150, yy + 12), fill=RED if c >= 100 else ORANGE)
            d.line((X0 + 110 + 220 * 100 / 150, yy - 3, X0 + 110 + 220 * 100 / 150, yy + 15), fill=INK, width=1)
            d.text((X0 + 338, yy - 3), f'{c:.0f}%', font=F(13), fill=INK)
        if order: d.text((X0 + 110 + 220 * 100 / 150 - 14, 300 + len(order) * 24 + 2), 'limit', font=F(12), fill=INK2)
        ff.stdin.write(np.asarray(im).tobytes())
        if fi == len(frames) * 2 // 3: im.save(name + '_still.png')
    ff.stdin.close(); ff.wait()
    fin = cum[-1][ever]
    print(f"{key} seed {seed}: {int(ever.sum())} people, room check {check:.0f}%, highest person {fin.max():.0f}%, median {np.median(fin):.0f}%, over the limit {(fin >= 100).sum()}; "
          f"{len(frames)} frames -> {name}.mp4 ({os.path.getsize(name + '.mp4') / 1e6:.1f} MB)", flush=True)


if __name__ == '__main__':
    args = sys.argv[1:] or ['office_4L_T60', 'classroom_4L_T60', 'waiting_2L_T60']
    for a in args:
        key, _, sd = a.partition(':'); render(key, int(sd) if sd else random.SystemRandom().randrange(10000, 99999))
