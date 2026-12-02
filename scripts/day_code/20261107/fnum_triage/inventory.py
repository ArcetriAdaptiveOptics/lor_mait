"""Inventory of every output F/# estimate on the LAS bench (21 Oct - 6 Nov 2026), and the measured fingerprint.

Own analysis, writing session of 7 Nov 2026 (question of the user: "why does no F/# method agree with another?").
Numbers are copied from reports/output_fnumber/output_fnumber.md (sections cited) and, where a stored fit exists,
re-read from its JSON (data/2026102*/fresnel/, data/*/fn_scan_*/fit.json, data/20261106/fnum/). Nothing is re-fitted.

Outputs next to this script: inventory.json, inventory.csv, inventory.png (values per method, ratios to the Fresnel
value of the same pupil stop), windows.png (F/# in sliding 10 mm windows against distance from focus).
Usage: python inventory.py
"""
import csv
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
D = ROOT / "data"

# --- stored fits -----------------------------------------------------------------------------------------------
SCANS = {  # key: (fresnel json, fit.json (50 % edge + moments), stop, source, band name of the main Fresnel fit)
    "ring_LED": ("20261027/fresnel/fresnel_fit_fn_scan_diode2_fine_152940.json", "20261027/fn_scan_diode2_fine_152940/fit.json",
                 "23 mm ring", "LED"),
    "ring_HeNe": ("20261027/fresnel/fresnel_fit_fn_scan_fine_121858.json", "20261027/fn_scan_fine_121858/fit.json",
                  "23 mm ring", "HeNe"),
    "membrane_halogen": ("20261027/fresnel/fresnel_fit_fn_scan_dmstop_sls_fine_150654.json",
                         "20261027/fn_scan_dmstop_sls_fine_150654/fit.json", "DM membrane 22.5 mm", "SLS201 lamp"),
    "designmask_halogen": ("20261027/fresnel/fresnel_fit_fn_scan_mask206_sls_fine_152124.json",
                           "20261027/fn_scan_mask206_sls_fine_152124/fit.json", "design mask 19.7x20.6", "SLS201 lamp"),
    "mask_lamp": ("20261106/fnum/fresnel_fit_fn_scan_mask_sls201_130202.json", "20261106/fnum/fn_scan_mask_sls201_130202/fit.json",
                  "current mask", "SLS201 lamp"),
    "mask_diode": ("20261106/fnum/fresnel_fit_fn_scan_diode_shsflat_174921.json",
                   "20261106/fnum/fn_scan_diode_shsflat_174921/fit.json", "current mask", "laser diode 632 nm"),
}
stored = {}
for k, (fj, ej, stop, src) in SCANS.items():
    f = json.loads((D / fj).read_text()); e = json.loads((D / ej).read_text())
    main = next(iter(f["bands"])); b = f["bands"][main]
    xf = b["x_focus_mm"]
    stored[k] = {"stop": stop, "source": src, "fresnel_band": main, "F_fresnel": b["F"], "F_fresnel_err": b["F_err"],
                 "x_focus_fresnel": xf, "rms_resid_um": b["rms_resid_um"],
                 "win_fresnel": b["sliding"], "Rg_over_R50": b["Rg_over_R50"], "blur_um": b["blur_sigma_um"],
                 "x_mm": f["x_mm"], "resid_um": b["resid_um"],
                 "F_edge50": e["edge"]["F"], "x_focus_edge50": e["edge"]["x_focus_mm"],
                 "F_moments": e["moments"]["F"], "k_moments": e["moments"]["D_over_sigma"], "x_focus_moments": e["moments"]["x_focus_mm"],
                 "win_centre": e["sliding"]["centre_mm"], "win_edge50": e["sliding"]["F_edge"], "win_moments": e["sliding"]["F_moments"],
                 "x_range": e["x_range_mm"],
                 "fresnel_spectrum_variants": {n: bb["F"] for n, bb in f["bands"].items()}}

