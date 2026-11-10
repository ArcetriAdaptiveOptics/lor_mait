"""Reviewer check (9 Nov 2026, own code, stored data): radius of the 50 % edge against azimuth on far-from-focus images
of the 6 Nov lamp scan and on the SHS pupil frame, to see whether the beam outline is an ellipse or the lens shape
expected from the double pass through the mask (check F of check_20261109_fnumber.py). Writes
check_20261109_edge_azimuth_stdout.txt and .png next to this script."""
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[1]
LOG = []
def say(*a):
    LOG.append(" ".join(str(x) for x in a)); print(LOG[-1], flush=True)

def edge_r(img, cx, cy, r0, nang=72, smooth=5):
    sm = ndimage.uniform_filter(img, smooth)
    ang = np.radians(np.arange(0, 360, 360 / nang)); rr = np.arange(0.5 * r0, 1.5 * r0, 0.25); out = []
    for a in ang:
        acc = []
        for da in np.radians(np.linspace(-2, 2, 5)):
            p = ndimage.map_coordinates(sm, [cy + rr * np.sin(a + da), cx + rr * np.cos(a + da)], order=1)
            inner = np.median(p[(rr > 0.80 * r0) & (rr < 0.92 * r0)]); outer = np.median(p[rr > 1.3 * r0])
            half = 0.5 * (inner + outer)
            k = np.where((p[:-1] >= half) & (p[1:] < half) & (rr[:-1] > 0.88 * r0))[0]
            if k.size:
                i = k[0]; acc.append(rr[i] + (p[i] - half) / (p[i] - p[i + 1]) * 0.25)
        out.append(np.mean(acc) if acc else np.nan)
    return np.degrees(ang), np.array(out)

def harmonics(ang, r):
    ok = np.isfinite(r); a = np.radians(ang[ok]); y = r[ok] / np.mean(r[ok]) - 1
    # centre error -> 1st harmonic; ellipse -> 2nd; lens shape -> 4th (and higher even terms)
    A = np.column_stack([np.ones_like(a)] + [f(n * a) for n in (1, 2, 3, 4, 6) for f in (np.cos, np.sin)])
    c = np.linalg.lstsq(A, y, rcond=None)[0]
    amp = {n: float(np.hypot(c[1 + 2 * i], c[2 + 2 * i])) for i, n in enumerate((1, 2, 3, 4, 6))}
    res = y - A[:, :5] @ c[:5]            # after removing centre error and ellipse
    return amp, res, a

def predicted(V=20.2, H=22.8, L=1.93):
    a, b, c15 = H / 2, V / 2, np.cos(np.radians(15)); ph = np.radians(np.arange(0, 360, 5.0)); rad = []
    for p_ in ph:
        ux, uy = np.cos(p_) / c15, np.sin(p_); best = np.inf
        for s in (-L / 2, L / 2):
            A = (ux / a) ** 2 + (uy / b) ** 2; B = -2 * ux * s / a ** 2; C = (s / a) ** 2 - 1
            best = min(best, (-B + np.sqrt(B * B - 4 * A * C)) / (2 * A))
        rad.append(best)
    return np.degrees(ph), np.array(rad)

fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
ap, rp = predicted(); amp, res, a = harmonics(ap, rp)
say(f"predicted outline (mask 20.2 x 22.8, L 1.93): harmonics of r/mean - 1: " + ", ".join(f"n={n}: {100 * v:.2f} %" for n, v in amp.items())
    + f"; after removing n = 1, 2: rms {100 * np.std(res):.2f} %, min {100 * res.min():+.2f} %, max {100 * res.max():+.2f} %")
