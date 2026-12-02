"""SHS Zernike before / after the user replaced the Alvium with the USB camera (26 Nov 2026, log 20261126 §7).
All frames with a valid SHSWorks evaluation (code 1) are used: the frames rejected by the golden gates failed only the
spot-level gate (HeNe flicker) or the spot count by <= 15. DM on the Fizeau flat (hold since 14:08), HeNe, wheel 1,
new SHS mask. Reads the two run folders, writes swap_compare.png / .out next to this script."""
import glob, json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
K = ["Z4", "Z5", "Z6", "Z7", "Z8", "Z9", "Z10", "Z11"]; res = {}; L = []
for tag, lab in (("before_swap", "26 Nov 14:25, Alvium in, HeNe"), ("after_swap", "26 Nov 14:54, USB camera in, HeNe")):
    d = sorted(glob.glob(str(ROOT / f"data/20261126/*_shs_{tag}")))[-1]
    r = [x for x in json.load(open(Path(d) / "result.json"))["rows"] if x["code"] == 1]
    Z = {k: np.array([x["noll_nm"][k] for x in r]) for k in K}
    res[lab] = {k: (v.mean(), v.std(ddof=1) / np.sqrt(len(v))) for k, v in Z.items()}
    L.append(f"{lab} ({Path(d).name}, {len(r)} frames): " + " ".join(f"{k} {m:+.1f}+-{e:.1f}" for k, (m, e) in res[lab].items()))
a, b = list(res.values())
L.append("after - before: " + " ".join(f"{k} {b[k][0] - a[k][0]:+.1f}" for k in K))
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1, 3]})
x = np.arange(len(K))
for i, (lab, v) in enumerate(res.items()):
    for j, A in enumerate(ax):
        ks = K[:1] if j == 0 else K[1:]
        A.bar(np.arange(len(ks)) + (i - 0.5) * 0.38, [v[k][0] for k in ks], 0.38, yerr=[v[k][1] for k in ks], label=lab, capsize=2)
        A.set_xticks(range(len(ks))); A.set_xticklabels(ks)
ax[0].set_ylabel("nm RMS of wavefront (Noll)"); ax[1].legend(fontsize=8); ax[1].axhline(0, color="k", lw=0.5)
ax[0].set_title("defocus", fontsize=9); ax[1].set_title("other terms", fontsize=9)
fig.suptitle("SHS, DM on the Fizeau flat, HeNe: before and after replacing the Alvium with the USB camera (26 Nov 2026)", weight="bold", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "swap_compare.png", dpi=100)
(OUT / "swap_compare.out").write_text("\n".join(L) + "\n"); print("\n".join(L))