# --- inventory (every estimate; value, low, high: low/high = quoted range or window range, else value +- stat) ---
# columns: stop, date, source, instrument, measures, definition, z range (distance from focus, mm), value, lo, hi, kind, ref
S = stored
I = []


def add(stop, date, source, inst, meas, defn, zr, val, lo, hi, kind, ref):
    I.append(dict(stop=stop, date=date, source=source, instrument=inst, measures=meas, definition=defn, z_range_mm=zr,
                  value=val, lo=lo, hi=hi, kind=kind, ref=ref))


def winrange(w):
    v = [x[1] for x in w] if w and isinstance(w[0], (list, tuple)) else list(w)
    return float(min(v)), float(max(v))


# old geometry / 19.3 mm masks (no Fresnel reference)
add("19.3 mm mask, old geometry", "22 Oct", "HeNe", "SHS", "pupil diameter on the lenslets, 50 % of local edge step",
    "F = f_coll / D (50 % edge of the imaged pupil)", "pupil image", 14.42, 14.42 * 0.98, 14.42 * 1.02, "measured",
    "output_fnumber §4.1; log 20261024 §1")
add("19.3 mm mask, final geometry", "26 Oct", "HeNe", "SHS", "same, pupil not sharply imaged", "F = f_coll / D", "pupil image",
    19.44, 19.44 * 0.98, 19.60, "measured", "output_fnumber §4.2; log 20261026 §2-3, §7")
# 23 mm ring
r = "23 mm ring"
add(r, "26 Oct", "HeNe", "SHS", "50 % edge, morning collimator position", "F = f_coll / D", "pupil image", 16.72, 16.72 * 0.98, 16.72 * 1.02, "measured", "output_fnumber §4.3; log 20261026 §5")
add(r, "26 Oct", "broadband", "SHS", "50 % edge, morning collimator position", "F = f_coll / D", "pupil image", 16.68, 16.68 * 0.98, 16.68 * 1.02, "measured", "log 20261026 §7")
add(r, "26 Oct", "broadband", "SHS", "50 % edge, sharpest pupil image", "F = f_coll / D", "pupil image", 16.06, 16.06 * 0.98, 16.06 * 1.02, "measured", "output_fnumber §3.1; log 20261026 §10")
add(r, "26 Oct", "HeNe", "GC1350 by hand", "edge and 2nd-moment size at two positions", "F = shift / change of diameter", "a few mm", 17.5, 16.7, 18.3, "measured", "output_fnumber §3.2; log 20261026 §12-13 (superseded)")
add(r, "27 Oct", "HeNe", "GC1350 cone scan", "radius where the edge falls to 30 % of the local step", "F = 1/slope of D(z)", "9-45", 16.19, 16.15, 16.23, "measured", "output_fnumber §3.3; log 20261027 §3")
add(r, "27 Oct", "HeNe", "GC1350 cone scan", "50 % of local edge step", "F = 1/slope of D(z)", "9-45", S["ring_HeNe"]["F_edge50"], *winrange(S["ring_HeNe"]["win_edge50"]), "measured", "log 20261027 §3; fit.json")
add(r, "27 Oct", "HeNe", "GC1350 cone scan", "second moment x median(D50/sigma)", "F = 1/slope of k*sigma(z)", "9-45", S["ring_HeNe"]["F_moments"], *winrange(S["ring_HeNe"]["win_moments"]), "measured", "log 20261027 §3; fit.json")
add(r, "27 Oct", "HeNe", "GC1350 cone scan", "diameter above 0.05-0.50 x peak (top hat)", "F = 1/slope of D(z)", "9-45", 16.2, 16.2, 41.2, "measured", "output_fnumber §3.3 (ruled out)")
add(r, "27 Oct", "HeNe", "GC1350 cone scan", "Fresnel/Debye fit of the edge (not used: coherent fringes)", "geometric marginal ray (R_g)", "9-45",
    S["ring_HeNe"]["F_fresnel"], *winrange(S["ring_HeNe"]["win_fresnel"]), "measured", "output_fnumber §3.4; log 20261027 §11")
