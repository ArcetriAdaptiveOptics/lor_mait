"""(Copy of data/20261103/baseline/aberr_bench.py for 6 Nov, imported by strehl_ab.py; unchanged: LAM_UM is set by the caller.)
Where do the aberrations come from? DM commands optimised on three different sensors, compared on all three.

Sensors, all fed at the same time (DM shape common to all):
  alv  Alvium G1-2040m (camera 1, 192.168.35.114) at the first (intermediate) focus: OAP1 + DM + OAP2 (+ pellicle)
  gc   GC1350 (192.168.34.111) at the output focus, BS arm: + sphere and the mirrors after the first focus
  shs  Optocraft SHS (SHSWorks TCP): + the SHS collimating lens / BS arm of the SHS
Commands: C_shs (SHS KL loop, scripts/kl_flatten_shs.py), C_gc / C_alv (modal sharpness on that camera, `sharpen`).
With WF_shs(C) = A1 + A2 + A_shs + D(C) (A1 first relay, A2 sphere + following mirrors, A_shs SHS arm, D(C) the DM):
  C_alv nulls A1 + D at the first focus  -> WF_shs(C_alv) ~ A2 + A_shs
  C_gc  nulls A1 + A2 + D at the output -> WF_shs(C_gc)  ~ A_shs  (+ GC-arm-only terms)
  so WF_shs(C_alv) - WF_shs(C_gc) ~ A2, and D(C_alv) = -A1 (measured on the SHS through the IM of C_shs - C_x).
Focus (Z4) is not interpretable (camera positions); tip/tilt neither.

usage (from relay_align/):
  python data/20261030/aberr/aberr_bench.py sharpen gc|alv BASE.fits [--modes 4 2 3 7 8 5 6 9 10] [--amp 0.15] [--iters 2]
  python data/20261030/aberr/aberr_bench.py measure LABEL=CMD.fits [LABEL=CMD.fits ...] [--nshs 5] [--nfr 20]
Outputs in data/20261029/aberr/<mode>_<HHMMSS>/. The DM is reset to zero at the end (hold a command with tools/dm_flat.bat).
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
from scipy import ndimage, special

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from relay_align.lab.devices import AlpaoDM  # noqa: E402

LAM_UM, FULL = 0.6328, 4095.0
# F/# at each focus (own scaling, to be refined): output with the 20.2 x 22.8 mask; SHS F/17.45 (29 Oct 15:30) -> cone
# F ~16.6-17.3 (28 Oct section 12); intermediate = output x 6.07 / 15.12 (OpticStudio, 22.5 mm stop, 28 Oct section 8)
CAMS = {"gc": dict(ip="192.168.34.111", pix=4.65, F=16.9, eps=0.08, exp="ExposureTimeAbs"),
        "alv": dict(ip="192.168.35.114", pix=2.74, F=16.9 * 6.07 / 15.12, eps=0.0, exp="ExposureTime")}
K = fits.getdata(ROOT / "bench" / "KL_20261015" / "KLCmd_1um.fits").astype(float)   # (96 modes, 97 actuators)


def load_cmd(p):
    p = Path(p)
    if p.suffix.lower() == ".txt":
        return np.loadtxt(p).ravel()
    return np.asarray(fits.getdata(p), float).ravel()


# ------------------------------------------------------------------ ideal PSF
def airy_pf_table(F, pix, eps, R_lamF=8.0, n=6, os_=15):
    """Peak-pixel fraction (max pixel / flux within R) of a pixel-integrated obscured Airy, for sub-pixel offsets
    0..0.5 px on each axis (n x n table)."""
    lf = LAM_UM * F / pix                                   # lambda F in pixels
    half = int(np.ceil(R_lamF * lf)) + 2
    offs = np.linspace(0, 0.5, n); tab = np.zeros((n, n))
    sub = (np.arange(os_) + 0.5) / os_ - 0.5
    for i, oy in enumerate(offs):
        for j, ox in enumerate(offs):
            g = np.arange(-half, half + 1)
            yy = (g[:, None, None, None] + sub[None, None, :, None] - oy)
            xx = (g[None, :, None, None] + sub[None, None, None, :] - ox)
            v = np.pi * np.hypot(xx, yy) / lf + 1e-12
            a = 2 * special.j1(v) / v
            if eps > 0:
                a = (a - eps ** 2 * 2 * special.j1(eps * v) / (eps * v)) / (1 - eps ** 2)
            img = (a ** 2).mean(axis=(2, 3))
            Y, X = np.indices(img.shape) - half
            tot = img[np.hypot(X - ox, Y - oy) <= R_lamF * lf].sum()
            tab[i, j] = img.max() / tot
    return offs, tab


def pf_ideal(table, fx, fy):
    offs, tab = table
    fx, fy = min(abs(fx), 0.5), min(abs(fy), 0.5)
    return float(ndimage.map_coordinates(tab, [[fy / offs[1]], [fx / offs[1]]], order=1)[0])


def spot_metrics(img, cam, table, R_lamF=8.0):
    """Background-subtracted: sharpness S, peak fraction PF, SR = PF / PF_ideal(sub-pixel offset)."""
    b = np.r_[img[:8].ravel(), img[-8:].ravel(), img[:, :8].ravel(), img[:, -8:].ravel()]
    w = img - np.median(b)
    py, px = np.unravel_index(np.argmax(ndimage.uniform_filter(w, 3)), w.shape)
    lf = LAM_UM * cam["F"] / cam["pix"]; R = R_lamF * lf
    Y, X = np.indices(w.shape); m = np.hypot(X - px, Y - py) <= R
    tot = w[m].sum(); wp = np.clip(w, 0, None) * m
    cy, cx = (wp * Y).sum() / wp.sum(), (wp * X).sum() / wp.sum()
    pk = w[m].max(); pf = pk / tot
    s = float((w[m] ** 2).sum() / tot ** 2)
    sr = pf / pf_ideal(table, cx - np.rint(cx), cy - np.rint(cy))
    return {"S": s, "PF": float(pf), "SR": float(sr), "cx": float(cx), "cy": float(cy), "peak": float(pk / FULL)}


# ------------------------------------------------------------------ cameras
class Cam:
    def __init__(self, vmb, name, roi=96):
        self.name, self.c = name, CAMS[name]; self.roi = roi
        self.cam = vmb.get_camera_by_id(self.c["ip"]); self.cam.__enter__()
        cam = self.cam
        cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12"))
        for n in ("ExposureAuto", "GainAuto"):
            if hasattr(cam, n):
                getattr(cam, n).set("Off")
        if name == "gc" and hasattr(cam, "GVSPPacketSize"):
            cam.GVSPPacketSize.set(8228)                   # 29 Oct: 9000 B packets -> incomplete frames
        if name == "alv" and hasattr(cam, "GVSPAdjustPacketSize"):   # Alvium: renegotiate after a power cycle (GC: fixed 8228 B above)
            import time as _t
            cam.GVSPAdjustPacketSize.run()
            while not cam.GVSPAdjustPacketSize.is_done():
                _t.sleep(0.05)
        if name == "alv":
            cam.OffsetX.set(0); cam.OffsetY.set(0); cam.Width.set(cam.WidthMax.get()); cam.Height.set(cam.HeightMax.get())
            if hasattr(cam, "DeviceLinkThroughputLimitMode"):
                cam.DeviceLinkThroughputLimitMode.set("On"); cam.DeviceLinkThroughputLimit.set(int(100e6))
        self.ex = getattr(cam, self.c["exp"]); self.lo, hi = self.ex.get_range(); self.hi = min(hi, 200e3)
        self.table = airy_pf_table(self.c["F"], self.c["pix"], self.c["eps"])
        self.cut = None

    def grab_full(self):
        from vimba import FrameStatus
        for _ in range(8):
            fr = self.cam.get_frame(timeout_ms=int(self.ex.get() / 1e3) + 8000)
            if fr.get_status() == FrameStatus.Complete:
                return np.squeeze(fr.as_numpy_ndarray()).astype(float)
        raise RuntimeError(f"{self.name}: no complete frame")

    def locate(self):
        """Find the spot on the full frame (exposure lowered until it is not saturated) and set the window."""
        for _ in range(20):
            img = self.grab_full()
            if img.max() < FULL or self.ex.get() <= self.lo * 1.001:
                break
            self.ex.set(max(self.lo, self.ex.get() * 0.3))
        py, px = np.unravel_index(np.argmax(ndimage.uniform_filter(ndimage.median_filter(img, 3), 5)), img.shape)  # median: hot pixels
        h = self.roi
        if self.name == "alv":                              # hardware ROI: fast frames
            cam = self.cam; inc = 16                 # Alvium OffsetX/Y step
            x0 = int(max(0, (px - h) // inc * inc)); y0 = int(max(0, (py - h) // inc * inc))
            cam.Width.set(2 * h); cam.Height.set(2 * h); cam.OffsetX.set(x0); cam.OffsetY.set(y0)
            self.cut = (y0, x0); self.win = None
        else:
            self.cut = (max(py - h, 0), max(px - h, 0)); self.win = (slice(self.cut[0], py + h), slice(self.cut[1], px + h))
        return int(px), int(py)

    def grab(self):
        img = self.grab_full()
        return img[self.win] if self.win is not None else img

    def frames(self, n):
        return [self.grab() for _ in range(n)]

    def autoexp(self, lo=0.45, hi=0.75):
        for _ in range(20):
            f = self.grab(); pk = f.max() / FULL; e = self.ex.get()
            if f.max() >= FULL and e > self.lo * 1.001:
                self.ex.set(max(self.lo, e * 0.5)); continue
            if lo <= pk <= hi or (pk < lo and e >= self.hi * 0.999) or (pk >= FULL and e <= self.lo * 1.001):
                return self.ex.get()
            self.ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), self.lo, self.hi)))
        return self.ex.get()

    def metrics(self, n):
        fr = self.frames(n); ms = [spot_metrics(f, self.c, self.table) for f in fr]
        sat = int(max((f >= FULL).sum() for f in fr))
        out = {k: float(np.mean([m[k] for m in ms])) for k in ms[0]}
        out.update({k + "_std": float(np.std([m[k] for m in ms])) for k in ("S", "SR")})
        out.update({"sat_px": sat, "exposure_us": float(self.ex.get()), "n": n})
        return out, np.mean(fr, 0)

    def close(self):
        if self.name == "alv":
            try:
                self.cam.OffsetX.set(0); self.cam.OffsetY.set(0)
                self.cam.Width.set(self.cam.WidthMax.get()); self.cam.Height.set(self.cam.HeightMax.get())
            except Exception:
                pass
        self.cam.__exit__(None, None, None)


# ------------------------------------------------------------------ helpers
def zern(j, rho, th):
    """Noll Zernike, RMS-normalised."""
    n = 0
    while (n + 1) * (n + 2) // 2 < j:
        n += 1
    k = j - n * (n + 1) // 2 - 1                            # 0..n
    ms = [m for m in range(-n, n + 1, 2)]
    am = sorted({abs(m) for m in ms}); seq = []
    for a_ in am:
        seq += [a_] if a_ == 0 else [a_, a_]
    m = seq[k]
    R = np.zeros_like(rho)
    for s in range((n - m) // 2 + 1):
        R += (-1) ** s * special.factorial(n - s) / (special.factorial(s) * special.factorial((n + m) // 2 - s)
                                                      * special.factorial((n - m) // 2 - s)) * rho ** (n - 2 * s)
    if m == 0:
        return np.sqrt(n + 1) * R
    f = np.cos(m * th) if j % 2 == 0 else np.sin(m * th)
    return np.sqrt(2 * (n + 1)) * R * f


def fit_zernikes(wmap, nmax=22):
    """Noll Z2..Z_nmax RMS coefficients [nm] of a WF map on the SHS lenslet grid (NaN outside); unit circle from the
    mask (centroid, radius sqrt(area/pi) + 0.5 lenslet: the mask is eroded by one lenslet)."""
    ok = np.isfinite(wmap); yy, xx = np.nonzero(ok)
    cy, cx = yy.mean(), xx.mean(); r0 = np.sqrt(ok.sum() / np.pi) + 0.5
    rho = np.hypot(xx - cx, yy - cy) / r0; th = np.arctan2(yy - cy, xx - cx)
    A = np.column_stack([zern(j, rho, th) for j in range(1, nmax + 1)])
    c, *_ = np.linalg.lstsq(A, wmap[ok], rcond=None)
    res = wmap[ok] - A @ c
    return {f"Z{j}": float(c[j - 1]) for j in range(2, nmax + 1)}, float(res.std()), (float(cx), float(cy), float(r0))


def make_out(tag):
    o = HERE / f"{tag}_{dt.datetime.now():%H%M%S}"; o.mkdir(); return o


class Log:
    def __init__(self, path):
        self.f = open(path, "a", encoding="utf-8")

    def __call__(self, m):
        line = f"{dt.datetime.now():%H:%M:%S}  {m}"; print(line, flush=True); self.f.write(line + "\n"); self.f.flush()


def focus_scan(dm, base, cam, say, amp=0.2, steps=7, nfr=3, settle=0.2):
    """KL 4 (focus) scan on the DM around `base`, best by sharpness; returns the best offset [um]."""
    amps = np.linspace(-amp, amp, steps); S = []
    for v in amps:
        dm.send(base + v * K[4]); time.sleep(settle)
        S.append(np.mean([spot_metrics(f, cam.c, cam.table)["S"] for f in cam.frames(nfr)]))
    S = np.array(S); k = int(np.argmax(S)); sel = slice(max(k - 2, 0), min(k + 3, steps))
    p = np.polyfit(amps[sel], S[sel], 2); best = -p[1] / (2 * p[0]) if p[0] < 0 else amps[k]
    best = float(np.clip(best, amps[0], amps[-1]))
    say(f"  {cam.name} focus scan: S {S.min():.4f}..{S.max():.4f}, best KL4 {best:+.3f} um")
    return best, amps.tolist(), S.tolist()


# ------------------------------------------------------------------ modes
def sharpen(a, cfg):
    from vimba import Vimba
    out = make_out(f"sharpen_{a.cam}"); say = Log(out / "run.log")
    base = load_cmd(a.base); cmd = base.copy(); coef = {m: 0.0 for m in a.modes}; res = {"base": a.base, "scans": []}
    dm = AlpaoDM(cfg["devices"]["dm"])
    try:
        say("DM: " + dm.open()); dm.send(cmd); time.sleep(0.5)
        with Vimba.get_instance() as vmb:
            cam = Cam(vmb, a.cam)
            try:
                say(f"{a.cam}: spot at {cam.locate()}, F {cam.c['F']:.2f}, pixel {cam.c['pix']} um")
                cam.autoexp(0.3, 0.45)
                m0, im0 = cam.metrics(a.nfr * 3); res["start"] = m0; np.save(out / "psf_start.npy", im0)
                say(f"start: exposure {m0['exposure_us']:.0f} us, S {m0['S']:.4f}, SR {m0['SR']:.3f}")
                amp = a.amp
                for it in range(a.iters):
                    for m in a.modes:
                        while True:
                            amps = coef[m] + np.linspace(-amp, amp, a.steps); S = []; satd = False
                            for v in amps:
                                dm.send(cmd + (v - coef[m]) * K[m]); time.sleep(a.settle)
                                fr = cam.frames(a.nfr)
                                if max(f.max() for f in fr) >= FULL:
                                    satd = True; break
                                S.append(np.mean([spot_metrics(f, cam.c, cam.table)["S"] for f in fr]))
                            if not satd:
                                break
                            if cam.ex.get() <= cam.lo * 1.001:
                                raise RuntimeError("saturated at the minimum exposure: more attenuation needed")
                            cam.ex.set(max(cam.lo, cam.ex.get() * 0.6)); say(f"  saturation: exposure -> {cam.ex.get():.0f} us")
                        S = np.array(S); k = int(np.argmax(S)); sel = slice(max(k - 2, 0), min(k + 3, len(S)))
                        p = np.polyfit(amps[sel], S[sel], 2)
                        best = -p[1] / (2 * p[0]) if p[0] < 0 else amps[k]
                        best = float(np.clip(best, amps[0], amps[-1]))
                        cmd = cmd + (best - coef[m]) * K[m]; coef[m] = best; dm.send(cmd); time.sleep(a.settle)
                        res["scans"].append({"iter": it, "mode": m, "amps_um": amps.tolist(), "S": S.tolist(), "best_um": best})
                        say(f"it {it} mode {m:2d}: best {best:+.4f} um, S max {S.max():.4f}, exposure {cam.ex.get():.0f} us")
                    amp /= 2
                cam.autoexp(0.45, 0.75)
                m1, im1 = cam.metrics(a.nfr * 5); res["end"] = m1; np.save(out / "psf_end.npy", im1)
                say(f"end: S {m1['S']:.4f} SR {m1['SR']:.3f} (start S {m0['S']:.4f} SR {m0['SR']:.3f}); coef [um] "
                    + ", ".join(f"{k_}:{v:+.3f}" for k_, v in coef.items()))
            finally:
                cam.close()
        res["coef_um"] = {str(k_): v for k_, v in coef.items()}
        h = fits.Header(); h["ORIGIN"] = f"aberr_bench.py sharpen {a.cam}"; h["BASEFLAT"] = str(a.base)[-60:]; h["UNITS"] = "normalised"
        fits.PrimaryHDU(cmd, header=h).writeto(out / f"C_{a.cam}.fits")
        say(f"command C_{a.cam}: min {cmd.min():+.4f} max {cmd.max():+.4f} rms {np.sqrt((cmd ** 2).mean()):.4f} -> {out}")
    finally:
        dm.close(); say("DM reset to zero and released")
        (out / "result.json").write_text(json.dumps(res, indent=1, default=float))


def measure(a, cfg):
    from vimba import Vimba
    from dm_flatten_shs import ShsWavefront
    out = make_out("measure"); say = Log(out / "run.log")
    cmds = [(s.split("=", 1)[0], Path(s.split("=", 1)[1])) for s in a.cmds]
    res = {"cmds": {k: str(v) for k, v in cmds}, "cams": {k: {kk: v[kk] for kk in ("F", "pix", "eps")} for k, v in CAMS.items()},
           "lambda_um": LAM_UM, "results": {}}
    dm = AlpaoDM(cfg["devices"]["dm"]); wfs = ShsWavefront(cfg["devices"]["shs"], a.nshs); wfs.max_missing = 0.08
    try:
        say("DM: " + dm.open()); say("SHS: " + wfs.open())
        with Vimba.get_instance() as vmb:
            cams = {n: Cam(vmb, n) for n in a.cams}
            try:
                for i, (lab, p) in enumerate(cmds):
                    base = load_cmd(p); dm.send(base); time.sleep(0.6); r = {"file": str(p)}
                    if i == 0:
                        say(f"SHS mask: {wfs.set_mask(n=5, erode=1)} points")
                        for n, c in cams.items():
                            say(f"{n}: spot at {c.locate()}")
                    maps = [wfs._frame_um() for _ in range(a.nshs)]
                    wm = np.nanmean(maps, 0); wm[~wfs.mask] = np.nan; wm *= 1e3
                    z, resid, geo = fit_zernikes(wm)
                    np.save(out / f"wf_{lab}.npy", wm[wfs.crop])
                    hi = {k: v for k, v in z.items() if int(k[1:]) >= 5}
                    r["shs"] = {"zernike_nm": z, "fit_residual_nm": resid, "pupil_cx_cy_r_lenslets": geo,
                                "rms_ptt_nm": float(np.sqrt(sum(v ** 2 for k, v in z.items() if int(k[1:]) >= 4) + resid ** 2)),
                                "rms_pttf_nm": float(np.sqrt(sum(v ** 2 for v in hi.values()) + resid ** 2)),
                                "shsworks_zernike_nm": wfs.last_zernikes}
                    r["shs"]["SR_marechal_pttf"] = float(np.exp(-(2 * np.pi * r["shs"]["rms_pttf_nm"] / (LAM_UM * 1e3)) ** 2))
                    say(f"[{lab}] SHS: WFE PTT-removed {r['shs']['rms_ptt_nm']:.1f} nm, +focus removed "
                        f"{r['shs']['rms_pttf_nm']:.1f} nm (SR Marechal {r['shs']['SR_marechal_pttf']:.3f}); "
                        + ", ".join(f"{k} {v:+.0f}" for k, v in z.items() if 4 <= int(k[1:]) <= 11))
                    for n, c in cams.items():
                        c.autoexp(0.3, 0.45)
                        best, amps, S = focus_scan(dm, base, c, say)
                        dm.send(base + best * K[4]); time.sleep(0.3)
                        c.autoexp(0.45, 0.75)
                        m, im = c.metrics(a.nfr); np.save(out / f"psf_{n}_{lab}.npy", im)
                        m.update({"focus_kl4_um": best, "focus_scan": {"amps_um": amps, "S": S}})
                        r[n] = m
                        say(f"[{lab}] {n}: SR {m['SR']:.3f} +- {m['SR_std']:.3f} (frame std), S {m['S']:.4f}, "
                            f"PF {m['PF']:.4f}, peak {m['peak']:.2f}, sat {m['sat_px']}, exp {m['exposure_us']:.0f} us")
                        dm.send(base); time.sleep(0.3)
                    res["results"][lab] = r
                    (out / "result.json").write_text(json.dumps(res, indent=1, default=float))
            finally:
                for c in cams.values():
                    c.close()
    finally:
        wfs.close(); dm.close(); say("DM reset to zero and released")
        (out / "result.json").write_text(json.dumps(res, indent=1, default=float))
    say(f"results in {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("sharpen"); s.add_argument("cam", choices=["gc", "alv"]); s.add_argument("base")
    s.add_argument("--modes", type=int, nargs="+", default=[4, 2, 3, 7, 8, 5, 6, 9, 10])
    s.add_argument("--amp", type=float, default=0.15); s.add_argument("--steps", type=int, default=9)
    s.add_argument("--iters", type=int, default=2); s.add_argument("--nfr", type=int, default=3)
    s.add_argument("--settle", type=float, default=0.15)
    m = sub.add_parser("measure"); m.add_argument("cmds", nargs="+", help="LABEL=command file")
    m.add_argument("--nshs", type=int, default=5); m.add_argument("--nfr", type=int, default=20)
    m.add_argument("--cams", nargs="+", default=["gc", "alv"])
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
    {"sharpen": sharpen, "measure": measure}[a.mode](a, cfg)
