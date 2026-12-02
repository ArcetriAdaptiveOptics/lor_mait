"""Through-focus (depth-of-focus) stack on the GC1350 with a DM command held, plus the SHS pupil intensity map.

For the pixel-independent F/# fit of dof_fit.py (action A-7 of reports/claims.md). Sequence:
1. DM BAX699: open and send CMD (held for the whole run; reset to zero at the end, as all our scripts).
2. SHS: one grab + evaluation, then the SHSWorks power-density map (field 40) and the Zernikes are saved
   (pupil apodisation for the model). SHSWorks settings are not changed.
3. MTS50: positions XC - HALF ... XC + HALF in STEP; at each, GC1350 exposure set for a 0.4-0.8 peak, mean of NFR
   complete frames, background-free crop of +-HW px around the peak saved (float32), JSON row with the stage position,
   exposure, peak, centroid and total signal. GC by IP only; packet size 8228 B (29 Oct: 9000 B gives incomplete frames).
Usage (from relay_align/): python data/20261030/dof/dof_acquire.py CMD.fits [--xc 3.3 --half 3.0 --step 0.05 --nfr 5]
Writes data/20261030/dof/dof_<HHMMSS>/ (frames x<pos>.npy, scan.json, shs_intensity.npy, shs.json).
"""
import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml
from astropy.io import fits
from scipy import ndimage

OUT0 = Path(__file__).resolve().parent; ROOT = OUT0.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from relay_align.lab.devices import AlpaoDM, ShsWorksSensor  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--xc", type=float, default=3.3)
ap.add_argument("--half", type=float, default=3.0); ap.add_argument("--step", type=float, default=0.05)
ap.add_argument("--nfr", type=int, default=5); ap.add_argument("--hw", type=int, default=64)
a = ap.parse_args()
IP, FULL = "192.168.34.111", 4095.0
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
out = OUT0 / f"dof_{dt.datetime.now():%H%M%S}"; out.mkdir()
log = open(out / "run.log", "a", encoding="utf-8")


def say(m):
    line = f"{dt.datetime.now():%H:%M:%S}  {m}"; print(line, flush=True); log.write(line + "\n"); log.flush()


cmd = np.asarray(fits.getdata(a.cmd), float).ravel()
say(f"cmd {a.cmd}; positions {a.xc - a.half:.2f}..{a.xc + a.half:.2f} step {a.step} mm; {a.nfr} frames; crop +-{a.hw} px")
dm = AlpaoDM(cfg["devices"]["dm"]); st = MTS50(default_serial()); rows = []
try:
    say("DM: " + dm.open()); dm.send(cmd); time.sleep(1.0); say("command held")
    shs = ShsWorksSensor(cfg["devices"]["shs"])
    try:
        say("SHS: " + shs.open()); z = shs.zernikes_nm(); I = shs.intensity_map()
        np.save(out / "shs_intensity.npy", I.astype(np.float32))
        (out / "shs.json").write_text(json.dumps({"zernike_nm_shsworks": z, "intensity_field": cfg["devices"]["shs"]["intensity_field"],
                                                  "shape": list(I.shape)}, indent=1))
        say(f"SHS intensity map {I.shape}, Zernikes " + ", ".join(f"{k} {v:+.0f}" for k, v in z.items() if k not in ("Z1", "Z2", "Z3")))
    finally:
        shs.close()
    say(st.open())
    if not st.is_homed():
        say("homing"); st.home()
    from vimba import Vimba, FrameStatus
    with Vimba.get_instance() as vmb:
        cam = vmb.get_camera_by_id(IP)
        with cam:
            cam.GVSPPacketSize.set(8228)
            cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12"))
            for n in ("ExposureAuto", "GainAuto"):
                if hasattr(cam, n):
                    getattr(cam, n).set("Off")
            ex = cam.ExposureTimeAbs; lo = ex.get_range()[0]; hi = 400e3

            def grab():
                for _ in range(8):
                    fr = cam.get_frame(timeout_ms=int(ex.get() / 1e3) + 5000)
                    if fr.get_status() == FrameStatus.Complete:
                        return np.squeeze(fr.as_numpy_ndarray()).astype(float)
                raise RuntimeError("no complete frame")

            for x in np.round(np.arange(a.xc - a.half, a.xc + a.half + 1e-9, a.step), 4):
                xs = st.move_to_mm(float(x)); time.sleep(0.2)
                for _ in range(20):                                  # exposure for a 0.4-0.8 peak
                    f = grab(); pk = f.max() / FULL; e = ex.get()
                    if f.max() >= FULL and e > lo * 1.001:
                        ex.set(max(lo, e * 0.5)); continue
                    if 0.4 <= pk <= 0.8 or (pk < 0.4 and e >= hi * 0.999):
                        break
                    ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), lo, hi)))
                frs = [grab() for _ in range(a.nfr)]; m = np.mean(frs, 0)
                py, px = np.unravel_index(np.argmax(ndimage.uniform_filter(m, 5)), m.shape)
                py = int(np.clip(py, a.hw, m.shape[0] - a.hw - 1)); px = int(np.clip(px, a.hw, m.shape[1] - a.hw - 1))
                # interline CCD smear: per-column median of the rows far from the spot, then the median of the far area
                rows_far = np.abs(np.arange(m.shape[0]) - py) > 90
                c = m - np.median(m[rows_far], axis=0)[None, :]
                Y, X = np.indices(c.shape); far = np.hypot(X - px, Y - py) > 90
                bkg = float(np.median(c[far])); c -= bkg; ron = float(np.std(c[far]))
                crop = c[py - a.hw:py + a.hw + 1, px - a.hw:px + a.hw + 1]
                np.save(out / f"x{xs:07.3f}.npy", crop.astype(np.float32))
                w = np.clip(crop, 0, None); yy, xx = np.indices(w.shape)
                row = {"x_mm": xs, "exposure_us": ex.get(), "peak": float(m.max() / FULL), "sat_px": int(max((f_ >= FULL).sum() for f_ in frs)),
                       "crop_origin_px": [px - a.hw, py - a.hw], "centroid_px": [float(px - a.hw + (w * xx).sum() / w.sum()),
                                                                               float(py - a.hw + (w * yy).sum() / w.sum())],
                       "signal_adu": float(crop.sum()), "noise_adu": ron, "nfr": a.nfr}
                rows.append(row)
                if len(rows) % 10 == 1:
                    say(f"x {xs:.3f} mm: exposure {row['exposure_us']:.0f} us, peak {row['peak']:.2f}, sat {row['sat_px']}, "
                        f"peak/sum {crop.max() / max(crop.sum(), 1):.4f}")
                (out / "scan.json").write_text(json.dumps({"cmd": a.cmd, "source": "HeNe 632.8 nm attenuated, OD3 on the GC flange",
                                                          "rows": rows}, indent=1))
finally:
    try:
        st.close()
    except Exception:
        pass
    dm.close(); say(f"DM reset to zero and released; {len(rows)} positions in {out}")
    log.close()
