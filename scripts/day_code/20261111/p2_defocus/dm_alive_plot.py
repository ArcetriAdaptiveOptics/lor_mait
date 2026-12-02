"""Figure of the DM-alive test of 11 Nov (reads dm_alive.out, writes dm_alive.png; log 20261111 section 1)."""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent
rows = [(m.group(1).strip(), float(m.group(2)), float(m.group(3)), float(m.group(4))) for m in
        re.finditer(r"\d\d:\d\d:\d\d  (.{14}) cmd.*?Z4\s+([-+\d.]+) Z5\s+([-+\d.]+) Z6\s+([-+\d.]+)", (OUT / "dm_alive.out").read_text())]
names = ["zero", "SHS flat", "flat + 400 Z4", "zero again"]
lab = ["DM at zero\n(no command)", "DM on the flat\nof 6 Nov", "flat + defocus step\n(400 units)", "DM at zero\nagain"]
fig, ax = plt.subplots(figsize=(8, 4.2)); w = 0.25
for j, (zn, col) in enumerate((("defocus (Noll 4)", "tab:blue"), ("astigmatism (Noll 5)", "tab:orange"), ("astigmatism (Noll 6)", "tab:green"))):
    v = [np.mean([r[1 + j] for r in rows if r[0] == n]) for n in names]
    ax.bar(np.arange(4) + (j - 1) * w, v, w, color=col, label=zn)
ax.set_xticks(range(4)); ax.set_xticklabels(lab); ax.axhline(0, color="k", lw=.8); ax.grid(axis="y", alpha=.3)
ax.set_ylabel("wavefront term read by the SHS [nm RMS]"); ax.legend(fontsize=8)
ax.set_title("DM check, 11 Nov 12:06: each bar = mean of 2 SHS readings", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "dm_alive.png", dpi=90)
