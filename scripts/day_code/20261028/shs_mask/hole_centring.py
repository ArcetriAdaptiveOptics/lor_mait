"""Hole shadow (45 deg holed mirror) centre relative to the pupil centre, on raw SHS frames saved by
data/20261026/shs_fnumber_raw.py (shs_raw_<time>/ + shs_fnumber_raw_<time>.json, pupil centre and 50 % edge diameter
per frame). Hole: frame smoothed over one lenslet, darkest point within 0.3 R of the pupil centre, 50 % points (half of
the level at 0.3-0.6 R) on 360 radial profiles from there, circle fit.
Usage (from relay_align/logs): python 20261028/shs_mask/hole_centring.py <shs_fnumber_raw_<time>.json> [...]
SHS x = bench vertical, SHS y = plane of reflection on the DM (bench horizontal), 22 Oct log.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage, optimize


def hole(path, centre):
    img = np.load(path).astype(float); p = img.shape[1] / 137
    sm = ndimage.uniform_filter(img, int(round(p))); sm -= np.median(sm)
    Y, X = np.indices(img.shape); cx, cy = centre
    R = np.sqrt(ndimage.binary_fill_holes(sm > 0.3 * np.percentile(sm, 99.5)).sum() / np.pi); rr = np.hypot(X - cx, Y - cy)
    lvl = np.median(sm[(rr > 0.3 * R) & (rr < 0.6 * R)])
    h = np.where(rr < 0.3 * R, ndimage.uniform_filter(sm, int(2 * p)), np.inf); hy0, hx0 = np.unravel_index(np.argmin(h), h.shape)
    P = []
    for a in np.linspace(0, 2 * np.pi, 360, endpoint=False):
        r = np.arange(0, 0.3 * R, 0.25); v = ndimage.map_coordinates(sm, [hy0 + r * np.sin(a), hx0 + r * np.cos(a)], order=1)
        idx = np.nonzero(v > 0.5 * lvl)[0]
        if len(idx) and idx[0] > 0:
            k = idx[0]; f = (0.5 * lvl - v[k - 1]) / (v[k] - v[k - 1]); q = r[k - 1] + f * 0.25
            P.append((hx0 + q * np.cos(a), hy0 + q * np.sin(a)))
    P = np.array(P)
    hx, hy, hr = optimize.least_squares(lambda q: np.hypot(P[:, 0] - q[0], P[:, 1] - q[1]) - q[2], [hx0, hy0, 2 * p]).x
    return (hx - cx) / p, (hy - cy) / p, 2 * hr / p


for jf in map(Path, sys.argv[1:]):
    j = json.loads(jf.read_text()); fr = sorted((jf.parent / jf.stem.replace("shs_fnumber_raw", "shs_raw")).glob("*.npy"))
    o = np.array([hole(f, q["centre_px"]) for f, q in zip(fr, j["per_frame"])])
    D = np.mean([q["d_edge50"] for q in j["per_frame"]]); dx, dy, hd = o.mean(0)
    res = {"file": jf.name, "pupil_lenslets": D, "hole_minus_pupil_lenslets": [dx, dy], "std": o[:, :2].std(0).tolist(),
           "pct_of_pupil": [100 * dx / D, 100 * dy / D], "mm_in_beam_20.2": [20.2 * dx / D, 20.2 * dy / D], "hole_diam_lenslets": hd}
    print(json.dumps(res, default=float))
    (jf.parent / (jf.stem + "_hole.json")).write_text(json.dumps(res, indent=1, default=float))
