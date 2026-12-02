"""2 Dec 2026, test T3 (log 20261202 §2.4; added to plan reports/plans/20261202_fnumber_discrepancy.md after T1).
Question: is the SHS curvature c taken from the SHSWorks wave-front map (as in every defocus-rate run) consistent with
the curvature computed from the raw spot displacements of the SAME frames (spot shift / lenslet focal length
1.7018 mm, the scale used for the beam angle in T1)? T1 + the 1 Dec defocus rate give sigma g = 1.022 +- 0.011; if the
map curvature is 2 % larger than the raw one, the defocus-rate F must be divided by about sqrt(1.022).

Acquisition (run): DM = Fizeau flat + amp x Noll 4 (rotated basis, nm RMS of mirror surface), A/B/A order
0, +A, 0, -A, 0, +A, 0, -A, 0, A = 200, 45 s settling; per state 4 x [one SHSWorks grab + evaluation -> wave-front map
(field 42, um, tip/tilt kept), then the raw image of the same grab saved (field 33)]. Lamp, wheel 1. DM reset at exit.
Analysis (analyse): c_map = least-squares fit W = piston + tilts + c r^2 + astigmatisms on the fixed mask of state 0
(r in lenslets; as p2_run_v6); c_raw from the raw frame: spot displacement field against the first frame of state 0,
within 1.3 mm of the pattern centre, fitted as shift = a + k (x, y) (+ astigmatic terms), c_raw = k / (FL 3.5556e-4)
[nm per lenslet^2] (W = c r^2 -> slope 2 c r per lenslet -> angle 2 c r 1e-9 / 75e-6 rad -> shift FL x angle).
Result: slope of c_map against c_raw over all frames = g_map / g_raw (1 if consistent).
usage: python map_vs_raw_defocus.py run [--amp 200]  |  python map_vs_raw_defocus.py analyse <run folder>
"""
import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "data/20261109/strehl"))
BASE = "data/20261104/20261104_155713_dm_hold/flatPosition.fits"; FL = 1.7018; RFIT = 1.300; PITCH_MM = 0.075


def run(a):
    import yaml
    import aberr_bench as ab
    from dm_flatten_shs import ShsWavefront
    from relay_align.lab import dm_modes
    from relay_align.lab.devices import AlpaoDM
    from relay_align.lab.fw102c import FW102C
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))
    out = HERE / f"defraw_{dt.datetime.now():%H%M%S}"; out.mkdir(); say = ab.Log(out / "run.log")
    wc = cfg["devices"]["filter_wheel"]; fw = FW102C(wc["ftdi_serial"], wc["positions"]); say("wheel: " + fw.open()); say(f"wheel at {fw.move(1)}"); fw.close()
    zc = dm_modes.rotate_basis(dm_modes.load_zernike_cmd(), -3.4); base = ab.load_cmd(ROOT / BASE)
    dm = AlpaoDM(cfg["devices"]["dm"]); wfs = ShsWavefront(cfg["devices"]["shs"], 1)
    res = {"base": BASE, "amp": a.amp, "states": []}
    try:
        say("DM: " + dm.open()); say("SHS: " + str(wfs.open()))
        dm.send(base); time.sleep(5)
        n = wfs.set_mask(n=5, erode=1); np.save(out / "mask.npy", wfs.mask); say(f"mask {n} lenslets")
        for k, sg in enumerate([0, 1, 0, -1, 0, 1, 0, -1, 0]):
            amp = sg * a.amp
            dm.send(base + (dm_modes.command(zc, {4: amp}) if amp else 0)); time.sleep(a.settle)
            for i in range(4):
                m = wfs._frame_um(); np.save(out / f"map_{k:02d}_{i}.npy", m.astype(np.float32))
                wfs._c.select_field(33); wfs._c.save_file(str(out / f"raw_{k:02d}_{i}.big"), "ORG")
            res["states"].append({"k": k, "amp": amp, "t": time.time()}); say(f"[{k}] amp {amp:+.0f}: 4 maps + raw frames")
            (out / "states.json").write_text(json.dumps(res, indent=1))
    finally:
        wfs.close(); dm.close(); say("DM reset to zero and released")
    return out


