"""Focal-plane optimisation of the DM shape on the GC1350 (no wavefront sensor): modal sharpness scan.

Base command: the held flat (FITS, normalised ALPAO commands). For each mode of the BAX699 KL basis
(bench/KL_20261015/KLCmd_1um.fits, ALPAO command per 1 um RMS) in the given order, the amplitude is scanned over
STEPS values around the current best (+-AMP um, AMP halved at each iteration); at each amplitude the mean of NFR frames
gives the sharpness S = sum(I^2) / (sum I)^2 in a +-32 px window around the spot (background = median of the frame
border), S is fitted with a parabola around its maximum and the mode is set to the optimum (kept inside the scanned
range). S does not depend on the exposure, which is lowered (x 0.6) and the mode scan repeated whenever a frame
saturates; saturation at the minimum exposure stops the run (more attenuation needed).
KL modes 0-1 (tip/tilt) are not used (they move the spot); default order: 4 focus, 2-3 astigmatism, 7-8 coma, 5-6
trefoil (identification by correlation with Zernikes on the actuator grid: 0.66-0.95).
At the end the best command is written (FITS) and held by scripts/dm_hold.py started as a separate process
(AlpaoDM.close resets the DM to zero when this script exits). Run with nothing else holding the DM or the GC1350.
Usage (from relay_align/): python data/20261028/dm_sharpness/dm_sharpness_opt.py FLAT_FITS [--modes 4 2 3 7 8 5 6]
       [--amp 0.15] [--steps 9] [--iters 2] [--nfr 3] [--x STAGE_MM]
"""
import argparse
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml
from astropy.io import fits

OUT0 = Path(__file__).resolve().parent; ROOT = OUT0.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import AlpaoDM  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("flat"); ap.add_argument("--modes", type=int, nargs="+", default=[4, 2, 3, 7, 8, 5, 6])
ap.add_argument("--amp", type=float, default=0.15); ap.add_argument("--steps", type=int, default=9)
ap.add_argument("--iters", type=int, default=2); ap.add_argument("--nfr", type=int, default=3)
ap.add_argument("--x", type=float, default=None); ap.add_argument("--settle", type=float, default=0.15)
a = ap.parse_args()
IP, FULL, H = "192.168.34.111", 4095.0, 32
out = OUT0 / f"run_{dt.datetime.now():%H%M%S}"; out.mkdir()
log = open(out / "run.log", "a", encoding="utf-8")


def say(m):
    line = f"{dt.datetime.now():%H:%M:%S}  {m}"; print(line, flush=True); log.write(line + "\n"); log.flush()


cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
flat = np.asarray(fits.getdata(a.flat), float).ravel()
K = fits.getdata(ROOT / "bench" / "KL_20261015" / "KLCmd_1um.fits").astype(float)     # (96 modes, 97 acts)
if a.x is not None:
    from relay_align.lab.mts50 import MTS50, default_serial
    st = MTS50(default_serial()); st.open(); say(f"stage -> {st.move_to_mm(a.x):.3f} mm"); st.close()
say(f"flat {a.flat}; modes {a.modes}; amp +-{a.amp} um, {a.steps} steps, {a.iters} iterations, {a.nfr} frames")


def sharp(img):
    from scipy import ndimage
    py, px = np.unravel_index(np.argmax(ndimage.uniform_filter(img, 3)), img.shape)
    border = np.r_[img[:20].ravel(), img[-20:].ravel(), img[:, :20].ravel(), img[:, -20:].ravel()]
    w = img[max(py - H, 0):py + H + 1, max(px - H, 0):px + H + 1] - np.median(border)
    return float((w ** 2).sum() / w.sum() ** 2), (int(px), int(py)), w


