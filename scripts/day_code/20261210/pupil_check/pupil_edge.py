"""10 Dec 2026, Dummy LOR REF WFS: is the pupil centre of pupil_viewer.py right? (user remark 12:52: spots outside the
dashed circle). On frame_end.fits of 20261210_124754_pupil_viewer (Mono8, 74.7 us, whole sensor, PSM 5 V 5 V, after the
mechanical centring): spots and lattice (lor_mait.dummy_wfs.shs), then three centres: flux-weighted (the viewer),
unweighted mean of the spot positions, and the geometric centre of the outline (fit of a circle to the outermost spot of
each row and column of the lattice); flux vs distance from the centre (is the illumination flat or Gaussian?).
Writes pupil_edge.json and pupil_edge.png here."""
import json, sys
from pathlib import Path
import numpy as np
from astropy.io import fits
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs.shs import analyse
img = fits.getdata(ROOT / "data/20261210/20261210_124754_pupil_viewer/frame_end.fits").astype(float)
r = analyse(img, 255.0)
sp, ij, A, x0 = r["spots"], r["ij"], r["A"], None
xy, fl = sp[:, :2], sp[:, 2]
c_flux = (fl[:, None] * xy).sum(0) / fl.sum()
c_mean = xy.mean(0)
# outline: outermost spot per lattice row and column
edge = []
for k in (0, 1):
    for v in np.unique(ij[:, k]):
        m = ij[:, k] == v
        o = ij[m, 1 - k]
        edge += [xy[m][np.argmin(o)], xy[m][np.argmax(o)]]
edge = np.unique(np.array(edge), axis=0)
M = np.column_stack([2 * edge, np.ones(len(edge))])
sol, *_ = np.linalg.lstsq(M, (edge ** 2).sum(1), rcond=None)
c_geo = sol[:2]; R = float(np.sqrt(sol[2] + (c_geo ** 2).sum()))
P = r["pitch_px"]
d = np.hypot(*(xy - c_geo).T) / P
res = {"n_spots": int(len(xy)), "n_lit_10pct": r["n_lit"], "pitch_px": P,
       "centre_flux_px": c_flux.tolist(), "centre_mean_px": c_mean.tolist(), "centre_geometric_px": c_geo.tolist(),
       "flux_minus_geometric_lenslet": ((c_flux - c_geo) / P).tolist(), "mean_minus_geometric_lenslet": ((c_mean - c_geo) / P).tolist(),
       "outline_radius_lenslet": R / P, "viewer_circle_radius_lenslet": float(np.sqrt(r["n_lit"] / np.pi)),
       "outline_rms_px": float(np.std(np.hypot(*(edge - c_geo).T) - R)), "n_edge": int(len(edge)),
       "flux_rel_by_radius": {f"{a}-{a+1}": float(np.median(fl[(d >= a) & (d < a + 1)]) / np.median(fl[d < 1.5]))
                              for a in range(0, 8) if ((d >= a) & (d < a + 1)).any()}}
print(json.dumps(res, indent=1))
json.dump(res, open(OUT / "pupil_edge.json", "w"), indent=1)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(13, 6))
sc = ax[0].scatter(xy[:, 0], xy[:, 1], c=fl / fl.max(), s=25, cmap="viridis"); plt.colorbar(sc, ax=ax[0], label="spot flux / max")
th = np.linspace(0, 2 * np.pi, 300)
ax[0].plot(c_geo[0] + R * np.cos(th), c_geo[1] + R * np.sin(th), "r-", label=f"outline fit, radius {R / P:.2f} lenslet")
rv = np.sqrt(r["n_lit"] / np.pi) * P
ax[0].plot(c_flux[0] + rv * np.cos(th), c_flux[1] + rv * np.sin(th), "g--", label=f"viewer circle ({rv / P:.2f} lenslet)")
for c, m, lab in ((c_flux, "go", "flux-weighted (viewer)"), (c_mean, "bs", "mean of spots"), (c_geo, "r+", "outline centre")):
    ax[0].plot(*c, m, ms=10, label=lab)
ax[0].plot(2256, 2256, "kx", ms=12, label="sensor centre"); ax[0].invert_yaxis(); ax[0].set_aspect("equal"); ax[0].legend(fontsize=8)
ax[0].set_title("spots and pupil centres", fontsize=10); ax[0].set_xlabel("camera x (px)"); ax[0].set_ylabel("camera y (px)")
ax[1].plot(d, fl / fl.max(), ".", ms=5); ax[1].set_xlabel("distance from the outline centre (lenslet)"); ax[1].set_ylabel("spot flux / max")
ax[1].set_title("illumination across the pupil", fontsize=10); ax[1].grid(alpha=0.3)
fig.suptitle("Dummy LOR, 10 Dec 2026 12:50, HeNe, PSM 5 V 5 V, after the mechanical centring: REF WFS pupil", fontsize=11)
fig.tight_layout(); fig.savefig(OUT / "pupil_edge.png", dpi=100)
