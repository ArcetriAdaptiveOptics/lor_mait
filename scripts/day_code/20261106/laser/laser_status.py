"""New source check (6 Nov 2026, log 20261106 §14): the user replaced the HeNe with a (non-HeNe) laser in the source.
Are the Alvium, GC1350 and SHS settings still right, and how stable is the flux?

Per camera (Alvium at the intermediate focus, GC1350 at the output focus, stage at FOCUS_X):
  exposure adjusted to a peak of ~0.6 of full scale (Mono12), shutter dark (3 frames) at that exposure,
  then a time series of N frames at fixed exposure: peak and flux (dark-subtracted sum in a 201 x 201 px window on
  the spot), relative std, min / max; the dark and the mean frame saved as FITS with the exposure in the header.
SHS: golden check (exposure line ignored), dark, one evaluation at the current exposure; if saturated or failing,
  the exposure is scaled down until the spot level is ~0.72 of full scale (the shs_golden tune target), then a dark
  at the new exposure and K evaluations: max grey of spots, number of spots, Z4-Z8.
Filter wheel: position read only. The DM is not touched (held on the Fizeau flat by dm_hold).
usage: python laser_status.py [N_CAM] [K_SHS] [--no-shs] [--no-cams] [--no-alvium] [--wheel POS]
Output: laser_status_<HHMMSS>.json / .out / .png, alvium_*.fits, gc_*.fits
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
import yaml   # noqa: E402

cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--wheel"]
N = int(args[0]) if args else 40
K = int(args[1]) if len(args) > 1 else 20
FOCUS_X = 6.4                                 # GC best focus without the field lens (log §7, §10)
STAMP = dt.datetime.now().strftime("%H%M%S"); log = []; res = {"stamp": STAMP, "N": N, "K": K}


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
    with open(OUT / f"laser_status_{STAMP}.out", "a") as fh:      # written as it goes (a hang must not lose it)
        fh.write(s + "\n")


def wheel():
    from relay_align.lab.fw102c import FW102C
    w = cfg["devices"]["filter_wheel"]; fw = FW102C(w["ftdi_serial"], w["positions"]); fw.open()
    if "--wheel" in sys.argv:                              # 17:10: move to a position first (OD for the laser)
        p("filter wheel moved to", fw.move(int(sys.argv[sys.argv.index("--wheel") + 1])))
    pos = fw.position(); fw.close()
    p(f"filter wheel position {pos} (OD {w['od'].get(pos)} at 632.8 nm)"); return pos


def camera(name, cam_cfg, shutter, exp_min):
    from astropy.io import fits
    from relay_align.lab.devices import VimbaCamera
    from scipy import ndimage
    try:
        from vmbpy import FrameStatus
    except ImportError:
        from vimba import FrameStatus
    cam = VimbaCamera(cam_cfg); p(name, cam.open())

    def grab():                                    # 17:15: complete frames only (incomplete ones carry garbage rows)
        for _ in range(8):
            fr = cam._cam.get_frame(timeout_ms=10000)
            if fr.get_status() == FrameStatus.Complete:
                return np.squeeze(fr.as_numpy_ndarray()).astype(float)
        raise RuntimeError(f"{name}: no complete frame in 8")
    cam.grab = grab
    c = cam._cam                                   # link setup as in relay_align/lab/cam_viewer.py (jumbo packets, limit)
    if hasattr(c, "GVSPAdjustPacketSize"):
        c.GVSPAdjustPacketSize.run()
        while not c.GVSPAdjustPacketSize.is_done():
            time.sleep(0.05)
    if hasattr(c, "DeviceLinkThroughputLimitMode") and "link_limit_MBps" in cam_cfg:
        c.DeviceLinkThroughputLimitMode.set("On")
        c.DeviceLinkThroughputLimit.set(int(float(cam_cfg["link_limit_MBps"]) * 1e6))
    exp_min = max(exp_min, cam._exposure_feature().get_range()[0] * 1.001)     # the camera's own lower limit

    def spot_peak(img):                            # peak in a 41 px box around the maximum of the smoothed image
        sm = ndimage.uniform_filter(img, 9); y, x = np.unravel_index(np.argmax(sm), sm.shape)
        return img[max(0, y - 20):y + 21, max(0, x - 20):x + 21].max(), y, x
    try:
        e = cam.get_exposure_us()
        for _ in range(25):                                    # peak to 0.45-0.75 of full scale
            cam.grab(); img = cam.grab(); pk = spot_peak(img)[0] / 4095
            if pk >= 0.999:
                if e <= exp_min * 1.001:
                    p(f"  {name}: SATURATED at the minimum exposure {e:.0f} us -> more OD needed"); break
                e = max(exp_min, e * 0.3)
            elif 0.45 <= pk <= 0.75:
                break
            else:
                e = float(np.clip(e * 0.6 / max(pk, 1e-3), exp_min, 2e6))
            cam.set_exposure_us(e); e = cam.get_exposure_us()
        p(f"  {name}: exposure {e:.0f} us, peak {pk:.3f} FS")
        shutter.shutter_close(0.5); cam.grab()
        dark = np.mean([cam.grab() for _ in range(3)], axis=0); shutter.shutter_open(0.5); cam.grab()
        t, peak, flux, frames = [], [], [], []
        img = cam.grab() - dark; _, iy, ix = spot_peak(img)
        sl = (slice(max(0, iy - 100), iy + 101), slice(max(0, ix - 100), ix + 101))
        t0 = time.time()
        for i in range(N):
            img = cam.grab() - dark
            t.append(time.time() - t0); peak.append(float(img[sl].max())); flux.append(float(img[sl].sum()))
            if i < 10:
                frames.append(img)
        mean = np.mean(frames, axis=0)
    finally:
        cam.close()
    hdr = fits.Header({"CAMERA": name, "EXPUS": e, "NFRAMES": 3, "DATE-OBS": dt.datetime.now().isoformat()})
    fits.writeto(OUT / f"{name}_dark_{STAMP}.fits", dark.astype(np.float32), hdr)
    hdr["NFRAMES"] = len(frames); fits.writeto(OUT / f"{name}_mean_{STAMP}.fits", mean.astype(np.float32), hdr)
    peak, flux = np.array(peak), np.array(flux)
    mean_full = mean; mean = mean[sl]
    w = mean; w = np.where(w > 0.02 * w.max(), w, 0); Y, X = np.indices(w.shape); s = w.sum()
    my, mx = (w * Y).sum() / s, (w * X).sum() / s
    sig = float(np.sqrt((w * ((X - mx) ** 2 + (Y - my) ** 2)).sum() / s))
    fwhm = float(2 * np.sqrt((mean > 0.5 * mean.max()).sum() / np.pi))
    r = {"exposure_us": e, "spot_px": [int(ix), int(iy)], "dark_mean": float(dark.mean()), "dark_max": float(dark.max()),
         "t_s": t, "peak": peak.tolist(), "flux": flux.tolist(), "sigma_px": sig, "fwhm_px": fwhm,
         "flux_rel_std": float(flux.std() / flux.mean()), "flux_ptp": float(np.ptp(flux) / flux.mean()),
         "peak_rel_std": float(peak.std() / peak.mean()), "peak_max_FS": float((peak + dark[sl].max()).max() / 4095)}
    p(f"  {name}: spot at ({ix}, {iy}) px, sigma {sig:.1f} px, FWHM(area) {fwhm:.1f} px; dark mean {dark.mean():.1f} DN;"
      f" {N} frames over {t[-1]:.0f} s: flux std {100*r['flux_rel_std']:.1f} %, peak-to-peak {100*r['flux_ptp']:.1f} %,"
      f" peak std {100*r['peak_rel_std']:.1f} %, highest peak {r['peak_max_FS']:.3f} FS")
    return r


def shs():
    from relay_align.lab import shs_golden as sg
    from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm
    g = sg.load(); FS = g["full_scale"]; sh_sn = cfg["devices"]["shutter"]["serial"]
    s = ShsLink(timeout_s=30); s.connect(); s.use_items(list(PF)); r = {}
    try:
        with DialogWatch() as dw:
            bad = [b for b in sg.check(s, g) if not b.startswith("camera SHU")]
            p("SHS golden check (exposure ignored):", bad or "OK")
            if bad:
                raise SystemExit("SHS not on the frozen configuration")
            e0 = float(s.cam()["SHU"]); r["exposure_start_us"] = e0
            sg.take_dark(s, sh_sn); s.grab(); e = e0
            for _ in range(10):
                s.grab(); ev = s.evaluate(); mg = ev["items"].get("max_gray", np.nan) / FS
                p(f"  SHS exposure {e:.0f} us: code {ev['code']}, max grey {mg:.3f} FS, spots {ev['items'].get('n_spots')}"
                  + ("" if ev["code"] == 1 else f" ({ev['msg'][:60]})"))
                if ev["code"] == 1 and abs(mg - 0.72) < 0.04:
                    break
                if ev["code"] != 1:                    # 17:15: no spots found = too little light (saturation still evaluates)
                    e = min(e * 3, 1.5e6)
                else:
                    e = e * 0.3 if mg >= 0.97 else e * 0.72 / mg
                s.set_cam("SHU", round(e)); e = float(s.cam()["SHU"])
                sg.take_dark(s, sh_sn); s.grab()
            r["exposure_us"] = e
            rows = []
            for _ in range(K):
                s.grab(); ev = s.evaluate(); it = ev["items"]
                z = noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}
                rows.append({"t": ev["t"], "code": ev["code"], "max_gray": it.get("max_gray", np.nan) / FS,
                             "n_spots": it.get("n_spots"), **{k: z.get(k) for k in ("Z4", "Z5", "Z6", "Z7", "Z8")}})
            r["rows"] = rows; r["dialogs"] = dw.closed
    finally:
        s.close()
    ok = [x for x in r["rows"] if x["code"] == 1]
    mg = np.array([x["max_gray"] for x in ok]); ns = [x["n_spots"] for x in ok]
    p(f"  SHS: {len(ok)}/{K} evaluations ok at {r['exposure_us']:.0f} us (start {r['exposure_start_us']:.0f} us);"
      f" max grey {mg.mean():.3f} +- {mg.std():.3f} FS (std {100*mg.std()/mg.mean():.1f} %), range {mg.min():.3f}-{mg.max():.3f};"
      f" spots {min(ns)}-{max(ns)}")
    for k in ("Z4", "Z5", "Z6", "Z7", "Z8"):
        v = np.array([x[k] for x in ok], float); p(f"    {k}: mean {v.mean():+.1f} nm, sd {v.std(ddof=1):.1f} nm")
    return r


if __name__ == "__main__":
    from relay_align.lab.ksc101 import KSC101
    try:
        res["wheel_pos"] = wheel()
    except Exception as e:                                   # COM port held by another program: not needed here
        p(f"filter wheel not read: {e!r}"[:160]); res["wheel_pos"] = None
    if "--no-cams" not in sys.argv:
        from relay_align.lab.mts50 import MTS50, default_serial
        st = MTS50(default_serial()); st.open()
        if not st.is_homed():
            st.home()
        st.move_to_mm(FOCUS_X); time.sleep(0.5); res["gc_stage_mm"] = st.position_mm(); st.close()
        p(f"GC stage at {res['gc_stage_mm']:.3f} mm")
        sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
        try:
            if not sh.is_open():
                sh.shutter_open(0.5)
            if "--no-alvium" not in sys.argv:
                res["alvium"] = camera("alvium", cfg["devices"]["cam1"], sh, cfg["devices"]["cam1"].get("exposure_min_us", 150))
            (OUT / f"laser_status_{STAMP}.json").write_text(json.dumps(res, indent=1, default=str))
            res["gc"] = camera("gc", {"camera_id": "192.168.34.111", "exposure_us": 1000}, sh, 50)
            (OUT / f"laser_status_{STAMP}.json").write_text(json.dumps(res, indent=1, default=str))
        finally:
            sh.shutter_open(0.5); sh.close()
    if "--no-shs" not in sys.argv:
        res["shs"] = shs()
    (OUT / f"laser_status_{STAMP}.json").write_text(json.dumps(res, indent=1, default=str))
    (OUT / f"laser_status_{STAMP}.out").write_text("\n".join(log) + "\n")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt   # noqa: E402
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for name, c in (("alvium", "C0"), ("gc", "C1")):
        if name in res:
            f = np.array(res[name]["flux"]); ax[0].plot(res[name]["t_s"], f / f.mean(), "o-", ms=3, color=c,
                                                        label=f"{name}: std {100*f.std()/f.mean():.1f} %")
    ax[0].set_xlabel("time [s]"); ax[0].set_ylabel("spot flux / mean"); ax[0].legend(); ax[0].grid(alpha=.3)
    ax[0].set_title("(a) flux in a 201 x 201 px window, dark subtracted", loc="left", fontsize=10)
    if "shs" in res:
        rows = [x for x in res["shs"]["rows"] if x["code"] == 1]
        ax[1].plot([x["t"] - rows[0]["t"] for x in rows], [x["max_gray"] for x in rows], "o-", ms=3, color="C2")
        ax[1].set_xlabel("time [s]"); ax[1].set_ylabel("SHS max grey of spots [fraction of full scale]"); ax[1].grid(alpha=.3)
        ax[1].set_title("(b) SHS spot level per evaluation (average of 4 frames)", loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / f"laser_status_{STAMP}.png", dpi=90)
    p(f"saved laser_status_{STAMP}.*")