add(r, "27 Oct", "LED", "GC1350 cone scan", "radius where the edge falls to 30 % of the local step", "F = 1/slope of D(z)", "10-45", 16.10, 16.07, 16.12, "measured", "output_fnumber §3.3")
add(r, "27 Oct", "LED", "GC1350 cone scan", "50 % of local edge step", "F = 1/slope of D(z)", "10-45", S["ring_LED"]["F_edge50"], *winrange(S["ring_LED"]["win_edge50"]), "measured", "log 20261027 §8; fit.json")
add(r, "27 Oct", "LED", "GC1350 cone scan", "second moment x median(D50/sigma)", "F = 1/slope of k*sigma(z)", "10-45", S["ring_LED"]["F_moments"], *winrange(S["ring_LED"]["win_moments"]), "measured", "log 20261027 §8; fit.json")
add(r, "27 Oct", "LED", "GC1350 cone scan", "diameter above 0.05-0.50 x peak (top hat)", "F = 1/slope of D(z)", "10-45", 16.0, 15.28, 16.75, "measured", "output_fnumber §3.3 (ruled out)")
add(r, "27 Oct", "LED", "GC1350 cone scan", "Fresnel/Debye fit of the edge", "geometric marginal ray (R_g)", "10-45",
    S["ring_LED"]["F_fresnel"], *winrange(S["ring_LED"]["win_fresnel"]), "measured", "output_fnumber §4.3; log 20261027 §11")
add(r, "28 Oct", "HeNe", "GC1350 through focus", "depth of focus, Gaussian apodisation free", "defocus rate, F_def", "+-1.6 around focus", 15.65, 15.59, 15.78, "measured", "output_fnumber §3.8; log 20261030 §2")
add(r, "28 Oct", "HeNe", "GC1350 through focus", "depth of focus, apodisation fixed at the SHS value", "defocus rate, F_def", "+-1.6 around focus", 16.66, 16.66, 16.66, "measured", "output_fnumber §3.8; log 20261030 §2")
add(r, "28 Oct", "HeNe", "GC1350 through focus", "PSF size (same fit)", "F_scale (PSF scale on pixels)", "+-1.6 around focus", 16.20, 16.07, 16.36, "measured", "output_fnumber §3.8")
add(r, "-", "-", "OpticStudio", "model, 23.0 mm stop", "working F/# (WFNO)", "-", 14.78, 14.78, 14.78, "model", "output_fnumber §2.2")
# membrane
m = "DM membrane 22.5 mm"
add(m, "28 Oct", "HeNe", "GC1350 at focus", "OTF cut-off, upper envelope over azimuths (fast axis)", "1/(lambda f_c): marginal ray, fast axis", "focus", 15.65, 15.3, 16.0, "measured", "output_fnumber §3.5; log 20261028 §7")
add(m, "28 Oct", "HeNe", "GC1350 at focus", "2-D PSF fit (reduced chi2 433)", "PSF scale, model pupil", "focus", 16.54, 16.19, 16.89, "measured", "output_fnumber §3.6; log 20261028 §9")
add(m, "28 Oct", "SLS201 lamp", "GC1350 cone scan", "50 % of local edge step", "F = 1/slope of D(z)", "10-46", S["membrane_halogen"]["F_edge50"], *winrange(S["membrane_halogen"]["win_edge50"]), "measured", "log 20261028 §10; fit.json")
add(m, "28 Oct", "SLS201 lamp", "GC1350 cone scan", "second moment x median(D50/sigma)", "F = 1/slope of k*sigma(z)", "10-46", S["membrane_halogen"]["F_moments"], *winrange(S["membrane_halogen"]["win_moments"]), "measured", "fit.json")
add(m, "28 Oct", "SLS201 lamp", "GC1350 cone scan", "Fresnel/Debye fit of the edge", "geometric marginal ray (R_g)", "10-46",
    S["membrane_halogen"]["F_fresnel"], *winrange(S["membrane_halogen"]["win_fresnel"]), "measured", "output_fnumber §4.4; log 20261028 §11.3")
