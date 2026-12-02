"""Step 2: camera gain vs repeatability (5 Nov 2026). Hypothesis H-gain: at GAI=100 (~+40 dB) the SHS is photon-starved
and the frame-to-frame scatter of the Zernikes is dominated by shot / read noise; lower gain + longer exposure at the
same peak grey level should reduce it.

For each gain G (argv, default 100 10 1): exposure SHU tuned so that the spot peak (p99.97 of dark-subtracted frame in
the beam box, hot pixels excluded) is ~70 % FS and no non-hot pixel saturates; then NL light frames (saved .big,
evaluated with the CURRENT SHSWorks evaluation parameters) and ND darks (shutter closed).
Wheel position unchanged (read and logged); DM: whatever is held (dm_hold Fizeau flat). Camera GAI/SHU restored at the end.
Outputs: frames/<HHMMSS>_gain<G>/ (light_xx.big, dark_xx.big, dark_mean.npy), gain_scan_<HHMMSS>.json/.out
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT.parent / "Thor"))
from relay_align.lab.fw102c import FW102C
from relay_align.lab.ksc101 import KSC101
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm, read_frame

GAINS = [float(g) for g in sys.argv[1:]] or [100.0, 10.0, 1.0]
NL, ND, TARGET = 12, 4, 0.70 * 4095
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
stamp = dt.datetime.now().strftime("%H%M%S")
log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

def thor():
    try:
        import pythor
        return {d["port"]: d["temp"] for d in pythor.get_thor_sensor_data("192.168.34.134") if d["connected"]}
    except Exception as e:                                 # noqa: BLE001
        return {"err": str(e)[:80]}

def peak_metric(img, dark, hot, box):
    y0, y1, x0, x1 = box
    d = (img - dark)[y0:y1, x0:x1][~hot[y0:y1, x0:x1]]
    nsat = int(((img >= 4094) & ~hot).sum())
    return float(np.percentile(d, 99.97)), nsat

wc = cfg["devices"]["filter_wheel"]
w = FW102C(wc["ftdi_serial"]); w.open(); pos = w.position(); w.close()
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF)); dw = DialogWatch().__enter__()
cam0 = s.cam(); p("start camera", cam0, "| wheel", pos, "| thor", thor())
BOX = (1511 - 450, 1511 + 450, 1859 - 450, 1859 + 450)       # beam box from raw_frames 113001 (centre 1859,1511)
res = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "wheel": pos, "cam0": cam0, "runs": []}
tmp = OUT / "frames" / "_tmp.big"
try:
    for G in GAINS:
        FR = OUT / "frames" / f"{stamp}_gain{G:g}"; FR.mkdir(parents=True, exist_ok=True)
        s.set_cam("GAI", G)
        shu = min(max(350 * 100 / G, 20), 900000)
        s.set_cam("SHU", round(shu))
        # dark at this gain for the metric (exposure-dependent dark is small; re-taken at the final SHU below)
        sh.shutter_close(); time.sleep(0.5); s.grab(); dk = read_frame(s.grab_save(tmp)); sh.shutter_open(); time.sleep(0.5)
        hot = dk > np.median(dk) + 200
        for it in range(8):
            s.grab()
            img = read_frame(s.grab_save(tmp))
            pk, nsat = peak_metric(img, dk, hot, BOX)
            p(f"G {G:g} SHU {shu:.0f} us: peak {pk:.0f} nsat {nsat}")
            if nsat == 0 and abs(pk - TARGET) < 0.08 * TARGET:
                break
            f = TARGET / max(pk, 50) if nsat == 0 else 0.6
            shu = min(max(shu * min(max(f, 0.3), 3.0), 20), 900000)
            s.set_cam("SHU", round(shu))
        cam = s.cam(); run = {"gain": G, "cam": cam, "light": [], "dark": [], "thor0": thor()}
        s.grab()                                             # drop one after the last change
        for i in range(NL):
            f = s.grab_save(FR / f"light_{i:02d}.big"); t0 = time.time(); ev = s.evaluate(); ev["dt_eval"] = time.time() - t0; ev["dialogs"] = len(dw.closed)
            run["light"].append({"file": f.name, "eval": ev, "TEM": s.temperature()})
            z = noll_nm(ev["zern_um"]) if ev["zern_um"] else {}
            p(f"  G {G:g} light {i}: code {ev['code']} t_eval {ev['dt_eval']:.1f}s dlg {ev['dialogs']} maxgray {ev['items'].get('max_gray')} n {ev['items'].get('n_spots')} "
              f"zfit {ev['items'].get('zfit_diam_mm')} " + " ".join(f"{k} {v:.1f}" for k, v in z.items()))
        sh.shutter_close(); time.sleep(0.5); s.grab()
        for i in range(ND):
            run["dark"].append({"file": s.grab_save(FR / f"dark_{i:02d}.big").name})
        sh.shutter_open(); time.sleep(0.5)
        L = np.array([read_frame(FR / r["file"]) for r in run["light"]])
        D = np.array([read_frame(FR / r["file"]) for r in run["dark"]])
        dm = D.mean(0); np.save(FR / "dark_mean.npy", dm.astype(np.float32))
        hot = dm > np.median(dm) + 200
        y0, y1, x0, x1 = BOX
        sub = (L.mean(0) - dm)[y0:y1, x0:x1]
        bgm = (sub < np.percentile(sub, 30)) & ~hot[y0:y1, x0:x1]
        pk, nsat = peak_metric(L.mean(0), dm, hot, BOX)
        Z = np.array([[noll_nm(r["eval"]["zern_um"])[k] for k in ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")]
                      for r in run["light"] if r["eval"]["code"] == 1])
        run["stats"] = {"exposure_us": cam["SHU"], "dark_mean": float(dm.mean()), "dark_tstd": float(D.std(0, ddof=1).mean()),
                        "n_hot": int(hot.sum()), "bg_mean": float(sub[bgm].mean()),
                        "bg_tstd": float(L[:, y0:y1, x0:x1][:, bgm].std(0, ddof=1).mean()),
                        "peak": pk, "nsat": nsat, "z_mean": Z.mean(0).tolist(), "z_std": Z.std(0, ddof=1).tolist(),
                        "n_spots": [r["eval"]["items"].get("n_spots") for r in run["light"]],
                        "zfit": [r["eval"]["items"].get("zfit_diam_mm") for r in run["light"]], "thor1": thor()}
        st = run["stats"]
        p(f"G {G:g}: SHU {cam['SHU']:.0f} us, dark {st['dark_mean']:.1f}+-{st['dark_tstd']:.2f} ADU, hot {st['n_hot']}, "
          f"bg {st['bg_mean']:.1f}+-{st['bg_tstd']:.2f}, peak {pk:.0f}, nsat {nsat}")
        p("   Z4 Z5 Z6 Z7 Z8 Z11 mean [nm]", np.round(Z.mean(0), 1).tolist())
        p("   std [nm]                     ", np.round(Z.std(0, ddof=1), 1).tolist())
        p("   n_spots", st["n_spots"], "zfit", sorted(set(x for x in st["zfit"] if x is not None)))
        res["runs"].append(run)
finally:
    s.set_cam("GAI", cam0["GAI"]); s.set_cam("SHU", cam0["SHU"])
    if not sh.is_open():
        sh.shutter_open()
    sh.close(); p("camera restored", s.cam()); s.close(); dw.__exit__(); p("dialogs closed:", dw.closed); res["dialogs"] = dw.closed
    tmp.unlink(missing_ok=True)
    (OUT / f"gain_scan_{stamp}.json").write_text(json.dumps(res, indent=1, default=str))
    (OUT / f"gain_scan_{stamp}.out").write_text("\n".join(log) + "\n")
