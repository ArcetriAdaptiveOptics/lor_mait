"""Synthetic flux change (5 Nov 2026): (raw - dark) * k + dark, rounded, clipped to 0-4095, written as .big, for the
first 6 frames of frames/114548_gain1 -> frames/scaled_k<k>/light_xx.big. Same noise pattern, only the signal level
changes: isolates the flux dependence of the SHSWorks algorithm from photon noise. Own construction."""
import sys
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; sys.path.insert(0, str(OUT.parents[2]))
from relay_align.lab.shs_robust import read_frame
src = OUT / "frames" / "114548_gain1"; dk = np.load(src / "dark_mean.npy").astype(float)
for k in (0.5, 0.7, 1.0, 1.3):
    d = OUT / "frames" / f"scaled_k{k:.1f}"; d.mkdir(exist_ok=True)
    for i in range(6):
        a = read_frame(src / f"light_{i:02d}.big")
        b = np.clip(np.rint((a - dk) * k + dk), 0, 4095).astype("<i4")
        ny, nx = b.shape
        (d / f"light_{i:02d}.big").write_bytes(np.array([nx, ny, 4], "<i2").tobytes() + np.array([0], "<i4").tobytes() + b.tobytes())
    print(k, "max", b.max(), "n>=4095", int((b >= 4095).sum()))
