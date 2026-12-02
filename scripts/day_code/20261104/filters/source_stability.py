"""Flux stability of the HeNe spot on the Alvium: wheel at position POS, fixed exposure, NF frames; per-frame flux in
R = 150 px around the centroid minus the annulus background (dark from 5 frames, shutter closed). Output
stability_pos<POS>.out and .npy (time [s], flux [ADU]). Usage: source_stability.py POS EXPOSURE_US NF"""
import sys, time
from pathlib import Path
import numpy as np, yaml
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import VimbaCamera
from relay_align.lab.fw102c import FW102C
from relay_align.lab.ksc101 import KSC101
POS, E, NF = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
wc = cfg["devices"]["filter_wheel"]
wheel, sh, cam = FW102C(wc["ftdi_serial"]), KSC101(cfg["devices"]["shutter"]["serial"]), VimbaCamera(cfg["devices"]["cam1"])
wheel.open(); sh.open(); cam.open(); pos0 = wheel.position()
try:
    wheel.move(POS); time.sleep(0.5); cam.set_exposure_us(E); cam.grab()
    sh.shutter_close(0.5); cam.grab(); dark = np.mean([cam.grab() for _ in range(5)], 0); sh.shutter_open(0.5); cam.grab()
    f0 = cam.grab() - dark
    from scipy import ndimage
    cy, cx = ndimage.center_of_mass(np.clip(ndimage.uniform_filter(f0, 9), 0, None) ** 2)
    yy, xx = np.ogrid[:f0.shape[0], :f0.shape[1]]; r = np.hypot(yy - cy, xx - cx)
    disk, ann = r < 150, (r >= 150) & (r < 210)
    t0, rows = time.time(), []
    for i in range(NF):
        d = cam.grab() - dark
        rows.append((time.time() - t0, d[disk].sum() - np.median(d[ann]) * disk.sum(), d[disk].max()))
    a = np.array(rows)
    f = a[:, 1]
    msg = (f"pos {POS}, {cam.get_exposure_us():.0f} us, {NF} frames in {a[-1, 0]:.1f} s, centroid ({cx:.0f}, {cy:.0f}): "
           f"flux mean {f.mean():.4g} ADU, std {f.std() / f.mean() * 100:.2f} %, min/max {f.min() / f.mean():.3f} / "
           f"{f.max() / f.mean():.3f}, first-last 5 {f[:5].mean() / f[-5:].mean():.3f}; peak max {a[:, 2].max():.0f}")
    print(msg); print(np.round(f / f.mean(), 3).tolist())
    np.save(OUT / f"stability_pos{POS}.npy", a)
    (OUT / f"stability_pos{POS}.out").write_text(msg + "\n" + str(np.round(f / f.mean(), 3).tolist()) + "\n")
finally:
    wheel.move(pos0); cam.close(); wheel.close(); sh.close()
