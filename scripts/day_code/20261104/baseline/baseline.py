"""Bench characterisation, copy of data/20261103/baseline/baseline.py (4 Nov 2026) + FW102C filter wheel per sensor.

4 Nov: before each sensor the wheel starts at --wheel-shs / --wheel-alv / --wheel-gc (1 = empty) and steps to higher
OD until the sensor is not saturated: SHS = <= 50 saturated pixels that are not hot (hot map from a raw dark taken
first); cameras = not saturated at their minimum exposure (re-checked for the GC at best focus). Positions and ODs
(lab_config devices.filter_wheel.od, +-0.1) go to result.json and run.log. Wheel put back to its start position at the end.

3 Nov: DM on the Fizeau flat, GC focused with the stage, spot + SR on GC and Alvium, SHS.

Steps (one hardware owner: DM, SHS, Alvium, GC1350, MTS50 opened here only; Kinesis must be closed):
  0. Shutter KSC101: state checked first, opened if found closed (it is closed after a power cycle).
     Darks (shutter closed, same exposure / window, 10 frames; SHS raw field 33, 3 frames) are taken before each
     final measurement and subtracted (Alvium, GC; SHS raw frame). SHSWorks Zernikes cannot be dark-subtracted from
     code. The GC focus scan uses the border-median background only.
  1. DM BAX699: bench/flatPosition.fits (interferometer flat), no DM focus change for the measurement.
  2. SHS: N maps on a mask valid in 5 frames (SHSWorks settings untouched), own Noll fit (Zemax sign), SHSWorks
     Zernikes, pupil centre / radius; raw frame (field 33) for the flux: max, saturated pixels.
  3. Alvium (first focus, manual slide not moved): spot, SR (own pixel-integrated Airy model), exposure, peak.
     Info only: KL4 (DM focus) scan to say how far the slide is from focus; the DM goes back to the flat.
  4. GC1350 (output focus) on the MTS50: Home if not homed, coarse scan then fine scan by sharpness S (exposure
     re-set at each position; per-axis rms widths give the line foci), stage left at best focus; spot + SR there.
  5. Flux verdict per sensor: too much (saturated at minimum exposure), too little (peak < 0.45 at the max
     exposure), or OK with the margin in each direction.
The DM is reset to zero when this script exits (driver): re-hold with tools/dm_flat.bat (bench/flatPosition.fits
is at the top of its list) or scripts/dm_hold.py bench/flatPosition.fits.

usage (from relay_align/):
  python data/20261104/baseline/baseline.py [--x0 3.3] [--coarse 1.5 5.5 0.25] [--fine 0.3 0.05] [--nfr 20] [--nshs 5]
Outputs: data/20261104/baseline/baseline_HHMMSS/ (run.log, result.json, psf_*.npy, wf_flat.npy, shs_raw.npy, gc_scan.json).
"""
import argparse
import json
import sys
import time
from pathlib import Path

import os
# 4 Nov 2026: MKL loads its CPU kernels at the first lstsq / polyfit by DLL name through PATH. Without the conda env
# folders on PATH (python started without activating relay_align_lab) python dies with 0xc06d007f there.
_E = Path(sys.executable).parent
os.environ["PATH"] = os.pathsep.join(str(_E / s) for s in ("", "Library/mingw-w64/bin", "Library/usr/bin", "Library/bin",
                                                          "Scripts")) + os.pathsep + os.environ.get("PATH", "")
import numpy as np
import yaml

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import aberr_bench as ab  # noqa: E402  (today's copy: Cam, spot_metrics, fit_zernikes, focus_scan, K)
from relay_align.lab.devices import AlpaoDM  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
from relay_align.lab.fw102c import FW102C  # noqa: E402

FLAT = ROOT / "bench" / "flatPosition.fits"


def widths(img):
    """Per-axis rms widths [px] of the background-subtracted light above 2 % of the peak."""
    b = np.r_[img[:8].ravel(), img[-8:].ravel(), img[:, :8].ravel(), img[:, -8:].ravel()]
    w = img - np.median(b); w = np.where(w > 0.02 * w.max(), w, 0)
    Y, X = np.indices(w.shape); t = w.sum()
    cx, cy = (w * X).sum() / t, (w * Y).sum() / t
    return float(np.sqrt((w * (X - cx) ** 2).sum() / t)), float(np.sqrt((w * (Y - cy) ** 2).sum() / t))


