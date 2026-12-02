"""Strehl ratio vs the assumed wavelength from the frames saved by strehl_ab.py (6 Nov 2026, log 20261106 §16).
The diode wavelength is not known: the SR (peak fraction / pixel-integrated obscured Airy, aberr_bench.spot_metrics)
is recomputed for LAMS; the A/B pattern does not depend on it, the absolute SR does (~1/lambda^2 at fixed WFE... the
ideal peak fraction scales with (pix / lambda F)^2).
usage: python strehl_lambda.py strehl_<HHMMSS>   -> strehl_lambda.json / .png in that folder
"""
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import aberr_bench as ab  # noqa: E402

LAMS = (0.632, 0.63, 0.64, 0.65, 0.66, 0.67, 0.68)   # 0.632 = the diode (user, 17:46); the rest: sensitivity
run = HERE / Path(sys.argv[1]).name; res = json.loads((run / "result.json").read_text())
out = {"lams_um": LAMS, "cams": {}}
for name, r in res["cams"].items():
    cam = {"F": r["F"], "pix": r["pix"], "eps": r["eps"]}; rows = []
    for st in r["states"]:
        fr = fits.getdata(run / f"{name}_{st['k']}_{st['cmd']}_frames.fits").astype(float)
        dk = fits.getdata(run / f"{name}_{st['k']}_{st['cmd']}_dark.fits").astype(float)
        row = {"k": st["k"], "cmd": st["cmd"], "SR": {}, "SR_std": {}}
        for lam in LAMS:
            ab.LAM_UM = lam; tab = ab.airy_pf_table(cam["F"], cam["pix"], cam["eps"])
            s = np.array([ab.spot_metrics(f - dk, cam, tab)["SR"] for f in fr])
            key = "0.632" if lam == 0.632 else f"{lam:.2f}"
            row["SR"][key] = float(s.mean()); row["SR_std"][key] = float(s.std())
        rows.append(row)
        print(name, st["k"], st["cmd"], " ".join(f"{l}: {v:.3f}" for l, v in row["SR"].items()), flush=True)
    A = {l: np.mean([x["SR"][l] for x in rows if x["cmd"] == "A"]) for l in rows[0]["SR"]}
    B = {l: np.mean([x["SR"][l] for x in rows if x["cmd"] == "B"]) for l in rows[0]["SR"]}
    out["cams"][name] = {"states": rows, "mean_A": A, "mean_B": B}
    print(name, "mean A", {k: round(v, 3) for k, v in A.items()}, "mean B", {k: round(v, 3) for k, v in B.items()})
(run / "strehl_lambda.json").write_text(json.dumps(out, indent=1))

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt   # noqa: E402
fig, ax = plt.subplots(1, len(out["cams"]), figsize=(5.5 * len(out["cams"]), 4.2), squeeze=False)
names = {"gc": "GC1350, output focus", "alv": "Alvium, intermediate focus"}
for a_, (name, c) in zip(ax[0], out["cams"].items()):
    for lam, col in ((0.632, "C3"), (0.65, "C1"), (0.68, "C2")):
        l = f"{lam:.2f}" if lam != 0.632 else "0.632"; ks = [x["k"] for x in c["states"]]
        a_.errorbar(ks, [x["SR"][l] for x in c["states"]], [x["SR_std"][l] for x in c["states"]], fmt="o-", color=col,
                    capsize=3, label=f"assumed wavelength {lam * 1000:.0f} nm")
    for x in c["states"]:
        a_.annotate(x["cmd"], (x["k"], x["SR"]["0.632"]), textcoords="offset points", xytext=(4, 6), fontsize=9)
    a_.set_xlabel("state in time order (A = Fizeau flat, B = SHS flat)"); a_.set_ylabel("Strehl ratio")
    a_.set_title(f"({'ab'[list(out['cams']).index(name)]}) {names.get(name, name)}", loc="left", fontsize=10)
    a_.grid(alpha=.3); a_.legend(fontsize=8)
fig.tight_layout(); fig.savefig(run / "strehl_lambda.png", dpi=90); print(run / "strehl_lambda.png")
