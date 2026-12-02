"""Online validation of the frozen SHS configuration (lab/shs_golden/golden.yaml), 5 Nov 2026.

Interleaved blocks A B A C A ...: A = golden (gain 1, golden exposure, wheel 1); the others change ONE thing:
  E<x>  exposure x ms at gain 1 (flux on the sensor x / golden, same photons per ADU)
  G10   GenICam gain 10, exposure / 10 (same ADU, 10x fewer photo-electrons)
  W2    wheel position 2 (OD ~1.21) with gain 10 and exposure x 16 / 10 (same ADU, 1.6x fewer photons than G10)
E<x>s = E<x> with the threshold scaled by x / golden exposure.
Each block: camera set (read back), dark into field 34 with the shutter (SHSWorks subtracts it, nRECRefType 8),
NB frames grabbed + evaluated, the first 2 saved raw (.big). Judged by the A/B/A difference: block mean minus the mean
of the two neighbouring A blocks, against its standard error (criterion written before the data: |diff| < 3 SE and
< 5 nm for Z4-Z11 -> flux-independent). Gates: code, n_spots, Zernike diameter (max grey only flagged here).
Thor temperatures and camera TEM per block. Camera, wheel, shutter restored at the end.
usage: python validate_golden.py [NB] [plan]   plan e.g. "A,E16,A,E40,A,G10,A,W2,A"
Output: validate_<HHMMSS>.json/.out, frames/validate_<HHMMSS>/
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT.parent / "Thor"))
from relay_align.lab import shs_golden as sg
from relay_align.lab.fw102c import FW102C
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm

NB = int(sys.argv[1]) if len(sys.argv) > 1 else 8
PLAN = (sys.argv[2] if len(sys.argv) > 2 else "A,E24,A,E24s,A,E40,A,E40s,A,E16s,A,G10,A,W2,A").split(",")
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
g = sg.load(); E0 = g["camera"]["exposure_us"]; THR0 = g["par"]["nSFSpotThreshold"]
stamp = dt.datetime.now().strftime("%H%M%S"); FR = OUT / "frames" / f"validate_{stamp}"; FR.mkdir(parents=True)
log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
def thor():
    try:
        import pythor
        return {d["port"]: d["temp"] for d in pythor.get_thor_sensor_data("192.168.34.134") if d["connected"]}
    except Exception as e:                                  # noqa: BLE001
        return {"err": str(e)[:60]}
def config(name):
    if name == "A":
        return {"gain": 1.0, "shu": E0, "wheel": 1}
    if name.startswith("E"):                     # E24 = 24 ms; E24s = same with the threshold scaled by the exposure
        ms = float(name[1:].rstrip("s"))
        return {"gain": 1.0, "shu": ms * 1000, "wheel": 1,
                "thr": round(THR0 * ms * 1000 / E0) if name.endswith("s") else THR0}
    if name == "G10":
        return {"gain": 10.0, "shu": E0 / 10, "wheel": 1}
    if name.startswith("W") and "e" in name:     # W<pos>g<gain>e<ms>, e.g. W2g10e36
        pos, rest = name[1:].split("g"); gain, ms = rest.split("e")
        return {"gain": float(gain), "shu": float(ms) * 1000, "wheel": int(pos)}
    if name == "W2":
        return {"gain": 10.0, "shu": E0 / 10 * 10 ** g.get("od_w2", 1.21), "wheel": 2}
    raise ValueError(name)

wc = cfg["devices"]["filter_wheel"]; w = FW102C(wc["ftdi_serial"]); w.open(); pos0 = w.position()
s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF))
res = {"plan": PLAN, "NB": NB, "blocks": [], "golden_sha256": sg.sha256()}
with DialogWatch() as dw:
    try:
        bad = sg.check(s, g)
        p("golden check:", "OK" if not bad else bad)
        if bad:
            raise SystemExit("apply golden first")
        for b, name in enumerate(PLAN):
            c = config(name)
            if w.position() != c["wheel"]:
                w.move(c["wheel"])
            s.set_cam("GAI", c["gain"]); s.set_cam("SHU", round(c["shu"])); s.grab()
            s.set_par_checked("nSFSpotThreshold", c.get("thr", THR0))
            sg.take_dark(s, cfg["devices"]["shutter"]["serial"])
            s.grab()
            rows = []
            for i in range(NB):
                if i < 2:
                    s.grab_save(FR / f"b{b:02d}_{name}_{i}.big")
                else:
                    s.grab()
                ev = s.evaluate(); why = [x for x in sg.gate(ev, g) if not x.startswith("max grey")
                                                and (name == "A" or not x.startswith("n_spots"))]
                rows.append({"code": ev["code"], "valid": not why, "why": why, "items": ev["items"],
                             "noll": noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}, "t": ev["t"]})
            ok = [r for r in rows if r["valid"]]
            Z = np.array([[r["noll"][k] for k in ZK] for r in ok]) if ok else np.zeros((0, len(ZK)))
            blk = {"b": b, "name": name, "cfg": c, "rows": rows, "n_valid": len(ok), "thor": thor(), "TEM": s.temperature(),
                   "max_gray": [r["items"].get("max_gray") for r in rows], "n_spots": sorted({r["items"].get("n_spots") for r in rows if r["items"]}),
                   "mean": Z.mean(0).tolist() if len(ok) else None,
                   "sem": (Z.std(0, ddof=1) / np.sqrt(len(ok))).tolist() if len(ok) > 1 else None,
                   "sd": Z.std(0, ddof=1).tolist() if len(ok) > 1 else None}
            res["blocks"].append(blk)
            p(f"[{b:2d}] {name:4s} gain {c['gain']:g} SHU {c['shu']:.0f} wheel {c['wheel']} valid {len(ok)}/{NB} "
              f"spots {blk['n_spots']} maxgray {np.nanmedian([x or np.nan for x in blk['max_gray']]):.0f} TEM {blk['TEM']}"
              + (f"\n      mean {np.round(Z.mean(0), 1).tolist()} sd {np.round(Z.std(0, ddof=1), 1).tolist()}" if len(ok) > 1 else "")
              + ("" if len(ok) == NB else f"\n      rejected: {[r['why'] for r in rows if not r['valid']][:3]}"))
    finally:
        s.set_cam("GAI", g["camera"]["gain"]); s.set_cam("SHU", E0); s.grab()
        s.set_par_checked("nSFSpotThreshold", THR0)
        if w.position() != pos0:
            w.move(pos0)
        w.close(); s.close()
        res["dialogs"] = dw.closed
# A/B/A analysis
A = [k for k, b in enumerate(res["blocks"]) if b["name"] == "A" and b["mean"]]
p("\nA/B/A: block mean - mean of the neighbouring A blocks [nm]  (SE)   verdict (|d| < 3 SE and < 5 nm)")
for k, b in enumerate(res["blocks"]):
    if b["name"] == "A" or not b["mean"]:
        continue
    lo = max([a for a in A if a < k], default=None); hi = min([a for a in A if a > k], default=None)
    nb = [res["blocks"][a] for a in (lo, hi) if a is not None]
    ref = np.mean([x["mean"] for x in nb], axis=0); refse = np.sqrt(np.sum([np.square(x["sem"]) for x in nb], axis=0)) / len(nb)
    d = np.array(b["mean"]) - ref; se = np.sqrt(np.square(b["sem"]) + np.square(refse))
    ok = (np.abs(d) < 3 * se) & (np.abs(d) < 5)
    b["abA"] = {"d": d.tolist(), "se": se.tolist(), "pass": ok.tolist()}
    p(f"  {b['name']:4s} " + " ".join(f"{z} {x:+6.1f}({e:4.1f}){'' if o else '!'}" for z, x, e, o in zip(ZK, d, se, ok)))
Aall = np.array([res["blocks"][a]["mean"] for a in A])
p("A blocks drift (max-min) [nm]: " + " ".join(f"{z} {x:.1f}" for z, x in zip(ZK, Aall.max(0) - Aall.min(0))))
p("dialogs closed:", len(res["dialogs"]))
(OUT / f"validate_{stamp}.json").write_text(json.dumps(res, indent=1, default=str))
(OUT / f"validate_{stamp}.out").write_text("\n".join(log) + "\n")
