"""MTF of the focal spot (otf_acquire.py) and the F/# from the OTF cut-off f_c = 1 / (lambda F).

Mean of the stack minus background (mean dark set with the same exposure and crop if given, else the median of the
crop beyond R_BKG px from the spot), 2-D FFT of the 256 x 256 crop, |OTF| normalised at f = 0 and divided by the pixel
MTF |sinc(fx p) sinc(fy p)|. The OTF support of an aberrated system is still bounded by the pupil autocorrelation:
along any direction it vanishes at f_c = D / (lambda L) = 1 / (lambda F) of that direction, whatever the aberrations.
Two estimates of f_c per azimuth (rays every 5 deg out to the edge of the sampled square, Nyquist 107.5 cyc/mm on
the axes, 152 on the diagonals): (a) threshold = last radius where the MTF is above K x the noise floor (noise = rms
of the MTF beyond 130 cyc/mm, corners of the square); (b) fit of A (f_c - f)^1.5 over 0.6-1.0 of the threshold
radius (the shape of the MTF of a hard-edged pupil near the cut-off). Then F = 1 / (lambda f_c).
Usage: python otf_analyse.py <otf_spot folder> [<otf_dark folder>]. Writes otf_analysis.json/.png in the spot folder.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage, optimize

S = Path(sys.argv[1]); DK = Path(sys.argv[2]) if len(sys.argv) > 2 else None
LAM, P, K, R_BKG = 0.6328e-3, 4.65e-3, 3.0, 90                 # mm, mm, threshold in noise units, px
info = json.loads((S / "otf.json").read_text())
stack = np.load(S / "stack.npy").astype(float); m = stack.mean(0); n = len(stack)
py, px = np.unravel_index(np.argmax(ndimage.uniform_filter(m, 3)), m.shape)
Y, X = np.indices(m.shape); far = np.hypot(X - px, Y - py) > R_BKG
dk = np.load(DK / "stack.npy").astype(float).mean(0) if DK else 0.0
rows_far = np.abs(np.arange(m.shape[0]) - py) > R_BKG
N = m.shape[0]; f1 = np.fft.fftshift(np.fft.fftfreq(N, P))     # cyc/mm
FX, FY = np.meshgrid(f1, f1); FXu, FYu = np.fft.ifftshift(FX), np.fft.ifftshift(FY)


def clean(fr):
    """dark, CCD smear (column offset from the rows far from the spot: interline CCD, short exposure), residual offset"""
    fr = fr - dk
    fr = fr - np.median(fr[rows_far], axis=0)[None, :]
    return fr - np.median(fr[far])


# per-frame cleaning and registration: complex OTF of each frame re-centred on its centroid (phase ramp, no
# interpolation), then averaged (vibration jitter would otherwise blur the mean image and lower the high frequencies)
acc = np.zeros((N, N), complex); img = np.zeros((N, N)); shifts = []
for fr in stack:
    c_ = clean(fr); w = np.clip(c_, 0, None) * (np.hypot(X - px, Y - py) < 30)
    cy_, cx_ = (w * Y).sum() / w.sum(), (w * X).sum() / w.sum(); shifts.append((cx_, cy_))
    F_ = np.fft.fft2(c_) * np.exp(2j * np.pi * ((cx_ - px) * FXu * P + (cy_ - py) * FYu * P))
    acc += F_; img += c_
img /= len(stack); shifts = np.array(shifts)
bkg_note = ("dark " + DK.name if DK else "no dark") + "; column smear and offset from the frame regions beyond "     f"{R_BKG} px; frames registered on their centroid (jitter rms {shifts[:, 0].std():.2f} / {shifts[:, 1].std():.2f} px)"
otf = np.fft.fftshift(acc); mtf = np.abs(otf) / np.abs(otf).max()
pix = np.abs(np.sinc(FX * P) * np.sinc(FY * P)); mtfc = mtf / pix
FR = np.hypot(FX, FY); noise = float(np.sqrt(np.mean(mtfc[FR > 130] ** 2)))
c = N // 2; df = f1[1] - f1[0]
ang = np.radians(np.arange(0, 180, 5)); res = []
for a in ang:
    rmax = 0.999 * f1.max() / max(abs(np.cos(a)), abs(np.sin(a)))
    fr = np.arange(0, rmax, df / 4)
    xs, ys = c + fr * np.cos(a) / df, c + fr * np.sin(a) / df
    prof = 0.5 * (ndimage.map_coordinates(mtfc, [ys, xs], order=1) + ndimage.map_coordinates(mtfc, [2 * c - ys, 2 * c - xs], order=1))
    above = np.where(prof > K * noise)[0]
    fth = fr[above[-1]] if above.size else np.nan
    fit = np.nan
    if np.isfinite(fth) and fth < 0.98 * rmax:
        sel = (fr > 0.6 * fth) & (fr < 1.05 * fth)
        try:
            p_, _ = optimize.curve_fit(lambda f, A, fc: A * np.clip(fc - f, 0, None) ** 1.5, fr[sel], prof[sel], p0=[prof[sel][0] / (0.4 * fth) ** 1.5, fth])
            fit = p_[1]
        except Exception:
            pass
    res.append({"deg": float(np.degrees(a)), "rmax": float(rmax), "f_threshold": float(fth), "f_fit": float(fit),
                "limited_by_sampling": bool(not np.isfinite(fth) or fth >= 0.98 * rmax), "profile": prof.tolist(), "f": fr.tolist()})
ok = [r for r in res if not r["limited_by_sampling"]]
fth = np.array([r["f_threshold"] for r in ok]); ffit = np.array([r["f_fit"] for r in ok]); dg = np.array([r["deg"] for r in ok])
out = {"spot": S.name, "dark": DK.name if DK else None, "background": bkg_note, "frames": n, "noise_floor": noise, "K": K,
       "valid_azimuths_deg": dg.tolist(), "f_threshold": fth.tolist(), "f_fit": ffit.tolist(),
       "F_threshold_median": float(1 / (LAM * np.nanmedian(fth))) if fth.size else None,
       "F_fit_median": float(1 / (LAM * np.nanmedian(ffit))) if np.isfinite(ffit).any() else None,
       "fc_expected_F15.82": 1 / (LAM * 15.82)}
print(json.dumps({k: v for k, v in out.items() if k not in ("f_threshold", "f_fit", "valid_azimuths_deg")}, indent=1, default=float))
for r in res:
    print(f"{r['deg']:5.0f} deg  rmax {r['rmax']:6.1f}  f_thr {r['f_threshold']:6.1f}  f_fit {r['f_fit']:6.1f}  {'(sampling-limited)' if r['limited_by_sampling'] else ''}")
(S / "otf_analysis.json").write_text(json.dumps(out | {"rays": [{k: v for k, v in r.items() if k not in ('profile', 'f')} for r in res]}, indent=1, default=float))

fig, ax = plt.subplots(1, 3, figsize=(16, 5))
ax[0].imshow(np.log10(np.clip(img / img.max(), 1e-5, None))[c - 40:c + 41, c - 40:c + 41] if False else np.log10(np.clip(img / img.max(), 1e-5, None))[py - 40:py + 41, px - 40:px + 41], cmap="magma")
ax[0].set_title(f"PSF (log10), {n} frames, {info['exposure_us']:.0f} us", loc="left", fontsize=9); ax[0].axis("off")
e = [f1[0] - df / 2, f1[-1] + df / 2] * 2
ax[1].imshow(np.log10(np.clip(mtfc, 1e-4, None)), extent=[e[0], e[1], e[1], e[0]], cmap="viridis", vmin=-4, vmax=0)
t = np.linspace(0, 2 * np.pi, 200); fc0 = 1 / (LAM * 15.82)
ax[1].plot(fc0 * np.cos(t), fc0 * np.sin(t), "w--", lw=1, label="1/(lambda F), F = 15.82")
for r in ok:
    a = np.radians(r["deg"])
    for s_ in (1, -1):
        ax[1].plot(s_ * r["f_threshold"] * np.cos(a), s_ * r["f_threshold"] * np.sin(a), "o", color="#eb6834", ms=3)
ax[1].set_xlabel("fx [cyc/mm]"); ax[1].set_ylabel("fy [cyc/mm]"); ax[1].legend(fontsize=7, loc="lower left")
ax[1].set_title("MTF / pixel MTF (log10); orange: threshold cut-off", loc="left", fontsize=9)
for r in res[::3]:
    ax[2].semilogy(r["f"], np.clip(r["profile"], 1e-5, None), lw=0.9, label=f"{r['deg']:.0f} deg")
ax[2].axhline(K * noise, color="k", ls=":", lw=1, label=f"{K:.0f} x noise")
ax[2].axvline(fc0, color="grey", ls="--", lw=1); ax[2].set_xlabel("spatial frequency [cyc/mm]"); ax[2].set_ylabel("MTF / pixel MTF")
ax[2].set_ylim(1e-4, 1.2); ax[2].legend(fontsize=6, ncol=2); ax[2].set_title("MTF along azimuths", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(S / "otf_analysis.png", dpi=105)
