"""Check 2 (7 Nov 2026, writing session, stored data only): corrected bench F/# for every combination of pupil-rim
model (cone_sim_rim.py) and estimator, for the lamp and the laser-diode scans of 6 Nov.

Estimator e has a simulated bias b_e = F_e(sim) / F_true (F_true = 17.17, marginal ray at the 50 % point of the rim,
t = 1). Corrected bench value = F_e(bench) / b_e. Estimators:
- Fresnel fit, free blur (bench: data/20261106/fnum/fresnel_fit_<scan>.json);
- Fresnel fit, blur proportional to the distance from focus, diode 1.6 / lamp 0.7 um/mm (bench:
  data/20261107/fnum_triage/fresnel_fit_<scan>_blurprop*.json);
- 50 % edge (bench: <scan>/fit.json 'edge');
- second moments x median D/sigma (bench: fit.json 'moments');
- second moments with the simulated k (k such that the simulated scan returns F_true): F = 1 / (k_sim x slope of
  sigma vs x on the bench).
Writes rim_sensitivity.json, rim_sensitivity.png and appends the table to rim_sensitivity.out.
"""
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
FN = ROOT / "data/20261106/fnum"; TR = ROOT / "data/20261107/fnum_triage"
FT = 17.17
SRC = {"lamp": ("fn_scan_mask_sls201_130202", "blurprop0.7"), "diode": ("fn_scan_diode_shsflat_174921", "blurprop1.6")}
RIMS = ["hard", "erf0.0075", "erf0.02", "erf0.04", "ramp0.04"]
RIMLAB = {"hard": "hard rim", "erf0.0075": "soft rim s=0.0075 (SHS)", "erf0.02": "soft rim s=0.02", "erf0.04": "soft rim s=0.04",
          "ramp0.04": "one-sided ramp 0.04"}
EST = ["Fresnel free blur", "Fresnel blur prop. distance", "50 % edge", "moments x median k", "moments x simulated k"]

lines = ["", "CORRECTED BENCH F/# (bench estimator / simulated bias; true F of the simulation 17.17 at the 50 % point of the rim)"]
res = {}
for src, (scan, prop) in SRC.items():
    rows = [json.loads(l) for l in (FN / scan / "scan.jsonl").read_text().splitlines() if l.strip()]
    ok = [r for r in rows if r["saturated_px"] == 0 and not r["saturated_at_min_exposure"] and not r.get("touches_border") and r.get("d_edge_mm") and r["d_edge_mm"] > 0.5]
    x = np.array([r["x_mm"] for r in ok]); s = np.array([r["sigma_mm"] for r in ok])
    slope_sigma = np.polyfit(x, s, 1)[0]
    fit = json.loads((FN / scan / "fit.json").read_text())
    bench = {"Fresnel free blur": next(iter(json.loads((FN / f"fresnel_fit_{scan}.json").read_text())["bands"].values()))["F"],
             "Fresnel blur prop. distance": next(iter(json.loads((TR / f"fresnel_fit_{scan}_{prop}.json").read_text())["bands"].values()))["F"],
             "50 % edge": fit["edge"]["F"], "moments x median k": fit["moments"]["F"]}
    pix = OUT / f"fresnel_fit_{scan}_blurfree_darkpix.json"
    if pix.exists():
        bench["Fresnel free blur, pixel darks"] = next(iter(json.loads(pix.read_text())["bands"].values()))["F"]
    res[src] = {"bench": bench, "slope_sigma": slope_sigma, "rims": {}}
    lines.append(f"== {src} ({scan}); bench raw values: " + ", ".join(f"{k} {v:.3f}" for k, v in bench.items()))
    lines.append(f"   {'rim model':26s} " + " ".join(f"{e[:22]:>24s}" for e in EST) + "   | sim fitted blur/R_g (free), x>30   sim Fresnel windows")
    for rim in RIMS:
        f = OUT / f"cone_sim_rim_{src}_{rim}.json"
        if not f.exists():
            continue
        S = json.loads(f.read_text())
        bias = {"Fresnel free blur": S["fresnel"]["F"] / FT, "Fresnel blur prop. distance": S["fresnel_prop"]["F"] / FT,
                "50 % edge": S["edge50"]["F"] / FT, "moments x median k": S["moments_median_k"]["F"] / FT}
        corr = {e: bench[e] / bias[e] for e in bias}
        corr["moments x simulated k"] = 1 / (S["k_right"] * slope_sigma); bias["moments x simulated k"] = float("nan")
        xs = np.array(S["x_mm"]); br = np.array(S["fresnel"]["blur_um"]) / 1e3 / np.array(S["fresnel"]["Rg_mm"])
        fw = [w[1] for w in S["fresnel"]["win"]]
        res[src]["rims"][rim] = {"bias": bias, "corrected": corr, "k_right": S["k_right"], "sim_blur_over_Rg_x>30": float(np.median(br[xs > 30])),
                                 "sim_fresnel_windows": [min(fw), max(fw)]}
        lines.append(f"   {RIMLAB[rim]:26s} " + " ".join(f"{corr[e]:7.3f} (b {bias[e]:.4f})".rjust(24) for e in EST)
                     + f"   | {np.median(br[xs > 30]):.3f}   {min(fw):.2f}-{max(fw):.2f}")
    allc = [v for r in res[src]["rims"].values() for v in r["corrected"].values()]
    sym = [v for k, r in res[src]["rims"].items() if k != "ramp0.04" for v in r["corrected"].values()]
    res[src]["range_all"] = [min(allc), max(allc)]; res[src]["range_symmetric_rims"] = [min(sym), max(sym)]
    lines.append(f"   range, all combinations: {min(allc):.3f}-{max(allc):.3f}; symmetric rims only (hard, s <= 0.04): {min(sym):.3f}-{max(sym):.3f} "
                 f"(mean {np.mean(sym):.3f}, half-range {0.5 * (max(sym) - min(sym)) / np.mean(sym) * 100:.2f} %)")
