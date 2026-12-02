# -*- coding: utf-8 -*-
"""Re-plot of the Alvium spot of 18 Nov 2026 16:15 from the stored mean frame (the first figure had a wrong date in the
title), with the 17 Nov position added (log 20261118 §5). No hardware.
usage: python alvium_replot.py  -> alvium_pos_161550.png (overwritten figure, data unchanged)"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from astropy.io import fits  # noqa: E402

OUT = Path(__file__).resolve().parent; ST = "161550"
mean = fits.getdata(OUT / f"alvium_mean_{ST}.fits").astype(float); h = fits.getheader(OUT / f"alvium_mean_{ST}.fits")
r = json.load(open(OUT / f"alvium_pos_{ST}.json")); m = r.get("centroid_px") or r.get("centroid")
REF = {"17 Nov 2026 HeNe, field lens in, before the re-alignment": (2169.7, 2377.5),
       "9 Nov 2026 diode, no field lens": (2172.0, 2371.0), "3 Nov 2026 HeNe crosshair": (2168.4, 2358.9)}
fig, ax = plt.subplots(figsize=(6.5, 6)); cx, cy = int(m[0]), int(m[1]); H = 60
ax.imshow(mean[cy - H:cy + H + 1, cx - H:cx + H + 1], cmap="gray", extent=[cx - H - .5, cx + H + .5, cy + H + .5, cy - H - .5])
ax.plot(*m, "+", color="#e67e22", ms=16, mew=2, label=f"18 Nov 2026 16:15, after the re-alignment ({m[0]:.1f}, {m[1]:.1f})")
for (k, (x, y)), col in zip(REF.items(), ("#d62728", "#1f6fb5", "#2ca02c")):
    ax.plot(x, y, "x", color=col, ms=12, mew=2, label=f"{k} ({x}, {y})")
ax.set_xlabel("sensor x (px, 2.74 µm)"); ax.set_ylabel("sensor y (px)"); ax.legend(fontsize=7, loc="lower right")
ax.set_title(f"Alvium, HeNe, field lens in, DM Fizeau flat, 18 Nov 2026 16:15, after the re-alignment\n"
             f"mean of {h['NFRAMES']} frames, wheel {h['WHEEL']}, {h['EXPUS']:.0f} µs", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / f"alvium_pos_{ST}.png", dpi=110)
