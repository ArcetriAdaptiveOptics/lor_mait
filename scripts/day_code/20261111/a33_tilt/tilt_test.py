"""A-33, bench test of the sub-pupil (claim C-58) with a commanded tilt (log 20261111 section 6).

Prediction written on 7 Nov (log 20261107 section 2, claims A-33): the SHS fits the wavefront on a disk of radius
1.300 mm, a fraction k = 0.82-0.85 of the pupil the DM Zernike commands are defined on, and reads wavefront = c times
the commanded mirror surface (c = 1.9-2.0). A commanded tilt of 1 nm RMS (Noll) must then be read as c k = 1.59 (SHS x)
/ 1.65 (SHS y) nm RMS of tilt on the SHS disk (range 1.56-1.70 from the ranges of c and k). Criterion fixed before
the run: measured |ratio| inside 1.56-1.70 = sub-pupil confirmed; the three differences of a run agree within 3 %.

Acquisition (python tilt_test.py run): DM = SHS flat of 6 Nov + A x ZernikeCmd row Noll j (basis rotated by -3 deg),
j = 2 then 3, A = +120, -120, +120, -120, +120 nm, 10 s settling (run 1; run 2: 60 s; run 3: python tilt_test.py run 20 480 9 = 20 s,
+-480 nm, 9 states), 2 raw SHS frames saved and 3 SHSWorks evaluations
(absolute tilt x / y in mrad) per state. Lamp SLS201, wheel 1, golden configuration already applied.
Analysis (python tilt_test.py analyse; stored frames only): spots and centroids as data/20261107/a28_subpupil/
raw_slopes.py (function spots, executed from that file), spots matched to the first frame, displacement of every spot
between states; for each inner state, (+) - (-) = sign x (state - mean of its two neighbours) (offset and linear drift
cancel), i.e. 240 nm of commanded difference. Tilt slope = mean displacement of the spots within 1.300 mm of the
centre of the spot pattern / lenslet focal length 1.7018 mm; Noll tilt coefficient a = slope x 1.300 mm / 2.
The sign of the own displacement is not tied to the sign convention of the prediction: magnitudes are compared.
Output: frames in run_<HHMMSS>/, tilt_test.out / .json / .png. The DM is reset to zero at the end of the run.
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "data/20261109/strehl"))
_a = sys.argv[2:] if len(sys.argv) > 1 and sys.argv[1] == "run" else []   # run [settling s] [amplitude nm] [number of states]
SETTLE = float(_a[0]) if _a else 10.0; AMP = int(_a[1]) if len(_a) > 1 else 120; NST = int(_a[2]) if len(_a) > 2 else 5
AMPS = [AMP * (-1) ** n for n in range(NST)]; FL = 1.7018; RFIT = 1.300; PRED = {"x": 1.59, "y": 1.65}; BAND = (1.56, 1.70)
log = open(OUT / "tilt_test.out", "a")


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(map(str, a)); print(s, flush=True); log.write(s + "\n"); log.flush()


def run():
    import yaml
    import aberr_bench as ab
    from relay_align.lab import dm_modes
    from relay_align.lab.devices import AlpaoDM
    from relay_align.lab.shs_golden import PF
    from relay_align.lab.shs_robust import DialogWatch, ShsLink
    cfg = yaml.safe_load((ROOT / "lab/lab_config.yaml").read_text(encoding="utf-8"))
    rd = OUT / f"run_{dt.datetime.now():%H%M%S}"; rd.mkdir()
    zc = dm_modes.rotate_basis(dm_modes.load_zernike_cmd(), -3.0); base = ab.load_cmd(ROOT / "bench" / "flat_shs_20261106.fits")
    dm = AlpaoDM(cfg["devices"]["dm"]); s = ShsLink(timeout_s=30); s.connect(); s.use_items(list(PF)); meta = []
    try:
        p("DM:", dm.open(), "run folder", rd.name)
        with DialogWatch():
            for j in (2, 3):
                for n, amp in enumerate(AMPS):
                    dm.send(base + dm_modes.command(zc, {j: amp})); time.sleep(SETTLE)
                    for i in range(2):
                        s.grab_save(rd / f"j{j}_s{n}_f{i}.big")
                    tt = []
                    for i in range(3):
                        s.grab(); ev = s.evaluate(); it = ev["items"]
                        tt.append([it.get("abs_tilt_x_mrad", np.nan), it.get("abs_tilt_y_mrad", np.nan), it.get("n_spots", np.nan)])
                    tt = np.array(tt); meta.append({"j": j, "n": n, "amp": amp, "tilt_x_mrad": tt[:, 0].tolist(), "tilt_y_mrad": tt[:, 1].tolist(), "code": ev["code"]})
                    p(f"Noll {j} state {n} amp {amp:+4d} nm: code {ev['code']}, SHSWorks tilt x {tt[:, 0].mean():+.4f} y {tt[:, 1].mean():+.4f} mrad (sd {tt[:, 0].std(ddof=1):.4f} / {tt[:, 1].std(ddof=1):.4f}), spots {tt[:, 2].mean():.0f}")
                    (rd / "states.json").write_text(json.dumps(meta, indent=1))
    finally:
        s.close(); dm.close(); p("DM reset to zero and released")
    return rd


def analyse(rd):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    src = (ROOT / "data/20261107/a28_subpupil/raw_slopes.py").read_text()
    ns = {}; exec(compile(src.split("\ndef grad_basis")[0].split('"""', 2)[2].replace("from zernike_tools import noll_to_nm, zernike", "")
                          .replace("OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]", f"ROOT = Path(r'{ROOT}'); OUT = ROOT"), "raw_slopes_funcs", "exec"), ns)
    meta = json.loads((rd / "states.json").read_text()); res = {"run": rd.name}
    fig, ax = plt.subplots(1, 3, figsize=(18, 5.5))
    for col, j in enumerate((2, 3)):
        ref = ns["spots"](ns["read_frame"](rd / f"j{j}_s0_f0.big"))[:, :2]; pos = []
        m = [s for s in meta if s["j"] == j]; sg = np.sign([s["amp"] for s in m]); da = 2 * abs(m[0]["amp"]); inner = range(1, len(m) - 1)
        for n in range(len(m)):
            fr = []
            for i in range(2):
                sp = ns["spots"](ns["read_frame"](rd / f"j{j}_s{n}_f{i}.big"))[:, :2]
                d = np.hypot(ref[:, None, 0] - sp[None, :, 0], ref[:, None, 1] - sp[None, :, 1]); k = d.argmin(1)
                q = sp[k].copy(); q[d.min(1) > 6 * 3.45e-3] = np.nan; fr.append(q)
            pos.append(np.mean(fr, axis=0))
        pos = np.array(pos); ok = np.isfinite(pos).all((0, 2)); c0 = ref[ok].mean(0)
        sel = ok & (np.hypot(ref[:, 0] - c0[0], ref[:, 1] - c0[1]) < RFIT)
        dif = np.array([sg[n] * (pos[n] - (pos[n - 1] + pos[n + 1]) / 2) for n in inner])  # (+) - (-), mm
        a = dif[:, sel].mean(1) / FL * RFIT / 2 * 1e6 / da          # [differences, x / y], Noll nm per nm commanded
        rmsres = (dif[:, sel] - dif[:, sel].mean(1, keepdims=True)).std() * 1e3
        t = np.array([[np.mean(s["tilt_x_mrad"]), np.mean(s["tilt_y_mrad"])] for s in m])
        tw = np.array([sg[n] * (t[n] - (t[n - 1] + t[n + 1]) / 2) for n in inner]) * 1e-3 * RFIT / 2 * 1e6 / da
        res[f"noll{j}"] = {"own_x": a[:, 0].tolist(), "own_y": a[:, 1].tolist(), "shsworks_x": tw[:, 0].tolist(), "shsworks_y": tw[:, 1].tolist(), "n_spots": int(sel.sum())}
        p(f"Noll {j} command, {sel.sum()} spots within {RFIT} mm: amplitude +-{da // 2} nm, own fit, SHS tilt per nm commanded, {len(a)} differences: "
          f"x {np.round(a[:, 0], 4).tolist()} y {np.round(a[:, 1], 4).tolist()}")
        for nm, v in (("own x", a[:, 0]), ("own y", a[:, 1]), ("SHSWorks abs tilt x", tw[:, 0]), ("SHSWorks abs tilt y", tw[:, 1])):
            p(f"   {nm}: {v.mean():+.4f} +- {v.std(ddof=1) / v.size ** .5:.4f} (standard error, N {v.size}; range min-max of the differences: {np.ptp(v) / max(abs(v.mean()), 1e-9) * 100:.1f} %)")
        p(f"   amplitude sqrt(x^2 + y^2), own: {np.hypot(a[:, 0].mean(), a[:, 1].mean()):.4f}; direction {np.degrees(np.arctan2(a[:, 1].mean(), a[:, 0].mean())):+.1f} deg; "
          f"spot-to-spot scatter of the displacement {rmsres:.2f} um (mean displacement {np.abs(dif[:, sel].mean(1)).max() * 1e3:.2f} um)")
        q = ax[col].quiver(ref[sel, 0], ref[sel, 1], dif[1, sel, 0], dif[1, sel, 1], np.hypot(dif[1, sel, 0], dif[1, sel, 1]) * 1e3, angles="xy", scale_units="xy", scale=4e-3 * da / 240, cmap="viridis")
        fig.colorbar(q, ax=ax[col], label=f"spot displacement, (+{da // 2}) - (-{da // 2}) nm [um]")
        ax[col].set_aspect("equal"); ax[col].set_xlabel("x on the SHS [mm]"); ax[col].set_ylabel("y on the SHS [mm]")
        ax[col].set_title(f"({'ab'[col]}) spot displacements for the commanded tilt Noll {j}\n(arrows magnified {250 * 240 / da:.0f} times)", loc="left", fontsize=10)
        for kx, (key, mk) in enumerate((("own_x", "o"), ("own_y", "s"))):
            v = np.abs(res[f"noll{j}"][key]); ax[2].plot(col * 2 + kx + np.linspace(-.15, .15, v.size), v, mk, color=("tab:blue", "tab:orange")[kx])
    ax[2].axhspan(*BAND, color="0.85", label="prediction of 7 Nov (1.56-1.70)")
    ax[2].set_xticks(range(4)); ax[2].set_xticklabels(["Noll 2\nSHS x", "Noll 2\nSHS y", "Noll 3\nSHS x", "Noll 3\nSHS y"]); ax[2].grid(alpha=.3); ax[2].legend(fontsize=8)
    ax[2].set_ylabel("|SHS tilt| per nm commanded (Noll RMS, SHS disk 1.300 mm)")
    ax[2].set_title("(c) measured response, one point per (+) - (-) difference, in time order", loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "tilt_test.png", dpi=90); (OUT / "tilt_test.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        analyse(run())
    else:
        analyse(sorted(OUT.glob("run_*"))[-1] if len(sys.argv) < 3 else OUT / sys.argv[2])
