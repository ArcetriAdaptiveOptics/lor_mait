"""[18 Nov 2026 copy (log 20261118 §8): golden loaded per source, exposure check skipped (re-tuned), tune 8 steps. Copy of data/20261105/shs_diff/dm_diff.py, 6 Nov 2026 (log 20261106): Zernikes to Z13 (golden order 8), trefoil
modes 8 / 9, rotation estimated per azimuthal order m (angle = atan(cross / target) / m), flat path as an option;
14:15: --rot ALPHA rotates the command basis in software (relay_align.lab.dm_modes.rotate_basis) to test the correction.]
Differential DM test of the frozen SHS configuration, + - + - + (5 Nov 2026, log 20261105 §14).

User suggestion: the DM (BAX699, linear within +-0.3 of command) is a calibrated wavefront source; read with the SHS
the difference between +A and -A of one mode, repeated, to see whether the SHS reading is correct and repeatable.

DM command = Fizeau flat + s * A * bench/ZernikeCmd.fits[mode] (command per metre of modal wavefront), s = + - + - +,
NB gated frames per state. Per run three A-B-A differences D_j = s_j (M_j - (M_j-1 + M_j+1) / 2), j = 1..3: each is
the response to 2A free of the static wavefront and of a linear drift. Gain = D(target) / 2A.
The DM is taken over from dm_hold (STOP -> released) and given back to a new dm_hold of the flat at the end; the
exposure is tuned at the flat to TARGET of full scale first and the golden exposure restored at the end.

usage: python dm_diff.py HOLD_FOLDER [NB] [--amps 120,60] [--modes 4,5,3,6,7] [--nraw 0]   (bench)
       --nraw K saves the first K raw frames of every state to frames_<HHMMSS>/A<A>_m<m>_s<k>/light_<i>.big
       (for offline re-evaluation with other parameters, ../shs_robust/offline_eval.py)
       python dm_diff.py --analyse dm_diff_<HHMMSS>.json   (offline, re-runs the analysis)
Output: dm_diff_<HHMMSS>.json / .out (json rewritten after every run)
"""
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z9", "Z10", "Z11", "Z12", "Z13")
TARGET = {3: "Z4", 4: "Z5", 5: "Z6", 6: "Z8", 7: "Z7", 8: "Z10", 9: "Z9"}   # 8 / 9: expected from the transposition (C-49)       # checked by the data of 14:12: mode 6 moves Z8, mode 7 Z7
                                                              # (the bench run used 6: Z7, 7: Z8; --analyse uses this)
ORDER_N = {3: 2, 4: 2, 5: 2, 6: 3, 7: 3, 8: 3, 9: 3}
AZ_M = {3: 0, 4: 2, 5: 2, 6: 1, 7: 1, 8: 3, 9: 3}                   # azimuthal order of each mode
PARTNER = {"Z5": "Z6", "Z6": "Z5", "Z7": "Z8", "Z8": "Z7", "Z9": "Z10", "Z10": "Z9"}
AMPS = (120.0, 60.0)
MODES = (4, 5, 3, 6, 7)
SIGNS = (1, -1, 1, -1, 1)
TUNE_FRAC = 0.72
NSPOTS_TOL = 0
log = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def analyse_run(run: dict) -> dict:
    st = run["states"]; D, SE = [], []
    for j in (1, 2, 3):
        if not all(st[k]["sem"] for k in (j - 1, j, j + 1)):
            continue
        m = [np.array(st[k]["mean"]) for k in (j - 1, j, j + 1)]
        e = [np.array(st[k]["sem"]) for k in (j - 1, j, j + 1)]
        D.append(SIGNS[j] * (m[1] - (m[0] + m[2]) / 2))
        SE.append(np.sqrt(e[1] ** 2 + (e[0] ** 2 + e[2] ** 2) / 4))
    if not D:
        return {}
    D, SE = np.array(D), np.array(SE)
    w = 1 / SE ** 2
    mean = (D * w).sum(0) / w.sum(0); se = 1 / np.sqrt(w.sum(0))
    chi2 = (((D - mean) / SE) ** 2).sum(0) if len(D) > 1 else np.full(len(ZK), np.nan)
    it = ZK.index(TARGET[run["mode"]]); twoA = 2 * run["A_nm"]
    return {"D": D.tolist(), "SE": SE.tolist(), "mean": mean.tolist(), "se": se.tolist(),
            "chi2": chi2.tolist(), "ndof": len(D) - 1, "gain": float(mean[it] / twoA),
            "gain_se": float(se[it] / twoA), "gain_each": (D[:, it] / twoA).tolist(),
            "spread_frac": float(np.ptp(D[:, it]) / twoA) if len(D) > 1 else None,
            "largest": ZK[int(np.argmax(np.abs(mean)))]}


