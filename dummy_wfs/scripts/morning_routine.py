# -*- coding: utf-8 -*-
"""Dummy LOR morning routine: the same starting state of the board at the start of every bench day (user, 4 Dec 2026).

usage: python dummy_wfs/scripts/morning_routine.py [--setup default|last|<file>] [--psm-cal default|last|<file>]
           [--fco-cal default|last|<file>] [--stretch-cycles N] [--no-camera] [--simulate] [--note TEXT]
           [--align [--settle-s 60]]

What it does (devices from dummy_wfs/config/lab_config.yaml; a device with backend `none` is SKIPPED, not an error):
 1. FCO (L505): homing (reference move `reference_mode`, e.g. FRF), referenced state and position read back;
 2. PSM (S330): stretch of the piezos, `stretch_cycles` sweeps per axis from the start to the end of the travel the
    controller reports (other axis at mid travel), every position read back; ends at mid travel;
 3. board setup (`board_setup_default` of lab_config.yaml, or --setup): FCO and PSM positions ('mid' = middle of
    the travel), REF WFS camera pixel format, ROI, exposure, gain; every value read back; one frame of the REF WFS
    camera with its level (max / full scale, saturated fraction) saved as FITS with the state in the header;
 4. loop calibrations: PSM (pupil position on the REF WFS vs PSM position) and FCO (Z4 vs FCO position) loaded and
    checked (`calibration_default` of lab_config.yaml or --psm-cal / --fco-cal; null = newest file); status
    OK / MISSING / INVALID, file, age in days;
 5. (only with --align) after --settle-s seconds (piezo creep after the stretch), the focus loop with the FCO and the
    pupil loop with the PSM on the REF WFS (lor_mait.dummy_wfs.loops; same as dummy_wfs/scripts/align_loops.py both):
    status OK, LIMIT (target outside the travel, e.g. Z4 = 0 on 4 Dec 2026), NOT_CONVERGED -> WARN.
Nothing is left moving; the stages keep the setup positions, the camera keeps the setup settings (volatile).
Output: data/YYYYMMDD/YYYYMMDD_HHMMSS_dummy_morning/: run.log (line by line), routine.json, ref_wfs_frame.fits.
--simulate: simulated PSM and FCO (any backend), no camera (no hardware: allowed in OFFLINE mode).
Exit code 0 if no step FAILED (SKIPPED / MISSING are reported, they do not fail the routine).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs.stages import make_stage, mid_travel  # noqa: E402
from lor_mait.paths import dummy_config, run_dir  # noqa: E402

import yaml  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--setup", default="default", help="board setup: default | last | file name or path")
    ap.add_argument("--psm-cal", default="default", help="PSM calibration: default | last | file name or path")
    ap.add_argument("--fco-cal", default="default", help="FCO calibration: default | last | file name or path")
    ap.add_argument("--stretch-cycles", type=int, default=None, help="PSM sweeps per axis (default: configuration)")
    ap.add_argument("--no-camera", action="store_true", help="do not open the REF WFS camera")
    ap.add_argument("--simulate", action="store_true", help="simulated PSM and FCO, no camera")
    ap.add_argument("--config", default=str(dummy_config()))
    ap.add_argument("--note", default="")
    ap.add_argument("--align", action="store_true",
                    help="step 5: focus and pupil loops on the REF WFS after the setup (lor_mait.dummy_wfs.loops)")
    ap.add_argument("--settle-s", type=float, default=60.0,
                    help="wait before step 5 (piezo creep after the stretch, 4 Dec 2026)")
    a = ap.parse_args(argv)
    if (ROOT / ".claude" / "OFFLINE").exists() and not a.simulate:
        raise SystemExit("OFFLINE mode: no bench (use --simulate)")
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    dev = cfg["devices"]
    out = run_dir("dummy_morning_sim" if a.simulate else "dummy_morning", cfg)
    log = out / "run.log"

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(t + "\n")

    def r(d: dict) -> dict:
        return {k: round(v, 5) for k, v in d.items()}

    res: dict = {"stamp": out.name[:15], "bench": "Dummy LOR", "simulate": a.simulate, "note": a.note,
                 "config": str(Path(a.config).resolve().relative_to(ROOT)) if Path(a.config).resolve().is_relative_to(ROOT) else a.config,
                 "steps": {}}
    st = res["steps"]
    p("Dummy LOR morning routine ->", out, "| simulate" if a.simulate else "", "|", a.note)

    fco = make_stage(dev.get("fco", {}), "FCO", a.simulate)
    psm = make_stage(dev.get("psm", {}), "PSM", a.simulate)
    cam = None
    try:
        # ------------------------------------------------------------ 1. FCO homing
        s1 = st["1_fco_homing"] = {"status": "SKIPPED"}
        if fco is None:
            s1["why"] = "FCO backend none (not driven yet)"
            p("1. FCO homing: SKIPPED (backend none)")
        else:
            try:
                s1["idn"] = fco.open()
                p("1. FCO opened:", s1["idn"], "| limits", fco.limits(), fco.units)
                s1["position_before"] = r(fco.position())
                if fco.needs_reference():
                    t0 = time.time()
                    fco.reference()
                    s1["homing_s"] = round(time.time() - t0, 2)
                s1["referenced"] = fco.is_referenced()
                s1["position_after"] = r(fco.position())
                s1["limits"] = fco.limits()
                s1["status"] = "OK" if all(s1["referenced"].values()) else "FAIL"
                p("1. FCO homing", s1["status"], "| referenced", s1["referenced"], "| position",
                  s1["position_after"], "| took", s1.get("homing_s", "-"), "s")
            except Exception as e:
                s1.update(status="FAIL", why=repr(e)); p("1. FCO homing FAILED:", repr(e)); traceback.print_exc()

        # ------------------------------------------------------------ 2. PSM stretch
        s2 = st["2_psm_stretch"] = {"status": "SKIPPED"}
        if psm is None:
            s2["why"] = "PSM backend none (not driven yet)"
            p("2. PSM stretch: SKIPPED (backend none)")
        else:
            try:
                s2["idn"] = psm.open()
                lim = psm.limits(); mid = mid_travel(psm)
                n = a.stretch_cycles if a.stretch_cycles is not None else int(dev["psm"].get("stretch_cycles", 3))
                s2.update(limits=lim, cycles=n, units=psm.units, moves=[])
                p("2. PSM opened:", s2["idn"], "| limits", lim, psm.units, "|", n, "sweeps per axis")
                psm.move(mid)
                worst = 0.0
                t0 = time.time()
                for k in range(n):
                    for ax in psm.axes:
                        for end in lim[ax]:
                            tgt = dict(mid); tgt[ax] = end
                            got = psm.move(tgt)
                            err = abs(got[ax] - end); worst = max(worst, err)
                            s2["moves"].append({"cycle": k, "axis": ax, "target": end, "read_back": round(got[ax], 5)})
                    p(f"2. PSM sweep {k + 1}/{n} done | largest |read back - target| so far {worst:.4g} {psm.units}")
                s2["end_position"] = r(psm.move(mid))
                s2.update(duration_s=round(time.time() - t0, 2), worst_error=worst, status="OK")
                p("2. PSM stretch OK |", 2 * n * len(psm.axes), "end-to-end moves in", s2["duration_s"], "s | at mid",
                  s2["end_position"])
            except Exception as e:
                s2.update(status="FAIL", why=repr(e)); p("2. PSM stretch FAILED:", repr(e)); traceback.print_exc()

        # ------------------------------------------------------------ 3. board setup
        s3 = st["3_board_setup"] = {"status": "OK", "devices": {}}
        try:
            sf = BS.pick_setup(a.setup, cfg)
            setup = BS.load_setup(sf)
            s3["file"] = str(sf.relative_to(ROOT)) if sf.is_relative_to(ROOT) else str(sf)
            s3["name"] = setup.get("name"); s3["note"] = setup.get("note")
            p("3. board setup", s3["file"], "|", setup.get("note", ""))
        except Exception as e:
            setup = None
            s3.update(status="FAIL", why=repr(e)); p("3. board setup not loaded:", repr(e))
        if setup is not None:
            for name, stage, ok_before in (("fco", fco, st["1_fco_homing"]["status"] in ("OK",)),
                                           ("psm", psm, st["2_psm_stretch"]["status"] in ("OK",))):
                spec = setup["devices"].get(name)
                d = s3["devices"][name] = {"spec": spec}
                if spec is None or spec.get("skip"):
                    d["status"] = "SKIPPED"; d["why"] = "not in the setup"; continue
                if stage is None:
                    d["status"] = "SKIPPED"; d["why"] = "backend none"; p(f"3. {name.upper()}: SKIPPED (backend none)"); continue
                if not ok_before:
                    d["status"] = "SKIPPED"; d["why"] = "step 1/2 failed"; p(f"3. {name.upper()}: not moved (step 1/2 failed)")
                    s3["status"] = "FAIL"; continue
                try:
                    tgt = BS.resolve_position(spec.get("position", "mid"), stage.axes, stage.limits())
                    got = stage.move(tgt)
                    d.update(target=r(tgt), read_back=r(got), units=stage.units, status="OK")
                    p(f"3. {name.upper()} at", d["read_back"], stage.units, "(target", d["target"], ")")
                except Exception as e:
                    d.update(status="FAIL", why=repr(e)); s3["status"] = "FAIL"; p(f"3. {name.upper()} FAILED:", repr(e))
            # REF WFS camera
            spec = setup["devices"].get("ref_wfs_cam")
            d = s3["devices"]["ref_wfs_cam"] = {"spec": spec}
            ccfg = dev.get("ref_wfs_cam", {})
            if spec is None or spec.get("skip"):
                d["status"] = "SKIPPED"; d["why"] = "not in the setup"
            elif a.no_camera or a.simulate or ccfg.get("backend", "vimba") == "none":
                d["status"] = "SKIPPED"; d["why"] = "--no-camera / --simulate / backend none"
                p("3. REF WFS camera: SKIPPED")
            else:
                try:
                    from lor_mait.dummy_wfs.alvium import ref_wfs_camera
                    cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None)   # the setup decides these
                    d["opened"] = cam.open()
                    ap_ = BS.apply_camera_setup(cam, spec)
                    d.update(read_back=ap_["read_back"], warnings=ap_["warnings"])
                    p("3. REF WFS camera", d["opened"], "| read back", ap_["read_back"])
                    for w in ap_["warnings"]:
                        p("3.   warning:", w)
                    img = cam.grab()
                    fs = BS.full_scale(ap_["read_back"]["pixel_format"])   # 15:35: was 255 for any format but Mono8
                    lev = BS.frame_stats(img, fs)
                    d["frame"] = lev
                    try:
                        d["temperature_C"] = float(cam.feature("DeviceTemperature").get())
                    except Exception:
                        pass
                    # any pixel at full scale is a clipped lenslet spot (4 Dec 14:40: a 1e-4 threshold let 1081 pass)
                    if lev["n_saturated_light"] > 0:
                        d["warnings"].append(f"{lev['n_saturated_light']} pixels of light at full scale: lower the exposure or the light")
                    elif lev["max_light_over_fs"] < 0.2:
                        d["warnings"].append(f"max {lev['max_over_fs']:.2f} of full scale: faint (source? shutter?)")
                    p("3. REF WFS frame | max/FS (hot pixels excluded)", round(lev["max_light_over_fs"], 3),
                      "| saturated pixels of light", lev["n_saturated_light"], "| hot pixels", lev["n_hot"], "| median", lev["median"], "| T", d.get("temperature_C"))
                    from astropy.io import fits
                    h = fits.Header()
                    h["BENCH"] = "Dummy LOR"; h["CAMERA"] = ccfg.get("model", ""); h["CAMID"] = ccfg.get("camera_id", "")
                    h["DATE-OBS"] = dt.datetime.now().isoformat(timespec="seconds")
                    h["EXPTIME"] = (ap_["read_back"]["exposure_us"] * 1e-6, "s")
                    h["GAIN_DB"] = ap_["read_back"]["gain_db"]
                    h["PIXFMT"] = ap_["read_back"]["pixel_format"]
                    h["ROI"] = str(ap_["read_back"]["roi"])
                    h["SETUP"] = s3.get("name", "")
                    h["SOURCE"] = setup.get("source", "")
                    for nm in ("fco", "psm"):
                        for ax, v in (s3["devices"].get(nm, {}).get("read_back") or {}).items():
                            h[f"{nm.upper()}_{ax}"[:8]] = v
                    if "temperature_C" in d:
                        h["CAMTEMP"] = d["temperature_C"]
                    fits.PrimaryHDU(img.astype("uint8" if fs == 255 else "uint16"), h).writeto(out / "ref_wfs_frame.fits")
                    d["file"] = "ref_wfs_frame.fits"
                    d["status"] = "WARN" if d["warnings"] else "OK"
                except Exception as e:
                    d.update(status="FAIL", why=repr(e)); s3["status"] = "FAIL"; p("3. REF WFS camera FAILED:", repr(e))
                    traceback.print_exc()
            lo = setup["devices"].get("lo_wfs_cam") or {}
            s3["devices"]["lo_wfs_cam"] = {"status": "SKIPPED", "why": "skip in the setup" if lo.get("skip")
                                           else "LO WFS camera not driven yet"}
            if s3["status"] == "OK" and any(v.get("status") == "WARN" for v in s3["devices"].values()):
                s3["status"] = "WARN"

        # ------------------------------------------------------------ 4. loop calibrations
        s4 = st["4_calibrations"] = {}
        for loop, which, stage in (("psm", a.psm_cal, psm), ("fco", a.fco_cal, fco)):
            c = BS.load_calibration(loop, cfg, which)
            if c["status"] == "OK" and stage is not None and getattr(stage, "opened", True):
                try:   # the calibration must speak of axes and positions this stage has
                    lim = stage.limits(); dd = c["data"]
                    axes = dd["psm_axes"] if loop == "psm" else [dd["fco_axis"]]
                    unit = dd["psm_units"] if loop == "psm" else dd["fco_units"]
                    bad = [str(x) for x in axes if str(x) not in lim]
                    if bad:
                        c.update(status="INVALID", why=f"axes {bad} not on the stage ({list(lim)})")
                    elif unit != stage.units:
                        c.update(status="INVALID", why=f"units {unit} != stage units {stage.units}")
                except Exception as e:
                    c["check_error"] = repr(e)
            s4[loop] = {k: v for k, v in c.items() if k != "data"} | ({"data": c["data"]} if "data" in c else {})
            p(f"4. {loop.upper()} calibration:", c["status"], "|", c.get("file", ""), "|",
              f"age {c.get('age_days')} d" if c["status"] == "OK" else c.get("why", ""))
        # ------------------------------------------------------------ 5. alignment loops (optional)
        s5 = st["5_align"] = {"status": "SKIPPED", "why": "not asked (--align)"}
        if a.align:
            cal_ok = {lp: s4.get(lp, {}).get("status") == "OK" for lp in ("psm", "fco")}
            cam_ok = cam is not None and s3["devices"].get("ref_wfs_cam", {}).get("status") in ("OK", "WARN")
            if not (cam_ok and all(cal_ok.values()) and fco is not None and psm is not None):
                s5["why"] = f"needs camera {cam_ok}, calibrations {cal_ok} and both stages"
                p("5. alignment: SKIPPED |", s5["why"])
            else:
                try:
                    from lor_mait.dummy_wfs import loops
                    fs = BS.full_scale(s3["devices"]["ref_wfs_cam"]["read_back"]["pixel_format"])
                    p(f"5. alignment: waiting {a.settle_s:.0f} s (piezo creep after the stretch)")
                    time.sleep(a.settle_s)
                    s5["focus"] = loops.focus(fco, cam.grab, fs, s4["fco"]["data"], log=lambda *x: p("5.", *x))
                    s5["pupil"] = loops.centre_pupil(psm, cam.grab, fs, s4["psm"]["data"], log=lambda *x: p("5.", *x))
                    st5 = (s5["focus"]["status"], s5["pupil"]["status"])
                    s5["status"] = "OK" if all(v in ("OK", "LIMIT") for v in st5) else "WARN"
                    s5["why"] = f"focus {st5[0]}, pupil {st5[1]}"
                    p("5. alignment", s5["status"], "|", s5["why"], "| FCO", s5["focus"]["final_fco"], "Z4",
                      round(s5["focus"]["final_z4_nm"]), "nm | PSM", s5["pupil"]["final_psm"], "error",
                      s5["pupil"]["final_error"], "lenslet")
                except Exception as e:
                    s5.update(status="FAIL", why=repr(e)); p("5. alignment FAILED:", repr(e)); traceback.print_exc()
    finally:
        for s in (fco, psm):
            if s is not None:
                try:
                    s.close()
                except Exception as e:
                    p("close", getattr(s, "name", s), "failed:", repr(e))
        if cam is not None:
            try:
                cam.close()
            except Exception as e:
                p("camera close failed:", repr(e))
        summary = {k: v.get("status", "-") for k, v in st.items() if k != "4_calibrations"}
        summary.update({f"4_cal_{k}": v["status"] for k, v in st.get("4_calibrations", {}).items()})
        res["summary"] = summary
        (out / "routine.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        p("summary:", summary)
        p("done ->", out)
    return 1 if "FAIL" in res["summary"].values() else 0


if __name__ == "__main__":
    sys.exit(main())
