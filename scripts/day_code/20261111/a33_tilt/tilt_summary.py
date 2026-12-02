"""Summary figure of the four commanded-tilt runs of 11 Nov (A-33, log 20261111 section 6).

Reads tilt_test_run1_10s.json (+-120 nm, 10 s settling, 5 states), tilt_test_run2_60s.json (+-120 nm, 60 s, 5 states)
and tilt_test_run3_480nm.json (+-480 nm, 20 s, 9 states), written by tilt_test.py, and plots every (+) - (-) difference
of the main-axis response (own centroid analysis and SHSWorks absolute tilt) against the prediction of 7 Nov.
Output: tilt_summary.png / .out next to this script.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(__file__).resolve().parent
RUNS = [("run 1\n+-120 nm, 10 s wait", "tilt_test_run1_10s.json"), ("run 2\n+-120 nm, 60 s wait", "tilt_test_run2_60s.json"),
        ("run 3\n+-480 nm, 20 s wait", "tilt_test_run3_480nm.json"), ("run 4\n+-480 nm, 20 s wait", "tilt_test_run4_480nm.json")]
CASES = [("noll2", "y", 1.65, "(a) commanded tilt Noll 2, read on the SHS y axis"), ("noll3", "x", 1.59, "(b) commanded tilt Noll 3, read on the SHS x axis")]
lines = []
fig, ax = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
for a, (key, axn, pred, title) in zip(ax, CASES):
    for k, (lab, f) in enumerate(RUNS):
        r = json.loads((OUT / f).read_text())[key]
        for off, src, mk, col, name in ((-.15, f"own_{axn}", "o", "tab:blue", "own centroid analysis"), (.15, f"shsworks_{axn}", "s", "tab:orange", "SHSWorks tilt")):
            v = np.abs(r[src]); x = k + off + np.linspace(-.1, .1, v.size)
            a.plot(x, v, mk, color=col, ms=5, label=name if k == 0 else None)
            a.plot([x[0], x[-1]], [v.mean()] * 2, "-", color=col, lw=1)
            lines.append(f"{key} {lab.splitlines()[0]} {name}: mean {v.mean():.3f}, min {v.min():.3f}, max {v.max():.3f}, "
                         f"range {np.ptp(v) / v.mean() * 100:.1f} %, N {v.size} differences")
    a.axhspan(1.56, 1.70, color="0.88", zorder=0, label="predicted range 1.56-1.70 (7 Nov)")
    a.axhline(pred, color="k", ls="--", lw=1, label=f"predicted value {pred}")
    a.axhspan(1.9, 2.0, color="tab:red", alpha=.15, zorder=0, label="no sub-pupil: 1.9-2.0")
    a.set_xticks(range(4)); a.set_xticklabels([r[0] for r in RUNS]); a.grid(alpha=.3); a.set_title(title, loc="left", fontsize=10)
    a.set_ylim(1.45, 2.02)
ax[0].set_ylabel("SHS tilt read per nm of tilt commanded\n(Noll RMS, SHS disk of radius 1.300 mm)"); ax[0].legend(fontsize=8, loc="center left")
fig.tight_layout(); fig.savefig(OUT / "tilt_summary.png", dpi=90)
(OUT / "tilt_summary.out").write_text("\n".join(lines) + "\n"); print("\n".join(lines))