def report(res: dict) -> None:
    p("\nper run: weighted mean of the A-B-A differences D [nm] (SE); target gain; spread of the 3 gains")
    for run in res["runs"]:
        a = run.get("an") or {}
        if not a:
            p(f"  m{run['mode']} A {run['A_nm']:.0f}: no complete A-B-A"); continue
        p(f"  m{run['mode']} ({TARGET[run['mode']]}) A {run['A_nm']:3.0f}: "
          + " ".join(f"{z} {x:+7.1f}({e:3.1f})" for z, x, e in zip(ZK, a["mean"], a["se"]))
          + f" | gain {a['gain']:.4f}+-{a['gain_se']:.4f} each {['%.4f' % g for g in a['gain_each']]}"
          + (f" spread {100*a['spread_frac']:.1f}%" if a["spread_frac"] is not None else "")
          + f" chi2(target) {a['chi2'][ZK.index(TARGET[run['mode']])]:.1f}/{a['ndof']}"
          + ("" if a["largest"] == TARGET[run["mode"]] else f"  LARGEST {a['largest']}"))
    p("\nodd / even parts from all valid frames (no drift correction): odd = (mean+ - mean-)/2 / A, even = (mean+ + mean-)/2 [nm]")
    for run in res["runs"]:
        it = ZK.index(TARGET[run["mode"]]); pl, mi = [], []
        for st in run["states"]:
            v = [r["noll"][TARGET[run["mode"]]] for r in st["rows"] if r["valid"]]
            (pl if st["sign"] > 0 else mi).extend(v)
        if pl and mi:
            a, b = np.mean(pl), np.mean(mi)
            run["odd_gain"] = float((a - b) / 2 / run["A_nm"]); run["even_nm"] = float((a + b) / 2)
            p(f"  m{run['mode']} {TARGET[run['mode']]} A {run['A_nm']:3.0f}: n+ {len(pl):2d} n- {len(mi):2d} "
              f"odd gain {run['odd_gain']:+.4f} even {run['even_nm']:+6.1f} nm")
    p("\ngain (A-B-A) vs amplitude")
    for m in MODES:
        row = [(r["A_nm"], r["an"]["gain"], r["an"]["gain_se"]) for r in res["runs"] if r["mode"] == m and r.get("an")]
        p(f"  m{m} {TARGET[m]}: " + "  ".join(f"A {A:3.0f}: {g:+.4f}({e:.4f})" for A, g, e in sorted(row)))
    p("\nlinearity: gain at 60 nm / gain at 120 nm")
    by = {(r["mode"], r["A_nm"]): r.get("an") for r in res["runs"]}
    for m in MODES:
        a, b = by.get((m, 120.0)), by.get((m, 60.0))
        if a and b:
            p(f"  m{m} {TARGET[m]}: {b['gain']:.4f} / {a['gain']:.4f} = {b['gain']/a['gain']:.4f}"
              f"  diff {b['gain']-a['gain']:+.4f} ({(b['gain']-a['gain'])/np.hypot(a['gain_se'], b['gain_se']):+.1f} SE)")
    p("\nradial order: gain per mode (A = 120 nm); (b) predicts gain_n3 = gain_n2^1.5")
    g2 = [abs(by[(m, 120.0)]["gain"]) for m in MODES if ORDER_N[m] == 2 and by.get((m, 120.0))]
    g3 = [abs(by[(m, 120.0)]["gain"]) for m in MODES if ORDER_N[m] == 3 and by.get((m, 120.0))]
    if g2 and g3:
        p(f"  n=2 mean {np.mean(g2):.4f} {['%.4f' % x for x in g2]}; n=3 mean {np.mean(g3):.4f} {['%.4f' % x for x in g3]};"
          f" (b) predicts {np.mean(g2)**1.5:.4f}")
    p("\ncross-talk as a rotation: r = D_other / D_target; astig angle = 0.5 atan(r), coma angle = atan(r) [deg]")
    for m in MODES:
        if not AZ_M.get(m):
            continue
        o = PARTNER[TARGET[m]]
        for A in AMPS:
            a = by.get((m, A))
            if a:
                t, x = a["mean"][ZK.index(TARGET[m])], a["mean"][ZK.index(o)]
                ex = a["se"][ZK.index(o)] / abs(t)
                p(f"  m{m} (azimuthal order {AZ_M[m]}) A {A:.0f}: {o}/{TARGET[m]} = {x/t:+.3f} +- {ex:.3f}"
                  f" -> {np.degrees(np.arctan(x / t)) / AZ_M[m]:+.2f} +- {np.degrees(ex) / AZ_M[m]:.2f} deg")