ax[0].plot(ap, 100 * res, "k-", lw=1, label="predicted lens shape (H along 0 deg)")
d = ROOT / "data/20261106/fnum/fn_scan_mask_sls201_130202"
rows = {round(r["x_mm"]): r for r in (json.loads(l) for l in (d / "scan.jsonl").read_text().splitlines() if l.strip())}
for xk, col in ((40, "#2a78d6"), (45, "#eb6834"), (50, "#1a9850")):
    r = rows[xk]; fn = f"x{r['x_mm']:07.3f}.fits"
    img = fits.getdata(d / fn).astype(float) - fits.getdata(d / "dark" / fn).astype(float)
    cx, cy = r["centroid_px"]; r0 = r["d_edge_mm"] / 2 / 4.65e-3
    ang, er = edge_r(img, cx, cy, r0); amp, res, a = harmonics(ang, er)
    say(f"GC1350 lamp x = {r['x_mm']:.2f} mm (R50 {r0:.0f} px): harmonics " + ", ".join(f"n={n}: {100 * v:.2f} %" for n, v in amp.items())
        + f"; after removing n = 1, 2: rms {100 * np.std(res):.2f} %, min {100 * res.min():+.2f} % at {np.degrees(a[np.argmin(res)]):.0f} deg, max {100 * res.max():+.2f} %")
    ax[0].plot(np.degrees(a), 100 * res, "o-", ms=3, lw=0.8, color=col, label=f"GC1350, lamp, x = {xk} mm")
ax[0].set_title("(a) cone-scan images: 50 % edge radius vs azimuth, centre error and ellipse removed", loc="left", fontsize=9)

def read_big(path):
    dt_ = {1: np.int8, 2: np.int16, 4: np.int32, 20: np.float32, 24: np.float64}
    with open(path, "rb") as f:
        nx, ny, key = np.fromfile(f, dtype="<i2", count=3); np.fromfile(f, dtype="<i4", count=1)
        dd = np.fromfile(f, dtype=np.dtype(dt_[int(key)]).newbyteorder("<"), count=int(nx) * int(ny))
    return dd.reshape(int(ny), int(nx)).astype(float)

ax[1].plot(ap, 100 * res * 0 , alpha=0)
ap, rp = predicted(); _, resp, _ = harmonics(ap, rp); ax[1].plot(ap, 100 * resp, "k-", lw=1, label="predicted lens shape")
for name, sub, col in (("lamp", "raw_130109", "#eb6834"), ("diode", "raw_165418", "#c0392b")):
    dd = ROOT / "data/20261106/pupil" / sub
    img = np.mean([read_big(f) for f in sorted(dd.glob("light_*.big"))], axis=0) - read_big(dd / "dark.big")
    pitch = 21.73; sm = ndimage.uniform_filter(img, int(round(pitch)))
    m = sm > 0.3 * np.percentile(sm, 99); yy, xx = np.nonzero(m); cx, cy = xx.mean(), yy.mean(); r0 = np.sqrt(m.sum() / np.pi)
    ang, er = edge_r(sm, cx, cy, r0, smooth=1); amp, res, a = harmonics(ang, er)
    say(f"SHS {name} (mean frame, smoothed over one lenslet; R {r0 / pitch:.2f} lenslets): harmonics " + ", ".join(f"n={n}: {100 * v:.2f} %" for n, v in amp.items())
        + f"; after removing n = 1, 2: rms {100 * np.std(res):.2f} %, min {100 * res.min():+.2f} % at {np.degrees(a[np.argmin(res)]):.0f} deg, max {100 * res.max():+.2f} %")
    ax[1].plot(np.degrees(a), 100 * res, "o-", ms=3, lw=0.8, color=col, label=f"SHS pupil image, {name}")
ax[1].set_title("(b) SHS pupil image: same quantity", loc="left", fontsize=9)
for a_ in ax:
    a_.set_xlabel("azimuth in the image [deg]"); a_.set_ylabel("edge radius / mean - 1 [%]"); a_.legend(frameon=False, fontsize=7); a_.grid(color="#e4e3dc", lw=0.6)
fig.tight_layout(); fig.savefig(OUT / "check_20261109_edge_azimuth.png", dpi=110)
(OUT / "check_20261109_edge_azimuth_stdout.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
