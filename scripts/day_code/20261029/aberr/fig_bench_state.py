"""Bench state at the end of 29 Oct (for the Monday report) and the DM stroke that removing the holed-flat (45 deg) mount
stress would save. Run from relay_align/: python data/20261029/aberr/fig_bench_state.py
-> fig_bench_state_1850.png, fig_stroke_gain_45deg.png, stroke_gain_45deg.json. Own computation (see log section 14)."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from aberr_bench import zern  # noqa: E402

M = H / "measure_184814"; res = json.loads((M / "result.json").read_text())["results"]
LAB = {"fizeau": "membrane flat (Fizeau)", "shs": "SHS flat (C_shs)", "gc": "GC sharpness (C_gc)"}


def crop(im, h):
    im = im - np.median(im); py, px = np.unravel_index(np.argmax(im), im.shape)
    return im[max(py - h, 0):py + h + 1, max(px - h, 0):px + h + 1]


def clean(w):
    ok = np.isfinite(w); yy, xx = np.nonzero(ok); cy, cx = yy.mean(), xx.mean(); r0 = np.sqrt(ok.sum() / np.pi) + 0.5
    rho = np.hypot(xx - cx, yy - cy) / r0; th = np.arctan2(yy - cy, xx - cx)
    A = np.column_stack([zern(j, rho, th) for j in range(1, 5)]); c, *_ = np.linalg.lstsq(A, w[ok], rcond=None)
    out = np.full(w.shape, np.nan); out[ok] = w[ok] - A @ c; return out


# ---- figure 1: bench state, 3 DM commands x (Alvium PSF, GC PSF, SHS map)
fig, ax = plt.subplots(3, 3, figsize=(10.5, 10.5))
for j, lab in enumerate(["fizeau", "shs", "gc"]):
    r = res[lab]
    for i, (cam, h) in enumerate((("alv", 12), ("gc", 18))):
        c = crop(np.load(M / f"psf_{cam}_{lab}.npy"), h)
        ax[i, j].imshow(np.log10(np.clip(c / c.max(), 1e-3, 1)), cmap="magma", vmin=-3, vmax=0)
        ax[i, j].set_title(f"{'Alvium, first focus' if cam == 'alv' else 'GC1350, output focus'}\n{LAB[lab]}: SR {r[cam]['SR']:.2f}",
                           fontsize=8); ax[i, j].axis("off")
    w = clean(np.load(M / f"wf_{lab}.npy")); v = 180
    im = ax[2, j].imshow(w, cmap="RdBu_r", vmin=-v, vmax=v); ax[2, j].axis("off")
    z = r["shs"]["zernike_nm"]
    ax[2, j].set_title(f"SHS WF, PTT+focus removed: {r['shs']['rms_pttf_nm']:.0f} nm\nZ5 {z['Z5']:+.0f}  Z6 {z['Z6']:+.0f}  "
                       f"Z7 {z['Z7']:+.0f}  Z8 {z['Z8']:+.0f} nm", fontsize=8)
fig.colorbar(im, ax=ax[2, :], fraction=0.02, label="nm")
fig.suptitle("LAS bench, 29 Oct 2026 18:48-18:50 CET: DM BAX699 commands vs the three sensors\n"
             "(HeNe 632.8 nm; each camera at its best DM focus; SR = own pixel-integrated Airy model; log PSF, 3 decades)",
             fontsize=9)
fig.savefig(H / "fig_bench_state_1850.png", dpi=105, bbox_inches="tight"); plt.close(fig)

# ---- figure 2 / table: what the holed-flat (45 deg) mount stress costs in DM stroke
# SHS Zernikes with the DM on the membrane flat (no DM correction): own fits, nm WF RMS
mon = np.genfromtxt(H / "monitor_170029/zernikes.csv", delimiter=",", names=True, dtype=None, encoding="utf-8")
sel = (mon["time"] >= "17:03:00") & (mon["time"] <= "17:05:30") & (mon["rms_pttf_nm"] < 300)
rest = {k: float(np.mean(mon[k][sel])) for k in ("Z5", "Z6", "Z7", "Z8", "Z9", "Z10", "Z11")}
fixed = {k: res["fizeau"]["shs"]["zernike_nm"][k] for k in rest}
ks = list(rest)
lo = lambda d: float(np.sqrt(sum(d[k] ** 2 for k in ks)))      # noqa: E731
stress = {k: fixed[k] - rest[k] for k in ks}
out = {"holed_flat_fixed_1848_nm": fixed, "holed_flat_resting_1703_nm": rest, "difference_stress_nm": stress,
       "rms_Z5_Z11_fixed_nm": lo(fixed), "rms_Z5_Z11_resting_nm": lo(rest), "rms_Z5_Z11_stress_nm": lo(stress),
       "dm_surface_rms_needed_fixed_nm": lo(fixed) / 2, "dm_surface_rms_needed_resting_nm": lo(rest) / 2,
       "note": "DM surface = WF / 2 (reflection, ~normal incidence); low orders Z5-Z11 only, focus excluded (target "
               "placement), noise of the SHS fit ~3-8 nm per term. Holed flat resting = 17:03-17:05:30 monitor mean "
               "(sphere already on the teflon screw); fixed = 18:48 measure_184814."}
(H / "stroke_gain_45deg.json").write_text(json.dumps(out, indent=1))
fig, axx = plt.subplots(figsize=(8, 3.6)); x = np.arange(len(ks)); w_ = 0.27
axx.bar(x - w_, [fixed[k] for k in ks], w_, label=f"holed flat fixed (18:48): {lo(fixed):.0f} nm")
axx.bar(x, [rest[k] for k in ks], w_, label=f"holed flat resting (17:03-17:05): {lo(rest):.0f} nm")
axx.bar(x + w_, [stress[k] for k in ks], w_, label=f"difference = mount stress: {lo(stress):.0f} nm")
axx.axhline(0, color="k", lw=0.5); axx.set_xticks(x); axx.set_xticklabels(ks); axx.set_ylabel("nm RMS WF (SHS)")
axx.legend(fontsize=7)
axx.set_title("Relay aberration with the DM on the membrane flat: holed flat (45 deg) fixed vs resting (own fit, Z5-Z11)", fontsize=8)
fig.tight_layout(); fig.savefig(H / "fig_stroke_gain_45deg.png", dpi=110); plt.close(fig)
print(json.dumps({k: (round(v, 1) if isinstance(v, float) else v) for k, v in out.items() if k.startswith(("rms", "dm"))}, indent=1))
