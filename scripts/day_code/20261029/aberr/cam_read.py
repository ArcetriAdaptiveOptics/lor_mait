"""Read-only camera check (DM not touched): spot position, SR (aberr_bench model), second-moment ellipse, saves the
mean frame. usage (from relay_align/): python data/20261029/aberr/cam_read.py alv|gc [N]"""
import datetime as dt, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[2]), str(H)]
from aberr_bench import Cam, spot_metrics
from vimba import Vimba
name = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
with Vimba.get_instance() as v:
    c = Cam(v, name)
    try:
        print("spot at", c.locate()); c.autoexp(0.45, 0.75)
        fr = c.frames(N); ms = [spot_metrics(f, c.c, c.table) for f in fr]; im = np.mean(fr, 0)
        w = np.clip(im - np.median(im), 0, None); py, px = np.unravel_index(np.argmax(w), w.shape)
        s = w[max(py - 15, 0):py + 16, max(px - 15, 0):px + 16]; s = np.where(s > 0.05 * s.max(), s, 0); Y, X = np.indices(s.shape)
        mx, my = (s * X).sum() / s.sum(), (s * Y).sum() / s.sum()
        cxx, cyy, cxy = [(s * a).sum() / s.sum() for a in ((X - mx) ** 2, (Y - my) ** 2, (X - mx) * (Y - my))]
        ev = np.linalg.eigvalsh([[cxx, cxy], [cxy, cyy]]); ang = 0.5 * np.degrees(np.arctan2(2 * cxy, cxx - cyy))
        print(f"{name}: SR {np.mean([m['SR'] for m in ms]):.3f} +- {np.std([m['SR'] for m in ms]):.3f}, S {np.mean([m['S'] for m in ms]):.4f}, "
              f"peak {np.mean([m['peak'] for m in ms]):.2f}, sat {int(max((f >= 4095).sum() for f in fr))}, exp {c.ex.get():.0f} us")
        print(f"  core (>5% peak) rms widths {np.sqrt(ev[1]):.2f} / {np.sqrt(ev[0]):.2f} px (ratio {np.sqrt(ev[1] / ev[0]):.2f}), major axis {ang:.0f} deg from x")
        out = H / f"cam_{name}_{dt.datetime.now():%H%M%S}.npy"; np.save(out, im); print("  saved", out.name)
    finally:
        c.close()
