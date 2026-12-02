"""Spot shape on camera 1 from the image moments: major/minor size (2-sigma and FWHM-equivalent), orientation.
Compares step 0 (22 Oct, flat mirror, v1 alignment), step 1 (23 Oct, after the moves) step 1b (fiber refocused) and step 1c (REF fiber)."""
import json
from pathlib import Path
import numpy as np
from scipy import ndimage
L = Path(__file__).resolve().parents[1]
runs = {"step 0 (22 Oct 13:15)": L / "20261022" / "20261022_131544_step0", "step 1 (23 Oct 13:25)": L / "20261023" / "20261023_132459_step1",
        "step 1b (23 Oct 14:33, fiber refocused)": L / "20261023" / "20261023_143345_step1",
        "step 1c REF fiber (23 Oct 15:33)": L / "20261023" / "20261023_153306_step1"}
out = {}
for k, d in runs.items():
    crop = ndimage.median_filter(np.load(d / "cam1_spot_crop.npy").astype(float), 3)
    s = json.loads((d / "summary.json").read_text())["cam1"]
    bkg = np.median(np.r_[crop[:8].ravel(), crop[-8:].ravel(), crop[:, :8].ravel(), crop[:, -8:].ravel()])
    w = np.clip(crop - bkg, 0, None); w[w < 0.05 * w.max()] = 0
    yy, xx = np.indices(w.shape); t = w.sum(); cx, cy = (w * xx).sum() / t, (w * yy).sum() / t
    cov = np.array([[(w * (xx - cx) ** 2).sum(), (w * (xx - cx) * (yy - cy)).sum()],
                    [(w * (xx - cx) * (yy - cy)).sum(), (w * (yy - cy) ** 2).sum()]]) / t
    ev, evec = np.linalg.eigh(cov); sig = np.sqrt(ev) * s["pixel_um"]
    ang = np.degrees(np.arctan2(evec[0, 1], evec[1, 1]))       # major axis angle from the image vertical (y down)
    out[k] = {"sigma_major_um": float(sig[1]), "sigma_minor_um": float(sig[0]), "fwhm_major_um": float(2.355 * sig[1]),
              "fwhm_minor_um": float(2.355 * sig[0]), "elongation": float(sig[1] / sig[0]), "major_axis_deg_from_vertical": float(ang),
              "exposure_us": s["exposure_us"], "centre_px": [s["x_px"], s["y_px"]]}
    print(k, {a: round(b, 2) if isinstance(b, float) else b for a, b in out[k].items()})
(L / "20261023" / "spot_shape.json").write_text(json.dumps(out, indent=1))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, axs = plt.subplots(1, len(runs), figsize=(4.5 * len(runs), 4.4))
for ax, (k, d) in zip(axs, runs.items()):
    s = json.loads((d / "summary.json").read_text())["cam1"]; x0, y0 = s["crop_origin_px"]
    crop = np.load(d / "cam1_spot_crop.npy").astype(float); n = crop.shape[0]
    ax.imshow(crop, cmap="inferno", extent=[x0, x0 + n, y0 + n, y0])
    ax.plot(2239.1, 2395.6, "+", color="#00e5ff", ms=14, mew=1.5)
    o = out[k]
    ax.set_title(f"{k}\nFWHM {o['fwhm_major_um']:.0f} x {o['fwhm_minor_um']:.0f} um, axis {o['major_axis_deg_from_vertical']:.0f} deg from vertical",
                 fontsize=8, loc="left")
    ax.set_xlabel("x [px]"); ax.set_ylabel("y [px]")
fig.suptitle("camera 1 (intermediate focus): spot before / after the moves; cyan = step-0 spot position", fontsize=9)
fig.tight_layout(); fig.savefig(L / "20261023" / "spot_shape.png", dpi=110)