both = [v for src in res for k, r in res[src]["rims"].items() if k != "ramp0.04" for v in r["corrected"].values()]
plaus = [v for src in res for k, r in res[src]["rims"].items() if k in ("hard", "erf0.0075", "erf0.02") for v in r["corrected"].values()]
res["summary"] = {"both_sources_symmetric": [min(both), max(both), float(np.mean(both))],
                  "both_sources_rims_up_to_0.02": [min(plaus), max(plaus), float(np.mean(plaus)), float(np.std(plaus, ddof=1))]}
lines.append(f"== both sources, symmetric rims s <= 0.04, 5 estimators: {min(both):.3f}-{max(both):.3f} (mean {np.mean(both):.3f})")
lines.append(f"== both sources, rims compatible with the SHS (s <= 0.02), 5 estimators: {min(plaus):.3f}-{max(plaus):.3f} "
             f"(mean {np.mean(plaus):.3f}, sd {np.std(plaus, ddof=1):.3f})")
(OUT / "rim_sensitivity.json").write_text(json.dumps(res, indent=1, default=float))
with (OUT / "rim_sensitivity.out").open("a") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))

# figure: corrected F per estimator (x) for each rim (marker), lamp and diode panels; bias panel
cols = {"hard": "#222222", "erf0.0075": "#2a78d6", "erf0.02": "#1a9e5c", "erf0.04": "#d6a12a", "ramp0.04": "#c0392b"}
fig, ax = plt.subplots(1, 3, figsize=(18, 5.5))
for k, src in enumerate(SRC):
    for j, rim in enumerate(RIMS):
        if rim not in res[src]["rims"]:
            continue
        c = res[src]["rims"][rim]["corrected"]
        ax[k].plot(np.arange(len(EST)) + (j - 2) * 0.08, [c[e] for e in EST], "o", color=cols[rim], label=RIMLAB[rim])
        b = res[src]["rims"][rim]["bias"]
        ax[2].plot(np.arange(4) + (j - 2) * 0.08 + (0.03 if k else -0.03), [b[e] for e in EST[:4]], "o" if k == 0 else "s", color=cols[rim], mfc="none" if k else cols[rim],
                   label=f"{src}, {RIMLAB[rim]}")
    for e_i, e in enumerate(EST[:4]):
        ax[k].plot(e_i + 0.3, res[src]["bench"][e], "x", color="#888888", ms=7, label="bench, uncorrected" if e_i == 0 else None)
    ax[k].axhline(16.89, color="#6b6a63", ls=":", lw=1, label="OpticStudio target 16.89")
    ax[k].axhspan(17.1 * 0.99, 17.1 * 1.01, color="#e4e3dc", alpha=0.6, label="17.1 +- 1 %")
    ax[k].set_xticks(range(len(EST))); ax[k].set_xticklabels([e.replace(" ", "\n", 2) for e in EST], fontsize=7)
    ax[k].set_ylabel("corrected bench F/#"); ax[k].set_ylim(16.4, 18.8)
    ax[k].set_title(f"({'ab'[k]}) {src}: bench value / simulated bias, per rim model", loc="left", fontsize=9)
    ax[k].legend(frameon=False, fontsize=6.5, ncol=2)
ax[2].axhline(1, color="#6b6a63", ls=":", lw=1)
ax[2].set_xticks(range(4)); ax[2].set_xticklabels([e.replace(" ", "\n", 2) for e in EST[:4]], fontsize=7)
ax[2].set_ylabel("simulated estimator / true F (17.17)"); ax[2].set_title("(c) simulated bias per rim model (filled lamp, open diode)", loc="left", fontsize=9)
ax[2].legend(frameon=False, fontsize=6, ncol=2)
for a_ in ax:
    a_.grid(color="#e4e3dc", lw=0.6)
    for s_ in ("top", "right"):
        a_.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "rim_sensitivity.png", dpi=105)
