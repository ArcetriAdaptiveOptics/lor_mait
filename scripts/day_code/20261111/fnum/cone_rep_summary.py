"""Summary of the five repeated lamp cone scans of 11 Nov (DM on the SHS flat) and of scans 6 and 7 (DM on the Fizeau flat, held 15 min each) against the scan of 6 Nov (log 20261111 section 5).

Reads, for every scan: scan.jsonl (50 % edge diameter d_edge_mm per stage position), fit.json (straight-line fit of the
edge diameter, fn_scan_fit.py) and, when present, the diffraction-model fit fresnel_fit_<scan>_blurfree_darkpix.json
(fresnel_fit_dark.py <scan> halogen free pix). The SHS defocus readings (SHSWorks Z4, nm) before / between / after
the scans are copied from run_rep.txt and run_rep2.txt.
Output: cone_rep_summary.png / .out next to this script.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
OLD = ROOT / "data/20261106/fnum/fn_scan_mask_sls201_130202"
OLDF = ROOT / "data/20261107/fnum_checks/fresnel_fit_fn_scan_mask_sls201_130202_blurfree_darkpix.json"
scans = [("6 Nov", OLD, OLDF, "k")] + [
    (f"scan {i}", d, OUT / f"fresnel_fit_{d.name}_blurfree_darkpix.json", c)
    for i, d, c in zip(range(1, 8), sorted(OUT.glob("fn_scan_rep*")), ["tab:red", "tab:blue", "tab:green", "tab:orange", "tab:purple", "tab:brown", "tab:olive"])]
Z4 = {"16:14": [36, 50, 41], "16:40": [-12, -2, 1], "17:00": [-2.7, -6.9, -0.6], "18:06 (Fizeau flat)": [-8.8, 2.7, 8.3], "18:15 (Fizeau flat)": [-6.5, -1.7, 5.4], "20:14 (Fizeau flat)": [3.7, -0.3, -4.0], "20:24 (Fizeau flat)": [2.7, -9.6, 3.6]}  # SHSWorks Z4, nm, 3 readings each
lines = []


def p(t):
    print(t); lines.append(t)


def load(d):
    r = [json.loads(s) for s in (d / "scan.jsonl").read_text().splitlines() if s.strip()]
    r = [q for q in r if q.get("d_edge_mm") is not None and q["x_cmd_mm"] >= 16]
    return np.array([q["x_cmd_mm"] for q in r]), np.array([q["d_edge_mm"] for q in r])


data = {n: load(d) for n, d, _, _ in scans}
ref = np.mean([data[f"scan {i}"][1] for i in (2, 3, 4, 5)], axis=0)
fig, ax = plt.subplots(1, 3, figsize=(19, 5))
for n, d, ff, col in scans:
    x, dd = data[n]; e = json.loads((d / "fit.json").read_text())["edge"]
    ax[0].plot(x, (dd - ref) * 1e3, "o-", ms=3, lw=1, color=col, label=n)
    k = 0 if n == "6 Nov" else int(n[-1])
    ax[1].errorbar(k, e["F"], e["F_err"], fmt="s", color=col, capsize=3)
    t = f"{n}: edge-diameter line F {e['F']:.3f} +- {e['F_err']:.3f}, focus {e['x_focus_mm']:.3f} mm, rms {e['rms_resid_mm'] * 1e3:.1f} um"
    if ff.exists():
        b = list(json.loads(ff.read_text())["bands"].values())[0]
        ax[2].errorbar(k, b["F"], b["F_err"], fmt="o", color=col, capsize=3)
        t += f"; diffraction fit F {b['F']:.3f} +- {b['F_err']:.3f}, focus {b['x_focus_mm']:.3f} mm, rms {b['rms_resid_um']:.1f} um"
    p(t)
for a, key in ((ax[1], "edge"), (ax[2], "fresnel")):
    v = []
    for n, d, ff, _ in scans[2:6]:
        if key == "edge":
            v.append(json.loads((d / "fit.json").read_text())["edge"]["F"])
        elif ff.exists():
            v.append(list(json.loads(ff.read_text())["bands"].values())[0]["F"])
    if len(v) > 1:
        v = np.array(v); p(f"{key}: scans 2-{1 + len(v)} mean {v.mean():.3f}, sd {v.std(ddof=1):.3f} ({v.std(ddof=1) / v.mean() * 100:.2f} %), N {v.size}")
        a.axhspan(v.mean() - v.std(ddof=1), v.mean() + v.std(ddof=1), color="0.85", zorder=0)
    a.set_xticks(range(8)); a.set_xticklabels(["6 Nov\n(F)", "1\n16:15", "2\n16:23", "3\n16:32", "4\n16:43", "5\n16:52", "6\n18:06\n(F)", "7\n20:15\n(F)"]); a.grid(alpha=.3)
    a.set_xlabel("scan (11 Nov, start time); (F) = mirror on the Fizeau flat, others on the SHS flat")
for k, v in Z4.items():
    p(f"SHS defocus (SHSWorks Z4) at {k}: {np.mean(v):+.1f} +- {np.std(v, ddof=1):.1f} nm (sd, N 3)")
ax[0].axhline(0, color="0.5"); ax[0].set_xlabel("stage position [mm]"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=8)
ax[0].set_ylabel("cone diameter (50 % edge) minus the mean of scans 2-5 [um]")
ax[0].set_title("(a) diameter of the cone, scan by scan, relative to the mean of scans 2-5", loc="left", fontsize=10)
ax[1].set_ylabel("F from the straight line through the 50 % edge diameter")
ax[1].set_title("(b) F from the 50 % edge (not the true F: the edge is\nshifted by diffraction); grey = mean +- sd of scans 2-5", loc="left", fontsize=10)
ax[2].set_ylabel("F from the diffraction-model fit (geometric F)")
ax[2].set_title("(c) geometric F from the diffraction-model fit;\ngrey = mean +- sd of scans 2-5", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "cone_rep_summary.png", dpi=90)
(OUT / "cone_rep_summary.out").write_text("\n".join(lines) + "\n")
