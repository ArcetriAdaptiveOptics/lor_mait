"""Strehl ratio of the Fizeau flat (A) and the SHS flat (B) on the GC1350 (output focus) and the Alvium (intermediate
focus), interleaved A B A B A, laser diode (6 Nov 2026, log 20261106 §16).

Per camera (GC first, then Alvium; wheel position per camera: GC 2, Alvium 4, log §14):
  - GC only: stage focus refined once with the B command (MTS50 scan around --x0, sharpness S of the spot),
  - per state: DM command sent, DM focus scan (KL 4, best sharpness: each command at its own best focus, as on
    29-30 Oct), exposure to a peak of 0.45-0.75, N frames, shutter dark (N/2 frames, same exposure / window).
  - SR per frame with the pixel-integrated obscured Airy model of aberr_bench.py at LAM_NOMINAL (in-run number only:
    the wavelength of the diode is not known). Every frame is saved (FITS cube, dark, header: exposure, stage x,
    wheel, command, KL4 offset), so `strehl_lambda.py` recomputes the SR on a wavelength grid.
The DM is reset to zero at the end (driver): the caller re-holds a flat.
usage: python strehl_ab.py A=FIZEAU.fits B=SHSFLAT.fits [--nfr 20] [--cams gc alv] [--x0 6.2] [--wheel GC ALV] (9 Nov: --wheel added)
Output: strehl_<HHMMSS>/ (run.log, result.json, <cam>_<k>_<label>_frames.fits, _dark.fits, figures)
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

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import aberr_bench as ab  # noqa: E402
from relay_align.lab.devices import AlpaoDM  # noqa: E402
from relay_align.lab.fw102c import FW102C  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

LAM_NOMINAL = 0.65                      # um, in-run SR only (diode wavelength unknown)
WHEEL = {"gc": 2, "alv": 4}
ORDER = "ABABA"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmds", nargs=2)
    ap.add_argument("--nfr", type=int, default=20); ap.add_argument("--cams", nargs="+", default=["gc", "alv"])
    ap.add_argument("--x0", type=float, default=6.2); ap.add_argument("--xspan", type=float, default=0.8)
    ap.add_argument("--xstep", type=float, default=0.1)
    ap.add_argument("--wheel", nargs=2, type=int, metavar=("GC", "ALV"), help="wheel positions (9 Nov: lamp 1 2)")
    a = ap.parse_args()
    if a.wheel:
        WHEEL.update(gc=a.wheel[0], alv=a.wheel[1])
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
    cmds = dict(s.split("=", 1) for s in a.cmds); C = {k: ab.load_cmd(ROOT / v) for k, v in cmds.items()}
    ab.LAM_UM = LAM_NOMINAL
    out = HERE / f"strehl_{dt.datetime.now():%H%M%S}"; out.mkdir(); say = ab.Log(out / "run.log")
    res = {"cmds": cmds, "order": ORDER, "lam_nominal_um": LAM_NOMINAL, "wheel": WHEEL, "cams": {}, "nfr": a.nfr}
    wc = cfg["devices"]["filter_wheel"]; sh_sn = cfg["devices"]["shutter"]["serial"]
    dm = AlpaoDM(cfg["devices"]["dm"])
    from vimba import Vimba
    try:
        say("DM: " + dm.open()); dm.send(C["B"]); time.sleep(0.5)
        with Vimba.get_instance() as vmb:
            for name in a.cams:
                fw = FW102C(wc["ftdi_serial"], wc["positions"]); fw.open(); pos = fw.move(WHEEL[name]); fw.close()
                say(f"{name}: wheel position {pos} (OD {wc['od'][pos]})")
                stage_x = None
                if name == "gc":
                    st = MTS50(default_serial()); st.open()
                    if not st.is_homed():
                        st.home()
                cam = ab.Cam(vmb, name); r = {"states": [], "F": cam.c["F"], "pix": cam.c["pix"], "eps": cam.c["eps"]}
                try:
                    if name == "gc":                                   # stage focus with command B
                        dm.send(C["B"]); time.sleep(0.5)
                        st.move_to_mm(a.x0); time.sleep(0.3); say(f"gc: spot at {cam.locate()}"); cam.autoexp(0.3, 0.6)
                        xs = np.round(np.arange(a.x0 - a.xspan, a.x0 + a.xspan + 1e-6, a.xstep), 3); S = []
                        for x in xs:
                            st.move_to_mm(float(x)); time.sleep(0.3)
                            fr = cam.frames(3)
                            if max(f.max() for f in fr) >= ab.FULL:
                                cam.ex.set(max(cam.lo, cam.ex.get() * 0.6)); fr = cam.frames(3)
                            S.append(float(np.mean([ab.spot_metrics(f, cam.c, cam.table)["S"] * 1 for f in fr])))
                            say(f"  stage x {x:.2f} mm: S {S[-1]:.4f} (exposure {cam.ex.get():.0f} us)")
                        k = int(np.argmax(S)); sel = slice(max(k - 2, 0), min(k + 3, len(xs)))
                        p = np.polyfit(xs[sel], S[sel], 2); xb = -p[1] / (2 * p[0]) if p[0] < 0 else xs[k]
                        xb = float(np.clip(xb, xs[0], xs[-1])); st.move_to_mm(xb); stage_x = st.position_mm()
                        say(f"gc: best stage focus {xb:.3f} mm (S peak at {xs[k]:.2f}); stage at {stage_x:.3f}")
                        r["stage_scan"] = {"x_mm": xs.tolist(), "S": S, "best_mm": xb}
                    else:
                        say(f"alv: spot at {cam.locate()}")
                    for k_, lab in enumerate(ORDER):
                        base = C[lab]; dm.send(base); time.sleep(0.5)
                        cam.autoexp(0.3, 0.45)
                        best, amps, S = ab.focus_scan(dm, base, cam, say)
                        dm.send(base + best * ab.K[4]); time.sleep(0.3); cam.autoexp(0.45, 0.75)
                        frames = np.array(cam.frames(a.nfr))
                        sh = KSC101(sh_sn); sh.open()
                        try:
                            with sh.closed(0.5):
                                cam.grab(); dark = np.array(cam.frames(max(a.nfr // 2, 5)))
                        finally:
                            sh.close()
                        dmean = dark.mean(0); e = float(cam.ex.get())
                        ms = [ab.spot_metrics(f - dmean, cam.c, cam.table) for f in frames]
                        sr = np.array([m["SR"] for m in ms])
                        hdr = fits.Header({"CAMERA": name, "EXPUS": e, "WHEEL": WHEEL[name], "CMD": lab,
                                           "CMDFILE": str(cmds[lab])[-60:], "KL4UM": best, "STAGEX": stage_x if stage_x else -1,
                                           "LAMNOM": LAM_NOMINAL, "DATE-OBS": dt.datetime.now().isoformat(),
                                           "WINY0": int(cam.cut[0]), "WINX0": int(cam.cut[1])})
                        fits.writeto(out / f"{name}_{k_}_{lab}_frames.fits", frames.astype(np.float32), hdr)
                        fits.writeto(out / f"{name}_{k_}_{lab}_dark.fits", dmean.astype(np.float32), hdr)
                        stt = {"k": k_, "cmd": lab, "kl4_um": best, "exposure_us": e, "SR_nom": float(sr.mean()),
                               "SR_nom_std": float(sr.std()), "peak": float(np.mean([m["peak"] for m in ms])),
                               "sat_px": int(max((f >= ab.FULL).sum() for f in frames)), "focus_scan": {"amps": amps, "S": S}}
                        r["states"].append(stt)
                        say(f"[{name} {k_} {lab}] SR(lam {LAM_NOMINAL}) {stt['SR_nom']:.3f} +- {stt['SR_nom_std']:.3f}"
                            f" (frame std), KL4 {best:+.3f} um, exposure {e:.0f} us, peak {stt['peak']:.2f}, sat {stt['sat_px']}")
                        res["cams"][name] = r
                        (out / "result.json").write_text(json.dumps(res, indent=1, default=float))
                finally:
                    cam.close()
                    if name == "gc":
                        st.close()
    finally:
        dm.close(); say("DM reset to zero and released")
        (out / "result.json").write_text(json.dumps(res, indent=1, default=float))
    say(f"results in {out}")


if __name__ == "__main__":
    main()
