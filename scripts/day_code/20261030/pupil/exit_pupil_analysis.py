"""Exit-pupil quality from exit_pupil.py: GC1350 view of the defocused beam (geometric shadow of the pupil) and the SHS
power-density map. Own analysis. Edge, centre and axes with the beam-edge ellipse of relay_align.lab.gc_pupil_viewer
(50 % points on 120 radial profiles); radial intensity profile (equivalent radius); edge width 80 % -> 20 % of the
inner level; apodisation = intensity at 0.9 R / centre; non-uniformity = rms of the intensity about its radial
profile inside 0.85 R (ripple, fringes, dust); hole shadow.
Usage (from relay_align/): python data/20261030/pupil/exit_pupil_analysis.py <exit_pupil_HHMMSS folder>
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

H = Path(__file__).resolve().parent; R = H.parents[2]; sys.path.insert(0, str(R))
from relay_align.lab.gc_pupil_viewer import analyse  # noqa: E402  (pure analysis function, no device)

D = Path(sys.argv[1]); PIX = 4.65e-3
img = np.load(D / "pupil_gc.npy").astype(float)
bg = np.median(np.r_[img[:30, :30].ravel(), img[:30, -30:].ravel(), img[-30:, :30].ravel(), img[-30:, -30:].ravel()])
r = analyse(img)
cx, cy = r["edge_centre"]; ax_, Vd = r["axes_px"], r["axis_dirs"]; deq = r["d_px"]
w = ndimage.uniform_filter(img - bg, 5)
Y, X = np.indices(img.shape); d = np.stack([X - cx, Y - cy], -1) @ Vd
rho = np.sqrt((d[..., 0] / (ax_[0] / 2)) ** 2 + (d[..., 1] / (ax_[1] / 2)) ** 2)           # 1 on the 50 % edge
edges = np.linspace(0, 1.3, 131); k = np.digitize(rho.ravel(), edges)
prof = np.bincount(k, w.ravel(), len(edges) + 1)[1:len(edges)] / np.maximum(np.bincount(k, None, len(edges) + 1)[1:len(edges)], 1)
rc = 0.5 * (edges[1:] + edges[:-1]); inner = np.median(prof[(rc > 0.3) & (rc < 0.6)])
pn = prof / inner
i80 = rc[np.where((rc > 0.6) & (pn < 0.8 * pn[(rc > 0.8) & (rc < 0.85)].mean()))[0][0]]
i20 = rc[np.where((rc > 0.6) & (pn < 0.2 * pn[(rc > 0.8) & (rc < 0.85)].mean()))[0][0]]
model = np.interp(rho, rc, prof); m_in = (rho < 0.85) & (rho > 0.2)
ripple = float(np.std((w - model)[m_in]) / inner)
touch = bool(((rho < 1.1) & ((X < 2) | (Y < 2) | (X > img.shape[1] - 3) | (Y > img.shape[0] - 3))).any())
out = {"gc": {"edge_centre_px": [float(cx), float(cy)], "axes_px": [float(v) for v in ax_],
              "axis_ratio": float(max(ax_) / min(ax_)), "major_axis_deg": float(np.degrees(np.arctan2(Vd[1, 0], Vd[0, 0])) % 180),
              "d_eq_mm": float(deq * PIX), "apodisation_I09_over_I0": float(np.interp(0.9, rc, pn) / pn[rc < 0.15].mean()),
              "edge_80_20_width_rel": float(i20 - i80), "edge_80_20_width_px": float((i20 - i80) * deq / 2),
              "ripple_rms_rel": ripple, "illum_minus_edge_px": (r["illum"] - r["edge_centre"]).tolist(),
              "hole_minus_edge_px": (r["hole"] - r["edge_centre"]).tolist(), "touches_border": touch}}
# SHS power-density map (optional)
HAS_SHS = (D / "shs_intensity.npy").exists()
if HAS_SHS:
  S = np.load(D / "shs_intensity.npy").astype(float); S = np.where(np.isfinite(S), S, 0)
  mk = S > 0.3 * np.percentile(S[S > 0], 95); yy, xx = np.nonzero(mk)
  scy, scx = np.average(yy, weights=S[mk]), np.average(xx, weights=S[mk]); rs = np.sqrt(mk.sum() / np.pi)
  YY, XX = np.indices(S.shape); rr = np.hypot(XX - scx, YY - scy) / rs
  sel = (rr > 0.2) & (rr < 0.95) & (S > 0); cp = np.polyfit(rr[sel] ** 2, S[sel], 2)
  C = np.cov(np.vstack([xx - scx, yy - scy]), aweights=S[mk]); ev = np.linalg.eigvalsh(C)
  out["shs"] = {"radius_lenslets": float(rs), "axis_ratio_moments": float(np.sqrt(ev[1] / ev[0])),
                "edge_over_centre_intensity_fit": float(np.polyval(cp, 1.0) / np.polyval(cp, 0.0)),
                "I09_over_centre_fit": float(np.polyval(cp, 0.81) / np.polyval(cp, 0.0))}
print(json.dumps(out, indent=1))
(D / "pupil_quality.json").write_text(json.dumps(out, indent=1))
fig, axs = plt.subplots(1, 3 if HAS_SHS else 2, figsize=(14 if HAS_SHS else 10, 4.4))
axs[0].imshow(np.sqrt(np.clip(w, 0, None)), cmap="magma"); axs[0].plot(*r["edge_pts"][::3].T, ".", ms=1.5, color="#2a78d6")
axs[0].plot(cx, cy, "+", color="#2a78d6", ms=12); axs[0].plot(*r["hole"], "x", color="#2ea043", ms=10)
axs[0].set_title(f"GC1350 at x = {json.loads((D / 'tilt.json').read_text())['pupil_view']['x_mm']:.0f} mm (sqrt stretch): 50 % edge, centre (+), hole (x)\naxes {ax_[0] * PIX:.2f} x {ax_[1] * PIX:.2f} mm, "
                 f"ratio {out['gc']['axis_ratio']:.3f}", fontsize=8); axs[0].axis("off")
axs[1].plot(rc, pn, color="#eb6834"); axs[1].axhline(1, color="#888", lw=.5); axs[1].set_xlabel("radius / 50 % edge radius")
axs[1].set_ylabel("intensity / level at 0.3-0.6"); axs[1].grid(alpha=.3)
axs[1].set_title(f"radial profile: I(0.9)/I(0) {out['gc']['apodisation_I09_over_I0']:.2f}, edge 80-20 % {out['gc']['edge_80_20_width_px']:.1f} px, "
                 f"ripple {100 * ripple:.1f} %", fontsize=8)
if HAS_SHS:
  im = axs[2].imshow(S, cmap="magma"); axs[2].set_title(f"SHS power-density map (lenslets), r {rs:.1f}, axis ratio {out['shs']['axis_ratio_moments']:.3f},\n"
                                                       f"edge / centre intensity (fit) {out['shs']['edge_over_centre_intensity_fit']:.2f}", fontsize=8)
  axs[2].axis("off"); plt.colorbar(im, ax=axs[2], fraction=0.046)
fig.tight_layout(); fig.savefig(D / "pupil_quality.png", dpi=105)