from vimba import Vimba, FrameStatus  # noqa: E402
dm = AlpaoDM(cfg["devices"]["dm"]); res = {"flat": a.flat, "modes": a.modes, "scans": []}
try:
    say("DM: " + dm.open())
    cmd = flat.copy(); dm.send(cmd); time.sleep(0.5)
    with Vimba.get_instance() as vmb:
        cam = vmb.get_camera_by_id(IP)
        with cam:
            if hasattr(cam, "GVSPAdjustPacketSize"):
                cam.GVSPAdjustPacketSize.run()
                while not cam.GVSPAdjustPacketSize.is_done():
                    time.sleep(0.05)
            cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12"))
            for n in ("ExposureAuto", "GainAuto"):
                if hasattr(cam, n):
                    getattr(cam, n).set("Off")
            ex = cam.ExposureTimeAbs; lo = ex.get_range()[0]

            def grab():
                for _ in range(6):
                    fr = cam.get_frame(timeout_ms=5000)
                    if fr.get_status() == FrameStatus.Complete:
                        return np.squeeze(fr.as_numpy_ndarray()).astype(float)
                raise RuntimeError("no complete frame")

            def measure():
                frs = [grab() for _ in range(a.nfr)]
                return max(f.max() for f in frs) >= FULL, np.mean(frs, 0)

            for _ in range(15):                             # start: peak ~0.35 (room to sharpen)
                sat, im = measure(); pk = im.max() / FULL; e = ex.get()
                if sat:
                    if e <= lo * 1.001:
                        raise RuntimeError("saturated at the minimum exposure with the flat: more attenuation needed")
                    ex.set(max(lo, e * 0.5)); continue
                if 0.25 <= pk <= 0.45:
                    break
                ex.set(max(lo, e * 0.35 / max(pk, 1e-3)))
            s0, pos0, w0 = sharp(im); say(f"start: exposure {ex.get():.0f} us, peak {pk:.2f}, S {s0:.5f}, spot at {pos0}")
            np.save(out / "psf_start.npy", w0); res["S_start"] = s0
            amp = a.amp; coef = {m: 0.0 for m in a.modes}
            for it in range(a.iters):
                for m in a.modes:
                    while True:
                        amps = coef[m] + np.linspace(-amp, amp, a.steps); S = []; satd = False
                        for v in amps:
                            c = cmd + (v - coef[m]) * K[m]; dm.send(c); time.sleep(a.settle)
                            sat, im = measure()
                            if sat:
                                satd = True; break
                            S.append(sharp(im)[0])
                        if not satd:
                            break
                        if ex.get() <= lo * 1.001:
                            raise RuntimeError(f"saturated at the minimum exposure (mode {m}): more attenuation needed")
                        ex.set(max(lo, ex.get() * 0.6)); say(f"  saturation: exposure -> {ex.get():.0f} us, mode {m} repeated")
                    S = np.array(S); k = int(np.argmax(S)); sel = slice(max(k - 2, 0), min(k + 3, len(S)))
                    p = np.polyfit(amps[sel], S[sel], 2)
                    best = -p[1] / (2 * p[0]) if p[0] < 0 else amps[k]
                    best = float(np.clip(best, amps[0], amps[-1]))
                    cmd = cmd + (best - coef[m]) * K[m]; coef[m] = best; dm.send(cmd); time.sleep(a.settle)
                    sat, im = measure(); s_now = sharp(im)[0]
                    res["scans"].append({"iter": it, "mode": m, "amps_um": amps.tolist(), "S": S.tolist(), "best_um": best,
                                         "S_after": s_now, "exposure_us": ex.get()})
                    say(f"it {it} mode {m:2d}: best {best:+.4f} um (scan {amps[0]:+.3f}..{amps[-1]:+.3f}), S max {S.max():.5f}, "
                        f"S now {s_now:.5f}, exposure {ex.get():.0f} us")
                amp /= 2
            s1, pos1, w1 = sharp(im); np.save(out / "psf_end.npy", w1); res["S_end"] = s1
            res["coef_um"] = {str(k_): v for k_, v in coef.items()}; res["exposure_end_us"] = ex.get()
            say(f"end: S {s1:.5f} (start {s0:.5f}, x {s1 / s0:.2f}); coefficients [um]: "
                + ", ".join(f"{k_}:{v:+.3f}" for k_, v in coef.items()))
    h = fits.Header(); h["ORIGIN"] = "dm_sharpness_opt.py"; h["BASEFLAT"] = Path(a.flat).name; h["UNITS"] = "normalised"
    fits.PrimaryHDU(cmd, header=h).writeto(out / "best_cmd.fits")
    say(f"command: min {cmd.min():+.4f} max {cmd.max():+.4f} rms {np.sqrt((cmd ** 2).mean()):.4f}")
finally:
    dm.close(); say("DM reset to zero and released")
    (out / "result.json").write_text(json.dumps(res, indent=1, default=float))
if (out / "best_cmd.fits").exists():
    p = subprocess.Popen([sys.executable, "-u", str(ROOT / "scripts" / "dm_hold.py"), str(out / "best_cmd.fits"),
                          "--note", f"sharpness-optimised on the GC1350, {out.name}"], cwd=str(ROOT),
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    say(f"dm_hold started (pid {p.pid}) with {out / 'best_cmd.fits'}")
log.close()
