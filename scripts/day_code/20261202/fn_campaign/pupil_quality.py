"""[1 Dec 2026: unchanged copy of data/20261126/pupil/pupil_quality.py, log 20261201 §2.] [26 Nov 2026: unchanged copy of data/20261125/pupil/pupil_quality.py, log 20261126 §4.] [18 Nov 2026: copy of data/20261117/pupil/pupil_quality.py with the lenslet pitch set to 21.728 px (C-64). 17 Nov: unchanged copy of data/20261106/pupil/pupil_quality.py, log 20261117 §1.3.]
Pupil quality and SHS F/# from raw SHS frames (6 Nov 2026, log 20261106; actions A-9, A-18).

Input: raw SHS camera frames (.big, field 33, saved by ShsLink.grab_save) and the shutter dark (.big, field 34) of the
same exposure. Per frame, after dark subtraction:
- pupil edge at 50 % of the local step on 180 radial profiles (edge50 of data/20261026/shs_fnumber_raw.py, copied):
  area-equivalent diameter in lenslets, ellipse axes, centre; F = 50 mm / (d * 0.075 mm) (SHS scale, C-04: +-2 %);
- irradiance map = frame smoothed over one lenslet pitch (local mean over a lenslet = power per lenslet);
- radial profile I(r / R50) (azimuthal median), normalised to its median at 0.30-0.60 R50:
  edge-to-centre ratio = level at 0.85-0.95 R50 (the apodisation number of A-18; 30 Oct: 0.30);
- uniformity = std / mean of the map in 0.30-0.85 R50 (outside the central hole);
- azimuthal asymmetry in 0.30-0.85 R50: amplitude of the 1st and 2nd harmonics of the azimuthal profile, fraction
  of the mean (1st = one side brighter, 2nd = elliptical illumination);
- central obscuration (shadow of the hole of the 45 deg holed flat): diameter at 50 % of the level around it,
  fraction of the pupil diameter, offset of its centre from the pupil centre.
usage: python pupil_quality.py DARK.big FRAME.big [FRAME.big ...] [--tag NAME]
Output: pupil_quality_<tag>.json / .png next to this script.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import ndimage

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame   # noqa: E402

F_LENS, PITCH_MM = 50.0, 0.075


def edge50(img):
    """Copy of data/20261026/shs_fnumber_raw.py edge50 (26 Oct), unchanged."""
    pitch = 21.728                    # 18 Nov: lenslet pitch in px (C-64); was img.shape[1] / 137 = 21.956
    sm = ndimage.uniform_filter(img, size=int(round(pitch)))
    sm = sm - np.median(sm)
    p995 = np.percentile(sm, 99.5)
    m = ndimage.binary_fill_holes(sm > 0.2 * p995)
    lab, n = ndimage.label(m); m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    d02 = 2 * np.sqrt(m.sum() / np.pi) / pitch
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean(); r_out = 0.5 * d02 * pitch
    ang = np.linspace(0, 2 * np.pi, 180, endpoint=False); rr = np.arange(0.5 * r_out, r_out + 11 * pitch, 0.25)
    edge = []
    for a in ang:
        prof = ndimage.map_coordinates(sm, [cy + rr * np.sin(a), cx + rr * np.cos(a)], order=1)
        inner = (rr > r_out - 3.0 * pitch) & (rr < r_out - 1.5 * pitch); outer = (rr > r_out + 6.0 * pitch) & (rr < r_out + 10.0 * pitch)
        half = 0.5 * (np.median(prof[inner]) + np.median(prof[outer]))
        k = np.where((prof[:-1] >= half) & (prof[1:] < half) & (rr[:-1] > r_out - 1.5 * pitch))[0]
        if k.size == 0:
            edge.append(np.nan); continue
        i = k[0]; f = (prof[i] - half) / (prof[i] - prof[i + 1]); edge.append(rr[i] + f * (rr[i + 1] - rr[i]))
    edge = np.array(edge); ok = np.isfinite(edge)
    ex, ey = cx + edge[ok] * np.cos(ang[ok]), cy + edge[ok] * np.sin(ang[ok])
    area = 0.5 * abs(np.dot(ex, np.roll(ey, 1)) - np.dot(ey, np.roll(ex, 1)))
    d50 = 2 * np.sqrt(area / np.pi) / pitch
    A = np.column_stack([ex ** 2, ex * ey, ey ** 2, ex, ey]); c = np.linalg.lstsq(A, np.ones_like(ex), rcond=None)[0]
    M = np.array([[c[0], c[1] / 2], [c[1] / 2, c[2]]]); x0 = np.linalg.solve(2 * M, -c[3:5])
    ev, evec = np.linalg.eigh(M / (1 + x0 @ M @ x0)); axes = 2 / np.sqrt(ev) / pitch
    major_deg = float(np.degrees(np.arctan2(evec[1, 0], evec[0, 0])) % 180)
    return {"pitch_px": pitch, "d_thr0.2": d02, "d_edge50": d50, "axes_major_minor": [float(axes[0]), float(axes[1])],
            "major_axis_deg_from_x": major_deg, "centre_px": [float(cx), float(cy)], "edge_points": int(ok.sum()),
            "ellipse_centre_px": [float(x0[0]), float(x0[1])]}, (ex, ey)


def quality(img):
    e, pts = edge50(img)
    pitch = e["pitch_px"]; cx, cy = e["ellipse_centre_px"]; R = 0.5 * e["d_edge50"] * pitch
    sm = ndimage.uniform_filter(img, size=int(round(pitch)))
    sm = sm - np.median(sm)
    Y, X = np.indices(img.shape); rn = np.hypot(X - cx, Y - cy) / R; ph = np.arctan2(Y - cy, X - cx)
    sub = (slice(int(cy - 1.3 * R), int(cy + 1.3 * R)), slice(int(cx - 1.3 * R), int(cx + 1.3 * R)))
    s, r, p = sm[sub], rn[sub], ph[sub]
    ref = np.median(s[(r > 0.30) & (r < 0.60)])
    bins = np.arange(0, 1.31, 0.02)
    prof = [float(np.median(s[(r >= a) & (r < b)]) / ref) for a, b in zip(bins[:-1], bins[1:])]
    ann = (r > 0.30) & (r < 0.85)
    unif = float(s[ann].std() / s[ann].mean())
    nb = 72; edges = np.linspace(-np.pi, np.pi, nb + 1)
    az = np.array([np.mean(s[ann & (p >= a) & (p < b)]) for a, b in zip(edges[:-1], edges[1:])])
    phc = 0.5 * (edges[:-1] + edges[1:]); mean = az.mean()
    harm = {}
    for k in (1, 2):
        ck, sk = 2 * np.mean(az * np.cos(k * phc)), 2 * np.mean(az * np.sin(k * phc))
        harm[k] = {"amp_frac": float(np.hypot(ck, sk) / mean), "phase_deg": float(np.degrees(np.arctan2(sk, ck)) / k)}
    # central obscuration: inside 0.35 R, threshold at half of the level of the 0.30-0.45 R ring
    lvl = np.median(s[(r > 0.30) & (r < 0.45)])
    hole = (s < 0.5 * lvl) & (r < 0.35)
    lab, n = ndimage.label(hole)
    hd = hoff = None
    if n:
        k = 1 + int(np.argmax(ndimage.sum(hole, lab, range(1, n + 1))))
        hy, hx = np.nonzero(lab == k)
        hd = float(2 * np.sqrt(len(hx) / np.pi) / (2 * R))
        hoff = [float((hx.mean() + sub[1].start - cx) / pitch), float((hy.mean() + sub[0].start - cy) / pitch)]
    out = {**e, "F_mean": F_LENS / (e["d_edge50"] * PITCH_MM), "axis_ratio": e["axes_major_minor"][1] and
           e["axes_major_minor"][0] / e["axes_major_minor"][1],
           "edge_to_centre_0.85-0.95": float(np.median([v for v, a in zip(prof, bins) if 0.85 <= a < 0.95])),
           "uniformity_std_over_mean_0.30-0.85": unif, "azimuthal_harmonics": harm,
           "hole_diam_frac_of_pupil": hd, "hole_offset_lenslets_xy": hoff,
           "radial_profile": {"r_over_R50": (bins[:-1] + 0.01).tolist(), "I_norm": prof}}
    return out, pts, s, sub


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "run"
    args = [a for a in args if a != tag]
    dark = read_frame(Path(args[0])) if args[0] != "none" else 0.0
    res, keep = [], None
    for f in args[1:]:
        q, pts, s, sub = quality(read_frame(Path(f)) - dark)
        q["file"] = str(Path(f).resolve().relative_to(ROOT)); res.append(q); keep = keep or (q, pts, s, sub)
        print(f"{Path(f).name}: d50 {q['d_edge50']:.2f} lenslets F/{q['F_mean']:.2f} axes {q['axes_major_minor'][0]:.2f} x "
              f"{q['axes_major_minor'][1]:.2f} (ratio {q['axis_ratio']:.4f}, major {q['major_axis_deg_from_x']:.0f} deg) "
              f"edge/centre {q['edge_to_centre_0.85-0.95']:.2f} unif {q['uniformity_std_over_mean_0.30-0.85']:.3f} "
              f"harm1 {q['azimuthal_harmonics'][1]['amp_frac']:.3f} harm2 {q['azimuthal_harmonics'][2]['amp_frac']:.3f} "
              f"hole {q['hole_diam_frac_of_pupil']} off {q['hole_offset_lenslets_xy']}")
    keys = ("d_edge50", "F_mean", "axis_ratio", "edge_to_centre_0.85-0.95", "uniformity_std_over_mean_0.30-0.85",
            "hole_diam_frac_of_pupil")
    summ = {k: [float(np.mean([q[k] for q in res])), float(np.std([q[k] for q in res], ddof=1)) if len(res) > 1 else None]
            for k in keys}
    summ["harm1"] = [float(np.mean([q["azimuthal_harmonics"][1]["amp_frac"] for q in res])), None]
    summ["harm2"] = [float(np.mean([q["azimuthal_harmonics"][2]["amp_frac"] for q in res])), None]
    print("mean, sd over frames:", {k: [round(v[0], 4), v[1] and round(v[1], 4)] for k, v in summ.items()})
    (OUT / f"pupil_quality_{tag}.json").write_text(json.dumps({"summary": summ, "frames": res}, indent=1))
    q, (ex, ey), s, sub = keep
    fig, ax = plt.subplots(1, 2, figsize=(12, 5.2))
    im = ax[0].imshow(s / np.median(s[s > 0.5 * s.max()]), cmap="viridis", vmin=0, vmax=1.3, origin="upper",
                      extent=(sub[1].start, sub[1].stop, sub[0].stop, sub[0].start))
    ax[0].plot(ex, ey, "-", color="#eb6834", lw=1)
    plt.colorbar(im, ax=ax[0], label="irradiance / median inside the pupil")
    ax[0].set_title(f"(a) SHS irradiance (raw frame smoothed over one lenslet),\norange = 50 % edge: "
                    f"{q['d_edge50']:.2f} lenslets -> F/{q['F_mean']:.2f} (SHS scale)", loc="left", fontsize=10)
    ax[0].set_xlabel("camera x [px]"); ax[0].set_ylabel("camera y [px]")
    for qq in res:
        ax[1].plot(qq["radial_profile"]["r_over_R50"], qq["radial_profile"]["I_norm"], color="#2a78d6", lw=1, alpha=0.6)
    ax[1].axvline(1, color="#888", lw=0.8, ls="--"); ax[1].axhline(0.5, color="#888", lw=0.8, ls=":")
    ax[1].set_xlabel("radius / radius of the 50 % edge"); ax[1].set_ylabel("irradiance / median at 0.3-0.6 R")
    ax[1].set_title(f"(b) radial profile (azimuthal median), {len(res)} frames:\nedge/centre "
                    f"{summ['edge_to_centre_0.85-0.95'][0]:.2f} at 0.85-0.95 R, central hole {summ['hole_diam_frac_of_pupil'][0]:.2f} of D",
                    loc="left", fontsize=10)
    ax[1].set_ylim(0, 1.4); ax[1].grid(color="#e6e5e0", lw=0.8)
    LABEL = {"hene_18nov": "18 Nov 2026, field lens in, HeNe, DM Fizeau flat", "lamp_18nov": "18 Nov 2026, field lens in, SLS201 lamp, DM Fizeau flat", "lamp150_18nov": "18 Nov 2026 13:06, field lens in, SLS201 lamp, DM Fizeau flat", "realigned_18nov": "18 Nov 2026 16:13, HeNe, after re-alignment (fibre, DM xy, sphere)"}.get(tag, tag)
    fig.suptitle(f"{LABEL}: harm1 (one side brighter) {summ['harm1'][0]:.2f}", fontsize=12, weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(OUT / f"pupil_quality_{tag}.png", dpi=110); print(OUT / f"pupil_quality_{tag}.png")
