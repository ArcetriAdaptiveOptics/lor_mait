# -*- coding: utf-8 -*-
"""Figures for the alignment report, from the saved sensitivity matrix (no Zemax).

usage: python scripts/report_figures.py bench.yaml out/prefix figdir [layout.png]
"""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from relay_align.sensitivity import analyse, resolution  # noqa: E402
from scripts.analyse import noise_of  # noqa: E402

SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e2dc"
BLUE, ORANGE, RED, MID = "#2a78d6", "#eb6834", "#e34948", "#f0efec"
DIVERGING = LinearSegmentedColormap.from_list("bwr_ds", [BLUE, MID, RED])
SEQ = LinearSegmentedColormap.from_list("seq", ["#fcfcfb", "#b7d3f6", "#5598e7", "#1c5cab", "#0d366b"])

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "font.family": "DejaVu Sans", "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False,
})

ADJ = ["fiber_LO.x", "fiber_LO.y", "fiber_LO.z", "OAP1.x", "OAP1.y", "OAP1.rx", "OAP1.ry",
       "DM.rx", "DM.ry", "OAP2.x", "OAP2.y", "OAP2.rx", "OAP2.ry",
       "HOLED_FLAT.z", "HOLED_FLAT.rx", "HOLED_FLAT.ry",
       "SPHERE.x", "SPHERE.y", "SPHERE.z", "SPHERE.rx", "SPHERE.ry"]
SET_A = ["fiber_LO.x", "fiber_LO.y", "fiber_LO.z", "DM.rx", "DM.ry", "OAP2.rx", "OAP2.ry"]
OBS_A = ["LO.trapped.Z4", "LO.trapped.Z5", "LO.trapped.Z6", "LO.trapped.x_um",
         "LO.trapped.y_um", "LO.HOLE.fx_mm", "LO.HOLE.fy_mm"]


def load(bench_file, prefix):
    bench = yaml.safe_load(open(bench_file, encoding="utf-8"))
    d = np.load(prefix + ".npz")
    J, names, dofs = d["J"], list(d["names"]), list(d["dofs"])
    res = np.array([resolution(x.split(".")[1], bench["elements"][x.split(".")[0]],
                               bench["mounts"]) for x in dofs])
    nominal = json.load(open(prefix + ".nominal.json"))
    return bench, J, names, dofs, res, nominal


def label(dof):
    el, d = dof.split(".")
    el = {"fiber_LO": "fibra LO", "HOLED_FLAT": "piano forato", "SPHERE": "sfera"}.get(el, el)
    d = {"rx": "tilt x", "ry": "tilt y"}.get(d, d)
    return f"{el} {d}"


