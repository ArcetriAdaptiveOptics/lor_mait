"""[25 Nov 2026: unchanged copy of data/20261118/fnum/fn_scan.py (log 20261125 §4), final record before the GC1350 is removed; new HeNe tube. 18 Nov 2026: copy of data/20261117/state/fn_scan.py (log 20261118 §11), PUPSTOP updated. 17 Nov 2026: copy of data/20261112/mask5/fn_scan.py, PUPSTOP = previous DM mask with the field lens mounted.]
[Copy of data/20261027/fn_scan.py, 6 Nov 2026 (log 20261106): ROOT for data/YYYYMMDD/<topic>/, stage homed if
needed, shutter dark (KSC101) of N frames at each position and exposure saved in dark/ and subtracted before the
analysis (the light FITS stay raw), PUPSTOP = current DM mask, source from the command line.]
F/# of the output beam from a stage scan: GC1350 on the MTS50/M-Z8 stage, beam size vs position through focus.

Stage 0 is extra-focal (after the output focus); positive moves go to the focus and then intra-focal (user, 27 Oct).
At each position: move, settle, exposure for a 0.4-0.8 peak (start from the previous exposure scaled by the beam area,
GC1350 Mono12), N frames averaged, saved as a FITS file (uint16, mean of N frames) whose header carries the
encoder position read back from the KDC101 after the move (STAGEPOS, mm; STAGECNT, encoder counts), the exposure, the
camera, the time and the per-image flags (user, 27 Oct: FITS for later re-analysis). Per frame: background from the corners, centroid, second-moment
radius sigma (pixels < 2 % of the peak and > 1.4 x the edge radius set to 0), edge diameter (ellipse through the points
half-way between the level just inside the edge and the background, 180 radial profiles, gc1350_pupil.py method).
Flags: saturated at the minimum exposure, beam touching the sensor border.
Fit (fn_scan_fit.py): D = |x - x_f| / F on both branches.
Usage: python fn_scan.py START STOP STEP [N] [LABEL] [SOURCE]    (mm, stage positions). Camera by IP 192.168.34.111 only.
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

D = Path(__file__).resolve().parent
ROOT = D.parents[2]
sys.path.insert(0, str(ROOT))
from relay_align.lab.mts50 import MTS50, default_serial   # noqa: E402
from relay_align.lab.ksc101 import KSC101, default_serial as shutter_serial   # noqa: E402

COUNTS_PER_MM = 34304                                      # MTS50-Z8 encoder


def save_fits(path, img, hdr):
    """uint16 image + header cards (key: (value, comment))."""
    from astropy.io import fits
    h = fits.Header()
    for k, (v, c) in hdr.items():
        h[k] = (v, c)
    fits.PrimaryHDU(np.round(img).astype(np.uint16), header=h).writeto(path, overwrite=True)


def fits_header(rec, label, cam_id, stage_sn, source="HeNe 632.8 nm in fiber"):
    return {"OBJECT": (f"LAS beam F/# scan {label}", "fn_scan.py"),
            "DATE-OBS": (rec["time"], "end of acquisition, local + UTC offset"),
            "STAGEPOS": (round(rec["x_mm"], 5), "[mm] MTS50/M-Z8 encoder position, read back"),
            "STAGECNT": (int(round(rec["x_mm"] * COUNTS_PER_MM)), "encoder counts (34304 / mm)"),
            "STAGECMD": (round(rec.get("x_cmd_mm", rec["x_mm"]), 5), "[mm] commanded position"),
            "STAGESN": (str(stage_sn), "KDC101 serial"),
            "STAGEDIR": ("0 extra-focal, + towards focus", "stage axis"),
            "EXPTIME": (rec["exposure_us"] * 1e-6, "[s] exposure per frame"),
            "EXPUS": (rec["exposure_us"], "[us] exposure per frame"),
            "NFRAMES": (rec["n"], "frames averaged (Mono12)"),
            "BUNIT": ("ADU", "mean of NFRAMES, 12-bit full scale 4095"),
            "INSTRUME": ("GC1350M", "Allied Vision Prosilica"),
            "CAMID": (cam_id, "camera id / IP 192.168.34.111"),
            "PIXSIZE": (4.65, "[um] pixel pitch"),
            "SATPX": (rec["saturated_px"], "pixels at full scale in any frame"),
            "SATMIN": (bool(rec["saturated_at_min_exposure"]), "saturated at the minimum exposure"),
            "SOURCE": (source, "light source (user)"),
            "PUPSTOP": ("DM mask of 28 Oct, field lens in, DM moved x-y (18 Nov)", "pupil stop"),
            "DARKSUB": ("dark/ same name", "shutter dark, N frames, same exposure (not subtracted here)")}

IP, PIX_MM = "192.168.34.111", 4.65e-3


def analyse(img, full):
    corners = np.r_[img[:40, :40].ravel(), img[:40, -40:].ravel(), img[-40:, :40].ravel(), img[-40:, -40:].ravel()]
    bkg = np.median(corners); w = img - bkg
    sm = ndimage.uniform_filter(w, size=5)
    pk = sm.max()
    m = ndimage.binary_fill_holes(sm > 0.2 * np.percentile(sm, 99.9))
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    yy, xx = np.nonzero(m); cy, cx = yy.mean(), xx.mean(); r_out = max(np.sqrt(m.sum() / np.pi), 3.0)
    touches = bool(yy.min() <= 2 or xx.min() <= 2 or yy.max() >= img.shape[0] - 3 or xx.max() >= img.shape[1] - 3)
    # second moments
    ww = ndimage.uniform_filter(w, 3); ww[ww < 0.02 * ww.max()] = 0
    Y, X = np.indices(ww.shape); ww[np.hypot(X - cx, Y - cy) > 1.4 * r_out] = 0
    t = ww.sum(); mx, my = (ww * X).sum() / t, (ww * Y).sum() / t
    sigma = float(np.sqrt((ww * ((X - mx) ** 2 + (Y - my) ** 2)).sum() / t))
    # edge
    ang = np.linspace(0, 2 * np.pi, 180, endpoint=False); rr = np.arange(0.4 * r_out, 1.35 * r_out + 4, 0.25)
    pts = []
    for a in ang:
        xs, ys = cx + rr * np.cos(a), cy + rr * np.sin(a)
        if xs.min() < 1 or ys.min() < 1 or xs.max() > img.shape[1] - 2 or ys.max() > img.shape[0] - 2:
            continue
        prof = ndimage.map_coordinates(sm, [ys, xs], order=1)
        inner = (rr > 0.85 * r_out) & (rr < 0.94 * r_out); outer = rr > 1.2 * r_out + 2
        if inner.sum() < 2 or outer.sum() < 2:
            continue
        half = 0.5 * (np.median(prof[inner]) + np.median(prof[outer]))
        k = np.where((prof[:-1] >= half) & (prof[1:] < half) & (rr[:-1] > 0.88 * r_out))[0]
        if k.size:
            i = k[0]; f = (prof[i] - half) / (prof[i] - prof[i + 1]); r = rr[i] + f * (rr[i + 1] - rr[i])
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    d_edge = axes = None
    if len(pts) >= 30:
        p = np.array(pts); ex, ey = p[:, 0], p[:, 1]
        A = np.column_stack([ex ** 2, ex * ey, ey ** 2, ex, ey]); c = np.linalg.lstsq(A, np.ones_like(ex), rcond=None)[0]
        M = np.array([[c[0], c[1] / 2], [c[1] / 2, c[2]]]); x0 = np.linalg.solve(2 * M, -c[3:5])
        ev = np.linalg.eigvalsh(M / (1 + x0 @ M @ x0))
        if np.all(ev > 0):
            axes = sorted((2 / np.sqrt(ev) * PIX_MM).tolist(), reverse=True); d_edge = float(np.sqrt(axes[0] * axes[1]))
    return {"centroid_px": [float(mx), float(my)], "sigma_px": sigma, "sigma_mm": sigma * PIX_MM, "d_edge_mm": d_edge,
            "axes_mm": axes, "edge_points": len(pts), "r_thr_mm": float(2 * r_out * PIX_MM), "touches_border": touches,
            "peak_fraction": float(np.percentile(img, 99.99) / full), "background": float(bkg)}


def main():
    from vimba import Vimba, FrameStatus
    START, STOP, STEP = (float(a) for a in sys.argv[1:4])
    N = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    LABEL = sys.argv[5] if len(sys.argv) > 5 else "scan"
    SOURCE = sys.argv[6] if len(sys.argv) > 6 else "HeNe 632.8 nm in fiber"
    stamp = dt.datetime.now().strftime("%H%M%S"); out = D / f"fn_scan_{LABEL}_{stamp}"; out.mkdir()
    log = out / "scan.jsonl"
    stage = MTS50(default_serial()); print(stage.open())
    if not stage.is_homed():
        print("homing the stage"); stage.home()
    sh = KSC101(shutter_serial()); sh.open()
    if not sh.is_open():
        raise SystemExit("shutter KSC101 closed: open it first (it is closed after a power cycle, C-37)")
    (out / "dark").mkdir()
    positions = np.arange(START, STOP + STEP / 2, STEP)
    with Vimba.get_instance() as vmb:
        cam = vmb.get_camera_by_id(IP)
        with cam:
            print(f"{cam.get_model()} {cam.get_id()} at {IP}")
            if hasattr(cam, "GVSPAdjustPacketSize"):
                cam.GVSPAdjustPacketSize.run()
                while not cam.GVSPAdjustPacketSize.is_done():
                    time.sleep(0.05)
            cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12")); full = 4095.0
            for n in ("ExposureAuto", "GainAuto"):
                if hasattr(cam, n):
                    getattr(cam, n).set("Off")
            if hasattr(cam, "StreamBytesPerSecond"):
                cam.StreamBytesPerSecond.set(int(min(cam.StreamBytesPerSecond.get_range()[1], 60e6)))
            ex = cam.ExposureTimeAbs; lo, hi = ex.get_range()
            ex.set(float(min(ex.get(), 2e6)))           # 12 Nov: 6.4 s left from the day before -> first grab timed out

            def grab():
                for _ in range(6):
                    fr = cam.get_frame(timeout_ms=int(ex.get() / 1000) + 5000)
                    if fr.get_status() == FrameStatus.Complete:
                        return np.squeeze(fr.as_numpy_ndarray()).astype(float)
                raise RuntimeError("no complete frame in 6 tries")

            prev_d = None
            for x in positions:
                stage.move_to_mm(float(np.clip(x, 0.05, 49.95))); time.sleep(0.5)
                xr = stage.position_mm()
                sat_min = False
                for it in range(20):                               # exposure for a 0.4-0.8 peak, no saturation
                    img = grab(); pk = np.percentile(img, 99.99) / full; e = ex.get()
                    if img.max() >= full:
                        if e <= lo * 1.001:
                            sat_min = True; break
                        ex.set(float(max(lo, e * 0.3))); continue
                    if 0.4 <= pk <= 0.8 or (pk < 0.4 and e >= hi * 0.999):
                        break
                    ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), lo, hi)))
                frames = [grab() for _ in range(N)]
                img = np.mean(frames, axis=0); e = ex.get()
                with sh.closed(0.5):
                    grab(); dark = np.mean([grab() for _ in range(N)], axis=0)
                r = analyse(img - dark, full) or {}
                r["dark_mean"] = float(dark.mean())
                if "background" in r:                       # fresnel_fit.py subtracts 'background' from the RAW light FITS
                    r["background"] += r["dark_mean"]
                rec = {"x_mm": xr, "x_cmd_mm": float(np.clip(x, 0.05, 49.95)), "exposure_us": e, "saturated_at_min_exposure": sat_min,
                       "saturated_px": int((np.max(frames, axis=0) >= full).sum()), "n": N, **r,
                       "time": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
                save_fits(out / f"x{xr:07.3f}.fits", img, fits_header(rec, LABEL, cam.get_id(), stage.serial, SOURCE))
                save_fits(out / "dark" / f"x{xr:07.3f}.fits", dark, fits_header(rec, LABEL + " DARK (shutter closed)", cam.get_id(), stage.serial, SOURCE))
                with log.open("a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                print(f"x {xr:7.3f} mm  exp {e:9.1f} us  peak {r.get('peak_fraction', 0):.2f}  sat {rec['saturated_px']:5d}"
                      f"  D_edge {r.get('d_edge_mm') or float('nan'):.4f}  sigma {r.get('sigma_mm', float('nan')):.4f} mm"
                      f"  border {r.get('touches_border')}", flush=True)
    stage.close(); sh.close(); print("saved", out)


if __name__ == "__main__":
    main()
