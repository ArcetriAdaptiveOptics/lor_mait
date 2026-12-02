"""Pupil-edge blur from the stored Fresnel fits of the cone scans (own analysis, 30 Oct 2026).
fresnel_fit.py fits, per image, a Gaussian blur sigma of the edge profile in the camera plane on top of the exact
Fresnel (Debye) diffraction of a hard-edged pupil. Two contributions add in quadrature:
- finite source / averaging: constant along the scan (geometric image of the source, independent of z);
- a soft or aberrated pupil edge (stop edge not sharp in the exit pupil): proportional to the beam radius, i.e. a
  constant fraction k of R_g.
Fit sigma^2 = s0^2 + (k R_g)^2 per scan -> k = pupil-edge blur (1 sigma) as a fraction of the pupil radius.
Usage (from relay_align/): python data/20261030/pupil/edge_blur_from_fresnel.py
"""
import json
from pathlib import Path
import numpy as np
F = Path(__file__).resolve().parents[2] / "20261027" / "fresnel"
for f in sorted(F.glob("fresnel_fit_*.json")):
    d = json.loads(f.read_text()); band = next(iter(d["bands"])); b = d["bands"][band]
    R = np.array(b["Rg_mm"]); s = np.array(b["blur_sigma_um"]) / 1e3
    A = np.column_stack([np.ones_like(R), R ** 2]); c, *_ = np.linalg.lstsq(A, s ** 2, rcond=None)
    s0 = np.sqrt(max(c[0], 0)); k = np.sqrt(max(c[1], 0))
    med_ratio = np.median(s / R)
    print(f"{d['scan']:38s} {band:30s} R_g {R.min():.2f}-{R.max():.2f} mm | blur {s.min()*1e3:5.1f}-{s.max()*1e3:5.1f} um | "
          f"fit s0 {s0*1e3:5.1f} um, k {100*k:5.2f} % of R | median sigma/R {100*med_ratio:5.2f} % | corr(sigma,R) {np.corrcoef(s, R)[0,1]:+.2f}")