def bench(hold: Path, nb: int, amps=AMPS, modes=MODES, nraw: int = 0, nspots: int | None = None,
          source: str = "HeNe", tune_frac: float = TUNE_FRAC, rot: float = 0.0) -> dict:
    import yaml
    from astropy.io import fits
    from dm_hold import load_cmd
    from relay_align.lab import shs_golden as sg
    from relay_align.lab.devices import AlpaoDM
    from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
    g = sg.load(source=source)                          # 18 Nov: per-source exposure and spot gate
    if nspots:                                                 # SLS201: one spot always missing (log §15)
        g["gates"]["n_spots"] = nspots
    g["gates"]["n_spots_tol"] = NSPOTS_TOL
    FLAT = ROOT / "data" / "20261104" / "20261104_155713_dm_hold" / "flatPosition.fits"    # Fizeau flat
    flat, _ = load_cmd(FLAT); Zc = fits.getdata(ROOT / "bench" / "ZernikeCmd.fits")
    if rot:
        from relay_align.lab.dm_modes import rotate_basis
        Zc = rotate_basis(Zc, rot); p(f"command basis rotated by {rot:+.2f} deg (dm_modes.rotate_basis)")
    res = {"flat": str(FLAT.relative_to(ROOT)), "NB": nb, "source": source, "tune_frac": tune_frac, "nspots_gate": g["gates"]["n_spots"], "nspots_tol": g["gates"].get("n_spots_tol", 0), "amps": list(amps), "modes": list(modes), "nraw": nraw, "signs": SIGNS, "rot_deg": rot, "runs": [], "start": dt.datetime.now().isoformat()}
    for m in modes:
        c = flat + max(amps) * 1e-9 * Zc[m]
        p(f"mode {m}: |A cmd| max {np.abs(max(amps)*1e-9*Zc[m]).max():.4f}, max |flat+cmd| {np.abs(c).max():.3f}")
        assert np.abs(c).max() < 0.3
    (hold / "STOP").write_text("dm_diff.py takes the DM\n")
    t0 = time.time()
    while "released" not in (hold / "run.log").read_text() and time.time() - t0 < 30:
        time.sleep(0.5)
    p("dm_hold released:", "released" in (hold / "run.log").read_text())
    dm = AlpaoDM(cfg["devices"]["dm"]); p(dm.open())
    s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF))
    try:
        with DialogWatch() as dw:
            E0 = float(s.cam()["SHU"])                     # restored at the end (golden for the HeNe, tuned for the SLS201)
            bad = [b for b in sg.check(s, g) if not b.startswith("camera SHU")]
            if bad:
                raise SystemExit(f"golden differs: {bad}")
            dm.send(flat); time.sleep(1.5)
            res["exposure_us"] = sg.tune(s, g, target_frac=tune_frac, iters=8); p(f"exposure tuned: {res['exposure_us']:.0f} us")
            sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab()
            for A in amps:
                for m in modes:
                    run = {"mode": m, "A_nm": A, "target": TARGET[m], "states": [], "t0": time.time()}
                    for k, sgn in enumerate(SIGNS):
                        dm.send(flat + sgn * A * 1e-9 * Zc[m]); time.sleep(1.5); s.grab()
                        rows = []
                        for i in range(nb):
                            if i < nraw:
                                s.grab_save(OUT / f"frames_{STAMP}" / f"A{A:.0f}_m{m}_s{k}" / f"light_{i:02d}.big")
                            else:
                                s.grab()
                            ev = s.evaluate(); why = sg.gate(ev, g)
                            rows.append({"t": ev["t"], "valid": not why, "why": why, "items": ev["items"],
                                         "noll": noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}})
                        ok = [r for r in rows if r["valid"]]
                        Z = np.array([[r["noll"][z] for z in ZK] for r in ok])
                        st = {"sign": sgn, "n": len(ok), "rows": rows,
                              "mean": Z.mean(0).tolist() if len(ok) else None,
                              "sem": (Z.std(0, ddof=1) / np.sqrt(len(ok))).tolist() if len(ok) > 1 else None,
                              "maxgray": float(np.nanmedian([r["items"].get("max_gray", np.nan) for r in rows])),
                              "TEM": s.temperature()}
                        run["states"].append(st)
                        p(f"  A {A:3.0f} m{m} {'+' if sgn > 0 else '-'} valid {len(ok):2d}/{nb} maxgray {st['maxgray']:.0f} "
                          + (" ".join(f"{z} {v:+7.1f}" for z, v in zip(ZK, st["mean"])) if st["mean"]
                             else str([r["why"] for r in rows][:2])))
                    run["an"] = analyse_run(run); res["runs"].append(run)
                    a = run["an"]
                    if a:
                        p(f"  -> gain {a['gain']:.4f}+-{a['gain_se']:.4f} each {['%.4f' % x for x in a['gain_each']]}")
                    (OUT / f"dm_diff_{STAMP}.json").write_text(json.dumps(res, indent=0, default=str))
            dm.send(flat); time.sleep(1.5)
            res["dialogs"] = dw.closed
    finally:
        if "E0" in locals():
            s.set_cam("SHU", round(E0)); s.grab()
        s.close()
        dm.send(flat); dm.close()                                  # close() resets the DM to zero
        subprocess.Popen([sys.executable, str(ROOT / "scripts" / "dm_hold.py"), str(FLAT), "--note",
                          "Fizeau flat, re-held after dm_diff.py (6 Nov)"], cwd=str(ROOT),
                         stdout=open(OUT / f"dm_hold_after_{STAMP}.txt", "w"), stderr=subprocess.STDOUT)
        p("starting exposure restored; DM given back to a new dm_hold of the flat")
    res["end"] = dt.datetime.now().isoformat()
    return res


