# -*- coding: utf-8 -*-
"""One-sided pupil illumination on the SHS: HeNe against the SLS201 lamp (18 Nov 2026, log 20261118 §2).
Irradiance = raw frame minus dark, smoothed over one lenslet (21.728 px), divided by its median inside 0.85 R; arrow =
first azimuthal harmonic (direction of the brighter side, length proportional to harm1) from the pupil_quality JSONs.
Output: illum_compare.png / .out next to this script."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.shs_robust import read_frame  # noqa: E402

D = ROOT / "data"
SETS = [("18 Nov 2026, field lens in, HeNe\n(DM Fizeau flat, routine reference)", OUT / "pupil_quality_hene_18nov.json"),
        ("18 Nov 2026, field lens in, SLS201 lamp\n(DM Fizeau flat, 150 ms)", OUT / "pupil_quality_lamp150_18nov.json"),
        ("12 Nov 2026, no field lens, SLS201 lamp\n(DM Fizeau flat, morning routine)", D / "20261117/pupil/pupil_quality_nofl_lamp_12nov.json")]
fig, ax = plt.subplots(1, 3, figsize=(16, 5.6)); L = []
for a, (lab, js) in zip(ax, SETS):
    q = json.load(open(js))["frames"][0]; f = Path(q["file"])
    f = f if f.is_absolute() else ROOT / f            # stored relative to the repository root
    dark = f.parent / "dark.big"
    img = read_frame(f) - (read_frame(dark) if dark.exists() else 0)
    I = ndimage.uniform_filter(img, 22); xc, yc = q["ellipse_centre_px"]; R = q["d_edge50"] * q["pitch_px"] / 2
    Y, X = np.indices(I.shape); I = I / np.median(I[np.hypot(X - xc, Y - yc) < 0.85 * R])
    a.imshow(I, cmap="viridis", vmin=0, vmax=1.6); a.set_xlim(xc - 1.15 * R, xc + 1.15 * R); a.set_ylim(yc + 1.15 * R, yc - 1.15 * R)
    h = q["azimuthal_harmonics"]["1"]; ph = np.radians(h["phase_deg"]); s = R * h["amp_frac"] / 0.35
    a.annotate("", (xc + s * np.cos(ph), yc + s * np.sin(ph)), (xc, yc), arrowprops=dict(color="r", width=3, headwidth=10))
    a.set_title(f"{lab}\nbrighter side (red arrow): harm1 {h['amp_frac']:.2f} at {h['phase_deg']:+.0f} deg; edge/centre "
                f"{q['edge_to_centre_0.85-0.95']:.2f}", fontsize=9.5)
    a.set_xlabel("SHS camera x (px)"); a.set_ylabel("SHS camera y (px)")
    L.append(f"{lab.splitlines()[0]}: harm1 {h['amp_frac']:.3f} phase {h['phase_deg']:+.1f} deg, edge/centre "
             f"{q['edge_to_centre_0.85-0.95']:.2f} ({f.parent.name}/{f.name}, dark {'yes' if dark.exists() else 'no'})")
fig.suptitle("Pupil irradiance on the SHS (raw frame - dark, smoothed over one lenslet, / median): HeNe against lamp", fontsize=12, weight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(OUT / "illum_compare.png", dpi=95)
(OUT / "illum_compare.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