add(m, "-", "-", "OpticStudio", "model, 22.5 mm stop", "WFNO", "-", 15.11, 14.86, 15.38, "model", "output_fnumber §2.2")
# design mask
dm = "design mask 19.7x20.6"
add(dm, "28 Oct", "SLS201 lamp", "GC1350 cone scan", "50 % of local edge step", "F = 1/slope of D(z)", "10-47", S["designmask_halogen"]["F_edge50"], *winrange(S["designmask_halogen"]["win_edge50"]), "measured", "log 20261028 §10; fit.json")
add(dm, "28 Oct", "SLS201 lamp", "GC1350 cone scan", "second moment x median(D50/sigma)", "F = 1/slope of k*sigma(z)", "10-47", S["designmask_halogen"]["F_moments"], *winrange(S["designmask_halogen"]["win_moments"]), "measured", "fit.json")
add(dm, "28 Oct", "SLS201 lamp", "GC1350 cone scan", "Fresnel/Debye fit of the edge", "geometric marginal ray (R_g)", "10-47",
    S["designmask_halogen"]["F_fresnel"], *winrange(S["designmask_halogen"]["win_fresnel"]), "measured", "output_fnumber §4.5; log 20261028 §11.3")
# current mask
c = "current mask"
add(c, "28 Oct", "not stated (lamp likely)", "SHS", "50 % edge", "F = f_coll / D", "pupil image", 17.58, 17.58 * 0.98, 17.58 * 1.02, "measured", "output_fnumber §4.6; log 20261028 §12")
add(c, "29 Oct", "HeNe (likely)", "SHS", "50 % edge, after centring (day range 17.34-17.55)", "F = f_coll / D", "pupil image", 17.45, 17.34, 17.55, "measured", "output_fnumber §4.6; log 20261029 §4, §14")
add(c, "30 Oct", "HeNe", "GC1350 through focus", "depth of focus, Gaussian apodisation free (edge 0.16)", "defocus rate, F_def", "-1.9..+2.0 around focus", 16.72, 16.72, 16.72, "measured", "output_fnumber §4.6; log 20261030 §5")
add(c, "30 Oct", "HeNe", "GC1350 through focus", "depth of focus, SHS-measured apodisation (edge 0.30)", "defocus rate, F_def", "-1.9..+2.0 around focus", 17.17, 16.78, 17.55, "measured", "output_fnumber §4.6; log 20261030 §5")
add(c, "30 Oct", "HeNe", "GC1350 through focus", "PSF size (same fit)", "F_scale (PSF scale on pixels)", "-1.9..+2.0 around focus", 16.85, 16.85, 16.85, "measured", "output_fnumber §4.6")
for key, src in (("mask_lamp", "SLS201 lamp"), ("mask_diode", "laser diode 632 nm")):
    s_ = S[key]; zr = f"{s_['x_range'][0] - s_['x_focus_fresnel']:.0f}-{s_['x_range'][1] - s_['x_focus_fresnel']:.0f}"
    add(c, "6 Nov", src, "GC1350 cone scan", "Fresnel/Debye fit of the edge, global", "geometric marginal ray (R_g)", zr, s_["F_fresnel"], *winrange(s_["win_fresnel"]), "measured", "output_fnumber §4.7; log 20261106 §10, §18")
    add(c, "6 Nov", src, "GC1350 cone scan", "50 % of local edge step", "F = 1/slope of D(z)", zr, s_["F_edge50"], *winrange(s_["win_edge50"]), "measured", "output_fnumber §4.7")
    add(c, "6 Nov", src, "GC1350 cone scan", f"second moment x median(D50/sigma) = {s_['k_moments']:.2f}", "F = 1/slope of k*sigma(z)", zr, s_["F_moments"], *winrange(s_["win_moments"]), "measured", "output_fnumber §4.7")