if __name__ == "__main__":
    if sys.argv[1] == "--analyse":
        f = OUT / Path(sys.argv[2]).name; STAMP = f.stem.split("_")[-1]
        res = json.loads(f.read_text())
        AMPS = tuple(res.get("amps", AMPS)); MODES = tuple(res.get("modes", MODES))
        for r in res["runs"]:
            r["an"] = analyse_run(r)
        report(res)
        (OUT / f"dm_diff_{STAMP}_analysis.out").write_text("\n".join(log) + "\n")
    else:
        import argparse
        ap = argparse.ArgumentParser(); ap.add_argument("hold"); ap.add_argument("nb", nargs="?", type=int, default=12)
        ap.add_argument("--amps", default="120,60"); ap.add_argument("--modes", default="4,5,3,6,7")
        ap.add_argument("--nraw", type=int, default=0); ap.add_argument("--nspots", type=int)
        ap.add_argument("--source", default="HeNe"); ap.add_argument("--tune-frac", type=float, default=TUNE_FRAC)
        ap.add_argument("--nspots-tol", type=int, default=0); ap.add_argument("--rot", type=float, default=0.0)
        a = ap.parse_args(); NSPOTS_TOL = a.nspots_tol
        STAMP = dt.datetime.now().strftime("%H%M%S")
        AMPS = tuple(float(x) for x in a.amps.split(",")); MODES = tuple(int(x) for x in a.modes.split(","))
        res = bench(Path(a.hold), a.nb, AMPS, MODES, a.nraw, a.nspots, a.source, a.tune_frac, a.rot)
        report(res)
        (OUT / f"dm_diff_{STAMP}.json").write_text(json.dumps(res, indent=0, default=str))
        (OUT / f"dm_diff_{STAMP}.out").write_text("\n".join(log) + "\n")
