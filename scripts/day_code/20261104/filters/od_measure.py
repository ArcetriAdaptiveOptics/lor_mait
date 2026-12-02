"""Optical density of the FW102C filters at 632.8 nm, measured with the Alvium (cam1) on the HeNe spot.

For each wheel position 1-6 (1 = empty = reference):
  1. exposure search: peak of the 3x3-median-filtered, dark-level-subtracted frame -> 0.5 of full scale
     (hot pixels removed by the median), within the camera range capped at EMAX_US;
  2. N frames with the shutter closed (dark) and N with it open, at that exposure;
  3. flux = sum of (light - dark) inside a disk of radius R around the centroid, minus the residual background
     (median of the annulus R..1.4R per pixel x disk area); rate = flux / exposure [ADU/us].
     Checked at R = 100, 150, 200 px (encircled flux must be stable).
OD_k = log10(rate_1 / rate_k). Assumes a linear sensor and exposure time proportional to the collected charge.
Outputs next to this script: od.json, od.out (printout), crops pos<k>_light.fits / pos<k>_dark.fits (400 x 400 around
the centroid, header: position, exposure, N), od_crops.png. Wheel and shutter are left as found.
"""
import json, sys, time
from pathlib import Path
import numpy as np, yaml
from scipy import ndimage
from astropy.io import fits

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import VimbaCamera
from relay_align.lab.fw102c import FW102C
from relay_align.lab.ksc101 import KSC101

cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
FS, N, EMAX_US, RADII, HALF = 4095.0, 5, 3.0e6, (100, 150, 200), 200
log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

def mean_frames(cam, n):
    return np.mean([cam.grab() for _ in range(n)], axis=0)

wc = cfg["devices"]["filter_wheel"]
wheel = FW102C(wc["ftdi_serial"], wc["positions"])
sh = KSC101(cfg["devices"]["shutter"]["serial"])
cam = VimbaCamera(cfg["devices"]["cam1"])
res = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "camera": cfg["devices"]["cam1"]["camera_id"], "n_frames": N,
       "radii_px": RADII, "positions": {}}
p(wheel.open()); p(sh.open()); p(cam.open())
pos0, sh0 = wheel.position(), sh.is_open()
ex = cam._exposure_feature(); emin, emax = ex.get_range(); emax = min(emax, EMAX_US)
p(f"start: wheel {pos0}, shutter {'open' if sh0 else 'closed'}, exposure range {emin:.0f}-{emax:.0f} us")
try:
    sh.shutter_close(0.5)
    bias = float(np.median(cam.grab()))                  # dark level for the exposure search only
    sh.shutter_open(0.5)
    e = emin
    for k in range(1, wc["positions"] + 1):
        wheel.move(k); time.sleep(0.5)
        for _ in range(12):                              # exposure search
            cam.set_exposure_us(e); cam.grab()
            f = cam.grab(); pk = (ndimage.median_filter(f, 3).max() - bias) / (FS - bias)
            sat = f.max() >= FS and pk > 0.9
            if 0.35 <= pk <= 0.7 and not sat:
                break
            new = e * 0.2 if sat else e * 0.5 / max(pk, 1e-4)
            new = float(np.clip(new, emin, emax))
            if abs(new - e) < 1e-3 * e:                  # at a limit
                break
            e = new
        e = cam.get_exposure_us()
        light = mean_frames(cam, N)
        sh.shutter_close(0.5); cam.grab(); dark = mean_frames(cam, N); sh.shutter_open(0.5)
        d = light - dark
        sm = ndimage.uniform_filter(d, 9)
        cy, cx = np.unravel_index(np.argmax(sm), sm.shape)
        yy, xx = np.ogrid[:d.shape[0], :d.shape[1]]
        r = np.hypot(yy - cy, xx - cx)
        w = np.clip(d, 0, None) * (r < 150)
        cy, cx = ndimage.center_of_mass(w)               # centroid inside 150 px of the peak
        r = np.hypot(yy - cy, xx - cx)
        fl = {}
        for R in RADII:
            disk, ann = r < R, (r >= R) & (r < 1.4 * R)
            fl[R] = float(d[disk].sum() - np.median(d[ann]) * disk.sum())
        rate = {R: fl[R] / e for R in RADII}
        pk = (ndimage.median_filter(d, 3).max()) / FS
        rec = {"exposure_us": e, "peak_fraction": float(pk), "saturated_px": int((light >= FS).sum()),
               "centroid_px": [float(cx), float(cy)], "flux_adu": fl, "rate_adu_per_us": rate,
               "at_exposure_limit": bool(e >= emax * 0.999 or e <= emin * 1.001)}
        res["positions"][k] = rec
        p(f"pos {k}: exposure {e:10.0f} us  peak {pk:5.3f}  sat {rec['saturated_px']:4d}  centroid ({cx:7.1f}, {cy:7.1f})  "
          + "  ".join(f"rate(R{R}) {rate[R]:.4g}" for R in RADII) + ("  AT EXPOSURE LIMIT" if rec["at_exposure_limit"] else ""))
        y0, x0 = int(round(cy)) - HALF, int(round(cx)) - HALF
        for name, im in (("light", light), ("dark", dark)):
            h = fits.Header(); h["OBJECT"] = f"FW102C pos {k} {name}"; h["WHEELPOS"] = k; h["EXPUS"] = e; h["NFRAMES"] = N
            h["CAMID"] = res["camera"]; h["CROPX0"] = x0; h["CROPY0"] = y0; h["DATE-OBS"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            fits.PrimaryHDU(im[max(y0, 0):y0 + 2 * HALF, max(x0, 0):x0 + 2 * HALF].astype(np.float32), header=h).writeto(
                OUT / f"pos{k}_{name}.fits", overwrite=False)
    ref = res["positions"][1]["rate_adu_per_us"]
    for k, rec in res["positions"].items():
        rec["od"] = {R: float(np.log10(ref[R] / rec["rate_adu_per_us"][R])) if rec["rate_adu_per_us"][R] > 0 else None
                     for R in RADII}
        p(f"pos {k}: OD " + "  ".join(f"R{R} {rec['od'][R]:.3f}" if rec['od'][R] is not None else f"R{R} n/a" for R in RADII))
finally:
    try:
        wheel.move(pos0); sh.shutter_open(0.3) if sh0 else sh.shutter_close(0.3)
        p(f"restored: wheel {wheel.position()}, shutter {'open' if sh.is_open() else 'closed'}")
    finally:
        cam.close(); wheel.close(); sh.close()
        (OUT / "od.json").write_text(json.dumps(res, indent=1, default=float))
        (OUT / "od.out").write_text("\n".join(log) + "\n")
