"""F/# from a 2-D fit of the focal-spot PSF (stack of otf_acquire.py, HeNe).

Data: the frames are cleaned (CCD column smear and offset from the rows/area > 90 px from the spot, as otf_analyse.py)
and registered on their centroid by a phase ramp on the complex OTF; the inverse FFT of the mean OTF is the PSF.
Model: monochromatic PSF of a pupil P(xi) in normalised pupil coordinates xi (|xi| <= 1 along the long axis):
    E(u) = sum_xi P(xi) exp(i 2 pi W(xi)) exp(-i pi xi . u / (lambda F)),   PSF = |E|^2,
computed with a separable matrix Fourier transform on a 3x oversampled detector grid and binned to 4.65 um pixels,
then convolved with a Gaussian (residual jitter / blur, sigma free), times a scale, plus a background.
P = ellipse (semi-axes 1 and q, rotated by theta: q < 1 is the shorter pupil axis) minus a central obscuration of
radius eps (shadow of the hole in the 45 deg holed mirror), with a Gaussian apodisation exp(-r^2 / w^2) in amplitude;
W = Noll Zernikes 4-11 (waves, free: the residual aberrations change the ring brightness, not the ring radii).
F refers to the long pupil axis; the other axis has F / q. Free: F, q, theta, eps, w, Z4-Z11, x0, y0, sigma, scale,
background. Weighted least squares (Poisson + read noise), 41 x 41 px around the peak.
Usage: python psf_fit.py <otf_spot folder> [LAMBDA_um]. Writes psf_fit.json / psf_fit.png in the folder.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage, optimize

S = Path(sys.argv[1]); LAM = (float(sys.argv[2]) if len(sys.argv) > 2 else 0.6328) * 1e-3   # mm
P_MM, R_BKG, HW, OS, NP = 4.65e-3, 90, 20, 3, 96

# ---------------------------------------------------------------- data: cleaned, registered mean PSF
stack = np.load(S / "stack.npy").astype(float); m = stack.mean(0); N = m.shape[0]
py, px = np.unravel_index(np.argmax(ndimage.uniform_filter(m, 3)), m.shape)
Y, X = np.indices(m.shape); far = np.hypot(X - px, Y - py) > R_BKG
rows_far = np.abs(np.arange(N) - py) > R_BKG
fu = np.fft.fftfreq(N); FXu, FYu = np.meshgrid(fu, fu)
acc = np.zeros((N, N), complex); var = np.zeros((N, N))
for fr in stack:
    c_ = fr - np.median(fr[rows_far], axis=0)[None, :]; c_ = c_ - np.median(c_[far])
    w = np.clip(c_, 0, None) * (np.hypot(X - px, Y - py) < 30)
    cy, cx = (w * Y).sum() / w.sum(), (w * X).sum() / w.sum()
    acc += np.fft.fft2(c_) * np.exp(2j * np.pi * ((cx - px) * FXu + (cy - py) * FYu))
psf = np.real(np.fft.ifft2(acc / len(stack)))
ron = np.std(psf[far])                                       # per-pixel noise of the mean, far from the spot
D = psf[py - HW:py + HW + 1, px - HW:px + HW + 1]
gain_guess = 1.0                                             # ADU scale for the Poisson term (relative weights only)
sig = np.sqrt(ron ** 2 + np.clip(D, 0, None) / len(stack) * gain_guess)

# ---------------------------------------------------------------- model
xi = (np.arange(NP) - (NP - 1) / 2) / ((NP - 1) / 2)          # pupil grid, -1..1
XI, ETA = np.meshgrid(xi, xi); dxi = xi[1] - xi[0]
nd = (2 * HW + 1) * OS
ud = (np.arange(nd) - (nd - 1) / 2) / OS * P_MM                # detector sub-pixel coordinates [mm], centred
R2 = XI ** 2 + ETA ** 2; RR = np.sqrt(R2); TH = np.arctan2(ETA, XI)
ZB = {4: np.sqrt(3) * (2 * R2 - 1), 5: np.sqrt(6) * R2 * np.sin(2 * TH), 6: np.sqrt(6) * R2 * np.cos(2 * TH),
      7: np.sqrt(8) * (3 * RR ** 3 - 2 * RR) * np.sin(TH), 8: np.sqrt(8) * (3 * RR ** 3 - 2 * RR) * np.cos(TH),
      9: np.sqrt(8) * RR ** 3 * np.sin(3 * TH), 10: np.sqrt(8) * RR ** 3 * np.cos(3 * TH),
      11: np.sqrt(5) * (6 * R2 ** 2 - 6 * R2 + 1)}
NAMES = ["F", "q", "theta", "eps", "w", *[f"Z{k}" for k in ZB], "x0", "y0", "blur", "scale", "bkg"]


def model(p):
    F, q, th, eps, wap = p[:5]; z = p[5:13]; x0, y0, blur, scale, bkg = p[13:]
    c, s = np.cos(th), np.sin(th)
    a, b = c * XI + s * ETA, -s * XI + c * ETA                  # pupil frame (long axis a)
    pup = ((a ** 2 + (b / q) ** 2) <= 1) & (R2 >= eps ** 2)
    W = sum(zk * ZB[k] for zk, k in zip(z, ZB))
    E0 = pup * np.exp(-R2 / wap ** 2) * np.exp(2j * np.pi * W)
    ax = np.exp(-1j * np.pi * np.outer(ud - x0 * P_MM, xi) / (LAM * F))
    ay = np.exp(-1j * np.pi * np.outer(ud - y0 * P_MM, xi) / (LAM * F))
    I = np.abs(ay @ E0 @ ax.T) ** 2
    I = I.reshape(2 * HW + 1, OS, 2 * HW + 1, OS).sum((1, 3))
    if blur > 0.05:
        I = ndimage.gaussian_filter(I, blur)
    return scale * I / I.sum() + bkg


p0 = np.array([15.5, 0.966, 0.0, 0.15, 1.2, *[0.0] * 8, 0.0, 0.0, 0.3, D.sum(), 0.0])
lb = [12, 0.85, -np.pi, 0.0, 0.3, *[-0.5] * 8, -3, -3, 0.0, 0.5 * D.sum(), -50]
ub = [20, 1.0, np.pi, 0.4, 5.0, *[0.5] * 8, 3, 3, 2.0, 2 * D.sum(), 50]
best = None
for th0 in np.radians([0, 45, 90, 135]):                      # theta start grid
    p0[2] = th0
    r = optimize.least_squares(lambda p: ((model(p) - D) / sig).ravel(), p0, bounds=(lb, ub), x_scale="jac")
    if best is None or r.cost < best.cost:
        best = r
p = best.x; J = best.jac; dof = J.shape[0] - J.shape[1]
cov = np.linalg.pinv(J.T @ J) * (2 * best.cost / dof); err = np.sqrt(np.diag(cov))
res = {n: float(v) for n, v in zip(NAMES, p)}; res_err = {n: float(v) for n, v in zip(NAMES, err)}
F, q = p[0], p[1]
out = {"stack": S.name, "frames": len(stack), "lambda_um": LAM * 1e3, "params": res, "errors_1sigma": res_err,
       "F_long_axis": F, "F_short_axis": F / q, "F_geometric_mean": F / np.sqrt(q), "theta_deg": float(np.degrees(p[2]) % 180),
       "chi2_red": float(2 * best.cost / dof), "window_px": 2 * HW + 1}
print(json.dumps({k: v for k, v in out.items() if k not in ("params", "errors_1sigma")}, indent=1, default=float))
print("params:", {k: round(v, 4) for k, v in res.items()})
print("1-sigma:", {k: round(v, 4) for k, v in res_err.items()})
(S / "psf_fit.json").write_text(json.dumps(out, indent=1, default=float))
M = model(p)
fig, ax = plt.subplots(1, 4, figsize=(16, 4.2))
for a_, img, t in zip(ax[:3], (D, M, D - M), ("data (registered mean)", "model", "data - model")):
    if t == "data - model":
        a_.imshow(img, cmap="RdBu_r", vmin=-np.abs(img).max(), vmax=np.abs(img).max())
    else:
        a_.imshow(np.log10(np.clip(img / D.max(), 1e-4, None)), cmap="magma", vmin=-3.5, vmax=0)
    a_.set_title(t, fontsize=9); a_.axis("off")
ax[3].semilogy(D[HW], "o", ms=3, color="#6b6a63", label="data row"); ax[3].semilogy(np.clip(M[HW], 1e-3, None), color="#eb6834", label="model row")
ax[3].semilogy(D[:, HW], "s", ms=3, color="#2a78d6", label="data column"); ax[3].semilogy(np.clip(M[:, HW], 1e-3, None), color="#2a78d6", lw=0.8, label="model column")
ax[3].legend(fontsize=7); ax[3].set_title(f"F long axis {F:.2f}, short axis {F / q:.2f}", fontsize=9)
fig.tight_layout(); fig.savefig(S / "psf_fit.png", dpi=105)
