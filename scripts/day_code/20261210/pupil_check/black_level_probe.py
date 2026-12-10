"""10 Dec 2026, Dummy LOR REF WFS Alvium: black level for the pupil thresholds (user 13:00: "put a black level on the
Alvium"; low threshold = 3 x the value at the frame edges, log 20261210 section 7.1). Reads the BlackLevel feature
(value, range, unit if any), then for a few values grabs one whole-sensor frame (--pixel-format, default Mono8) at 74.7 us and reports the
edge strips (50 px along the four edges: mean, std, fraction of zeros) and the brightest spot. The original value is
restored at the end and read back. Writes black_level_probe.json here."""
import json
import sys
from pathlib import Path

import argparse

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--pixel-format", default="Mono8")
ap.add_argument("--values", default="")
ap.add_argument("--tag", default="")
a = ap.parse_args()

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs.alvium import ref_wfs_camera  # noqa: E402

cam = ref_wfs_camera(pixel_format=None, exposure_us=None); cam.open()
res = {}
try:
    rb = BS.apply_camera_setup(cam, {"pixel_format": a.pixel_format, "exposure_us": 75.0, "gain_db": 0.0, "roi": None})["read_back"]
    res["camera"] = rb
    names = [n for n in ("BlackLevelSelector", "BlackLevel", "BlackLevelRaw") if cam.has(n)]
    res["features"] = names
    f = cam.feature("BlackLevel")
    orig = f.get()
    try:
        rng = f.get_range()
    except Exception:  # noqa: BLE001
        rng = None
    try:
        inc = f.get_increment()
    except Exception:  # noqa: BLE001
        inc = None
    res["black_level_original"] = orig; res["range"] = rng; res["increment"] = inc
    print("BlackLevel", orig, "range", rng, "increment", inc, "features", names, flush=True)
    lo, hi = (rng if rng else (0, 10))
    rows = []
    vals = [float(x) for x in a.values.split(",")] if a.values else [orig, lo, lo + 2, lo + 5, lo + 10]
    for v in sorted(set(min(hi, x) for x in vals)):
        f.set(v); rbv = f.get()
        img = np.asarray(cam.grab(), float)
        w = 50
        e = np.concatenate([img[:w].ravel(), img[-w:].ravel(), img[:, :w].ravel(), img[:, -w:].ravel()])
        r = {"set": v, "read_back": rbv, "edge_mean": float(e.mean()), "edge_std": float(e.std()),
             "edge_zero_frac": float((e == 0).mean()), "median": float(np.median(img)),
             "peak": float(np.partition(img.ravel(), -2)[-2])}
        rows.append(r); print(r, flush=True)
    res["rows"] = rows
finally:
    try:
        cam.feature("BlackLevel").set(res.get("black_level_original", 0))
        res["restored"] = cam.feature("BlackLevel").get(); print("restored", res["restored"])
    finally:
        cam.close()
json.dump(res, open(OUT / f"black_level_probe{a.tag}.json", "w"), indent=1, default=str)
