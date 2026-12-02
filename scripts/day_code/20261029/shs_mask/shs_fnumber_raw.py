"""Output F/# from the raw SHS frame (SHSWorks field 33), pupil edge at 50 % of the local step (method of
data/20261023/shs_pupil_edge_check.py, 23 Oct log section 14). Read only: N grabs, each analysed separately.
26 Oct 15:2x: background-robust version (broadband source, ambient light on the whole sensor): the smoothed frame minus
its median (the beam covers a small part of the sensor), and the edge taken half-way between the level just inside and
the background 6-10 lenslets outside the edge, beyond the light diffracted by the edge (identical to 50 % of the step when the outside is dark).
Usage: python shs_fnumber_raw.py N (grab N frames) | python shs_fnumber_raw.py shs_raw_HHMMSS (re-analyse saved frames).
f = 50 mm SHS lens, 75 um lenslets. Writes shs_fnumber_raw.json / .png and the raw frames (npy) in shs_raw_<time>/.
"""
import datetime as dt
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from scipy import ndimage

D = Path(__file__).resolve().parent
ROOT = D.parents[2]
sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import ShsWorksSensor               # noqa: E402
from relay_align.lab.vendor.read_write_big_bix import read_bix   # noqa: E402

ARG = sys.argv[1] if len(sys.argv) > 1 else "3"
N = int(ARG) if ARG.isdigit() else 0
F_LENS, PITCH_MM = 50.0, 0.075


def edge50(img):
    pitch = img.shape[1] / 137
    sm = ndimage.uniform_filter(img, size=int(round(pitch)))
    sm = sm - np.median(sm)                                         # background (beam = small part of the sensor)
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
            "major_axis_deg_from_x": major_deg, "centre_px": [float(cx), float(cy)], "edge_points": int(ok.sum())}, (ex, ey)


if N == 0:                                           # re-analyse saved frames
    out = D / ARG; stamp = ARG.replace("shs_raw_", "") + "_reanalysed"
    frames = [np.load(f).astype(float) for f in sorted(out.glob("field33_*.npy"))]; N = len(frames)
else:
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())["devices"]["shs"]
    stamp = dt.datetime.now().strftime("%H%M%S"); out = D / f"shs_raw_{stamp}"; out.mkdir(exist_ok=True)
    tmp = Path(cfg.get("temp_dir", "C:/Users/Public/relay_align_tmp")); tmp.mkdir(parents=True, exist_ok=True)
    s = ShsWorksSensor(cfg); s.open()
    frames = []
    try:
        for k in range(N):
            s.zernikes_nm()                                  # one grab into the measurement field
            s._c.select_field(33); s._c.save_file(str(tmp / "raw33.bix"), "ORG")
            raw, *_ = read_bix(str(tmp / "raw33.bix"))
            img = np.ma.filled(raw.astype(float), 0); frames.append(img)
            np.save(out / f"field33_{k}.npy", img.astype(np.float32))
    finally:
        s.close()
res = [edge50(f) for f in frames]
r = [x[0] for x in res]
d = np.array([x["d_edge50"] for x in r]); ax = np.array([x["axes_major_minor"] for x in r])
Fn = lambda n: F_LENS / (n * PITCH_MM)
summ = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "n": N, "per_frame": r,
        "d_edge50_mean": float(d.mean()), "d_edge50_std": float(d.std()), "F_mean": Fn(d.mean()),
        "axes_mean": ax.mean(axis=0).tolist(), "F_major_axis": Fn(ax[:, 0].mean()), "F_minor_axis": Fn(ax[:, 1].mean()),
        "d_thr0.2_mean": float(np.mean([x["d_thr0.2"] for x in r])), "model_lenslets": 39.5, "model_F": 16.89}
(D / f"shs_fnumber_raw_{stamp}.json").write_text(json.dumps(summ, indent=1))
for k in ("d_edge50_mean", "d_edge50_std", "F_mean", "axes_mean", "F_major_axis", "F_minor_axis", "d_thr0.2_mean"):
    print(k, np.round(summ[k], 3))
print("major axis deg from x:", [round(x["major_axis_deg_from_x"], 1) for x in r], "centre px:", r[0]["centre_px"])
img, (ex, ey) = frames[0], res[0][1]; cx, cy = r[0]["centre_px"]; z = 0.7 * d.mean() * r[0]["pitch_px"]
fig, a = plt.subplots(figsize=(5.6, 5.6))
a.imshow(np.sqrt(np.clip(img, 0, None)), cmap="gray"); a.plot(ex, ey, "-", color="#eb6834", lw=1)
a.set_xlim(cx - z, cx + z); a.set_ylim(cy + z, cy - z); a.set_xticks([]); a.set_yticks([])
a.set_title(f"raw SHS frame, 50 % edge: {d.mean():.2f} lenslets -> F/{Fn(d.mean()):.2f}\n"
            f"axes {ax[:, 0].mean():.1f} x {ax[:, 1].mean():.1f} lenslets (model 39.5, F/16.89)", loc="left", fontsize=9)
fig.tight_layout(); fig.savefig(D / f"shs_fnumber_raw_{stamp}.png", dpi=120)
