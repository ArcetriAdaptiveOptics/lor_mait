"""Figures of the 29 Oct aberration / stroke work (log section 5-7). Run from relay_align/:
python data/20261029/aberr/figures.py  -> data/20261029/aberr/fig_*.png"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits

H = Path(__file__).resolve().parent; R = H.parents[2]; sys.path.insert(0, str(H))
from aberr_bench import fit_zernikes, zern  # noqa: E402

LAB = {"fizeau": "membrane flat (Fizeau)", "shs": "SHS flat (C_shs)", "alv": "Alvium sharpness (C_alv)",
       "gc": "GC sharpness (C_gc)"}


def crop(im, h):
    py, px = np.unravel_index(np.argmax(im), im.shape)
    return im[max(py - h, 0):py + h + 1, max(px - h, 0):px + h + 1]


def psf_row(axes, folder, cam, labels, h, res):
    for ax, lab in zip(axes, labels):
        im = np.load(H / folder / f"psf_{cam}_{lab}.npy"); c = crop(im - np.median(im), h)
        ax.imshow(np.log10(np.clip(c / c.max(), 1e-3, 1)), cmap="magma", vmin=-3, vmax=0)
        r = res["results"][lab][cam]
        ax.set_title(f"{LAB[lab]}\nSR {r['SR']:.2f} +- {r['SR_std']:.2f}", fontsize=8); ax.set_xticks([]); ax.set_yticks([])


# 1. PSF gallery: GC (16:30 / 16:36, more flux, OD3) and Alvium (16:12, before saturation)
r1 = json.loads((H / "measure_163000/result.json").read_text()); r2 = json.loads((H / "measure_163606/result.json").read_text())
r0 = json.loads((H / "measure_161146/result.json").read_text())
fig, ax = plt.subplots(2, 4, figsize=(11, 6))
psf_row(ax[0, :3], "measure_163000", "gc", ["fizeau", "shs", "alv"], 18, r1)
psf_row(ax[0, 3:], "measure_163606", "gc", ["gc"], 18, r2)
psf_row(ax[1, :3], "measure_161146", "alv", ["fizeau", "shs", "alv"], 12, r0)
ax[1, 3].axis("off")
ax[1, 3].text(0, 0.5, "log10 PSF, 3 decades\ntop: GC1350 at the output focus\n(4.65 um px, +-18 px)\n"
              "bottom: Alvium at the first focus\n(2.74 um px, +-12 px, 16:12)\neach at its best DM focus (KL4 scan)",
              fontsize=8, va="center")
fig.suptitle("29 Oct: PSF for each DM command (SR = peak fraction / pixel-integrated Airy, own model)", fontsize=10)
fig.tight_layout(); fig.savefig(H / "fig_psf_gallery.png", dpi=110); plt.close(fig)

# 2. SHS wavefront maps, PTT + focus removed (own fit)
def clean(w):
    ok = np.isfinite(w); yy, xx = np.nonzero(ok); cy, cx = yy.mean(), xx.mean(); r0_ = np.sqrt(ok.sum() / np.pi) + 0.5
    rho = np.hypot(xx - cx, yy - cy) / r0_; th = np.arctan2(yy - cy, xx - cx)
    A = np.column_stack([zern(j, rho, th) for j in range(1, 5)]); c, *_ = np.linalg.lstsq(A, w[ok], rcond=None)
    out = np.full(w.shape, np.nan); out[ok] = w[ok] - A @ c; return out


maps = [("measure_163000", "fizeau"), ("measure_163000", "shs"), ("measure_163000", "alv"), ("measure_163606", "gc")]
fig, ax = plt.subplots(1, 4, figsize=(12, 3.4))
for a_, (fo, lab) in zip(ax, maps):
    w = clean(np.load(H / fo / f"wf_{lab}.npy")); v = np.nanpercentile(np.abs(w), 99)
    im = a_.imshow(w, cmap="RdBu_r", vmin=-v, vmax=v); a_.set_title(f"{LAB[lab]}\nrms {np.nanstd(w):.0f} nm", fontsize=8)
    a_.set_xticks([]); a_.set_yticks([]); plt.colorbar(im, ax=a_, fraction=0.046, label="nm")
fig.suptitle("SHS wavefront, piston/tilt/focus removed (SHS lenslet grid; x = bench vertical, y = plane of reflection)", fontsize=9)
fig.tight_layout(); fig.savefig(H / "fig_shs_maps.png", dpi=110); plt.close(fig)

# 3. Zernike bars on the SHS
ks = [f"Z{j}" for j in range(5, 12)]
fig, ax = plt.subplots(figsize=(8, 3.6)); w_ = 0.2
for i, (fo, lab) in enumerate(maps):
    res = json.loads((H / fo / "result.json").read_text())["results"][lab]["shs"]["zernike_nm"]
    ax.bar(np.arange(len(ks)) + (i - 1.5) * w_, [res[k] for k in ks], w_, label=LAB[lab])
ax.axhline(0, color="k", lw=0.5); ax.set_xticks(range(len(ks))); ax.set_xticklabels(ks); ax.set_ylabel("nm RMS (Noll, Zemax sign)")
ax.legend(fontsize=7); ax.set_title("SHS Zernikes per DM command (16:30-16:36, own fit on the SHSWorks map)", fontsize=9)
fig.tight_layout(); fig.savefig(H / "fig_shs_zernikes.png", dpi=110); plt.close(fig)

# 4. GC sharpness scans (C_gc)
sc = json.loads((H / "sharpen_gc_163211/result.json").read_text())["scans"]
fig, ax = plt.subplots(2, 7, figsize=(14, 4.2), sharey=True)
for s in sc:
    if s["mode"] in (4, 2, 3, 7, 8, 5, 6, 9, 10, 11, 12, 13, 14):
        k = [4, 2, 3, 7, 8, 5, 6, 9, 10, 11, 12, 13, 14].index(s["mode"]); a_ = ax.flat[k]
        a_.plot(s["amps_um"], s["S"], ".-", label=f"it {s['iter']}"); a_.axvline(s["best_um"], color="C3" if s["iter"] else "C2", lw=0.6)
        a_.set_title(f"KL {s['mode']}", fontsize=8); a_.tick_params(labelsize=7)
ax.flat[-1].axis("off"); ax.flat[0].set_ylabel("S"); ax.flat[7].set_ylabel("S"); ax.flat[0].legend(fontsize=6)
fig.suptitle("GC1350 modal sharpness from the SHS flat (amplitude in um of KL, 1 um RMS surface per mode)", fontsize=9)
fig.tight_layout(); fig.savefig(H / "fig_gc_sharpness.png", dpi=100); plt.close(fig)

# 5. stroke in KL modes relative to the membrane flat
K = fits.getdata(R / "bench/KL_20261015/KLCmd_1um.fits").astype(float); P = np.linalg.pinv(K.T)
fz = np.asarray(fits.getdata(R / "bench/flatPosition.fits"), float).ravel()
cm = {"C_shs": H / "C_shs.fits", "C_gc": H / "C_gc.fits", "C_alv": H / "C_alv.fits"}
fig, ax = plt.subplots(figsize=(9, 3.4)); n = 16
for i, (k, p) in enumerate(cm.items()):
    a = P @ (np.asarray(fits.getdata(p), float).ravel() - fz)
    ax.bar(np.arange(n) + (i - 1) * 0.27, a[:n], 0.27, label=f"{k}: total {np.sqrt((a ** 2).sum()):.3f} um, "
           f"w/o PTT+focus {np.sqrt((np.delete(a, [0, 1, 4]) ** 2).sum()):.3f} um")
ax.axhline(0, color="k", lw=0.5); ax.set_xticks(range(n)); ax.set_xlabel("KL mode (0-1 tip/tilt, 2-3 astig., 4 focus, 5-6 trefoil, 7-8 coma)")
ax.set_ylabel("um RMS surface"); ax.legend(fontsize=7)
ax.set_title("DM stroke relative to the membrane flat (Fizeau), first 16 KL modes (own computation)", fontsize=9)
fig.tight_layout(); fig.savefig(H / "fig_stroke_kl.png", dpi=110); plt.close(fig)
print("figures written")