add(c, "6 Nov", "SLS201 lamp", "SHS", "50 % edge (38.200 lenslets)", "F = f_coll / D", "pupil image", 17.452, 17.452 * 0.98, 17.452 * 1.02, "measured", "output_fnumber §4.7; log 20261106 §8")
add(c, "6 Nov", "laser diode 632 nm", "SHS", "50 % edge (38.02 lenslets)", "F = f_coll / D", "pupil image", 17.53, 17.53 * 0.98, 17.53 * 1.02, "measured", "output_fnumber §4.7; log 20261106 §14")
add(c, "28 Oct", "-", "own computation", "sizing prediction, membrane calibration", "prediction (Fresnel-scaled)", "-", 17.38, 17.38, 17.38, "prediction", "output_fnumber §6.3")
add(c, "28 Oct", "-", "own computation", "sizing prediction, design-mask calibration", "prediction (Fresnel-scaled)", "-", 16.89, 16.89, 16.89, "prediction", "output_fnumber §6.3")
add(c, "-", "-", "OpticStudio", "target (20.135 mm circular stop on the DM)", "WFNO", "-", 16.89, 16.89, 16.89, "model", "output_fnumber §2.2")

(OUT / "inventory.json").write_text(json.dumps({"inventory": I, "stored_fits": S}, indent=1, default=float))
with open(OUT / "inventory.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(I[0].keys())); w.writeheader(); w.writerows(I)

# --- fingerprint: ratio of each estimator to the Fresnel value of the same scan / stop ------------------------
print("ratio to the Fresnel value of the same scan (same images):")
fp = {}
for k, s_ in S.items():
    fp[k] = {"edge50/Fresnel": s_["F_edge50"] / s_["F_fresnel"], "moments/Fresnel": s_["F_moments"] / s_["F_fresnel"],
             "x_focus edge50 - Fresnel [mm]": s_["x_focus_edge50"] - s_["x_focus_fresnel"],
             "x_focus moments - Fresnel [mm]": s_["x_focus_moments"] - s_["x_focus_fresnel"],
             "Fresnel window spread [%]": 100 * (winrange(s_["win_fresnel"])[1] - winrange(s_["win_fresnel"])[0]) / s_["F_fresnel"],
             "Rg/R50 first..last": (s_["Rg_over_R50"][0], s_["Rg_over_R50"][-1]),
             "blur first..last [um]": (s_["blur_um"][0], s_["blur_um"][-1]), "resid RMS [um]": s_["rms_resid_um"], "k": s_["k_moments"]}
    print(f"  {k:20s} edge50 {fp[k]['edge50/Fresnel']:.3f}  moments {fp[k]['moments/Fresnel']:.3f}  "
          f"dxf(edge) {fp[k]['x_focus edge50 - Fresnel [mm]']:+.2f}  dxf(mom) {fp[k]['x_focus moments - Fresnel [mm]']:+.2f}  "
          f"Fresnel windows {fp[k]['Fresnel window spread [%]']:.1f} %  resid {s_['rms_resid_um']:.1f} um  "
          f"Rg/R50 {s_['Rg_over_R50'][0]:.3f}->{s_['Rg_over_R50'][-1]:.3f}  blur {np.median(s_['blur_um'][:5]):.0f}->{np.median(s_['blur_um'][-5:]):.0f} um")
ext = {"SHS sharpest / Fresnel, ring (26-27 Oct)": 16.06 / 15.816, "SHS / Fresnel, current mask lamp (6 Nov)": 17.452 / S["mask_lamp"]["F_fresnel"],
       "SHS / Fresnel, current mask diode (6 Nov)": 17.53 / S["mask_diode"]["F_fresnel"],
       "DoF free apod / Fresnel, ring": 15.65 / 15.816, "DoF SHS apod / Fresnel, ring": 16.66 / 15.816,
       "DoF free apod / Fresnel lamp, current mask": 16.72 / S["mask_lamp"]["F_fresnel"], "DoF SHS apod / Fresnel lamp, current mask": 17.17 / S["mask_lamp"]["F_fresnel"],
       "F_scale / Fresnel, ring": 16.20 / 15.816, "F_scale / Fresnel lamp, current mask": 16.85 / S["mask_lamp"]["F_fresnel"],
       "OTF envelope / Fresnel, membrane": 15.65 / 15.859, "PSF fit / Fresnel, membrane": 16.54 / 15.859}
for k, v in ext.items():
    print(f"  {k:48s} {v:.3f}")
(OUT / "inventory_fingerprint.json").write_text(json.dumps({"same_scan": fp, "cross_method": ext}, indent=1, default=float))

# --- figure 1: values (current mask) and ratios (all stops) -----------------------------------------------------
COL = {"SLS201 lamp": "#d9822b", "laser diode 632 nm": "#c0392b", "HeNe": "#2a78d6", "HeNe (likely)": "#2a78d6",
       "LED": "#3a9d5d", "broadband": "#8e6bbf", "not stated (lamp likely)": "#999999", "-": "#444444"}
fig, ax = plt.subplots(1, 2, figsize=(19, 9), gridspec_kw={"width_ratios": [1.0, 1.0]})
cur = [e for e in I if e["stop"] == c]
order = sorted(range(len(cur)), key=lambda i: cur[i]["value"]); labs_ = []
for j, i in enumerate(order):
    e = cur[i]; col = COL.get(e["source"], "#444")
    mk = "o" if e["kind"] == "measured" else ("s" if e["kind"] == "prediction" else "D")
    ax[0].errorbar(e["value"], j, xerr=[[e["value"] - e["lo"]], [e["hi"] - e["value"]]], fmt=mk, color=col, ms=7, capsize=3, lw=1.4)
    lab = f"{e['instrument']}: {e['measures']}  [{e['date']}, {e['source']}]"
    labs_.append(lab)
ax[0].axvline(16.89, color="#666", ls=":", lw=1); ax[0].text(16.89, len(cur) - 0.3, "target 16.89", fontsize=8, color="#666", ha="center")
ax[0].set_xlim(15.7, 19.0); ax[0].set_yticks(range(len(labs_))); ax[0].set_yticklabels(labs_, fontsize=7.5); ax[0].set_xlabel("output F/#")
ax[0].set_title("(a) current DM mask, no field lens: every estimate.\nBar = 10 mm window range, stated range, or +-2 % (SHS).\nCircle measured, square prediction, diamond model", loc="left", fontsize=9)
# panel b: ratio estimator / Fresnel, per stop
fam = [("50 % edge of the cone (same images)", "edge50/Fresnel"), ("2nd moment x median D/sigma (same images)", "moments/Fresnel")]
y = 0; yt = []; ylab = []
for k, s_ in S.items():
    if k == "ring_HeNe":
        continue
    col = COL[s_["source"]]
    for lab_, key in fam:
        ax[1].plot(fp[k][key], y, "o", color=col, ms=7)
    yt.append(y); ylab.append(f"{s_['stop']}, {s_['source']}")
    lo, hi = winrange(s_["win_fresnel"])
    ax[1].plot([lo / s_["F_fresnel"], hi / s_["F_fresnel"]], [y + 0.25, y + 0.25], "-", color=col, lw=4, alpha=0.45)
    y += 1
for lab_, v, yy, col in (("SHS sharpest", ext["SHS sharpest / Fresnel, ring (26-27 Oct)"], 0, COL["broadband"]),
                         ("SHS", ext["SHS / Fresnel, current mask lamp (6 Nov)"], 3, COL["SLS201 lamp"]),
                         ("SHS", ext["SHS / Fresnel, current mask diode (6 Nov)"], 4, COL["laser diode 632 nm"]),
                         ("DoF free", ext["DoF free apod / Fresnel, ring"], 0, COL["HeNe"]), ("DoF SHS-apod", ext["DoF SHS apod / Fresnel, ring"], 0, COL["HeNe"]),
                         ("DoF free", ext["DoF free apod / Fresnel lamp, current mask"], 3, COL["HeNe"]), ("DoF SHS-apod", ext["DoF SHS apod / Fresnel lamp, current mask"], 3, COL["HeNe"]),
                         ("OTF", ext["OTF envelope / Fresnel, membrane"], 1, COL["HeNe"]), ("PSF fit", ext["PSF fit / Fresnel, membrane"], 1, COL["HeNe"])):
    ax[1].plot(v, yy - 0.25, "^", color=col, ms=7, mec="k", mew=0.4); ax[1].text(v, yy - 0.45, lab_, fontsize=6.5, ha="center", va="top")
for k in S:
    if k == "ring_HeNe":
        continue
ax[1].axvline(1, color="#666", lw=1)
ax[1].set_yticks(yt); ax[1].set_yticklabels(ylab, fontsize=8); ax[1].set_xlabel("estimator F/# divided by the Fresnel F/# of the same stop")
ax[1].set_title("(b) estimator / Fresnel F/# of the same stop.\nCircles: 50 % edge (1.02-1.05), 2nd moments x median D/sigma (1.05-1.08);\nthick bar: Fresnel 10 mm windows; triangles: SHS, depth of focus (DoF), OTF, PSF fit", loc="left", fontsize=9)
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"):
        a_.spines[s_].set_visible(False)
ax[1].invert_yaxis()
fig.tight_layout(); fig.subplots_adjust(left=0.25, wspace=0.55); fig.savefig(OUT / "inventory.png", dpi=110)

# --- figure 2: window F/# vs distance from focus -------------------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8), sharey=False)
for k, s_ in S.items():
    col = COL[s_["source"]]; ls = "--" if k == "ring_HeNe" else "-"
    xf = s_["x_focus_fresnel"]; F0 = s_["F_fresnel"]
    cw = np.array([w[0] for w in s_["win_fresnel"]]) - xf; fw = np.array([w[1] for w in s_["win_fresnel"]])
    lab = f"{s_['stop']}, {s_['source']}"
    ax[0].plot(cw, fw / F0, ls, color=col, marker="o", ms=3, lw=1, label=lab)
    ax[1].plot(np.array(s_["win_centre"]) - xf, np.array(s_["win_edge50"]) / F0, ls, color=col, marker="o", ms=3, lw=1)
    ax[2].plot(np.array(s_["x_mm"]) - xf, s_["Rg_over_R50"], ls, color=col, marker="o", ms=3, lw=1)
ax[0].set_title("Fresnel fit: F/# in 10 mm windows / global Fresnel F/#", loc="left", fontsize=9)
ax[1].set_title("50 % edge: F/# in 10 mm windows / global Fresnel F/#", loc="left", fontsize=9)
ax[2].set_title("R_g / R50 per image (Fresnel radius / 50 % edge radius)", loc="left", fontsize=9)
ax[0].set_ylim(0.88, 1.10); ax[1].set_ylim(0.95, 1.12)
for a_ in ax:
    a_.set_xlabel("distance from the Fresnel focus [mm] (window centre)"); a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"):
        a_.spines[s_].set_visible(False)
ax[0].axhline(1, color="#666", lw=0.8); ax[1].axhline(1, color="#666", lw=0.8)
ax[0].legend(frameon=False, fontsize=7)
fig.tight_layout(); fig.savefig(OUT / "windows.png", dpi=110)
print(f"{len(I)} estimates written")
