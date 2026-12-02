"""Compare the simulated cone scans (cone_sim.py, known F/17.17) with the bench scans of 6 Nov (own analysis, 7 Nov 2026).

Also applies to the BENCH scans an estimator not used so far: second-moment radius with the conversion factor taken
from the SHS pupil profile itself (k_pupil = 2 / sqrt(<t^2>), hole included) instead of the median D50/sigma of the
scan, and the same with the factor the simulation says is right for that pipeline (k_sim = k such that the simulated
scan returns the true F).
Writes cone_sim_compare.json / .png next to this script.
"""
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
CASES = ["uniform_mono", "uniform_hole_mono", "lamp_hole_halogen_blur10", "lamp_nohole_halogen_blur10",
         "diode_hole_mono", "diode_nohole_mono", "hene_gauss_hole_mono", "diode_hole_softedge_mono"]
LABEL = {"uniform_mono": "uniform pupil", "uniform_hole_mono": "uniform + hole", "lamp_hole_halogen_blur10": "lamp profile + hole, halogen band",
         "lamp_nohole_halogen_blur10": "lamp profile, no hole", "diode_hole_mono": "diode profile + hole, 632 nm",
         "diode_nohole_mono": "diode profile, no hole", "hene_gauss_hole_mono": "Gaussian edge 0.30 + hole",
         "diode_hole_softedge_mono": "diode + hole + soft edge 0.04"}
sims = {c: json.loads((OUT / f"cone_sim_{c}.json").read_text()) for c in CASES if (OUT / f"cone_sim_{c}.json").exists()}
Ft = 17.17

# bench
bench = {}
for key, scan, fj in (("lamp", "fn_scan_mask_sls201_130202", "fresnel_fit_fn_scan_mask_sls201_130202.json"),
                      ("diode", "fn_scan_diode_shsflat_174921", "fresnel_fit_fn_scan_diode_shsflat_174921.json")):
    d = ROOT / "data/20261106/fnum"
    rows = [json.loads(l) for l in (d / scan / "scan.jsonl").read_text().splitlines() if l.strip()]
    ok = [r for r in rows if r["saturated_px"] == 0 and not r["saturated_at_min_exposure"] and not r.get("touches_border") and r.get("d_edge_mm") and r["d_edge_mm"] > 0.5]
    x = np.array([r["x_mm"] for r in ok]); s = np.array([r["sigma_mm"] for r in ok]); dd = np.array([r["d_edge_mm"] for r in ok])
    fr = json.loads((d / fj).read_text()); b = next(iter(fr["bands"].values())); fit = json.loads((d / scan / "fit.json").read_text())
    bench[key] = {"x": x, "sigma": s, "d50": dd, "F_fresnel": b["F"], "xf": b["x_focus_mm"], "win": b["sliding"], "RgR50": b["Rg_over_R50"],
                  "blur": b["blur_sigma_um"], "resid": b["resid_um"], "F_edge50": fit["edge"]["F"], "F_mom": fit["moments"]["F"]}

res = {"sim": {}, "bench": {}}
for c, s in sims.items():
    fw = [w[1] for w in s["fresnel"]["win"]]
    res["sim"][c] = {"Fresnel/true": s["fresnel"]["F"] / Ft, "Fresnel windows/true": [min(fw) / Ft, max(fw) / Ft],
                     "edge50/true": s["edge50"]["F"] / Ft, "edge50/Fresnel": s["edge50"]["F"] / s["fresnel"]["F"],
                     "moments_mediank/true": s["moments_median_k"]["F"] / Ft, "moments_mediank/Fresnel": s["moments_median_k"]["F"] / s["fresnel"]["F"],
                     "moments_pupilk/true": s["moments_pupil_k"]["F"] / Ft, "k_median": s["moments_median_k"]["k"], "k_pupil": s["moments_pupil_k"]["k"],
                     "k_true_for_pipeline": s["moments_pupil_k"]["k"] * s["moments_pupil_k"]["F"] / Ft,
                     "thr0.05/true": s["threshold_0.05"]["F"] / Ft, "thr0.135/true": s["threshold_0.135"]["F"] / Ft, "thr0.5/true": s["threshold_0.5"]["F"] / Ft,
                     "x_focus_err_mm": {"Fresnel": s["fresnel"]["x_focus"] - s["x_focus_true"], "edge50": s["edge50"]["x_focus"] - s["x_focus_true"],
                                        "moments": s["moments_median_k"]["x_focus"] - s["x_focus_true"]},
                     "Fresnel_resid_um": s["fresnel"]["rms_resid_um"]}
