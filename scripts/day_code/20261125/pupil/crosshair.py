# -*- coding: utf-8 -*-
"""Crosshair shadow vs central-hole shadow vs pupil centre on the SHS (17 Nov 2026, log 20261117 §1.3).

The SHS irradiance (raw frame minus dark, smoothed over one lenslet = 21.728 px) shows the shadow of the crosshair on
the spherical mirror (two dark lines with a dot at each end) and the shadow of the hole of the 45 deg holed flat
(dark square at the centre). User, 17 Nov: the crosshair looks shifted from the hole.
Per frame: pupil centre and radius R = ellipse centre and 50 % edge of pupil_quality.py (its JSON); hole centre =
centroid of the pixels below 35 % of the pupil median within 0.2 R of the pupil centre (largest region); vertical line =
minimum of the band-averaged profile of I / (I smoothed over 5 lenslets) within +-0.3 R of the centre, in four bands
(0.2-0.4, 0.4-0.7 R above and below), line position = median of the four minima (lines taken parallel to the camera axes); horizontal line likewise; crosshair
centre = intersection of the two lines. Offsets in lenslets (75 um on the SHS) and in % of the pupil diameter.
usage: python crosshair.py TAG RUN_DIR FRAME [FRAME ...]   (pupil_quality_<TAG>.json must exist next to this script)
Output: crosshair_<TAG>.json / .out / .png
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame  # noqa: E402

PITCH = 21.728
tag, run, frames = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
pq = json.load(open(OUT / f"pupil_quality_{tag}.json")); pqf = pq["frames"]
dark = read_frame(run / "dark.big"); L, res = [], []


def line_fit(coord, pos):
    c = np.array([0.0, np.median(pos)])               # start from the median position (the line is near vertical / horizontal)
    for thr in (11, 6, 3):
        keep = np.abs(pos - np.polyval(c, coord)) < thr
        c = np.polyfit(coord[keep], pos[keep], 1)
    return c, keep


for fname, q in zip(frames, pqf):
    I = ndimage.uniform_filter(read_frame(run / fname) - dark, int(round(PITCH)))
    xc, yc = q["ellipse_centre_px"]; R = q["d_edge50"] * PITCH / 2
    Y, X = np.indices(I.shape); r = np.hypot(X - xc, Y - yc)
    med = np.median(I[r < 0.85 * R])
    hole = (I < 0.35 * med) & (r < 0.2 * R); lab, n = ndimage.label(hole)
    k = np.argmax(ndimage.sum(hole, lab, range(1, n + 1))) + 1; hy, hx = ndimage.center_of_mass(lab == k)
    # 17 Nov: per-row minima were pulled by the irradiance gradient; now band-averaged profiles of I / (I smoothed over
    # 5 lenslets along the profile): the line is the minimum of that ratio. Four bands per line (0.2-0.4, 0.4-0.7 R on
    # each side of the centre), straight line through the band minima.
    def band_min(axis, lo, hi, centre_other, centre_along):
        if axis == "v":       # rows lo..hi (absolute y), profile along x
            sub = I[int(lo):int(hi), int(centre_along - 0.3 * R):int(centre_along + 0.3 * R)]
            base = ndimage.uniform_filter1d(sub, int(5 * PITCH), axis=1); prof = np.mean(sub / base, axis=0)
            off = int(centre_along - 0.3 * R)
        else:                 # cols lo..hi (absolute x), profile along y
            sub = I[int(centre_along - 0.3 * R):int(centre_along + 0.3 * R), int(lo):int(hi)]
            base = ndimage.uniform_filter1d(sub, int(5 * PITCH), axis=0); prof = np.mean(sub / base, axis=1)
            off = int(centre_along - 0.3 * R)
        k = int(np.argmin(prof[5:-5])) + 5
        if 0 < k < len(prof) - 1:                                     # parabolic refinement
            a0, a1, a2 = prof[k - 1], prof[k], prof[k + 1]; d = 0.5 * (a0 - a2) / (a0 - 2 * a1 + a2) if (a0 - 2 * a1 + a2) else 0
        else:
            d = 0
        return off + k + d, float(prof[k])
    bands = [(-0.7, -0.4), (-0.4, -0.2), (0.2, 0.4), (0.4, 0.7)]
    vy = np.array([yc + 0.5 * (b0 + b1) * R for b0, b1 in bands]); vx = np.array([band_min("v", yc + b0 * R, yc + b1 * R, 0, xc)[0] for b0, b1 in bands])
    bx = np.array([xc + 0.5 * (b0 + b1) * R for b0, b1 in bands]); hy_ = np.array([band_min("h", xc + b0 * R, xc + b1 * R, 0, yc)[0] for b0, b1 in bands])
    # robust: the lines are within ~1 deg of the camera axes (12 Nov fit); a band can lock on a lenslet-scale dip, so the
    # line position is the median of the four band minima (no tilt fitted)
    cv = np.array([0.0, np.median(vx)]); ch = np.array([0.0, np.median(hy_)]); ys, xs = vy, bx
    kv = kh = np.ones(4, bool)
    vfit_rms = float(np.std(vx - np.polyval(cv, vy))); hfit_rms = float(np.std(hy_ - np.polyval(ch, bx)))
    # intersection: x = cv0*y + cv1 ; y = ch0*x + ch1
    ix = (cv[0] * ch[1] + cv[1]) / (1 - cv[0] * ch[0]); iy = ch[0] * ix + ch[1]
    D = 2 * R
    o = {"file": fname, "pupil_centre_px": [xc, yc], "D_px": D, "hole_px": [hx, hy], "cross_px": [ix, iy],
         "v_line_slope_deg": float(np.degrees(np.arctan(cv[0]))), "h_line_slope_deg": float(np.degrees(np.arctan(ch[0]))),
         "v_band_resid_px": vfit_rms, "h_band_resid_px": hfit_rms,
         "cross_minus_hole_lenslets": [(ix - hx) / PITCH, (iy - hy) / PITCH],
         "hole_minus_pupil_lenslets": [(hx - xc) / PITCH, (hy - yc) / PITCH],
         "cross_minus_pupil_lenslets": [(ix - xc) / PITCH, (iy - yc) / PITCH], "_I": I, "_v": (ys, vx, cv), "_h": (xs, hy_, ch)}
    res.append(o)
    L.append(f"{fname}: pupil D {D / PITCH:.2f} lenslets; crosshair - hole ({o['cross_minus_hole_lenslets'][0]:+.2f}, "
             f"{o['cross_minus_hole_lenslets'][1]:+.2f}) lenslets; hole - pupil centre ({o['hole_minus_pupil_lenslets'][0]:+.2f}, "
             f"{o['hole_minus_pupil_lenslets'][1]:+.2f}); crosshair - pupil centre ({o['cross_minus_pupil_lenslets'][0]:+.2f}, "
             f"{o['cross_minus_pupil_lenslets'][1]:+.2f}); line tilts v {o['v_line_slope_deg']:+.2f} h {o['h_line_slope_deg']:+.2f} deg; "
             f"band residuals v {vfit_rms:.1f} h {hfit_rms:.1f} px")
summ = {}
for k in ("cross_minus_hole_lenslets", "hole_minus_pupil_lenslets", "cross_minus_pupil_lenslets"):
    a = np.array([o[k] for o in res]); summ[k] = {"mean": a.mean(0).tolist(), "sd": a.std(0, ddof=1).tolist() if len(a) > 1 else [0, 0]}
    D = np.mean([o["D_px"] for o in res]) / PITCH
    L.append(f"MEAN {k}: ({a.mean(0)[0]:+.2f}, {a.mean(0)[1]:+.2f}) lenslets, sd ({summ[k]['sd'][0]:.2f}, {summ[k]['sd'][1]:.2f}); "
             f"= ({100 * a.mean(0)[0] / D:+.1f}, {100 * a.mean(0)[1] / D:+.1f}) % of D")
(OUT / f"crosshair_{tag}.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
json.dump({"tag": tag, "run": str(run), "summary": summ, "frames": [{k: v for k, v in o.items() if not k.startswith("_")} for o in res]},
          open(OUT / f"crosshair_{tag}.json", "w"), indent=1, default=float)
o = res[0]; I = o["_I"]; xc, yc = o["pupil_centre_px"]; R = o["D_px"] / 2
fig, ax = plt.subplots(1, 2, figsize=(14, 6.5))
for a, h in zip(ax, (1.05 * R, 0.25 * R)):
    a.imshow(I / np.median(I[np.hypot(*np.indices(I.shape)[::-1] - np.array([xc, yc])[:, None, None]) < 0.85 * R]), cmap="viridis",
             vmin=0, vmax=1.3)
    ys, vx, cv = o["_v"]; xs, hy_, ch = o["_h"]
    a.plot(vx, ys, "o", color="w", ms=5); a.plot(xs, hy_, "o", color="w", ms=5)
    yy = np.linspace(yc - R, yc + R, 10); a.plot(np.polyval(cv, yy), yy, "-", color="r", lw=1)
    xx = np.linspace(xc - R, xc + R, 10); a.plot(xx, np.polyval(ch, xx), "-", color="r", lw=1)
    a.plot(*o["cross_px"], "+", color="r", ms=18, mew=2, label="crosshair centre (red lines)")
    a.plot(*o["hole_px"], "x", color="#ff7f0e", ms=14, mew=2, label="hole shadow centre")
    a.plot(xc, yc, "o", mfc="none", color="w", ms=12, mew=2, label="pupil centre (50 % edge)")
    a.set_xlim(xc - h, xc + h); a.set_ylim(yc + h, yc - h); a.set_xlabel("SHS camera x (px)"); a.set_ylabel("SHS camera y (px)")
cm = summ["cross_minus_hole_lenslets"]["mean"]; hm = summ["hole_minus_pupil_lenslets"]["mean"]
ax[0].legend(fontsize=8, loc="lower left")
LABEL = {"realigned_18nov": "18 Nov 2026 16:13, HeNe, after re-alignment (fibre, DM xy, sphere)", "lamp150_18nov": "18 Nov 2026 13:06, field lens in, SLS201 lamp, DM Fizeau flat", "hene_18nov": "18 Nov 2026, field lens in, HeNe, DM Fizeau flat", "lamp_18nov": "18 Nov 2026, field lens in, SLS201 lamp, DM Fizeau flat", "fl_hene": "17 Nov 2026 16:15, field lens in, HeNe, SHS before the move", "shs_moved": "17 Nov 2026 17:42, field lens in, HeNe, SHS moved (Z4 +7 nm)", "nofl_lamp_12nov": "12 Nov 2026, no field lens, SLS201 lamp"}.get(tag, tag)
ax[0].set_title(f"(a) SHS irradiance, {LABEL}\nwhite dots = band minima used for the lines", fontsize=10)
fig.suptitle(LABEL, fontsize=13, weight="bold")
ax[1].set_title(f"(b) zoom: crosshair - hole ({cm[0]:+.2f}, {cm[1]:+.2f}) lenslets; hole - pupil ({hm[0]:+.2f}, {hm[1]:+.2f})", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(OUT / f"crosshair_{tag}.png", dpi=95)