def wheel_set(w, pos, say, why=""):
    if w.position() != pos:
        w.move(pos); time.sleep(0.5)
    od = (w.od or {}).get(pos)
    say(f"  wheel position {pos} (OD {od if od is not None else '?'}){' ' + why if why else ''}")
    return pos


def wheel_for_cam(w, c, start, say, label):
    """Lowest position >= start where the camera is not saturated at its minimum exposure (after autoexp)."""
    for pos in range(start, w.npos + 1):
        wheel_set(w, pos, say, f"for {label}")
        c.autoexp(0.45, 0.75); f = c.grab()
        if not (f.max() >= ab.FULL and c.ex.get() <= c.lo * 1.001):
            return pos
        say(f"  {label}: saturated at the minimum exposure {c.ex.get():.0f} us -> more OD")
    return w.npos


def take_dark(cfg, grab, n, say, label):
    """Shutter closed -> drop 1 frame, mean of n frames from grab(), shutter back to its state (open). Returns the mean."""
    scfg = cfg["devices"]["shutter"]; sh = KSC101(scfg["serial"]); sh.open()
    try:
        with sh.closed(float(scfg.get("settle_s", 0.5))):
            grab()
            d = np.mean([grab() for _ in range(n)], 0)
        state = "open" if sh.is_open() else "CLOSED"
    finally:
        sh.close()
    say(f"  dark {label}: n {n}, mean {d.mean():.2f}, median {np.median(d):.2f}, max {d.max():.0f} ADU; shutter {state}")
    return d


def metrics_dark(cam, n, dark):
    """Cam.metrics with the dark subtracted from each frame (saturation counted on the raw frames)."""
    fr = cam.frames(n); sat = int(max((f >= ab.FULL).sum() for f in fr))
    fd = [f - dark for f in fr]; ms = [ab.spot_metrics(f, cam.c, cam.table) for f in fd]
    out = {k: float(np.mean([m[k] for m in ms])) for k in ms[0]}
    out.update({k + "_std": float(np.std([m[k] for m in ms])) for k in ("S", "SR")})
    out.update({"sat_px": sat, "exposure_us": float(cam.ex.get()), "n": n, "dark_subtracted": True,
                "dark_mean_adu": float(dark.mean())})
    return out, np.mean(fd, 0)


def flux_verdict(cam, m):
    e, lo, hi, pk = m["exposure_us"], cam.lo, cam.hi, m["peak"]
    if m["sat_px"] > 0 and e <= lo * 1.001:
        return f"TOO MUCH LIGHT: saturated ({m['sat_px']} px) at the minimum exposure {lo:.0f} us -> add attenuation"
    if pk < 0.45 and e >= hi * 0.999:
        return f"TOO LITTLE LIGHT: peak {pk:.2f} at the max exposure {hi / 1e3:.0f} ms -> remove ~x{0.6 / max(pk, 1e-3):.1f} attenuation"
    return (f"OK: peak {pk:.2f} at {e:.0f} us; could take x{e / lo:.0f} more light "
            f"(minimum {lo:.0f} us) or x{hi / e:.0f} less (max {hi / 1e3:.0f} ms)")


class Live:
    """Live data of a stage scan for scripts/live_scan_view.py, which runs in its own process (a figure drawn in
    this acquisition loop does not respond; user, 3 Nov 2026). Writes <out>/live.jsonl and <out>/live_spot.npy."""
    def __init__(self, out, phase, viewer=True):
        import subprocess
        self.out = Path(out); self.jl = self.out / "live.jsonl"
        with open(self.jl, "a", encoding="utf-8") as f:
            f.write(json.dumps({"phase": phase}) + chr(10))
        if viewer and not getattr(Live, "_proc", None):
            Live._proc = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "live_scan_view.py"), str(self.out),
                                           "--title", f"GC focus scan {self.out.name}"])

    def update(self, rows, img):
        with open(self.jl, "a", encoding="utf-8") as f:
            f.write(json.dumps(rows[-1]) + chr(10))
        tmp = self.out / "live_spot_tmp.npy"; np.save(tmp, img.astype(np.float32)); tmp.replace(self.out / "live_spot.npy")

    def save(self, path, rows):
        """Static figure of one scan phase (Agg, no window)."""
        from matplotlib.figure import Figure
        fig = Figure(figsize=(9, 4)); ax = fig.subplots(1, 2); x = [r["x_mm"] for r in rows]
        ax[0].plot(x, [r["sx_px"] for r in rows], "o-", label="sx"); ax[0].plot(x, [r["sy_px"] for r in rows], "s-", label="sy")
        ax[0].plot(x, [np.hypot(r["sx_px"], r["sy_px"]) for r in rows], "k.-", label="quadrature")
        ax[0].set_xlabel("stage x [mm]"); ax[0].set_ylabel("rms width [px]"); ax[0].legend(); ax[0].grid(alpha=.3)
        ax[1].plot(x, [r["S"] for r in rows], "o-"); ax[1].set_xlabel("stage x [mm]"); ax[1].set_ylabel("sharpness S"); ax[1].grid(alpha=.3)
        fig.tight_layout(); fig.savefig(path, dpi=100)


