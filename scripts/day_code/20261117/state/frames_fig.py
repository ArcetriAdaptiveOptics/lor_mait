# -*- coding: utf-8 -*-
"""Camera and SHS frames of the field-lens state check (17 Nov 2026, log 20261117 §1).

(a) Alvium, mean of 20 frames minus the shutter dark, wheel 6, 183 us (alvium_mean_170717.fits), 120 x 120 px crop
    with today's centroid and the earlier reference positions.
(b)-(d) GC1350 at stage 0, 12 (best focus) and 50 mm (fn_scan_fullFL_170856, raw light minus the shutter dark),
    fields of view 1.2 / 0.3 / 2.6 mm centred on the beam, exposure in the title.
(e) SHS raw frame of the morning routine reference (20261117_161243_morning/frame_876.big minus dark.big), HeNe,
    wheel 1, 1.3 ms, DM on the Fizeau flat, full sensor; (f) a 1.5 mm crop at the pupil centre with the lenslet spots.
Output: frames_fig.png next to this script.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame  # noqa: E402

fig, ax = plt.subplots(2, 3, figsize=(16, 10.5))
al = fits.getdata(OUT / "alvium_mean_170717.fits").astype(float); r = json.load(open(OUT / "alvium_pos_170717.json"))
cx, cy = r["centroid_px"]; H = 25; X0, Y0 = int(cx) - H, int(cy) - H
a = ax[0, 0]; a.imshow(np.sqrt(al[Y0:Y0 + 2 * H, X0:X0 + 2 * H].clip(0)), cmap="gray", extent=[X0 - .5, X0 + 2 * H - .5, Y0 + 2 * H - .5, Y0 - .5])
a.plot(cx, cy, "+", color="#e67e22", ms=16, mew=2, label=f"17 Nov ({cx:.1f}, {cy:.1f})")
a.plot(2172, 2371, "x", color="#1f6fb5", ms=12, mew=2, label="9 Nov, no field lens (2172, 2371)")
a.plot(2168.4, 2358.9, "x", color="#2ca02c", ms=12, mew=2, label="HeNe crosshair 3 Nov (2168.4, 2358.9)")
a.legend(fontsize=8, loc="lower right"); a.set_xlabel("sensor x (px, 2.74 µm)"); a.set_ylabel("sensor y (px)")
a.set_title("(a) Alvium (intermediate focus), 20 frames, wheel 6, 183 µs\n(square-root grey scale, 50 x 50 px)", fontsize=10)
scan = OUT / "fn_scan_fullFL_170856"
for a, name in zip(ax[0, 1:].tolist() + [ax[1, 0]], ("x000.050", "x012.000", "x049.950")):
    f = scan / f"{name}.fits"; h = fits.getheader(f)
    img = fits.getdata(f).astype(float) - fits.getdata(scan / "dark" / f.name).astype(float)
    y, x = np.unravel_index(np.argmax(np.where(img > 0.3 * img.max(), img, 0) * 1.0), img.shape)
    w = img.clip(0); Y, X = np.indices(w.shape); m = w > 0.05 * w.max(); x = (w * X)[m].sum() / w[m].sum(); y = (w * Y)[m].sum() / w[m].sum()
    fov = {"x000.050": 0.6, "x012.000": 0.15, "x049.950": 1.3}[name]; hw = int(fov / 4.65e-3); xi, yi = int(x), int(y)
    sub = img[max(0, yi - hw):yi + hw, max(0, xi - hw):xi + hw]
    a.imshow(sub, cmap="gray", vmin=0, vmax=sub.max(), extent=[-fov, fov, fov, -fov])
    a.set_xlabel("mm from the beam centre (sensor x)"); a.set_ylabel("mm (sensor y)")
    a.set_title(f"GC1350 at stage {h['STAGEPOS']:.1f} mm, {h['EXPUS'] / 1000:.1f} ms; beam at ({x:.0f}, {y:.0f}) px",
                fontsize=10)
ax[0, 1].set_title("(b) " + ax[0, 1].get_title(), fontsize=10); ax[0, 2].set_title("(c) " + ax[0, 2].get_title() + "\nbest focus", fontsize=10)
ax[1, 0].set_title("(d) " + ax[1, 0].get_title(), fontsize=10)
run = ROOT / "data/20261117/20261117_161243_morning"
shs = read_frame(run / "frame_876.big") - read_frame(run / "dark.big")
S = 75.0 / 21.728 / 1000                                                      # mm per SHS camera pixel
a = ax[1, 1]; a.imshow(shs, cmap="gray", vmin=0, vmax=np.percentile(shs, 99.9), extent=[0, shs.shape[1] * S, shs.shape[0] * S, 0])
a.set_xlabel("mm on the lenslets"); a.set_ylabel("mm"); a.set_title("(e) SHS raw frame, reference of the morning routine\n(HeNe, wheel 1, 1.3 ms, DM Fizeau flat; dark subtracted)", fontsize=10)
yy, xx = np.nonzero(shs > 0.3 * np.percentile(shs, 99.9)); yc, xc = int(np.median(yy)), int(np.median(xx)); c = int(0.75 / S)
a = ax[1, 2]; sub = shs[yc - c:yc + c, xc - c:xc + c]
a.imshow(sub, cmap="gray", vmin=0, vmax=sub.max(), extent=[-0.75, 0.75, 0.75, -0.75])
a.set_xlabel("mm from the pupil centre"); a.set_ylabel("mm"); a.set_title("(f) SHS, 1.5 mm crop at the pupil centre: lenslet spots (75 µm pitch)", fontsize=10)
fig.suptitle("17 Nov 2026, field lens mounted, HeNe: frames of the three sensors", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(OUT / "frames_fig.png", dpi=95)
