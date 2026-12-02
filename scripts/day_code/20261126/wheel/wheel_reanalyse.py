"""Re-analysis of the wheel test of 26 Nov 2026 12:33-12:38 (wheel_ratio.py, log 20261126 §4) without the shutter darks.

Why: the shutter darks changed between before and after (75 ms: mean 261 -> 113 counts; 9 ms: 26 -> 14): the shutter
closes the source only, room light reaches the SHS and changed during the test, so the total flux minus dark is wrong.
Here the spot signal is taken against the local floor between the spots: floor = minimum filter over one lenslet pitch
(22 px) followed by a uniform filter of the same size (smooth background, ambient light + dark level), signal = sum
over the pupil mask of (frame - floor). The smooth ambient light cancels; the lenslet spots remain.
Transmission T = (signal2 / t2) / mean(signal1 / t1 of the two neighbouring position-1 blocks); blocks whose
position-1 neighbours differ by more than 10 % are flagged (HeNe flux changing, no bracketing).
Reads frames/ (raw .big); writes wheel_reanalyse.out / .json / .png next to this script.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame  # noqa: E402

P = 22
files = sorted((OUT / "frames").glob("b*_pos*_*.big"))
blocks = {}
for f in files:
    k, pos, t, j = map(int, re.match(r"b(\d+)_pos(\d)_(\d+)_(\d+)", f.stem).groups())
    blocks.setdefault(k, {"pos": pos, "t_us": t, "files": []})["files"].append(f)
first = np.mean([read_frame(f) for f in blocks[0]["files"]], axis=0)
sm = ndimage.uniform_filter(first, 9); mask = ndimage.binary_dilation(sm > 0.15 * sm.max(), iterations=10)
L = []


def p(s):
    print(s, flush=True); L.append(s)


def floor(img):
    return ndimage.uniform_filter(ndimage.minimum_filter(img, P), P)


for k in sorted(blocks):
    b = blocks[k]; sig, amb = [], []
    for f in b["files"]:
        im = read_frame(f); fl = floor(im); sig.append((im - fl)[mask].sum()); amb.append(fl[mask].mean())
    sig = np.array(sig) / b["t_us"]; b["rate"] = sig; b["m"] = sig.mean(); b["se"] = sig.std(ddof=1) / np.sqrt(len(sig))
    b["floor_mean"] = float(np.mean(amb))
    p(f"block {k} pos {b['pos']} t {b['t_us']} us: spot signal/us {b['m']:.1f} +- {b['se']:.1f} (frame sd "
      f"{100 * sig.std(ddof=1) / sig.mean():.1f} %), floor under the pupil {b['floor_mean']:.1f} counts")
res = []
for k in sorted(blocks):
    b = blocks[k]
    if b["pos"] != 2:
        continue
    a, c = blocks[k - 1], blocks[k + 1]; r1 = (a["m"] + c["m"]) / 2; e1 = np.hypot(a["se"], c["se"]) / 2
    T = b["m"] / r1; eT = T * np.hypot(b["se"] / b["m"], e1 / r1); nd = 100 * (c["m"] / a["m"] - 1)
    ok = abs(nd) < 10
    res.append({"block": k, "t_us": b["t_us"], "T": T, "T_se": eT, "OD": -np.log10(T), "OD_se": eT / T / np.log(10),
                "neighbours_differ_pct": nd, "bracketed": ok})
    p(f"position 2 block {k} (t {b['t_us']} us): T {T:.4f} +- {eT:.4f}, OD {-np.log10(T):.3f} +- {eT / T / np.log(10):.3f}; "
      f"neighbours differ {nd:+.1f} % -> {'used' if ok else 'NOT used (flux changing)'}")
u = [r for r in res if r["bracketed"]]
if u:
    w = np.array([1 / r["OD_se"] ** 2 for r in u]); od = np.array([r["OD"] for r in u])
    p(f"OD(2) - OD(1), bracketed blocks {[r['block'] for r in u]}: {np.sum(w * od) / w.sum():.3f} +- {1 / np.sqrt(w.sum()):.3f}"
      f" (spread {od.max() - od.min():.3f}); lab_config 1.21; GC1350 18 Nov: 0.29 lower")
(OUT / "wheel_reanalyse.out").write_text("\n".join(L) + "\n", encoding="utf-8")
(OUT / "wheel_reanalyse.json").write_text(json.dumps(res, indent=1, default=float))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
for k in sorted(blocks):
    b = blocks[k]; col = "tab:blue" if b["pos"] == 1 else ("tab:orange" if b["t_us"] < 50000 else "tab:red")
    ax[0].plot(k + np.linspace(-0.3, 0.3, len(b["rate"])), b["rate"] * (1 if b["pos"] == 1 else 10 ** 1.21), "o", ms=3, color=col)
ax[0].set_yscale("log"); ax[0].set_xlabel("block (blue: wheel 1 empty; red: wheel 2, 75 ms; orange: wheel 2, 38 ms)")
ax[0].set_ylabel("spot signal per µs (wheel 2 x 10^1.21)")
ax[0].set_title("26 Nov 2026 12:33-12:38, HeNe (new tube), SHS raw frames, spot signal above the local floor:\n"
                "the HeNe flux falls by 60 % between blocks 4 and 6", fontsize=9)
for r in res:
    ax[1].errorbar(r["block"], r["OD"], yerr=r["OD_se"], fmt="o" if r["bracketed"] else "x",
                   color="tab:red" if r["bracketed"] else "grey", capsize=3)
ax[1].axhline(1.21, color="k", ls="--", label="lab_config.yaml: 1.21 (4 Nov, Alvium)")
ax[1].axhline(0.92, color="grey", ls=":", label="1.21 - 0.29 (GC1350, 18 Nov)")
ax[1].set_xlabel("block"); ax[1].set_ylabel("OD(wheel 2) - OD(wheel 1)"); ax[1].legend(fontsize=8)
ax[1].set_title("26 Nov 2026, HeNe, SHS: wheel position 2 against 1 (empty)\nred = bracketed by steady wheel-1 blocks, grey x = flux changing", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "wheel_reanalyse.png", dpi=100)