def gc_scan(st, cam, xs, nfr, say, live=None):
    rows = []
    for x in xs:
        st.move_to_mm(float(x)); time.sleep(0.3)
        cam.autoexp(0.3, 0.6)
        fr = cam.frames(nfr)
        S = float(np.mean([ab.spot_metrics(f, cam.c, cam.table)["S"] for f in fr]))
        sx, sy = widths(np.mean(fr, 0)); pk = max(f.max() for f in fr) / ab.FULL
        rows.append({"x_mm": float(x), "S": S, "sx_px": sx, "sy_px": sy, "exp_us": float(cam.ex.get()), "peak": float(pk)})
        say(f"  GC x {x:6.3f} mm: S {S:.4f}, rms widths {sx:.2f} / {sy:.2f} px, exp {cam.ex.get():.0f} us, peak {pk:.2f}")
        if live is not None:
            live.update(rows, np.mean(fr, 0))
    # best focus = circle of least confusion: minimum of the quadrature width (S is flat and noisy on an astigmatic spot)
    W = np.array([np.hypot(r["sx_px"], r["sy_px"]) for r in rows]); k = int(np.argmin(W)); sel = slice(max(k - 2, 0), min(k + 3, len(W)))
    xa = np.array([r["x_mm"] for r in rows]); p = np.polyfit(xa[sel], W[sel], 2)
    best = -p[1] / (2 * p[0]) if p[0] > 0 else xa[k]
    lx = xa[int(np.argmin([r["sx_px"] for r in rows]))]; ly = xa[int(np.argmin([r["sy_px"] for r in rows]))]
    return float(np.clip(best, xa.min(), xa.max())), rows, float(lx), float(ly)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--x0", type=float, default=3.3, help="GC stage start / centre of the coarse scan [mm]")
    ap.add_argument("--coarse", type=float, nargs=3, default=[1.5, 5.5, 0.25])
    ap.add_argument("--fine", type=float, nargs=2, default=[0.3, 0.05], help="half range, step [mm] around the coarse best")
    ap.add_argument("--nfr", type=int, default=20); ap.add_argument("--nshs", type=int, default=5)
    ap.add_argument("--wheel-shs", type=int, default=1, help="FW102C start position for the SHS (steps up if saturated)")
    ap.add_argument("--shs-fixed", action="store_true", help="keep the SHS at --wheel-shs even if saturated (user choice)")
    ap.add_argument("--wheel-alv", type=int, default=2, help="start position for the Alvium (OD 0 saturates at 183 us)")
    ap.add_argument("--wheel-gc", type=int, default=1, help="start position for the GC1350")
    ap.add_argument("--no-shs", action="store_true", help="skip the SHS (e.g. SHSWorks cannot read frames)")
    ap.add_argument("--shs-only", action="store_true", help="DM on the flat + SHS only, no cameras / stage")
    ap.add_argument("--gc-only", action="store_true", help="DM on the flat + GC focus / SR only (no SHS, no Alvium)")
    ap.add_argument("--no-gc", action="store_true", help="SHS + Alvium only (no stage, no GC): quick A/B of an alignment move")
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
    from vimba import Vimba
    from dm_flatten_shs import ShsWavefront
    from relay_align.lab.vendor.read_write_big_bix import read_bix
    out = ab.make_out("baseline"); say = ab.Log(out / "run.log")
    flat = ab.load_cmd(FLAT); res = {"flat": str(FLAT.relative_to(ROOT)), "lambda_um": ab.LAM_UM,
                                      "cams": {k: {kk: v[kk] for kk in ("F", "pix", "eps")} for k, v in ab.CAMS.items()}}
    dm = AlpaoDM(cfg["devices"]["dm"]); wfs = ShsWavefront(cfg["devices"]["shs"], a.nshs); wfs.max_missing = 0.08
    st = MTS50(default_serial())
    wc = cfg["devices"]["filter_wheel"]; w = FW102C(wc["ftdi_serial"], wc.get("positions", 6)); w.od = wc.get("od") or {}
    say("wheel: " + w.open()); wpos0 = w.position(); say(f"wheel at position {wpos0}"); res["wheel"] = {"start": wpos0}
    try:
        sh = KSC101(cfg["devices"]["shutter"]["serial"]); say("shutter: " + sh.open())   # after a power cycle it is CLOSED
        try:
            was = sh.is_open()
            if not was:
                sh.shutter_open(float(cfg["devices"]["shutter"].get("settle_s", 0.5)))
            say(f"shutter was {'open' if was else 'CLOSED'}, now {'open' if sh.is_open() else 'CLOSED'}")
            res["shutter"] = {"found_open": was, "open": sh.is_open()}
        finally:
            sh.close()
        say("DM: " + dm.open()); dm.send(flat); time.sleep(1.0)
        say(f"DM on the Fizeau flat {res['flat']} (rms {np.sqrt((flat ** 2).mean()):.4f})")
        # ---------------- SHS
        if not (a.no_shs or a.gc_only):
         try:
          say("SHS: " + wfs.open())
          tmp = Path(cfg["devices"]["shs"].get("temp_dir") or "."); tmp.mkdir(parents=True, exist_ok=True)
          def _raw33():
              wfs._c.select_field(33); wfs._c.grab_org(); wfs._c.save_file(str(tmp / "raw33.bix"), "ORG")
              r, *_ = read_bix(str(tmp / "raw33.bix")); return np.ma.filled(r.astype(float), 0)
          dshs = take_dark(cfg, _raw33, 3, say, "shs raw (field 33)"); np.save(out / "dark_shs_raw.npy", dshs.astype(np.float32))
          hot = dshs >= 0.5 * 4094
          for pos in range(a.wheel_shs, w.npos + 1):
              wheel_set(w, pos, say, "for the SHS"); _raw33()
              r33 = _raw33(); ns = int(((r33 >= 4094) & ~hot).sum())
              say(f"  SHS: {ns} saturated pixels that are not hot ({int(hot.sum())} hot); raw - dark p99.9 "
                  f"{np.percentile(r33 - dshs, 99.9):.0f}")
              if ns <= 50 or a.shs_fixed:
                  break
          res["wheel"]["shs"] = {"pos": w.position(), "od": w.od.get(w.position())}
          npts = wfs.set_mask(n=5, erode=1)
          maps = [wfs._frame_um() for _ in range(a.nshs)]
          wm = np.nanmean(maps, 0); wm[~wfs.mask] = np.nan; wm *= 1e3
          z, resid, geo = ab.fit_zernikes(wm); np.save(out / "wf_flat.npy", wm[wfs.crop])
          rms_ptt = float(np.sqrt(sum(v ** 2 for k, v in z.items() if int(k[1:]) >= 4) + resid ** 2))
          rms_pttf = float(np.sqrt(sum(v ** 2 for k, v in z.items() if int(k[1:]) >= 5) + resid ** 2))
          raw = _raw33(); np.save(out / "shs_raw.npy", raw.astype(np.float32))
          rawd = raw - dshs                             # hot = SHS hot pixels (bright in the dark too), from the start
          nsat_real = int(((raw >= 4094) & ~hot).sum())
          say(f"SHS: {int(hot.sum())} hot pixels in the dark (>= 2047 ADU); saturated pixels not hot: {nsat_real} -> "
              + ("TOO MUCH LIGHT on the SHS" if nsat_real > 50 else "SHS flux OK (no saturated spots)"))
          res.setdefault("shs_dark", {}).update({"hot_px": int(hot.sum()), "sat_px_not_hot": nsat_real})
          res.setdefault("shs_dark", {}).update({"dark_mean": float(dshs.mean()), "raw_minus_dark_p99_9": float(np.percentile(rawd, 99.9)), "raw_minus_dark_median": float(np.median(rawd))})
          say(f"SHS raw - dark: p99.9 {np.percentile(rawd, 99.9):.0f}, median {np.median(rawd):.1f} (SHSWorks Zernikes are not dark-subtracted)")
          nsat = int((raw >= 4094).sum())
          res["shs"] = {"mask_points": npts, "zernike_nm": z, "fit_residual_nm": resid, "pupil_cx_cy_r_lenslets": geo,
                        "rms_ptt_nm": rms_ptt, "rms_pttf_nm": rms_pttf, "shsworks_zernike_nm": wfs.last_zernikes,
                        "raw_max": float(raw.max()), "raw_p99_9": float(np.percentile(raw, 99.9)),
                        "raw_median": float(np.median(raw)), "raw_sat_px": nsat}
          say(f"SHS: {npts} points, pupil {geo}; WFE PTT removed {rms_ptt:.0f} nm, +focus removed {rms_pttf:.0f} nm; "
              + ", ".join(f"{k} {v:+.0f}" for k, v in z.items() if 4 <= int(k[1:]) <= 11))
          say(f"SHS raw frame: max {raw.max():.0f}, p99.9 {np.percentile(raw, 99.9):.0f}, median {np.median(raw):.0f}, "
              f"saturated (>= 4094) {nsat} px -> " + ("TOO MUCH LIGHT on the SHS (saturated lenslet spots)" if nsat > 50
                                                      else "SHS flux OK (no saturation)"))
          (out / "result.json").write_text(json.dumps(res, indent=1, default=float))
         except Exception as err:                      # e.g. SHSWorks "calculation of spots": keep the raw frame for the flux
          say(f"SHS evaluation failed: {type(err).__name__}: {str(err)[:150]}")
          try:
            tmp = Path(cfg["devices"]["shs"].get("temp_dir") or "."); tmp.mkdir(parents=True, exist_ok=True)
            wfs._c.select_field(33); wfs._c.grab_org(); wfs._c.save_file(str(tmp / "raw33.bix"), "ORG")
            raw, *_ = read_bix(str(tmp / "raw33.bix")); raw = np.ma.filled(raw.astype(float), 0)
            np.save(out / "shs_raw.npy", raw.astype(np.float32)); nsat = int((raw >= 4094).sum())
            res["shs"] = {"error": str(err)[:200], "raw_max": float(raw.max()), "raw_p99_9": float(np.percentile(raw, 99.9)),
                          "raw_median": float(np.median(raw)), "raw_sat_px": nsat}
            say(f"SHS raw frame: max {raw.max():.0f}, p99.9 {np.percentile(raw, 99.9):.0f}, median {np.median(raw):.0f}, "
                f"saturated {nsat} px")
          except Exception as err2:
            say(f"SHS raw frame not read either: {type(err2).__name__}: {str(err2)[:150]}")
        # ---------------- cameras
        if a.shs_only:
            return
        if not a.no_gc:
            say("MTS50: " + st.open())
            if not st.is_homed():
                say("MTS50 not homed: homing (the GC moves) ..."); say(f"homed at {st.home():.3f} mm")
            st.move_to_mm(a.x0); say(f"GC stage at {st.position_mm():.3f} mm")
        with Vimba.get_instance() as vmb:
            cams = {n: ab.Cam(vmb, n) for n in (("gc",) if a.gc_only else ("alv",) if a.no_gc else ("alv", "gc"))}
            try:
                for n, c in cams.items():
                    say(f"{n}: spot at {c.locate()} (full frame px)")
                # Alvium at the current slide position
                if not a.gc_only:
                    c = cams["alv"]; dm.send(flat); time.sleep(0.3)
                    wheel_for_cam(w, c, a.wheel_alv, say, "alv"); c.autoexp(0.45, 0.75)
                    res["wheel"]["alv"] = {"pos": w.position(), "od": w.od.get(w.position())}
                    dk = take_dark(cfg, c.grab, 10, say, f"alv {c.ex.get():.0f} us"); np.save(out / "dark_alv_flat.npy", dk)
                    m, im = metrics_dark(c, a.nfr, dk); np.save(out / "psf_alv_flat.npy", im)
                    m["flux"] = flux_verdict(c, m); res["alv"] = m
                    say(f"[alv, Fizeau flat] SR {m['SR']:.3f} +- {m['SR_std']:.3f}, peak {m['peak']:.2f}, sat {m['sat_px']}, "
                        f"exp {m['exposure_us']:.0f} us, centroid ({m['cx'] + c.cut[1]:.1f}, {m['cy'] + c.cut[0]:.1f}) px; {m['flux']}")
                    c.autoexp(0.3, 0.45); best, amps, S = ab.focus_scan(dm, flat, c, say)
                    dm.send(flat + best * ab.K[4]); time.sleep(0.3); c.autoexp(0.45, 0.75)
                    dk = take_dark(cfg, c.grab, 10, say, f"alv {c.ex.get():.0f} us")
                    mf, imf = metrics_dark(c, a.nfr, dk); np.save(out / "psf_alv_dmfocus.npy", imf)
                    res["alv_info_dm_focus"] = {"kl4_um": best, "SR": mf["SR"], "SR_std": mf["SR_std"], "scan": {"amps_um": amps, "S": S}}
                    say(f"[alv, info] best DM focus KL4 {best:+.3f} um -> SR {mf['SR']:.3f} (slide not moved; DM back to the flat)")
                    dm.send(flat); time.sleep(0.3)
                # GC focused with the stage
                if a.no_gc:
                    return
                c = cams["gc"]
                wheel_for_cam(w, c, a.wheel_gc, say, f"gc at {st.position_mm():.2f} mm")
                xs = np.arange(a.coarse[0], a.coarse[1] + 1e-9, a.coarse[2])
                say(f"GC coarse scan {xs[0]:.2f}-{xs[-1]:.2f} mm, step {a.coarse[2]} mm")
                live = Live(out, "coarse")
                b1, rows1, lx1, ly1 = gc_scan(st, c, xs, 3, say, live); live.save(out / "gc_scan_coarse.png", rows1)
                xs2 = np.arange(b1 - a.fine[0], b1 + a.fine[0] + 1e-9, a.fine[1])
                xs2 = xs2[(xs2 >= 0) & (xs2 <= 50)]
                say(f"GC coarse best {b1:.3f} mm (line foci x {lx1:.2f} / y {ly1:.2f} mm); fine scan {xs2[0]:.3f}-{xs2[-1]:.3f} mm")
                live2 = Live(out, "fine")
                b2, rows2, lx2, ly2 = gc_scan(st, c, xs2, 5, say, live2); live2.save(out / "gc_scan_fine.png", rows2)
                st.move_to_mm(b2); time.sleep(0.3)
                wheel_for_cam(w, c, w.position(), say, "gc at best focus"); c.autoexp(0.45, 0.75)
                res["wheel"]["gc"] = {"pos": w.position(), "od": w.od.get(w.position())}
                dk = take_dark(cfg, c.grab, 10, say, f"gc {c.ex.get():.0f} us"); np.save(out / "dark_gc_flat.npy", dk)
                m, im = metrics_dark(c, a.nfr, dk); np.save(out / "psf_gc_flat.npy", im)
                m["flux"] = flux_verdict(c, m); m["stage_x_mm"] = float(st.position_mm())
                m["line_foci_mm"] = {"coarse": [lx1, ly1], "fine": [lx2, ly2]}; res["gc"] = m
                (out / "gc_scan.json").write_text(json.dumps({"coarse": rows1, "fine": rows2}, indent=1))
                say(f"[gc, Fizeau flat, stage {m['stage_x_mm']:.3f} mm] SR {m['SR']:.3f} +- {m['SR_std']:.3f}, peak {m['peak']:.2f}, "
                    f"sat {m['sat_px']}, exp {m['exposure_us']:.0f} us; line foci x {lx2:.2f} / y {ly2:.2f} mm "
                    f"(separation {abs(lx2 - ly2):.2f} mm); {m['flux']}")
            finally:
                for c in cams.values():
                    c.close()
    finally:
        try:
            st.close()
        except Exception:
            pass
        if not a.no_shs:
            wfs.close()
        dm.close(); say("DM reset to zero and released (re-hold bench/flatPosition.fits)")
        try:
            w.move(wpos0); say(f"wheel back to position {w.position()}"); w.close()
        except Exception as err:
            say(f"wheel not restored: {err}")
        (out / "result.json").write_text(json.dumps(res, indent=1, default=float))
    say(f"results in {out}")


if __name__ == "__main__":
    main()
