"""Look at a raw SHS frame (gain 1, peak ~70 % FS, 5 Nov 2026): log-scale crops (centre, edge, absolute-tilt lenslet)
and the histogram of the per-subaperture brightest-pixel values -> look_frame.png. Own analysis."""
import sys
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
OUT = Path(__file__).resolve().parent; sys.path.insert(0, str(OUT.parents[2]))
from relay_align.lab.shs_robust import read_frame
fol = OUT / "frames" / "114548_gain1"
img = read_frame(fol / "light_00.big") - np.load(fol / "dark_mean.npy")
PX = 3.45e-3
def rc(xmm, ymm):            # SHSWorks mm (x right, y up from the bottom row) -> array row, col
    return int(round(img.shape[0] - ymm / PX)), int(round(xmm / PX))
cy, cx = rc(6.506, 5.155); ty, tx = rc(7.661, 5.171)
fig, ax = plt.subplots(2, 2, figsize=(11, 10))
for a, (r, c, t) in zip(ax.flat[:3], [(cy, cx, "pupil centre (6.51, 5.16) mm"), (cy, cx + 360, "x edge (+1.24 mm)"),
                                     (ty, tx, "absolute-tilt lenslet (7.66, 5.17) mm")]):
    crop = np.clip(img[r - 80:r + 80, c - 80:c + 80], 1, None)
    im = a.imshow(crop, norm=LogNorm(1, 4095), cmap="magma", extent=[-80, 80, 80, -80])
    a.set_title(t); a.set_xlabel("x [px]"); a.set_ylabel("y [px]")
    fig.colorbar(im, ax=a, label="grey value - dark [ADU]")
# brightest pixel of every 21.7 px subaperture cell in a 3 mm box
P = 0.075 / PX; peaks = []
for i in range(-20, 21):
    for j in range(-20, 21):
        r0, c0 = int(cy + i * P - P / 2), int(cx + j * P - P / 2)
        peaks.append(img[r0:r0 + int(P), c0:c0 + int(P)].max())
a = ax[1, 1]; a.hist(peaks, bins=np.logspace(0, np.log10(4096), 60)); a.set_xscale("log")
for v, l in [(200, "thr 200"), (400, "thr 400"), (800, "thr 800")]:
    a.axvline(v, ls="--", c="k"); a.text(v, a.get_ylim()[1] * 0.9, l, rotation=90)
a.set_xlabel("brightest pixel per lenslet cell [ADU]"); a.set_ylabel("cells"); a.set_title("cells in a 3 x 3 mm box")
fig.suptitle("Raw SHS frame 114548_gain1/light_00 (gain 1, 32 ms, AVE 4), dark subtracted")
fig.tight_layout(); fig.savefig(OUT / "look_frame.png", dpi=90)
pk = np.array(peaks); print("cells", len(pk), "with peak >400:", (pk > 400).sum(), ">200:", (pk > 200).sum(), ">800:", (pk > 800).sum(),
      "median of bright cells", np.median(pk[pk > 400]))
