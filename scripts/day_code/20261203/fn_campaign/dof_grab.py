"""3 Dec 2026, F-number campaign run B2 (HeNe), method M5 depth of focus / through-focus stack (plan
reports/plans/20261202_fnumber_campaign_final_layout.md §4.1, §11.2; log 20261203). Copy of otf_grab.py (M6) with the
frame loop replaced by a stage scan: positions x0 - half .. x0 + half in steps of --step (default +-3 mm, 0.05 mm =
121 positions), --nfr frames per position (default 20) of the 256 x 256 px window located at x0, exposure set once at
x0 for a peak of 0.5-0.7 of full scale and fixed for the whole scan (so the peak falls off focus; nothing saturates).
One uint16 FITS cube per position (header STAGEPOS read back, TIME, exposure, window, source, wheel), a shutter dark of
100 frames at the end. The DM is not touched (a dm_hold of the Fizeau flat must be running). The pupil apodisation is
taken from the raw SHS frames grabbed just before and after (shs_golden measure, in the sequence).
usage: python dof_grab.py --x 11.80 --source HeNe --wheel 6 [--half 3.0] [--step 0.05] [--nfr 20]
Output: dof_<HHMMSS>/ (run.log, pos_<iii>.fits, dark.fits, meta.json).
"""
import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "data/20261109/strehl"))
import aberr_bench as ab  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--x", type=float, nargs="?", default=None, const=None); ap.add_argument("--source", required=True)
    ap.add_argument("--half", type=float, default=3.0); ap.add_argument("--step", type=float, default=0.05); ap.add_argument("--nfr", type=int, default=20); ap.add_argument("--wheel", type=int, default=1)
    a = ap.parse_args()
    from astropy.io import fits
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
    out = HERE / f"dof_{dt.datetime.now():%H%M%S}"; out.mkdir(); say = ab.Log(out / "run.log")
    from relay_align.lab.fw102c import FW102C
    wc = cfg["devices"]["filter_wheel"]; fw = FW102C(wc["ftdi_serial"], wc["positions"]); say("wheel: " + fw.open())
    try:
        got = fw.move(a.wheel); time.sleep(0.5); say(f"wheel at {got}")
        if got != a.wheel:
            raise RuntimeError("wheel read back wrong")
    finally:
        fw.close()
    sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open(); st = MTS50(default_serial())
    from vimba import Vimba
    if a.x is None:  # 21:3x fix: run_A.sh x_focus globbed run_* and hit run_A_launcher.out, so --x came empty
        import glob as _g
        r = sorted(p for p in _g.glob(str(Path(__file__).resolve().parent / "run_[0-9]*")) if Path(p).is_dir())[-1]
        st_ = json.load(open(Path(r) / "states.json"))["states"]
        a.x = float(np.mean([q["x_r2"] for q in st_ if q["amp"] == 0 and not q.get("warmup")]))
        say(f"--x empty: best focus {a.x:.3f} mm from {Path(r).name} (amp-0 states, warm-up excluded)")
    meta = {"x_mm": a.x, "source": a.source, "wheel": a.wheel, "half_mm": a.half, "step_mm": a.step, "nfr": a.nfr, "positions": []}
    try:
        if not sh.is_open():
            sh.shutter_open(0.5)
        say(f"shutter open: {sh.is_open()}"); say("stage: " + st.open())
        if not st.is_homed():
            raise RuntimeError("stage not homed")
        st.move_to_mm(a.x); time.sleep(0.5); xr = st.position_mm(); say(f"stage at {xr:.4f} mm"); meta["x_read_mm"] = xr
        with Vimba.get_instance() as vmb:
            cam = ab.Cam(vmb, "gc", roi=128)            # 256 x 256 window as otf_acquire.py (28 Oct)
            try:
                cam.locate()
                for _ in range(25):
                    pk = max(f.max() for f in cam.frames(3)) / ab.FULL; e = cam.ex.get()
                    if 0.5 < pk < 0.7:
                        break
                    cam.ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), cam.lo, cam.hi)))
                e = float(cam.ex.get()); meta.update(exposure_us=e, peak=float(pk), win=[int(cam.cut[0]), int(cam.cut[1])])
                say(f"exposure {e:.0f} us, peak {pk:.2f}, window origin {cam.cut}")
                hdr = {"STAGEPOS": xr, "EXPUS": e, "WINY0": int(cam.cut[0]), "WINX0": int(cam.cut[1]), "SOURCE": a.source,
                       "WHEEL": a.wheel, "CAMERA": "GC1350 192.168.34.111"}
                nsat = 0; xs = a.x + np.arange(-a.half, a.half + a.step / 2, a.step)
                for i, xp in enumerate(xs):
                    st.move_to_mm(float(xp)); time.sleep(0.3); xq = st.position_mm()
                    t0 = time.time(); fr = cam.frames(a.nfr); ns = sum(int(f.max() >= ab.FULL) for f in fr); nsat += ns
                    h = fits.PrimaryHDU(np.array(fr).astype(np.uint16))
                    for k, v in dict(hdr, STAGEPOS=xq, TSTART=t0, TEND=time.time()).items():
                        h.header[k] = v
                    h.writeto(out / f"pos_{i:03d}.fits"); pk = max(f.max() for f in fr) / ab.FULL
                    meta["positions"].append({"i": i, "x_set": float(xp), "x_read": xq, "peak": float(pk), "n_sat": ns})
                    if i % 10 == 0:
                        say(f"pos {i:3d}/{len(xs)}: x {xq:.4f} mm, peak {pk:.2f}, saturated frames {ns}")
                st.move_to_mm(a.x); time.sleep(0.3)
                meta["n_saturated_frames"] = nsat
                sh.shutter_close(0.5); time.sleep(0.5); dk = cam.frames(100); sh.shutter_open(0.5); time.sleep(0.5)
                h = fits.PrimaryHDU(np.array(dk).astype(np.uint16))
                for k, v in dict(hdr, DARK=True).items():
                    h.header[k] = v
                h.writeto(out / "dark.fits"); say(f"dark 100 frames, mean {np.mean(dk):.1f}; shutter open {sh.is_open()}")
                if not sh.is_open():
                    raise RuntimeError("shutter did not reopen")
            finally:
                cam.close()
    finally:
        try:
            st.close()
        finally:
            sh.close(); (out / "meta.json").write_text(json.dumps(meta, indent=1))
    say(f"done, {out}")


if __name__ == "__main__":
    main()
