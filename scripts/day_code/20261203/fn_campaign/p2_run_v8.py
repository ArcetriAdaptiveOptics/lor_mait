"""Review P2 variant b (plan reports/plans/20261110_p2_defocus_rate.md, log 20261110 Â§3): output F-number from the
defocus rate. Source SLS201 lamp, wheel 1 (user, 10 Nov); SHS and GC1350 see the beam together through the pellicle.

Per state of ORDER (DM = SHS flat + amp x Noll 4 of bench/ZernikeCmd.fits rotated by -3 deg; amp in nm RMS of mirror
surface, the unit of the basis), in one DM hold:
  1. SHS: K maps (fixed mask from state 0), own fit of W = piston + tilts + c r^2 + two astigmatisms on the lenslet grid
     (c in nm per lenslet^2), plus the SHSWorks Z4;
  2. GC1350 focus scan on the MTS50: sharpness S and second-moment radius per position (3 frames each); best focus =
     parabola vertex of S (5 points around the peak) and of r2 (5 points around the minimum);
  3. SHS again: K maps.
The first state of each sign gets a coarse scan (+-3 mm in 0.25 mm) before the fine scan (+-0.6 mm in 0.1 mm); later
states are centred on the linear prediction from the states already measured.
Prerequisite (separate commands, logged): shs_golden apply --source SLS201; shs_golden measure 3 p2rim --source SLS201
(dark into field 34, raw frames for the rim fit). The shutter must be open.
Output: run_<HHMMSS>/ (run.log line by line, states.json after every state, gc_<k>_scan.npz with the S / r2 curves).
The DM is reset to zero at the end (driver).
Version 2 (11 Nov, log 20261111 §1; v1 = p2_run.py): the v1 scatter (108 um) came from the focus estimate (scan +-0.6 mm,
5-point vertex, 3 frames) and the DM defocus drifted inside a hold. Changes: scan +-1.2 mm in 0.15 mm, 6 frames per
position, one SHS map at every stage position (time stamped, c_scan), 10 s settling after each DM step, start
positions from v1 (no coarse scan). The analysis fits one parabola to the whole curve.
Version 3 (11 Nov, log 20261111 section 3): in v2 every best focus lay 0.13-0.89 mm above the scan centre (the DM offset
had moved since v1) and the result depended on the focus estimator. Change: the scan is centred on the focus
predicted from the SHS curvature read just before it, x = 5.94 - 0.8825 c [mm] (line of v2), settling 20 s.
Analysis fixed before the run: primary = one parabola through the whole r2 curve; cross-check = sharpness within
0.75 mm of its peak; all best focuses must lie within 0.45 mm of the scan centre.
usage: python p2_run_v3.py [--K 2]

Version 4 (25 Nov 2026, log 20261125 §3, plan reports/plans/20261125_p2_defocus_fieldlens.md): field lens in, HeNe,
SHS direct and GC1350 in reflection (layout of 18 Nov). Changes from v3:
  - base = Fizeau flat (held by the DM before the run, settled); Noll 4 of the basis rotated by -3.4 deg (new mapping;
    the angle does not matter for the defocus);
  - HeNe: the SHS reads at wheel SHS_WHEEL (1), the GC near focus needs wheel GC_WHEEL (6): the wheel is switched
    between the SHS blocks and the GC scan; hence no SHS map at every stage position (c_scan empty);
  - the start position is found by a coarse scan (+-3 mm, 0.25 mm) until two amplitudes have a focus, then predicted
    from the line x_S against the SHS c of the states measured (sign and slope not assumed);
  - a fine scan whose minimum lies at the edge is re-centred once.
Version 5 (25 Nov 17:22, log 20261125 §3.4): identical to v4 except SETTLE_S = 120 s after each DM step: in run 1 (v4,
20 s) the SHS curvature drifted between the reading before and after the scan (DM creep), and the F-number from c before
(18.4) and from c after (17.6) differed by 4.6 % on the first 5 states.
usage: python p2_run_v5.py [--K 2] [--x0 12.0] [--shs-wheel 1] [--gc-wheel 6]
Version 6 (1 Dec 2026, log 20261201 §2): copy of v5 (data/20261125/p2_defocus/p2_run_v5.py), only changes: --source
(recorded in states.json; v5 wrote "HeNe" fixed), defaults --shs-wheel 1 --gc-wheel 1 for the SLS201 lamp (both
cameras at wheel 1 as on 11 Nov), results in run_<HHMMSS>/ next to this script. Measurement and analysis unchanged.
usage: python p2_run_v6.py --source SLS201 [--K 2] [--x0 12.0]
Version 7 (2 Dec 2026, test T2 of plan reports/plans/20261202_fnumber_discrepancy.md, log 20261202 §2): copy of v6 with
one SHS map at every stage position of the fine scan (c_scan / t_scan filled, as v2-v3 of 11 Nov), possible because
with the lamp both cameras read at wheel 1 (the wheel does not move); everything else unchanged.
usage: python p2_run_v7.py --source SLS201
Version 8 (2 Dec 2026 15:50, F-number campaign, plan reports/plans/20261202_fnumber_campaign_final_layout.md §5 and §11,
log 20261202 §5): copy of v7 (data/20261202/discrepancy/p2_run_v7.py), measurement unchanged, plus:
  - a warm-up state (amp 0, "warmup": true in states.json) before the 16 states of v7; it is excluded from the
    analysis (in T2 the first state was the zero-defocus outlier);
  - every GC1350 frame of every fine scan saved: gc_<k>_frames.fits (uint16 cube, the 192 x 192 px window used by the
    metrics, NFR frames per stage position; header: window origin, exposure, state, amplitude, source; extension
    POS = encoder position and time of each frame);
  - a shutter dark of NFR frames at the exposure of each state after its fine scan (gc_<k>_dark.fits), shutter read
    back open before the SHS block that follows (the run stops if it does not reopen);
  - every SHSWorks map used for c saved: shs_<k>_maps.npz (before, during scan, after; values on the fixed mask
    shs_mask.npy).
usage: python p2_run_v8.py --source SLS201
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
from dm_flatten_shs import ShsWavefront  # noqa: E402
from relay_align.lab import dm_modes  # noqa: E402
from relay_align.lab.devices import AlpaoDM  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

ORDER = [0, 0, 200, -100, -200, 100, 0, -200, 100, 200, -100, 0, 100, -200, -100, 200, 0]   # v8: k = 0 warm-up
WARMUP = {0}
BASE = "data/20261104/20261104_155713_dm_hold/flatPosition.fits"      # Fizeau flat (v4)
FINE_HALF, FINE_STEP, COARSE_HALF, COARSE_STEP, NFR = 1.2, 0.15, 5.0, 0.25, 6     # v4: coarse +-5 mm
XP = {0: 5.65, 200: 2.75, -100: 6.98, -200: 8.33, 100: 4.27}   # mean best focus per step in run_120850 (v1)
SETTLE_S = 120                         # v5: 120 s (v4: 20 s)
ab.LAM_UM = 0.65                      # only sets the window radius of spot_metrics (8 lambda F)


def r2_metric(img):
    """Second-moment radius^2 [px^2] in the window: border-median background, 5 % threshold, about the centroid."""
    b = np.r_[img[:8].ravel(), img[-8:].ravel(), img[:, :8].ravel(), img[:, -8:].ravel()]
    w = img - np.median(b); w[w < 0.05 * w.max()] = 0
    Y, X = np.indices(w.shape); t = w.sum(); cy, cx = (w * Y).sum() / t, (w * X).sum() / t
    return float((w * ((X - cx) ** 2 + (Y - cy) ** 2)).sum() / t)


def vertex(x, y, kind):
    """Parabola vertex through the 5 points around the extremum (max for S, min for r2); None if not bracketed."""
    k = int(np.argmax(y) if kind == "max" else np.argmin(y))
    sel = slice(max(k - 2, 0), min(k + 3, len(x)))
    p = np.polyfit(x[sel], y[sel], 2)
    ok = (p[0] < 0) if kind == "max" else (p[0] > 0)
    v = -p[1] / (2 * p[0]) if ok else x[k]
    return float(v), bool(ok and 0 < k < len(x) - 1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--K", type=int, default=2); ap.add_argument("--x0", type=float, default=12.0)
    ap.add_argument("--shs-wheel", type=int, default=1); ap.add_argument("--gc-wheel", type=int, default=1)
    ap.add_argument("--source", required=True)
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
    out = HERE / f"run_{dt.datetime.now():%H%M%S}"; out.mkdir(); say = ab.Log(out / "run.log")
    zc = dm_modes.rotate_basis(dm_modes.load_zernike_cmd(), -3.4); base = ab.load_cmd(ROOT / BASE)
    res = {"order": ORDER, "base": BASE, "K": a.K, "unit": "amp in nm RMS of mirror surface (ZernikeCmd basis)",
           "version": 8, "source": a.source, "shs_wheel": a.shs_wheel, "gc_wheel": a.gc_wheel, "states": []}
    from relay_align.lab.fw102c import FW102C
    wc = cfg["devices"]["filter_wheel"]; fw = FW102C(wc["ftdi_serial"], wc["positions"]); say("wheel: " + fw.open())

    def wheel(n):
        got = fw.move(n); time.sleep(0.5)
        if got != n:
            raise RuntimeError(f"wheel read back {got}, wanted {n}")
    sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
    try:
        say(f"shutter open: {sh.is_open()}")
        if not sh.is_open():
            sh.shutter_open(0.5); say(f"shutter opened: {sh.is_open()}")
    except Exception:
        sh.close(); raise
    dm = AlpaoDM(cfg["devices"]["dm"]); wfs = ShsWavefront(cfg["devices"]["shs"], 1); wfs.max_missing = 0.08
    st = MTS50(default_serial())
    from vimba import Vimba
    try:
        say("DM: " + dm.open()); say("SHS: " + str(wfs.open())); say("stage: " + st.open())
        if not st.is_homed():
            raise RuntimeError("stage not homed")
        dm.send(base); time.sleep(1.0)
        n = wfs.set_mask(n=5, erode=1); yy, xx = np.nonzero(wfs.mask); xc, yc = xx.mean(), yy.mean()
        X, Y = xx - xc, yy - yc
        A = np.column_stack([np.ones_like(X), X, Y, X ** 2 + Y ** 2, X ** 2 - Y ** 2, 2 * X * Y]).astype(float)
        say(f"SHS mask {n} lenslets, centre ({xc:.2f}, {yc:.2f}) on the canvas"); np.save(out / "shs_mask.npy", wfs.mask)
        from astropy.io import fits

        def save_cube(path, cube, hdr, pos=None):
            h = fits.PrimaryHDU(np.asarray(cube).astype(np.uint16))
            for kk, vv in hdr.items():
                h.header[kk] = vv
            hl = [h]
            if pos is not None:
                hl.append(fits.BinTableHDU.from_columns([fits.Column(name=nm, format="D", array=np.asarray(col, float))
                                                         for nm, col in pos.items()], name="POS"))
            fits.HDUList(hl).writeto(path)
        res["mask_n"] = n

        def shs_block(tag):
            wheel(a.shs_wheel)
            cs, z4, vv = [], [], []
            wfs.acquire_map(1)                                           # drop one
            for _ in range(a.K):
                v = wfs.acquire_map(1); c, *_ = np.linalg.lstsq(A, v, rcond=None)
                cs.append(c); z4.append(wfs.last_zernikes.get("Z4", np.nan)); vv.append(np.asarray(v, np.float32))
            maps[tag] = np.array(vv)
            cs = np.array(cs)
            say(f"  SHS {tag}: c = {cs[:, 3].mean():+.4f} +- {cs[:, 3].std(ddof=1):.4f} nm/lenslet^2 (K {a.K}), "
                f"astig {cs[:, 4].mean():+.4f} / {cs[:, 5].mean():+.4f}, SHSWorks Z4 {np.nanmean(z4):+.1f} nm")
            return {"c": cs[:, 3].tolist(), "astig0": cs[:, 4].tolist(), "astig45": cs[:, 5].tolist(), "z4_shsworks_nm": z4}

        with Vimba.get_instance() as vmb:
            cam = ab.Cam(vmb, "gc")
            try:
                for k, amp in enumerate(ORDER):
                    t0 = time.time(); maps = {}
                    dm.send(base + dm_modes.command(zc, {4: amp})); time.sleep(SETTLE_S)
                    s1 = shs_block("before")
                    known = [(np.mean(s["shs_before"]["c"]), s["x_r2"]) for s in res["states"] if s.get("ok_r2")]
                    amps_known = {s["amp"] for s in res["states"] if s.get("ok_r2")}
                    wheel(a.gc_wheel)
                    coarse = None
                    if len(amps_known) >= 2:
                        pp = np.polyfit([q[0] for q in known], [q[1] for q in known], 1)
                        xp = float(np.polyval(pp, np.mean(s1["c"])))
                        say(f"  predicted focus {xp:.3f} mm (line {pp[0]:+.4f} mm per nm/lenslet^2 from {len(known)} states)")
                    else:
                        xp = a.x0 if not known else float(np.mean([q[1] for q in known if True]))
                    if len(amps_known) < 2 and amp not in amps_known:
                        xs = np.round(np.arange(xp - COARSE_HALF, xp + COARSE_HALF + 1e-6, COARSE_STEP), 3)
                        xs = xs[(xs > 0.1) & (xs < 49.9)]
                        st.move_to_mm(float(xs[len(xs) // 2])); cam.locate(); cam.autoexp(0.25, 0.5)
                        S = []
                        for x in xs:
                            st.move_to_mm(float(x)); time.sleep(0.2)
                            fr = cam.frames(2)
                            if max(f.max() for f in fr) >= ab.FULL:
                                cam.ex.set(max(cam.lo, cam.ex.get() * 0.5)); fr = cam.frames(2)
                            S.append(float(np.mean([ab.spot_metrics(f, cam.c, cam.table)["S"] for f in fr])))
                        xp = float(xs[int(np.argmax(S))]); coarse = {"x": xs.tolist(), "S": S}
                        say(f"  coarse scan {xs[0]:.2f}..{xs[-1]:.2f} mm: S peak at {xp:.2f} mm")
                    for attempt in range(2):
                        st.move_to_mm(float(np.clip(xp, 0.1, 49.9))); time.sleep(0.3)
                        cam.locate(); e = cam.autoexp(0.35, 0.6)
                        xs = np.round(np.arange(xp - FINE_HALF, xp + FINE_HALF + 1e-6, FINE_STEP), 3)
                        xs = xs[(xs > 0.1) & (xs < 49.9)]
                        S, R2, enc, nsat, cscan, tscan, cube, fpos, ftim, vscan = [], [], [], 0, [], [], [], [], [], []
                        for x in xs:
                            st.move_to_mm(float(x)); time.sleep(0.2); enc.append(st.position_mm())
                            fr = cam.frames(NFR)
                            if max(f.max() for f in fr) >= ab.FULL:
                                nsat += 1; cam.ex.set(max(cam.lo, cam.ex.get() * 0.6)); fr = cam.frames(NFR)
                            tf = time.time(); cube += fr; fpos += [enc[-1]] * len(fr); ftim += [tf] * len(fr)
                            S.append(float(np.mean([ab.spot_metrics(f, cam.c, cam.table)["S"] for f in fr])))
                            R2.append(float(np.mean([r2_metric(f) for f in fr]))); tscan.append(time.time())
                            if a.gc_wheel == a.shs_wheel:                    # v7: SHS map at every position
                                v = wfs.acquire_map(1); cscan.append(float(np.linalg.lstsq(A, v, rcond=None)[0][3]))
                                vscan.append(np.asarray(v, np.float32))
                        xS, okS = vertex(np.array(enc), np.array(S), "max"); xR, okR = vertex(np.array(enc), np.array(R2), "min")
                        kmin = int(np.argmin(R2))
                        if 1 < kmin < len(R2) - 2 or attempt == 1:
                            break
                        say(f"  fine scan not bracketed (r2 minimum at the edge, {enc[kmin]:.3f} mm); re-centred"); xp = float(enc[kmin])
                    np.savez(out / f"gc_{k:02d}_scan.npz", x=np.array(enc), S=np.array(S), r2=np.array(R2), c=np.array(cscan), t=np.array(tscan))
                    hdr = {"STATE": k, "AMP_NM": amp, "WARMUP": k in WARMUP, "EXPUS": float(cam.ex.get()), "WINY0": int(cam.cut[0]),
                           "WINX0": int(cam.cut[1]), "NFR": NFR, "SOURCE": a.source, "WHEEL": a.gc_wheel, "CAMERA": "GC1350 192.168.34.111"}
                    save_cube(out / f"gc_{k:02d}_frames.fits", cube, hdr, {"STAGEPOS": fpos, "TIME": ftim})
                    sh.shutter_close(0.5); time.sleep(0.5); dk = cam.frames(NFR); sh.shutter_open(0.5); time.sleep(0.5)
                    if not sh.is_open():
                        raise RuntimeError("shutter did not reopen after the dark")
                    save_cube(out / f"gc_{k:02d}_dark.fits", dk, dict(hdr, DARK=True))
                    maps["scan"] = np.array(vscan)
                    s2 = shs_block("after")
                    np.savez(out / f"shs_{k:02d}_maps.npz", **maps)
                    rec = {"k": k, "amp": amp, "warmup": k in WARMUP, "t": dt.datetime.now().strftime("%H:%M:%S"), "shs_before": s1, "shs_after": s2,
                           "x_pred": xp, "x_S": xS, "ok_S": okS, "x_r2": xR, "ok_r2": okR, "exposure_us": float(cam.ex.get()),
                           "n_sat_positions": nsat, "c_scan": cscan, "t_scan": tscan, "coarse": coarse, "dur_s": round(time.time() - t0, 1)}
                    res["states"].append(rec)
                    cm = np.mean(s1["c"] + s2["c"])
                    say(f"[{k:2d} amp {amp:+4d}] focus S {xS:.4f} mm ({'ok' if okS else 'EDGE'}), r2 {xR:.4f} mm "
                        f"({'ok' if okR else 'EDGE'}), SHS c {cm:+.4f} (before-after {np.mean(s1['c']) - np.mean(s2['c']):+.4f}), "
                        f"exposure {cam.ex.get():.0f} us, sat {nsat}, {rec['dur_s']} s")
                    (out / "states.json").write_text(json.dumps(res, indent=1, default=float))
            finally:
                cam.close()
    finally:
        try:
            st.close()
        finally:
            wfs.close(); dm.close(); sh.close(); say("DM reset to zero and released; stage, shutter and SHS released")
            try:
                wheel(a.shs_wheel); say(f"wheel back to {a.shs_wheel}")
            finally:
                fw.close()
            (out / "states.json").write_text(json.dumps(res, indent=1, default=float))
    say(f"done, results in {out}")


if __name__ == "__main__":
    main()