# second moments of the bench with the k the simulation of the same source says is right
for key, case in (("lamp", "lamp_hole_halogen_blur10"), ("diode", "diode_hole_mono")):
    B = bench[key]; out = {"F_fresnel": B["F_fresnel"], "F_edge50": B["F_edge50"], "F_moments_mediank": B["F_mom"]}
    c1 = np.polyfit(B["x"], B["sigma"], 1)
    if case in sims:
        kp = sims[case]["moments_pupil_k"]["k"]; ks = res["sim"][case]["k_true_for_pipeline"]
        out.update({"k_pupil": kp, "F_moments_pupilk": 1 / (kp * c1[0]), "k_sim": ks, "F_moments_simk": 1 / (ks * c1[0]),
                    "x_focus_moments": -c1[1] / c1[0],
                    "F_edge50_corrected_by_sim": B["F_edge50"] / res["sim"][case]["edge50/true"],
                    "F_fresnel_corrected_by_sim": B["F_fresnel"] / res["sim"][case]["Fresnel/true"]})
        win = []
        for c0 in np.arange(B["x"].min() + 5, B["x"].max() - 5 + 1e-6, 1.0):
            sel = np.abs(B["x"] - c0) <= 5
            win.append((float(c0), float(1 / (ks * np.polyfit(B["x"][sel], B["sigma"][sel], 1)[0]))))
        out["moments_simk_windows"] = win
    res["bench"][key] = out
    print(key, {k: (round(v, 3) if isinstance(v, float) else "...") for k, v in out.items()})
for c, r in res["sim"].items():
    print(f"{c:28s} Fresnel {r['Fresnel/true']:.4f} [{r['Fresnel windows/true'][0]:.3f}-{r['Fresnel windows/true'][1]:.3f}] "
          f"edge50 {r['edge50/true']:.4f} (/Fres {r['edge50/Fresnel']:.4f})  mom(med k {r['k_median']:.2f}) {r['moments_mediank/true']:.4f} (/Fres {r['moments_mediank/Fresnel']:.4f})  "
          f"mom(pupil k {r['k_pupil']:.3f}) {r['moments_pupilk/true']:.4f}  k_right {r['k_true_for_pipeline']:.3f}  thr .05/.135/.5 {r['thr0.05/true']:.3f}/{r['thr0.135/true']:.3f}/{r['thr0.5/true']:.3f}  "
          f"dxf F/e/m {r['x_focus_err_mm']['Fresnel']:+.2f}/{r['x_focus_err_mm']['edge50']:+.2f}/{r['x_focus_err_mm']['moments']:+.2f}  resid {r['Fresnel_resid_um']:.1f}")
(OUT / "cone_sim_compare.json").write_text(json.dumps(res, indent=1, default=float))

# ---- figure ------------------------------------------------------------------------------------------------
CC = {"uniform_mono": "#888888", "uniform_hole_mono": "#444444", "lamp_hole_halogen_blur10": "#d9822b", "lamp_nohole_halogen_blur10": "#f0b27a",
      "diode_hole_mono": "#c0392b", "diode_nohole_mono": "#e6a0a0", "hene_gauss_hole_mono": "#2a78d6", "diode_hole_softedge_mono": "#7d3c98"}
fig, ax = plt.subplots(2, 2, figsize=(16, 10))
# (a) ratios
est = [("Fresnel fit", "Fresnel/true"), ("50 % edge", "edge50/true"), ("2nd mom. x median D/sigma", "moments_mediank/true"),
       ("2nd mom. x pupil k", "moments_pupilk/true"), ("threshold 0.05 peak", "thr0.05/true"), ("threshold 1/e2", "thr0.135/true"), ("threshold 0.5 peak", "thr0.5/true")]
a = ax[0, 0]
for j, (c, r) in enumerate(res["sim"].items()):
    for i, (lab, k) in enumerate(est):
        a.plot(i + (j - 3.5) * 0.08, r[k], "o", color=CC[c], ms=6, label=LABEL[c] if i == 0 else None)
    lo, hi = r["Fresnel windows/true"]; a.plot([(j - 3.5) * 0.08] * 2, [lo, hi], "-", color=CC[c], lw=2, alpha=0.6)
