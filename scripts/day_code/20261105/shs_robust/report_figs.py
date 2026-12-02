"""Figures of the SHS repeatability report (5 Nov 2026), from the stored outputs of this folder (no hardware):
  fig_threshold.png  Zernikes vs Spotfind threshold, same 12 raw frames (gain 1), offline scans B + C (size 13)
  fig_scaled.png     synthetic flux test: Zernike change vs signal scale k, fixed vs scaled threshold (scan S)
  fig_abA.png        online A/B/A: block minus neighbouring reference blocks, validate_123330 + validate_124516
"""
import glob
import json
from pathlib import Path

import matplotlib
import numpy as np
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")
COL = dict(zip(ZK, ("#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#7f7f7f")))
def latest(p):
    return json.loads(sorted(OUT.glob(p))[-1].read_text())

# ---------------------------------------------------------------- threshold
pts = {}
for d in (latest("offline_cases_B_*.json"), latest("offline_cases_C_*.json")):
    for name, c in d["cases"].items():
        if c["pars"].get("nSFSize") != 13 or c["pars"].get("nSFOffset") != 10 or c["pars"].get("nSFSpotAzimutalCorr") != 2:
            continue
        rows = [r for r in c["rows"] if r["folder"].endswith("gain1") and r["rep"] == 0 and r["code"] == 1]
        if len(rows) < 12:
            continue
        thr = c["pars"]["nSFSpotThreshold"]
        Z = np.array([[r["noll"][z] for z in ZK] for r in rows])
        pts[thr] = (Z.mean(0), Z.std(0, ddof=1) / np.sqrt(len(rows)), np.mean([r["items"]["n_spots"] for r in rows]))
th = sorted(pts)
fig, ax = plt.subplots(2, 1, figsize=(8, 8), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
for j, z in enumerate(ZK):
    ax[0].errorbar(th, [pts[t][0][j] for t in th], [pts[t][1][j] for t in th], fmt="o-", c=COL[z], label=z, ms=4, capsize=2)
ax[0].axvspan(400, 600, color="g", alpha=0.08, label="chosen range")
ax[0].set_ylabel("mean over 12 frames, Noll RMS [nm]"); ax[0].legend(ncol=4, fontsize=8); ax[0].grid(alpha=0.3)
ax[0].set_title("Same 12 raw frames (gain 1, 32 ms, spot peaks ~800-3000 ADU), only the threshold changes\n"
                "(offset 10, spot size 13 px, mask 2.6 mm, inner 10 %; error bars: standard error)", fontsize=9)
ax[1].plot(th, [pts[t][2] for t in th], "ks-"); ax[1].set_ylabel("spots used"); ax[1].grid(alpha=0.3)
ax[1].set_xlabel("Spotfind threshold [ADU]"); ax[1].set_xscale("log")
fig.tight_layout(); fig.savefig(OUT / "fig_threshold.png", dpi=100); plt.close(fig)

# ---------------------------------------------------------------- scaled frames
d = latest("offline_cases_S_*.json")
def Zc(case, k):
    rows = [r for r in d["cases"][case]["rows"] if r["folder"].endswith(f"k{k:.1f}")]
    if not all(r["code"] == 1 for r in rows):
        return None
    return np.array([[r["noll"][z] for z in ZK] for r in rows])
ks = (0.5, 0.7, 1.0, 1.3)
fig, ax = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
ref = Zc("S_thr450", 1.0)
for j, z in enumerate(ZK):
    y = []
    for k in ks:
        a = Zc("S_thr450", k); y.append(np.nan if a is None else (a - ref)[:, j].mean())
    ax[0].plot(ks, y, "o-", c=COL[z], label=z)
    y2 = [(Zc(c, k) - ref)[:, j].mean() for k, c in zip(ks, ("S_thr225", "S_thr315", "S_thr450", "S_thr585"))]
    ax[1].plot(ks, y2, "o-", c=COL[z], label=z)
ax[0].set_ylim(-80, 80)
ax[0].text(0.52, -75, "k = 0.5: 744 of 889 spots,\nZ4..Z11 off by 100-1000 nm (off scale)", fontsize=8)
ax[0].set_title("fixed threshold 450 ADU"); ax[1].set_title("threshold scaled with the signal (450 k)")
for a in ax:
    a.axhline(0, c="k", lw=0.5); a.grid(alpha=0.3); a.set_xlabel("signal scale k  ((raw - dark) k + dark)")
ax[0].set_ylabel("Z(k) - Z(1), mean of 6 frames [nm]"); ax[1].legend(ncol=2, fontsize=8)
fig.suptitle("Synthetic flux change on the same 6 raw frames (gain 1): SHSWorks depends only on threshold / signal", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "fig_scaled.png", dpi=100); plt.close(fig)

# ---------------------------------------------------------------- A/B/A
blocks = []
for f in ("validate_123330.json", "validate_124516.json"):
    for b in json.loads((OUT / f).read_text())["blocks"]:
        if "abA" in b:
            sat = sum(r["items"].get("max_gray", 0) >= 4000 for r in b["rows"])
            c = b["cfg"]
            lab = (f"exposure {c['shu']/1000:.0f} ms\ncamera gain {c['gain']:g}\n"
                   + ("wheel empty" if c["wheel"] == 1 else f"wheel ND pos. {c['wheel']}")
                   + (f"\nthreshold {c['thr']}" if c.get("thr") not in (None, 450) else "")
                   + (f"\n{sat}/10 saturated" if sat else ""))
            blocks.append((lab, b["abA"]))
fig, ax = plt.subplots(figsize=(13, 5.5)); x = np.arange(len(blocks)); w = 0.13
for j, z in enumerate(ZK):
    ax.errorbar(x + (j - 2.5) * w, [b[1]["d"][j] for b in blocks], [b[1]["se"][j] for b in blocks], fmt="o", c=COL[z], label=z, ms=4, capsize=2)
ax.axhline(0, c="k", lw=0.5); ax.axhspan(-5, 5, color="g", alpha=0.08)
ax.set_xticks(x); ax.set_xticklabels([b[0] for b in blocks], fontsize=7.5)
ax.set_ylabel("changed block - mean of the 2 reference\nblocks around it [nm RMS]"); ax.grid(alpha=0.3, axis="y"); ax.legend(ncol=6, fontsize=8)
ax.set_title("One setting changed per block (labels below); reference blocks: exposure 32 ms, camera gain 1, wheel empty. "
             "10 frames per block, error bars = standard error, green band = +-5 nm", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "fig_abA.png", dpi=100); plt.close(fig)
print("ok")
