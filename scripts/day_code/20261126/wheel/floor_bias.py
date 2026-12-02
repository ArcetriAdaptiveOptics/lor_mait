"""Bias of the local-floor spot signal of wheel_reanalyse.py (reviewer's check, 26 Nov 2026, log 20261126 §5.2): the same
signal (frame - floor, summed over the pupil mask, per µs) computed on the shutter-closed frames at 9 ms and 75 ms
(frames/dark_*). Any non-zero result is the bias of the method (the minimum filter sits below the mean floor), to be
compared with the spot signal of the open-shutter blocks. Writes floor_bias.out next to this script."""
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame  # noqa: E402

P = 22
first = np.mean([read_frame(f) for f in sorted((OUT / "frames").glob("b00_pos1_*.big"))], axis=0)
sm = ndimage.uniform_filter(first, 9); mask = ndimage.binary_dilation(sm > 0.15 * sm.max(), iterations=10)
L = []
for f in sorted((OUT / "frames").glob("dark_*.big")):
    tag, t, k = re.match(r"dark_(\w+?)_(\d+)_(\d+)", f.stem).groups()
    im = read_frame(f); fl = ndimage.uniform_filter(ndimage.minimum_filter(im, P), P)
    L.append(f"{f.name}: bias signal/us {(im - fl)[mask].sum() / float(t):8.1f}")
spot = {9028: 4700.0, 75091: 400.0}            # typical spot signal/us of the open blocks (wheel_reanalyse.out)
for t in (9028, 75091):
    v = [float(l.split()[-1]) for l in L if f"_{t}_" in l]
    if v:
        L.append(f"exposure {t} us: mean bias {np.mean(v):.1f} per us = {100 * np.mean(v) / spot[t]:.2f} % of the spot signal")
print("\n".join(L)); (OUT / "floor_bias.out").write_text("\n".join(L) + "\n")