# bench, expressed relative to its own Fresnel (unknown truth): plot est/Fresnel as stars at x+0.4
for key, col in (("lamp", "#d9822b"), ("diode", "#c0392b")):
    B = res["bench"][key]
    for i, v in ((1, B["F_edge50"] / B["F_fresnel"]), (2, B["F_moments_mediank"] / B["F_fresnel"])):
        a.plot(i + 0.42, v, "*", color=col, ms=13, mec="k", mew=0.5)
    lo = min(w[1] for w in bench[key]["win"]) / B["F_fresnel"]; hi = max(w[1] for w in bench[key]["win"]) / B["F_fresnel"]
    a.plot([0.42 + (0.05 if key == "diode" else 0)] * 2, [lo, hi], "-", color=col, lw=4, alpha=0.7)
a.axhline(1, color="k", lw=0.8); a.set_xticks(range(len(est))); a.set_xticklabels([e[0] for e in est], fontsize=8, rotation=15)
a.set_ylabel("estimated F/# / true F/# (simulation)"); a.set_ylim(0.85, 1.15)
a.set_title("(a) each estimator on simulated scans of known F/17.17 (dots; bar = Fresnel 10 mm windows)\n"
            "stars / thick bars at the right of a column: bench 6 Nov, estimator / bench Fresnel (lamp orange, diode red)", loc="left", fontsize=9)
a.legend(frameon=False, fontsize=7, ncol=2, loc="lower left")
# (b) Fresnel windows vs distance from focus
a = ax[0, 1]
for c, s in sims.items():
    w = np.array(s["fresnel"]["win"]); a.plot(w[:, 0] - s["x_focus_true"], w[:, 1] / Ft, "-", color=CC[c], lw=1.2)
for key, col in (("lamp", "#d9822b"), ("diode", "#c0392b")):
    B = bench[key]; w = np.array(B["win"]); a.plot(w[:, 0] - B["xf"], w[:, 1] / B["F_fresnel"], "--o", color=col, ms=3, lw=1.5, label=f"bench {key} (/ its global Fresnel)")
a.axhline(1, color="k", lw=0.8); a.set_ylim(0.9, 1.06); a.legend(frameon=False, fontsize=8)
a.set_xlabel("window centre, distance from focus [mm]"); a.set_ylabel("window F/# / reference")
a.set_title("(b) Fresnel F/# in 10 mm windows: simulations (solid, / true) vs bench (dashed)", loc="left", fontsize=9)
# (c) R_g / R50
a = ax[1, 0]
for c, s in sims.items():
    a.plot(np.array(s["x_mm"]) - s["x_focus_true"], 1 / np.array(s["R50_over_true"]), "-", color=CC[c], lw=1.2)
for key, col in (("lamp", "#d9822b"), ("diode", "#c0392b")):
    B = bench[key]; a.plot(B["x"] - B["xf"], B["RgR50"], "--o", color=col, ms=3, lw=1.5, label=f"bench {key}: R_g(fit) / R50")
a.set_xlabel("distance from focus [mm]"); a.set_ylabel("ratio"); a.legend(frameon=False, fontsize=8)
a.set_title("(c) true marginal radius / 50 % edge radius (simulations, solid) and fitted R_g / R50 (bench, dashed)", loc="left", fontsize=9)
# (d) blur
a = ax[1, 1]
for c, s in sims.items():
    a.plot(np.array(s["x_mm"]) - s["x_focus_true"], s["fresnel"]["blur_um"], "-", color=CC[c], lw=1.2)
for key, col in (("lamp", "#d9822b"), ("diode", "#c0392b")):
    B = bench[key]; a.plot(B["x"] - B["xf"], B["blur"], "--o", color=col, ms=3, lw=1.5, label=f"bench {key}")
a.set_xlabel("distance from focus [mm]"); a.set_ylabel("fitted blur sigma [um]"); a.legend(frameon=False, fontsize=8)
a.set_title("(d) blur parameter of the Fresnel fit along the scan (simulations: 0 or 10 um true blur)", loc="left", fontsize=9)
for a in ax.ravel():
    a.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"):
        a.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "cone_sim_compare.png", dpi=105)
