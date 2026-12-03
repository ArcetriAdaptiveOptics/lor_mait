"""[3 Dec 2026, v2 for run B (HeNe) of the F-number campaign, log 20261203: --shs-wheel / --gc-wheel; the wheel is
moved to the GC position for the exposure search, the dark and the GC frames of every state, and back to the SHS
position for every SHS block (as p2_run_v8). Defaults 1 / 1 = the lamp behaviour of v1. Nothing else changed.]
2 Dec 2026, test T1 [10:55 change, after the first check (tilt_104359): SHSWorks abs tilt read 1.45 x the
own spot displacement / 1.7018 mm on the same frames (on 11 Nov they agreed within 1 %); the primary SHS angle is now
the own analysis of raw frames, 2 saved before and 2 after the GC frames of every state (shs_<k>_b0/b1/a0/a1.big);
SHSWorks values kept as a record.] of plan reports/plans/20261202_fnumber_discrepancy.md (log 20261202 §2).
Tilt calibration: sideways shift of the spot on the GC1350 per unit wavefront tilt read by the SHS.

Physics (plan §4): the SHS reads the absolute beam tilt alpha [mrad] after its collimator (SHSWorks items
abs_tilt_x/y, lenslet focal length 1.7018 mm); the focus then moves sideways by y = f_c alpha at the GC focal plane.
f_eff = |dy / d alpha| = m f_c / g (nominal f_c 50 mm). No stage motion and no edge model: GC pixel 4.65 um.
F_tilt = f_eff / (2 R p) with R the SHS rim radius in lenslets and p = 0.075 mm.
Prediction, fixed before the run (R = 18.670 lenslets, 1 Dec; 2 R p = 2.8005 mm): f_eff = 50.00 mm (nominal, F 17.85),
50.39 mm (if the defocus rate, F 17.99, is right), 49.58 mm (if the cone scan, F 17.71, is right). (Equivalent, in the
units of the plan: K = f_eff / p = 0.6667 / 0.6718 / 0.6611 um per nm/lenslet.)

Procedure: DM = base (Fizeau flat) + amp x Noll 2 or Noll 3 of bench/ZernikeCmd.fits rotated by -3.4 deg (amp in nm RMS
of mirror surface); optional pre-hold of the base (--prehold-min) with the SHS defocus logged every minute; GC1350 fixed
at --x mm (3 mm past focus, spot about 40 px wide), full frames, fixed exposure found once, shutter dark at the start;
both cameras at wheel 1 (lamp). Per state (A/B/A order 0, +A, 0, -A, 0, +A, 0, -A, 0 for each mode and amplitude):
settle SETTLE_S, SHS K evaluations (grab + SHSWorks evaluation: abs tilt x / y in mrad, Fringe Zernikes) and one raw
SHS frame saved (own spot analysis possible later), NFR GC frames, SHS K evaluations. GC centroid: dark-subtracted
frame, median of the frame border as residual background, iterative circular window 3 x the second-moment radius.
The DM is reset to zero at the end (driver).
Analysis (fixed now; tilt_cal_analysis.py): GC centroid [um] = M (alpha_x, alpha_y) [mrad] + offset + drift x time,
least squares over all states of one amplitude; f_eff = sqrt(|det M|) [um per mrad = mm] (a rotation / mirror between the two cameras does not change it); the
singular values of M give K per axis. Standard errors from the residuals.
usage: python tilt_cal.py [--x 15.0] [--amps 300 600] [--K 4] [--prehold-min 20] [--first-check]
Output: tilt_<HHMMSS>/ (run.log, states.json, dark.npy, gc_<k>.npy = mean frame of each state, shs_<k>.big raw SHS frame).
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
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "data/20261109/strehl"))
import aberr_bench as ab  # noqa: E402
from relay_align.lab import dm_modes  # noqa: E402
from relay_align.lab.devices import AlpaoDM  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

BASE = "data/20261104/20261104_155713_dm_hold/flatPosition.fits"      # Fizeau flat (as 25 Nov / 1 Dec)
PATTERN = [0, 1, 0, -1, 0, 1, 0, -1, 0]
SETTLE_S, NFR, PIX_UM = 60, 10, 4.65


def centroid(img):
    """Centroid [px] and second-moment radius [px] of the spot: border-median background, iterative circular window."""
    b = np.r_[img[:20].ravel(), img[-20:].ravel(), img[:, :20].ravel(), img[:, -20:].ravel()]
    w = img - np.median(b); Y, X = np.indices(w.shape)
    sm = np.convolve(w.sum(0), np.ones(9) / 9, "same"); cx = float(np.argmax(sm))
    sm = np.convolve(w.sum(1), np.ones(9) / 9, "same"); cy = float(np.argmax(sm)); rad = 60.0
    for _ in range(12):
        m = (X - cx) ** 2 + (Y - cy) ** 2 < rad ** 2; ww = np.where(m, w, 0); ww[ww < 0] = 0; t = ww.sum()
        nx, ny = (ww * X).sum() / t, (ww * Y).sum() / t
        r = np.sqrt((ww * ((X - nx) ** 2 + (Y - ny) ** 2)).sum() / t)
        done = abs(nx - cx) < 1e-3 and abs(ny - cy) < 1e-3; cx, cy, rad = nx, ny, max(3 * r, 10.0)
        if done:
            break
    return float(cx), float(cy), float(r)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--x", type=float, default=15.0)
    ap.add_argument("--amps", type=float, nargs="+", default=[300, 600]); ap.add_argument("--modes", type=int, nargs="+", default=[2, 3])
    ap.add_argument("--K", type=int, default=4); ap.add_argument("--prehold-min", type=float, default=0.0)
    ap.add_argument("--shs-wheel", type=int, default=1); ap.add_argument("--gc-wheel", type=int, default=1)
    ap.add_argument("--first-check", action="store_true", help="stop after the first +A state (dry check of the shift)")
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
    out = HERE / f"tilt_{dt.datetime.now():%H%M%S}"; out.mkdir(); say = ab.Log(out / "run.log")
    zc = dm_modes.rotate_basis(dm_modes.load_zernike_cmd(), -3.4); base = ab.load_cmd(ROOT / BASE)
    res = {"base": BASE, "unit": "amp in nm RMS of mirror surface (ZernikeCmd basis, rotated -3.4 deg)", "x_mm": a.x,
           "K": a.K, "settle_s": SETTLE_S, "nfr": NFR, "pix_um": PIX_UM, "states": [], "prehold": []}
    from relay_align.lab.fw102c import FW102C
    wc = cfg["devices"]["filter_wheel"]; fw = FW102C(wc["ftdi_serial"], wc["positions"]); say("wheel: " + fw.open())
    res["shs_wheel"], res["gc_wheel"] = a.shs_wheel, a.gc_wheel

    def wheel(n):
        got = fw.move(n); time.sleep(0.5)
        if int(got) != n:
            raise RuntimeError(f"wheel read back {got}, wanted {n}")
    wheel(a.shs_wheel); say(f"wheel at {a.shs_wheel} (SHS), GC frames at {a.gc_wheel}")
    sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
    from relay_align.lab.shs_golden import PF
    from relay_align.lab.shs_robust import DialogWatch, ShsLink
    dm = AlpaoDM(cfg["devices"]["dm"]); s_l = ShsLink(timeout_s=30)
    st = MTS50(default_serial()); dw = DialogWatch(); dw.__enter__()
    from vimba import Vimba
    try:
        if not sh.is_open():
            sh.shutter_open(0.5)
        say(f"shutter open: {sh.is_open()}")
        s_l.connect(); s_l.use_items(list(PF)); say("DM: " + dm.open()); say("SHS link connected"); say("stage: " + st.open())
        if not st.is_homed():
            raise RuntimeError("stage not homed")
        dm.send(base); time.sleep(1.0)

        def shs_block(tag, save=None):
            tx, ty, ns, codes, zz = [], [], [], [], []
            wheel(a.shs_wheel)
            for i, f in enumerate(save or []):
                s_l.grab_save(f)
            for _ in range(a.K):
                s_l.grab(); ev = s_l.evaluate(); it = ev["items"]; codes.append(ev["code"])
                tx.append(it.get("abs_tilt_x_mrad", np.nan)); ty.append(it.get("abs_tilt_y_mrad", np.nan))
                ns.append(it.get("n_spots", np.nan)); zz.append(ev["zern_um"])
            say(f"  SHS {tag}: tilt x {np.nanmean(tx):+.5f} +- {np.nanstd(tx, ddof=1):.5f}, y {np.nanmean(ty):+.5f} +- "
                f"{np.nanstd(ty, ddof=1):.5f} mrad, spots {np.nanmean(ns):.0f}, codes {sorted(set(codes))}")
            return {"tx": tx, "ty": ty, "n_spots": ns, "codes": codes, "zern_um": zz, "t": time.time()}

        t_end = time.time() + 60 * a.prehold_min
        while time.time() < t_end:
            s = shs_block(f"pre-hold, {(t_end - time.time()) / 60:.1f} min left"); res["prehold"].append(s); time.sleep(50)
        with Vimba.get_instance() as vmb:
            cam = ab.Cam(vmb, "gc")
            try:
                st.move_to_mm(a.x); time.sleep(0.5); say(f"stage at {st.position_mm():.4f} mm")
                wheel(a.gc_wheel); cam.locate(); cam.win = None
                for _ in range(20):                             # fixed exposure: peak 0.5-0.7 of full scale
                    pk = cam.grab_full().max() / ab.FULL; e = cam.ex.get()
                    if 0.45 < pk < 0.7:
                        break
                    cam.ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), cam.lo, cam.hi)))
                say(f"GC exposure {cam.ex.get():.0f} us, peak {pk:.2f} of full scale"); res["exposure_us"] = float(cam.ex.get())
                sh.shutter_close(0.5); time.sleep(0.5)
                dark = np.mean([cam.grab_full() for _ in range(NFR)], axis=0); np.save(out / "dark.npy", dark.astype(np.float32))
                sh.shutter_open(0.5); time.sleep(0.5); say(f"shutter dark taken, mean {dark.mean():.1f}; shutter open {sh.is_open()}")
                k = 0
                for amp in a.amps:
                    for mode in a.modes:
                        for sgn in PATTERN:
                            t0 = time.time(); v = sgn * amp
                            dm.send(base + (dm_modes.command(zc, {mode: v}) if v else 0)); time.sleep(SETTLE_S)
                            s1 = shs_block("before", [out / f"shs_{k:03d}_b{i}.big" for i in range(2)])
                            wheel(a.gc_wheel); fr = [cam.grab_full() for _ in range(NFR)]; tg = time.time()
                            mx = max(f.max() for f in fr); img = np.mean(fr, axis=0) - dark
                            np.save(out / f"gc_{k:03d}.npy", img.astype(np.float32))
                            cx, cy, r = centroid(img)
                            s2 = shs_block("after", [out / f"shs_{k:03d}_a{i}.big" for i in range(2)])
                            rec = {"k": k, "mode": mode, "amp": v, "abs_amp": amp, "t_gc": tg, "cx_px": cx, "cy_px": cy,
                                   "r_px": r, "peak": float(mx / ab.FULL), "shs_before": s1, "shs_after": s2,
                                   "dur_s": round(time.time() - t0, 1)}
                            res["states"].append(rec)
                            say(f"[{k:3d} Noll {mode} {v:+6.0f}] GC centroid ({cx:8.3f}, {cy:8.3f}) px, r {r:.1f} px, peak "
                                f"{mx / ab.FULL:.2f}; SHS tilt ({np.nanmean(s1['tx'] + s2['tx']):+.5f}, {np.nanmean(s1['ty'] + s2['ty']):+.5f}) mrad")
                            (out / "states.json").write_text(json.dumps(res, indent=1, default=float))
                            k += 1
                            if a.first_check and sgn == 1:
                                say("first check done, stopping"); return
            finally:
                cam.close()
    finally:
        try:
            st.close()
        finally:
            try:
                sh.close()
            finally:
                s_l.close(); dm.close(); dw.__exit__(None, None, None); say("DM reset to zero and released; stage, shutter and SHS released")
                fw.close()
                (out / "states.json").write_text(json.dumps(res, indent=1, default=float))
    say(f"done, results in {out}")


if __name__ == "__main__":
    main()
