"""Exit pupil of the LAS output (30 Oct 2026, no part moved by hand): quality and axial position.

1. Quality: DM on CMD; GC1350 at stage x = XPUP (defocused beam = geometric shadow of the pupil, Fresnel number ~50):
   mean of NFR frames saved; SHS power-density map (field 40) saved. Analysis in exit_pupil_analysis.py.
2. Axial position: the DM is the stop, so tilting it (KL modes 0 / 1, +-AMP um of surface) is equivalent to a change
   of field: the output focus moves by delta and the chief ray from the exit pupil to the new focus point is displaced
   by delta (1 - s / L) at a distance s upstream of the focus (L: exit pupil distance, positive upstream). The GC
   centroid is measured at stage positions XS for tilts 0, +KL0, -KL0, +KL1, -KL1 (interleaved, NREP cycles, so slow
   drifts cancel); the differential (+) - (-) cancels the stage-axis angle.
Stage: x = 0 at the extra-focal end; x grows upstream (towards the exit pupil); output focus at x ~ 3.2 mm.
Usage (from relay_align/): python data/20261030/pupil/exit_pupil.py CMD.fits [--amp 2.0 --nrep 2 --nfr 5]
Writes data/20261030/pupil/exit_pupil_<HHMMSS>/ (pupil_gc.npy, shs_intensity.npy, tilt.json, frames of the far positions).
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

OUT0 = Path(__file__).resolve().parent; ROOT = OUT0.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import AlpaoDM, ShsWorksSensor  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--amp", type=float, default=2.0)
ap.add_argument("--nrep", type=int, default=2); ap.add_argument("--nfr", type=int, default=5)
ap.add_argument("--xpup", type=float, default=30.0)
ap.add_argument("--no-shs", action="store_true", help="skip the SHS map (e.g. SHSWorks busy)")
ap.add_argument("--xs", type=float, nargs="+", default=[3.2, 13.0, 23.0, 33.0, 43.0, 49.0])
a = ap.parse_args()
IP, FULL = "192.168.34.111", 4095.0
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
K = fits.getdata(ROOT / "bench" / "KL_20261015" / "KLCmd_1um.fits").astype(float)
base = np.asarray(fits.getdata(a.cmd), float).ravel()
TILTS = {"0": np.zeros(97), "+KL0": a.amp * K[0], "-KL0": -a.amp * K[0], "+KL1": a.amp * K[1], "-KL1": -a.amp * K[1]}
out = OUT0 / f"exit_pupil_{dt.datetime.now():%H%M%S}"; out.mkdir()
log = open(out / "run.log", "a", encoding="utf-8")


def say(m):
    line = f"{dt.datetime.now():%H:%M:%S}  {m}"; print(line, flush=True); log.write(line + "\n"); log.flush()


say(f"cmd {a.cmd}; tilt +-{a.amp} um KL0/KL1; max |cmd| {max(np.abs(base + v).max() for v in TILTS.values()):.3f} "
    f"(max_cmd {cfg['devices']['dm']['max_cmd']}); positions {a.xs}; pupil view at x = {a.xpup}")
dm = AlpaoDM(cfg["devices"]["dm"]); st = MTS50(default_serial()); res = {"cmd": a.cmd, "amp_um": a.amp, "xs": a.xs, "rows": []}
try:
    say("DM: " + dm.open()); dm.send(base); time.sleep(1.0)
    if not a.no_shs:
        shs = ShsWorksSensor(cfg["devices"]["shs"])
        try:
            say("SHS: " + shs.open()); z = shs.zernikes_nm(); I = shs.intensity_map()
            np.save(out / "shs_intensity.npy", I.astype(np.float32)); res["shs_zernike_nm"] = z
        finally:
            shs.close()
    say(st.open())
    if not st.is_homed():
        st.home()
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

            def autoexp():
                for _ in range(20):
                    f = grab(); pk = ndimage.median_filter(f, 3).max() / FULL; e = ex.get()   # peak, hot pixels removed
                    if f.max() >= FULL and e > lo * 1.001:
                        ex.set(max(lo, e * 0.5)); continue
                    if 0.4 <= pk <= 0.75 or (pk < 0.4 and e >= hi * 0.999):
                        return
                    ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), lo, hi)))

            def clean(m):
                bg = np.median(np.r_[m[:30, :30].ravel(), m[:30, -30:].ravel(), m[-30:, :30].ravel(), m[-30:, -30:].ravel()])
                return m - bg

            def centroid(m):
                # light above 10 % of the (smoothed) peak, largest connected blob, dilated by 5 px: works for the
                # focal spot and for the large defocused beam alike
                c = clean(m); sm = ndimage.uniform_filter(c, 3); blob = sm > 0.1 * sm.max()
                lab, n = ndimage.label(blob); blob = lab == (1 + np.argmax(ndimage.sum(blob, lab, range(1, n + 1))))
                blob = ndimage.binary_dilation(blob, iterations=5); w = np.where(blob, np.clip(c, 0, None), 0); Y, X = np.indices(c.shape)
                touches = bool(w[:3].any() or w[-3:].any() or w[:, :3].any() or w[:, -3:].any())
                return float((w * X).sum() / w.sum()), float((w * Y).sum() / w.sum()), float(w.sum()), touches

            # 1. pupil view
            xs_ = st.move_to_mm(a.xpup); time.sleep(0.3); autoexp()
            m = np.mean([grab() for _ in range(3 * a.nfr)], 0); np.save(out / "pupil_gc.npy", m.astype(np.float32))
            res["pupil_view"] = {"x_mm": xs_, "exposure_us": ex.get(), "peak": float(m.max() / FULL)}
            say(f"pupil view at x {xs_:.3f} mm saved (exposure {ex.get():.0f} us)")
            # 2. tilt scan, interleaved at each stage position
            for x in a.xs:
                xs_ = st.move_to_mm(x); time.sleep(0.3)
                dm.send(base); time.sleep(0.3); autoexp()
                for rep in range(a.nrep):
                    for name, v in TILTS.items():
                        dm.send(base + v); time.sleep(0.3)
                        frs = [grab() for _ in range(a.nfr)]
                        sat = int(max((f >= FULL).sum() for f in frs)); m = np.mean(frs, 0)
                        cx, cy, s, tch = centroid(m)
                        res["rows"].append({"x_mm": xs_, "rep": rep, "tilt": name, "cx": cx, "cy": cy, "sum": s, "touches_border": tch,
                                            "sat_px": sat, "exposure_us": ex.get()})
                        if rep == 0 and x in (a.xs[0], a.xs[-1]):
                            np.save(out / f"x{xs_:06.2f}_{name}.npy", m.astype(np.float32))
                dm.send(base)
                r0 = [r for r in res["rows"] if r["x_mm"] == xs_]
                d0 = np.mean([r["cx"] for r in r0 if r["tilt"] == "+KL0"]) - np.mean([r["cx"] for r in r0 if r["tilt"] == "-KL0"])
                d1 = np.mean([r["cy"] for r in r0 if r["tilt"] == "+KL1"]) - np.mean([r["cy"] for r in r0 if r["tilt"] == "-KL1"])
                say(f"x {xs_:.2f} mm: exposure {ex.get():.0f} us; (+)-(-) KL0 dx {d0:+.2f} px, KL1 dy {d1:+.2f} px; "
                    f"border {any(r['touches_border'] for r in r0)}, sat {max(r['sat_px'] for r in r0)}")
                (out / "tilt.json").write_text(json.dumps(res, indent=1))
finally:
    try:
        st.close()
    except Exception:
        pass
    dm.close(); say("DM reset to zero and released")
    (out / "tilt.json").write_text(json.dumps(res, indent=1)); log.close()
