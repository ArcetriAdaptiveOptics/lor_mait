"""Radial light profile on the SHS raw frame (field 33): 19.3 mm mask (12:40) vs 23 mm retaining ring (15:04).
Is there a sharp edge (a stop) or a soft apodized fall-off? Image smoothed over one lenslet (= flux per lenslet),
median in annuli of 0.25 lenslet around the beam centre found by shs_fnumber_raw.py, normalised to the median between
3 and 8 lenslets from the centre (outside the central hole shadow). Background = median of the frame (dark
or ambient light). Usage: python shs_radial_profile.py "label=HHMMSS" ... (default: mask vs ring of 26 Oct). Also: fraction of the total flux outside the
50 % edge, and the radius enclosing 95 / 99 % of the flux. Writes shs_radial_profile.json / .png.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

D = Path(__file__).resolve().parent
import sys
RUNS = dict(a.split("=") for a in sys.argv[1:]) or {"19.3 mm mask": "124005", "23 mm ring": "150409"}   # label=stamp ...
TAG = "_" + "_".join(RUNS.values()) if len(sys.argv) > 1 else ""
res, prof = {}, {}
for name, st in RUNS.items():
    meta = json.loads((D / f"shs_fnumber_raw_{st}.json").read_text())
    st = st.replace("_reanalysed", "")
    pf = meta["per_frame"][0]; pitch = pf["pitch_px"]; cx, cy = pf["centre_px"]
    img = np.load(D / f"shs_raw_{st}" / "field33_0.npy").astype(float)
    bkg = np.median(img)                                                      # beam = small part of the sensor
    sm = ndimage.uniform_filter(img - bkg, size=int(round(pitch)))
    yy, xx = np.indices(sm.shape); r = np.hypot(xx - cx, yy - cy) / pitch          # lenslets
    edges = np.arange(0, 32, 0.25); rc = 0.5 * (edges[1:] + edges[:-1])
    idx = np.digitize(r.ravel(), edges) - 1; v = sm.ravel()
    med = np.array([np.median(v[idx == k]) if np.any(idx == k) else np.nan for k in range(len(rc))])
    norm = np.nanmedian(med[(rc > 3) & (rc < 8)]); med = med / norm
    r50 = pf["d_edge50"] / 2
    w = np.clip(img - bkg, 0, None); tot = w.sum(); rr = r.ravel(); ww = w.ravel(); order = np.argsort(rr)
    cum = np.cumsum(ww[order]) / tot
    r95, r99 = rr[order][np.searchsorted(cum, 0.95)], rr[order][np.searchsorted(cum, 0.99)]
    out50 = ww[rr > r50].sum() / tot
    # sharpness: radial distance over which the profile falls from 80 % to 20 % of its level at r50 - 2 lenslets
    lev = np.interp(r50 - 2, rc, med); sel = rc > r50 - 2
    r80 = rc[sel][np.argmax(med[sel] < 0.8 * lev)]; r20 = rc[sel][np.argmax(med[sel] < 0.2 * lev)]
    res[name] = {"r50_lenslets": r50, "level_at_r50-2": float(lev), "fall_80_to_20_lenslets": float(r20 - r80),
                 "flux_outside_r50": float(out50), "r95_flux": float(r95), "r99_flux": float(r99),
                 "F_from_r95 (f=50)": 50 / (2 * r95 * 0.075), "F_from_r50": 50 / (2 * r50 * 0.075)}
    prof[name] = (rc, med, r50)
    print(name, {k: round(v, 3) for k, v in res[name].items()})
(D / f"shs_radial_profile{TAG}.json").write_text(json.dumps(res, indent=1))

fig, ax = plt.subplots(figsize=(8, 4.2))
for (name, (rc, med, r50)), col in zip(prof.items(), ("#2a78d6", "#eb6834", "#1baf7a")):
    ax.plot(rc, med, color=col, lw=2, label=f"{name}: 50 % edge at r = {r50:.2f}")
    ax.axvline(r50, color=col, ls="--", lw=1)
if "19.3 mm mask" in prof:
    ax.axvline(prof["19.3 mm mask"][2] * 23 / 19.3, color="#6b6a63", ls=":", lw=1)
    ax.text(prof["19.3 mm mask"][2] * 23 / 19.3, 1.05, " 23 mm ring if it\n scaled like the mask", fontsize=7.5, color="#6b6a63", va="top")
ax.set_xlabel("radius on the SHS [lenslets]"); ax.set_ylabel("flux per lenslet (normalised, 3-8 lenslets = 1)")
ax.set_xlim(0, 30); ax.set_ylim(0, 1.15); ax.grid(color="#e4e3dc", lw=0.6); ax.legend(frameon=False, fontsize=8, loc="lower left")
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
ax.set_title("SHS raw frame: radial profile, " + " vs ".join(RUNS), loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(D / f"shs_radial_profile{TAG}.png", dpi=120)