def fig_heatmap(J, names, dofs, res, path):
    cols = [("trapped", j) for j in (4, 5, 6, 7, 8)] + [("final", j) for j in (4, 5, 6, 7, 8)]
    M = np.array([[J[names.index(f"LO.{p}.Z{j}"), dofs.index(d)] * res[dofs.index(d)]
                   for p, j in cols] for d in ADJ])
    lim = np.max(np.abs(M))
    fig, ax = plt.subplots(figsize=(8.2, 7.4))
    ax.imshow(M, cmap=DIVERGING, vmin=-lim, vmax=lim, aspect="auto")
    for i in range(M.shape[0]):
        for k in range(M.shape[1]):
            v = M[i, k]
            if abs(v) >= 0.5:
                ax.text(k, i, f"{v:.0f}" if abs(v) >= 10 else f"{v:.1f}", ha="center",
                        va="center", fontsize=8, color="#ffffff" if abs(v) > 0.6 * lim else INK)
    zn = {4: "Z4\nfuoco", 5: "Z5\nastig 45°", 6: "Z6\nastig 0°", 7: "Z7\ncoma y", 8: "Z8\ncoma x"}
    ax.set_xticks(range(len(cols)), [zn[j] for _, j in cols], fontsize=8)
    ax.set_yticks(range(len(ADJ)), [label(d) for d in ADJ], fontsize=9)
    ax.axvline(4.5, color=INK2, lw=1)
    ax.text(2, -1.1, "fuoco intermedio (foro)", ha="center", color=INK2, fontsize=9)
    ax.text(7, -1.1, "fuoco finale", ha="center", color=INK2, fontsize=9)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fig_astig_vs_spot(J, names, dofs, res, path):
    pick = ["fiber_LO.x", "OAP1.ry", "DM.ry", "OAP2.ry", "OAP2.x"]
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for d in pick:
        k = dofs.index(d)
        spot = abs(J[names.index("LO.trapped.x_um"), k] * res[k])
        ast = abs(J[names.index("LO.trapped.Z5"), k] * res[k])
        ax.scatter(spot, max(ast, 0.3), s=64, color=BLUE, edgecolor=SURF, linewidth=2, zorder=3)
        ax.annotate(label(d), (spot, max(ast, 0.3)), textcoords="offset points", xytext=(8, -3),
                    color=INK, fontsize=9)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(5, 400)
    ax.set_ylim(0.2, 100)
    ax.set_xlabel("spostamento dello spot al fuoco intermedio per passo [µm]")
    ax.set_ylabel("astigmatismo per passo [nm RMS]")
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.text(14, 0.24, "(astig ≈ 0: solo puntamento)", color=INK2, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fig_singular(J, names, dofs, res, path):
    noise = np.array([noise_of(n) for n in names])
    allrep = analyse(J, res, noise)
    ci = [dofs.index(d) for d in SET_A]
    ri = [names.index(o) for o in OBS_A]
    arep = analyse(J[np.ix_(ri, ci)], res[ci], noise[ri])
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.plot(range(1, len(allrep.singular) + 1), allrep.singular, color=ORANGE, lw=2,
            marker="o", ms=5, mec=SURF, mew=1.5, label="tutti i 26 DoF, tutte le misure")
    ax.plot(range(1, len(arep.singular) + 1), arep.singular, color=BLUE, lw=2,
            marker="o", ms=5, mec=SURF, mew=1.5, label="set scelto: fibra XYZ + tilt DM + tilt OAP2")
    ax.set_yscale("log")
    ax.axhspan(1e-7, 1e-2, color=MID, zorder=0)
    ax.text(1, 2e-3, "combinazioni invisibili alle misure (modi nulli)", ha="left", va="top",
            color=INK2, fontsize=8)
    ax.set_xlabel("indice del modo")
    ax.set_ylabel("valore singolare\n[unità di rumore per passo]")
    ax.set_ylim(1e-6, 2e3)
    ax.grid(True, which="major", axis="y", color=GRID, lw=0.8)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _zernike(j, r, t):
    return {4: np.sqrt(3) * (2 * r**2 - 1), 5: np.sqrt(6) * r**2 * np.sin(2 * t),
            6: np.sqrt(6) * r**2 * np.cos(2 * t), 7: np.sqrt(8) * (3 * r**3 - 2 * r) * np.sin(t),
            8: np.sqrt(8) * (3 * r**3 - 2 * r) * np.cos(t), 9: np.sqrt(8) * r**3 * np.sin(3 * t),
            10: np.sqrt(8) * r**3 * np.cos(3 * t),
            11: np.sqrt(5) * (6 * r**4 - 6 * r**2 + 1)}[j]


def psf(coeffs_nm, wl_nm, half=5, n=96, pad=6):
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
    r, t = np.hypot(x, y), np.arctan2(y, x)
    pup = (r <= 1).astype(float)
    opd = sum(c * _zernike(j, r, t) for j, c in coeffs_nm.items())
    field = np.zeros((n * pad, n * pad), complex)
    field[:n, :n] = pup * np.exp(2j * np.pi * opd / wl_nm)
    img = np.abs(np.fft.fftshift(np.fft.fft2(field))) ** 2
    ref = np.abs(np.fft.fft2(np.pad(pup, ((0, n * (pad - 1)), (0, n * (pad - 1)))))).max() ** 2
    c, h = n * pad // 2, half * pad   # +-half lambda*F
    return img[c - h:c + h, c - h:c + h] / ref, img.max() / ref


def fig_psf(J, names, dofs, res, nominal, path):
    zs = range(4, 12)
    lo = {j: nominal[f"LO.final.Z{j}"] for j in zs}
    ref = {j: nominal[f"REF.final.Z{j}"] for j in zs}
    col = lambda d: np.array([J[names.index(f"LO.final.Z{j}"), dofs.index(d)] for j in zs])
    # OAP1 tilt y of 1/4 turn (4 steps), then fiber x/y/z least squares on Z4..Z6
    k = dofs.index("OAP1.ry")
    err = np.array([lo[j] for j in zs]) + col("OAP1.ry") * res[k] * 4
    F = np.column_stack([col(d) for d in ("fiber_LO.x", "fiber_LO.y", "fiber_LO.z")])
    dx, *_ = np.linalg.lstsq(F[:3], -err[:3], rcond=None)
    dx = np.round(dx / 0.01) * 0.01            # micrometer resolution
    corr = err + F @ dx
    cases = [
        ("LO nominale", lo, 1500.0, 5),
        ("LO, OAP1 tilt y +¼ giro", dict(zip(zs, err)), 1500.0, 5),
        (f"LO, corretto con fibra x {dx[0]*1e3:+.0f} µm", dict(zip(zs, corr)), 1500.0, 5),
        ("REF nominale (scala ×3)", ref, 632.0, 16),
    ]
    fig, axs = plt.subplots(1, 4, figsize=(10.5, 3.2))
    for ax, (title, c, wl, half) in zip(axs, cases):
        im, strehl = psf(c, wl, half)
        ext = (-half, half, -half, half)
        ax.imshow(np.sqrt(im / im.max()), cmap=SEQ, vmin=0, vmax=1, extent=ext)
        rms = np.sqrt(sum(v**2 for v in c.values()))
        ax.set_title(title, fontsize=9, color=INK)
        ax.text(-0.92 * half, -0.92 * half, f"WFE {rms:.0f} nm · Strehl {strehl:.2f}",
                fontsize=8, color=INK)
        tk = [-0.8 * half, 0, 0.8 * half]
        ax.set_xticks(tk, [f"{t:.0f}" for t in tk])
        ax.set_yticks(tk, [f"{t:.0f}" for t in tk])
        ax.tick_params(labelsize=7)
    axs[0].set_ylabel("λF/D")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return dx


def fig_layout(src, path):
    """Annotated top view of the board (Zemax 3D viewer export, both fibers)."""
    img = plt.imread(src)
    top, bottom = 330, 880
    fig, ax = plt.subplots(figsize=(10, 10 * (bottom - top) / 1600))
    ax.imshow(img[top:bottom, :, :3])
    ax.axis("off")
    labels = [((1275, 412), "fibra REF\n(in trasmissione)", (1050, 345)),
              ((1395, 382), "fibra LO\n(in riflessione)", (1430, 345)),
              ((1356, 458), "lamina 50/50\n(dicroico)", (1180, 470)),
              ((1497, 530), "OAP1", (1540, 470)),
              ((1010, 505), "DM / piano in pupilla", (700, 380)),
              ((1430, 720), "OAP2", (1480, 820)),
              ((1192, 724), "fuoco nel foro\n(specchio forato 45°)", (1020, 840)),
              ((115, 724), "sfera", (170, 600))]
    for (x, y), text, (tx, ty) in labels:
        ax.annotate(text, (x, y - top), xytext=(tx, ty - top), fontsize=9, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    fig.tight_layout(pad=0.2)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main(bench_file, prefix, figdir, layout=None):
    out = Path(figdir)
    out.mkdir(parents=True, exist_ok=True)
    bench, J, names, dofs, res, nominal = load(bench_file, prefix)
    fig_heatmap(J, names, dofs, res, out / "heatmap.png")
    fig_astig_vs_spot(J, names, dofs, res, out / "astig_vs_spot.png")
    fig_singular(J, names, dofs, res, out / "singular.png")
    dx = fig_psf(J, names, dofs, res, nominal, out / "psf.png")
    print("fiber correction (mm):", dx)
    if layout:
        fig_layout(layout, out / "layout.png")


if __name__ == "__main__":
    main(*sys.argv[1:5])


AQUA = "#1baf7a"


def _ecdf(ax, v, **kw):
    v = np.sort(v)
    ax.step(v, np.arange(1, len(v) + 1) / len(v), where="post", **kw)


def fig_mc(prefix, path_wfe, path_iter):
    """Monte Carlo figures from the saved linear and Zemax runs."""
    lin = {tf: np.load(f"{prefix}.mc_linear_t{tf}.npy") for tf in (16, 32)}
    zmx = {tf: np.load(f"{prefix}.mc_zemax_t{tf}.npy") for tf in (16, 32)
           if Path(f"{prefix}.mc_zemax_t{tf}.npy").exists()}
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    _ecdf(ax, lin[16][:, 0], color=ORANGE, lw=2, label="prima (posa manuale)")
    _ecdf(ax, lin[16][:, 1], color=BLUE, lw=2, label="dopo, tilt 1/16 giro")
    _ecdf(ax, lin[32][:, 1], color=AQUA, lw=2, label="dopo, tilt 1/32 giro")
    for tf, col in ((16, BLUE), (32, AQUA)):
        if tf in zmx:
            v = np.sort(zmx[tf][:, 1])
            ax.scatter(v, np.arange(1, len(v) + 1) / len(v), s=28, color=col,
                       edgecolor=SURF, linewidth=1.5, zorder=3)
    if 16 in zmx:
        v = np.sort(zmx[16][:, 0])
        ax.scatter(v, np.arange(1, len(v) + 1) / len(v), s=28, color=ORANGE,
                   edgecolor=SURF, linewidth=1.5, zorder=3)
    ax.set_xscale("log")
    ax.set_xlabel("WFE del canale LO al fuoco finale, Z4–Z11 [nm RMS]")
    ax.set_ylabel("frazione dei casi")
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.axvline(107, color=INK2, lw=1, ls=":")
    ax.text(112, 0.05, "λ/14 a 1.5 µm", color=INK2, fontsize=8)
    ax.legend(frameon=False, fontsize=9, loc="center right")
    ax.text(0.01, 1.02, "linee: modello lineare (2000 casi) · punti: Zemax (30 casi)",
            transform=ax.transAxes, color=INK2, fontsize=8)
    fig.tight_layout()
    fig.savefig(path_wfe, dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    bins = np.arange(0, 12)
    for k, (tf, col) in enumerate(((16, BLUE), (32, AQUA))):
        h = np.bincount(lin[tf][:, 3].astype(int), minlength=len(bins))[:len(bins)] / len(lin[tf])
        ax.bar(bins + (k - 0.5) * 0.4, h, width=0.38, color=col,
               label=f"tilt 1/{tf} giro", edgecolor=SURF, linewidth=1)
    ax.set_xlabel("iterazioni misura → correzione")
    ax.set_ylabel("frazione dei casi")
    ax.set_xticks(bins[1:])
    ax.grid(True, axis="y", color=GRID, lw=0.8)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(path_iter, dpi=160)
    plt.close(fig)
