"""[Copy of data/20261105/shs_robust/offline_eval.py, 6 Nov 2026: use_items after each case (Zernike count follows
nRECZernikeOrder), higher Zernikes printed.]
Offline re-evaluation of saved raw SHS frames under different SHSWorks parameter sets (5 Nov 2026).

No camera grab: each case writes its parameters (write + read-back), then loads every .big of the chosen frame
folders into field 33 and evaluates (MID 30 + MID 04). Frame 0 of each folder is evaluated REPEAT times in a row
(determinism: must be bit-identical). The parameters touched are snapshotted first and restored at the end.

usage: python offline_eval.py CASES.json [tag]
CASES.json: {"folders": ["frames/114548_gain1", ...], "repeat": 3,
             "cases": {"name": {"par": value, ...}, ...}}      (each case starts from the snapshot + "base" if given)
Output: offline_<tag>_<HHMMSS>.json/.out
"""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm

spec = json.loads(Path(sys.argv[1]).read_text())
TAG = sys.argv[2] if len(sys.argv) > 2 else Path(sys.argv[1]).stem
stamp = dt.datetime.now().strftime("%H%M%S"); log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")
ZX = ("Z9", "Z10", "Z12", "Z13", "Z14", "Z15")   # printed when the order gives them (6 Nov copy)
base = spec.get("base", {})
touched = sorted(set(base) | {k for c in spec["cases"].values() for k in c} |
                 {"dSFSpotAzimutalCorrValue", "dSFRasterOffsetX", "dSFRasterOffsetY", "nSFOffset", "nSFSpotThreshold",
                  "nSFSize"})
s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF)); dw = DialogWatch().__enter__()
snap = s.pars(touched)
p("snapshot", snap)
res = {"spec": spec, "snapshot": snap, "cases": {}}
try:
    for name, case in spec["cases"].items():
        for k, v in snap.items():                            # back to the snapshot, then base, then the case
            if k in base or k in case:
                continue
        pars = {**base, **case}
        for k in [k for k in touched if k not in pars and k in snap and not k.startswith(("dSFRaster", "dSFSpotAz"))]:
            s.set_par_checked(k, snap[k])
        for k, v in pars.items():
            s.set_par_checked(k, v)
        s.use_items(list(PF))                                # the number of Zernikes follows nRECZernikeOrder
        rows = []
        for fol in spec["folders"]:
            files = sorted((OUT / fol).glob("light_*.big"))
            for j, f in enumerate(files):
                for r in range(spec.get("repeat", 1) if j == 0 else 1):
                    nd = len(dw.closed)
                    ev = s.load_eval(f)
                    az = s.par("dSFSpotAzimutalCorrValue")
                    auto = {k: s.par(k) for k in ("nSFOffset", "nSFSpotThreshold", "nSFSize")}
                    z = noll_nm(ev["zern_um"]) if ev["code"] == 1 and ev["zern_um"] else {}
                    rows.append({"folder": fol, "file": f.name, "rep": r, "code": ev["code"], "items": ev["items"],
                                 "zern_um": ev["zern_um"], "noll": z, "az": az, "eff": auto,
                                 "dialog": len(dw.closed) > nd})
        res["cases"][name] = {"pars": pars, "rows": rows}
        p(f"=== {name}: {pars}")
        for fol in spec["folders"]:
            rr = [r for r in rows if r["folder"] == fol and r["rep"] == 0]
            ok = [r for r in rr if r["code"] == 1]
            rep = [r for r in rows if r["folder"] == fol and r["file"] == rr[0]["file"]]
            det = all(r["zern_um"] == rep[0]["zern_um"] for r in rep)
            line = f"  {fol}: ok {len(ok)}/{len(rr)} codes {sorted(set(r['code'] for r in rr))} determ {det}"
            if ok:
                Z = np.array([[r["noll"][k] for k in ZK] for r in ok])
                ns = [r["items"].get("n_spots") for r in ok]; zf = [r["items"].get("zfit_diam_mm") for r in ok]
                line += (f" nspots {min(ns):.0f}-{max(ns):.0f} zfit {min(zf):.3f}-{max(zf):.3f}"
                         f"\n     mean {np.round(Z.mean(0), 1).tolist()}\n     std  {np.round(Z.std(0, ddof=1), 1).tolist() if len(ok) > 1 else '-'}"
                         + (f"\n     higher {[(k, round(float(np.mean([r['noll'][k] for r in ok])), 1)) for k in ZX if k in ok[0]['noll']]}"
                            if any(k in ok[0]['noll'] for k in ZX) else "")
                         + f"  az {np.mean([r['az'] for r in ok]):.2e} eff {ok[0]['eff']}")
            p(line)
finally:
    for k, v in snap.items():
        try:
            s.set_par_checked(k, v)
        except Exception as e:                                # noqa: BLE001
            p("RESTORE FAILED", k, v, e)
    p("restored snapshot; dialogs closed:", len(dw.closed))
    dw.__exit__(); s.close()
    (OUT / f"offline_{TAG}_{stamp}.json").write_text(json.dumps(res, indent=1, default=str))
    (OUT / f"offline_{TAG}_{stamp}.out").write_text("\n".join(log) + "\n")