def analyse(rd):
    src = (ROOT / "data/20261107/a28_subpupil/raw_slopes.py").read_text(); ns = {}
    exec(compile(src.split("\ndef grad_basis")[0].split('"""', 2)[2].replace("from zernike_tools import noll_to_nm, zernike", "")
                 .replace("OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]", f"ROOT = Path(r'{ROOT}'); OUT = ROOT"), "f", "exec"), ns)
    ST = json.loads((rd / "states.json").read_text())["states"]; mask = np.load(rd / "mask.npy")
    yy, xx = np.nonzero(mask); X, Y = xx - xx.mean(), yy - yy.mean()
    A = np.column_stack([np.ones_like(X), X, Y, X ** 2 + Y ** 2, X ** 2 - Y ** 2, 2 * X * Y]).astype(float)
    ref = ns["spots"](ns["read_frame"](rd / "raw_00_0.big"))[:, :2]; c0 = ref.mean(0); sel = np.hypot(*(ref - c0).T) < RFIT
    rows = []
    for s in ST:
        for i in range(4):
            m = np.load(rd / f"map_{s['k']:02d}_{i}.npy")[mask] * 1e3; ok = np.isfinite(m)
            cm = np.linalg.lstsq(A[ok], m[ok], rcond=None)[0][3]
            sp = ns["spots"](ns["read_frame"](rd / f"raw_{s['k']:02d}_{i}.big"))[:, :2]
            d = np.hypot(ref[:, None, 0] - sp[None, :, 0], ref[:, None, 1] - sp[None, :, 1]); j = d.argmin(1)
            okr = sel & (d.min(1) < 8 * 3.45e-3); q = sp[j] - ref; u, v = (ref - c0).T
            # shift_x = a + k u + p u - q v ; shift_y = b + k v - p v - q u  (defocus k, astigmatisms p, q)
            Ux = np.column_stack([np.ones_like(u), np.zeros_like(u), u, u, v])[okr]; Uy = np.column_stack([np.zeros_like(u), np.ones_like(u), v, -v, u])[okr]
            co = np.linalg.lstsq(np.r_[Ux, Uy], np.r_[q[okr, 0], q[okr, 1]], rcond=None)[0]
            cr = co[2] / (FL * 2e-9 / (PITCH_MM * 75e-6))
            rows.append((s["k"], s["amp"], cm, cr))
    r = np.array(rows, float); cm, cr = r[:, 2] - r[r[:, 1] == 0, 2].mean(), r[:, 3]
    p_ = np.polyfit(cr, cm, 1); res = cm - np.polyval(p_, cr); se = np.sqrt((res ** 2).sum() / (len(cr) - 2) / ((cr - cr.mean()) ** 2).sum())
    lines = [f"{rd.name}: {len(r)} frames; per state mean c_map / c_raw [nm per lenslet^2]:"]
    for k in sorted(set(r[:, 0])):
        q = r[r[:, 0] == k]; lines.append(f"  state {int(k)} amp {q[0, 1]:+5.0f}: c_map {q[:, 2].mean():+.4f}  c_raw {q[:, 3].mean():+.4f}")
    lines.append(f"slope c_map against c_raw = g_map / g_raw = {p_[0]:.4f} +- {se:.4f} (1 if the map and the raw spots agree)")
    print("\n".join(lines)); (rd / "map_vs_raw.out").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("folder", nargs="?")
    ap.add_argument("--amp", type=float, default=200); ap.add_argument("--settle", type=float, default=45)
    a = ap.parse_args()
    if a.mode == "run":
        analyse(run(a))
    else:
        analyse((HERE / a.folder).resolve())
