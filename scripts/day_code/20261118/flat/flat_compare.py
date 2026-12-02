# -*- coding: utf-8 -*-
"""SHS flat with the field lens (17 Nov 2026) against the SHS flat without it (6 Nov), log 20261117 §1.

usage: python flat_compare.py NEW_FLAT.fits
Commands (97 actuators, normalised units): NEW (today), OLD = bench/flat_shs_20261106.fits (laser diode, no field lens),
BIAS = the Fizeau flat both loops started from (data/20261104/20261104_155713_dm_hold/flatPosition.fits).
Per difference (NEW - BIAS, OLD - BIAS, NEW - OLD): rms and max |delta| over the actuators, and a least-squares fit of
the ZernikeCmd rows Noll 2-10 (bench/ZernikeCmd.fits, rows per m of mirror surface on the full Fizeau pupil, user
7 Nov 2026) plus piston: coefficient = nm RMS of mirror surface (x2 = wavefront) on the Fizeau pupil, which is larger
than the SHS disk (SHS reads about 2 k^n per unit, k ~ 0.82, log 20261107 §2-3). The rest after the fit = higher
orders. The 3 deg DM/SHS rotation is not removed (it mixes the cos/sin pairs by ~5 %).
Output: flat_compare.out / .json / .png next to this script.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.dm_flat_gui import actuator_xy  # noqa: E402

NEW = Path(sys.argv[1]).resolve(); OLD = ROOT / "bench/flat_shs_20261106.fits"
BIAS = ROOT / "data/20261104/20261104_155713_dm_hold/flatPosition.fits"
NAMES = {2: "tilt x", 3: "tilt y", 4: "defocus", 5: "astig 45", 6: "astig 0", 7: "coma y", 8: "coma x", 9: "trefoil y", 10: "trefoil x"}


def vec(p):
    return np.asarray(fits.getdata(p), float).ravel()


new, old, bias = vec(NEW), vec(OLD), vec(BIAS)
zc = np.asarray(fits.getdata(ROOT / "bench/ZernikeCmd.fits"), float)          # rows Noll 1-10
A = zc[:10].T                                                                  # 97 x 10 (piston .. Noll 10)
L, R = [f"NEW {NEW.relative_to(ROOT)}", f"OLD {OLD.relative_to(ROOT)}", f"BIAS {BIAS.relative_to(ROOT)}"], {}
for name, d in (("18 Nov flat (field lens, SHS in focus, DM moved) - Fizeau flat", new - bias), ("6 Nov flat (no field lens) - Fizeau flat", old - bias), ("18 Nov flat - 6 Nov flat", new - old)):
    c, *_ = np.linalg.lstsq(A, d, rcond=None); rest = d - A @ c
    R[name] = {"rms": float(d.std()), "max_abs": float(np.abs(d).max()), "zern_nm_surface": {j: float(c[j - 1] * 1e9) for j in range(2, 11)},
               "rest_rms": float(rest.std()), "delta": d.tolist()}
    L.append(f"\n{name}: rms {d.std():.4f}, max |delta| {np.abs(d).max():.4f} (normalised units); after Noll 1-10: rms {rest.std():.4f}")
    L.append("  Zernike content, nm RMS of mirror surface on the Fizeau pupil (x2 for wavefront): "
             + ", ".join(f"Z{j} {NAMES[j]} {c[j - 1] * 1e9:+.0f}" for j in range(2, 11)))
(OUT / "flat_compare.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
json.dump(R, open(OUT / "flat_compare.json", "w"), indent=1)
x, y = actuator_xy()
fig, ax = plt.subplots(1, 4, figsize=(19, 4.8), gridspec_kw={"width_ratios": [1, 1, 1, 1.3]})
v = max(np.abs(R[k]["delta"]).max() for k in R)
for a, (k, r) in zip(ax[:3], R.items()):
    sc = a.scatter(x, y, c=r["delta"], s=170, cmap="RdBu_r", vmin=-v, vmax=v, edgecolors="k", linewidths=0.3)
    a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([]); a.set_title(k.replace(" - ", "\n- ") + f"\nrms {r['rms']:.4f}, max {r['max_abs']:.4f}", fontsize=10)
fig.colorbar(sc, ax=ax[:3], shrink=0.8, label="command difference (normalised units)")
j = np.arange(2, 11); w = 0.27
for i, (k, r) in enumerate(R.items()):
    ax[3].bar(j + (i - 1) * w, [r["zern_nm_surface"][jj] for jj in j], w, label=k)
ax[3].set_xticks(j); ax[3].set_xticklabels([f"Z{jj}\n{NAMES[jj]}" for jj in j], fontsize=7); ax[3].axhline(0, color="k", lw=0.6)
ax[3].set_ylabel("nm RMS of mirror surface (Fizeau pupil)"); ax[3].legend(fontsize=8); ax[3].grid(alpha=.3, axis="y")
ax[3].set_title("(d) Zernike content of each difference", fontsize=10)
fig.suptitle("DM flat on the SHS, 18 Nov 2026 (field lens, SHS in focus, DM moved) against 6 Nov 2026 (no field lens); both start from the Fizeau flat", fontsize=11)
fig.savefig(OUT / "flat_compare.png", dpi=105, bbox_inches="tight")
