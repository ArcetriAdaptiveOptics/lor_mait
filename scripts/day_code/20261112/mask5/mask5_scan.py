# -*- coding: utf-8 -*-
"""5-hole mask (12 Nov 2026): beam separations on the GC1350 against the stage position, and on the SHS.

usage: python mask5_scan.py GC_RUN_DIR SHS_RUN_DIR [SHS_RUN_DIR ...]

GC1350 (4.65 um pixels): each light FITS minus its shutter dark; the four beams are the four largest regions of the
smoothed image above 15 % of its maximum; centroid of the dark-subtracted counts within each region (grown by 6 px).
Beams named by their place on the sensor: T(op), B(ottom), L(eft), R(ight); opposite pairs T-B and L-R (each pair =
two DM holes on opposite sides of the centre). Separation s(x) of each pair fitted by s = a (x - x0): a = separation
per mm of stage travel (dimensionless), x0 = where the pair meets (the focus of that pair).
SHS (lenslet plane, 75 um lenslets = 21.728 px, C-64): the lenslet spots of each beam are merged by a 15 px Gaussian
smoothing; centroid of the dark-subtracted counts of each group; opposite-pair separations in mm on the lenslets.
Check independent of the hole distances: if the SHS F/# scale is right (F = 50 mm / D on the SHS, C-04), then
a = s_SHS / 50 mm for the same pair.
Output: mask5_scan.json / .out / .png next to this script.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402
from scipy import ndimage  # noqa: E402

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame  # noqa: E402

GC_UM, SHS_UM = 4.65, 75.0 / 21.728


def four_beams(img, sigma, frac=0.15, grow=6):
    sm = ndimage.gaussian_filter(img, sigma)
    m = sm > frac * sm.max()
    lab, n = ndimage.label(m)
    if n < 4:
        return None
    sz = ndimage.sum(m, lab, range(1, n + 1)); keep = np.argsort(sz)[::-1][:4] + 1
    if sz[keep[-1] - 1] < 0.1 * sz[keep[0] - 1]:
        return None
    w = np.clip(img, 0, None); cen = []
    for k in keep:
        reg = ndimage.binary_dilation(lab == k, iterations=grow)
        Y, X = np.nonzero(reg); ww = w[Y, X]
        cen.append(((ww * X).sum() / ww.sum(), (ww * Y).sum() / ww.sum(), ww.sum()))
    cen = np.array(cen); c0 = cen[:, :2].mean(0)
    ang = np.degrees(np.arctan2(-(cen[:, 1] - c0[1]), cen[:, 0] - c0[0]))   # image y down -> up positive
    name = {}
    for a, c in zip(ang, cen):
        k = "R" if -45 <= a < 45 else "T" if 45 <= a < 135 else "B" if -135 <= a < -45 else "L"
        name[k] = c
    return name if len(name) == 4 else None


def sep(b, p, q, um):
    return float(np.hypot(*(b[p][:2] - b[q][:2])) * um)


def linfit(x, y):
    A = np.column_stack([x, np.ones_like(x)]); c, rss = np.linalg.lstsq(A, y, rcond=None)[:2]
    r = y - A @ c; s2 = (r @ r) / (len(x) - 2); cov = s2 * np.linalg.inv(A.T @ A)
    a, b = c; x0 = -b / a
    gx = np.array([b / a ** 2, -1 / a]); sx0 = np.sqrt(gx @ cov @ gx)
    return dict(a=float(a), sa=float(np.sqrt(cov[0, 0])), x0=float(x0), sx0=float(sx0), rms=float(np.sqrt(s2)), res=r.tolist())


gc_run = Path(sys.argv[1]); shs_runs = [Path(a) for a in sys.argv[2:]]
L, res = [], {"gc_run": str(gc_run), "shs_runs": [str(s) for s in shs_runs]}
rows = []
for f in sorted(gc_run.glob("x*.fits")):
    img = fits.getdata(f).astype(float) - fits.getdata(f.parent / "dark" / f.name).astype(float)
    x = fits.getheader(f)["STAGEPOS"]
    b = four_beams(img, 2.0)
    if b is None:
        L.append(f"GC x {x:7.3f} mm: four separate beams not found, skipped"); continue
    rows.append(dict(x=x, **{k: [float(v[0] * GC_UM), float(v[1] * GC_UM)] for k, v in b.items()},
                     TB=sep(b, "T", "B", GC_UM), LR=sep(b, "L", "R", GC_UM)))
x = np.array([r["x"] for r in rows])
fits_ = {p: linfit(x, np.array([r[p] for r in rows]) / 1000) for p in ("TB", "LR")}   # mm per mm
for p, q in fits_.items():
    L.append(f"GC pair {p}: separation per mm of stage a = {q['a']:.5f} ± {q['sa']:.5f} (SE), meets at x0 = "
             f"{q['x0']:.2f} ± {q['sx0']:.2f} mm, residual rms {q['rms'] * 1000:.2f} um, N {len(x)}")
L.append(f"GC ratio a_TB / a_LR = {fits_['TB']['a'] / fits_['LR']['a']:.4f}")
res.update(gc_rows=rows, gc_fit=fits_)

shs = []
for run in shs_runs:
    dark = read_frame(run / "dark.big")
    for f in sorted(run.glob("frame_*.big")):
        b = four_beams(read_frame(f) - dark, 15.0, frac=0.1, grow=10)
        if b is None:
            L.append(f"SHS {run.name}/{f.name}: four groups not found"); continue
        shs.append(dict(run=run.name, file=f.name, **{k: [float(v[0] * SHS_UM), float(v[1] * SHS_UM)] for k, v in b.items()},
                        TB=sep(b, "T", "B", SHS_UM), LR=sep(b, "L", "R", SHS_UM)))
for p in ("TB", "LR"):
    v = np.array([s[p] for s in shs]) / 1000
    for run in shs_runs:
        vr = np.array([s[p] for s in shs if s["run"] == run.name]) / 1000
        L.append(f"SHS pair {p} ({run.name}): {vr.mean():.4f} ± {vr.std(ddof=1) / np.sqrt(len(vr)):.4f} mm (SE, N {len(vr)})")
    a50 = v.mean() / 50.0
    L.append(f"SHS pair {p}: all frames {v.mean():.4f} mm -> s_SHS / 50 mm = {a50:.5f}; GC a / (s_SHS / 50 mm) = "
             f"{fits_[p]['a'] / a50:.4f}" if p in fits_ else "")
res["shs"] = shs
(OUT / "mask5_scan.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
json.dump(res, open(OUT / "mask5_scan.json", "w"), indent=1)

fig, axs = plt.subplots(1, 4, figsize=(19, 4.8))
a = axs[0]
for k, c in zip("TBLR", ("#1f6fb5", "#e67e22", "#2ca02c", "#9467bd")):
    P = np.array([r[k] for r in rows]) / 1000
    a.plot(P[:, 0], P[:, 1], "o-", color=c, ms=4, label=k)
a.invert_yaxis(); a.set_aspect("equal"); a.set_xlabel("sensor x (mm)"); a.set_ylabel("sensor y (mm)")
a.set_title("(a) GC1350: beam centroids along the scan", fontsize=10); a.legend(fontsize=8)
a = axs[1]
for p, c in (("TB", "#1f6fb5"), ("LR", "#2ca02c")):
    y = np.array([r[p] for r in rows]) / 1000; q = fits_[p]
    a.plot(x, y, "o", color=c, label=f"{p}: {q['a']:.5f} per mm, meets at {q['x0']:.1f} mm")
    xx = np.linspace(min(q["x0"], x.min()), x.max(), 50); a.plot(xx, q["a"] * (xx - q["x0"]), "-", color=c, lw=1)
a.set_xlabel("stage position (mm)"); a.set_ylabel("separation of the pair (mm)"); a.grid(alpha=0.3); a.legend(fontsize=8)
a.set_title("(b) GC1350: separation of opposite beams, straight-line fits", fontsize=10)
a = axs[2]
for p, c in (("TB", "#1f6fb5"), ("LR", "#2ca02c")):
    a.plot(x, np.array(fits_[p]["res"]) * 1000, "o-", color=c, label=f"{p}: rms {fits_[p]['rms'] * 1000:.2f} µm")
a.axhline(0, color="k", lw=0.8); a.set_xlabel("stage position (mm)"); a.set_ylabel("residual (µm)"); a.grid(alpha=0.3)
a.legend(fontsize=8); a.set_title("(c) GC1350: distance of the points from the lines", fontsize=10)
a = axs[3]
if shs:
    f0 = shs_runs[0]; img = read_frame(f0 / "frame_000.big") - read_frame(f0 / "dark.big")
    a.imshow(img, cmap="gray", vmin=0, vmax=np.percentile(img, 99.995),
             extent=[0, img.shape[1] * SHS_UM / 1000, img.shape[0] * SHS_UM / 1000, 0])
    s = shs[0]
    for k in "TBLR":
        a.plot(s[k][0] / 1000, s[k][1] / 1000, "+", color="#e67e22", ms=12, mew=2)
    tb = np.mean([q["TB"] for q in shs]) / 1000; lr = np.mean([q["LR"] for q in shs]) / 1000
    a.set_title(f"(d) SHS lenslet plane: T-B {tb:.3f} mm, L-R {lr:.3f} mm", fontsize=10)
    a.set_xlabel("mm on the lenslets"); a.set_ylabel("mm")
    xs = [s[k][0] / 1000 for k in "TBLR"]; ys = [s[k][1] / 1000 for k in "TBLR"]
    a.set_xlim(min(xs) - 0.6, max(xs) + 0.6); a.set_ylim(max(ys) + 0.6, min(ys) - 0.6)
fig.suptitle("5-hole mask on the DM: four beams on the output camera (GC1350 on the stage) and on the SHS", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(OUT / "mask5_scan.png", dpi=110)
