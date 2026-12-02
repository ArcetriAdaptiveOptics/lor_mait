# -*- coding: utf-8 -*-
"""Fast DM defocus scan read on the Alvium spot size (18 Nov 2026, log 20261118 §7).

Question: is the Alvium spot of 18 Nov 16:15 larger than on 17 Nov (r2 2.26 against 1.91 px, §6) because the fibre
image is out of focus (then a DM defocus brings r2 back down, minimum at a* != 0) or because the fibre output itself
changed size after the HeNe re-coupling (then the minimum stays at a* ~ 0 with r2 ~ 2.26 px)?
DM = Fizeau flat + a x row Noll 4 of bench/ZernikeCmd.fits (a in nm RMS of mirror surface on the Fizeau pupil, user
7 Nov 2026; wavefront = 2a). The Fizeau flat is sent first and left 3 min (settling transient, C-69), then the states
SEQ (two interleaved passes, so a linear drift shows in the repeated zeros), 5 complete Alvium frames per state,
2 s after each command. Wheel 6, fixed exposure, shutter dark at the start. Per frame: r2 = second-moment radius of
the dark-subtracted spot (pixels above 2 % of the peak, 41 px box), peak fraction, peak level (saturation check).
Fit: r2^2 = c0 + c2 (a - a*)^2 over all frames -> a* (vertex, nm surface) and r2 at the vertex.
The DM is reset to zero at the end (driver); re-hold the Fizeau flat afterwards.
usage: python alvium_focus_scan.py [EXPOSURE_US=580]  -> focus_scan_<HHMMSS>.out / .json / .png next to this script
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402
from astropy.io import fits  # noqa: E402
from scipy import ndimage  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from dm_hold import load_cmd  # noqa: E402
from relay_align.lab.devices import AlpaoDM, VimbaCamera  # noqa: E402
from relay_align.lab.fw102c import FW102C  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
try:
    from vmbpy import FrameStatus  # noqa: E402
except ImportError:
    from vimba import FrameStatus  # noqa: E402

EXP = float(sys.argv[1]) if len(sys.argv) > 1 else 580.0
SEQ = [0, 100, -100, 50, -50, 0, -100, 100, -50, 50, 0]          # nm RMS of mirror surface
NF, WAIT_CMD, SETTLE = 5, 2.0, 180
FLAT = ROOT / "data/20261104/20261104_155713_dm_hold/flatPosition.fits"
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
ST = dt.datetime.now().strftime("%H%M%S")


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S} " + " ".join(str(x) for x in a); print(s, flush=True)
    with open(OUT / f"focus_scan_{ST}.out", "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


def spot(f):
    sm = ndimage.uniform_filter(f, 5); y, x = np.unravel_index(np.argmax(sm), sm.shape)
    b = f[y - 20:y + 21, x - 20:x + 21].copy(); pk = b.max(); b[b < 0.02 * pk] = 0
    Y, X = np.indices(b.shape); w = b.sum(); x0, y0 = (b * X).sum() / w, (b * Y).sum() / w
    return float(np.sqrt((b * ((X - x0) ** 2 + (Y - y0) ** 2)).sum() / w)), float(pk / w), float(pk)


flat, _ = load_cmd(FLAT); zc = np.asarray(fits.getdata(ROOT / "bench/ZernikeCmd.fits"), float); z4 = zc[3]
w = cfg["devices"]["filter_wheel"]; fw = FW102C(w["ftdi_serial"], w["positions"]); fw.open(); p("wheel ->", fw.move(6)); fw.close()
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
if not sh.is_open():
    sh.shutter_open(); time.sleep(0.5)
cam_cfg = cfg["devices"]["alvium"] if "alvium" in cfg["devices"] else cfg["devices"]["cam1"]
cam = VimbaCamera(cam_cfg); p("camera", cam.open()); c = cam._cam
if hasattr(c, "GVSPAdjustPacketSize"):
    c.GVSPAdjustPacketSize.run()
    while not c.GVSPAdjustPacketSize.is_done():
        time.sleep(0.05)
if hasattr(c, "DeviceLinkThroughputLimitMode") and "link_limit_MBps" in cam_cfg:
    c.DeviceLinkThroughputLimitMode.set("On"); c.DeviceLinkThroughputLimit.set(int(float(cam_cfg["link_limit_MBps"]) * 1e6))
cam.set_exposure_us(EXP); p("exposure", cam.get_exposure_us(), "us")


def grab():
    for _ in range(8):
        fr = c.get_frame(timeout_ms=10000)
        if fr.get_status() == FrameStatus.Complete:
            return np.squeeze(fr.as_numpy_ndarray()).astype(float)
    raise RuntimeError("no complete frame in 8")


dm = AlpaoDM(cfg["devices"]["dm"]); rows = []
try:
    p("DM", dm.open())
    sh.shutter_close(0.5); grab(); dark = np.mean([grab() for _ in range(5)], axis=0); sh.shutter_open(0.5); grab()
    dm.send(flat); p(f"Fizeau flat sent, waiting {SETTLE} s")
    t0 = time.time()
    while time.time() - t0 < SETTLE:
        r2, pf, pk = spot(grab() - dark); p(f"  settling {time.time() - t0:5.0f} s  r2 {r2:.2f} px  peak {pk / 4095:.2f} FS"); time.sleep(20)
    for k, a in enumerate(SEQ):
        dm.send(flat + a * 1e-9 * z4); time.sleep(WAIT_CMD); grab()
        for i in range(NF):
            r2, pf, pk = spot(grab() - dark); rows.append({"k": k, "a_nm": a, "t_s": time.time() - t0, "r2": r2, "pf": pf, "peak": pk / 4095})
        rr = [r["r2"] for r in rows if r["k"] == k]
        p(f"state {k:2d} a {a:+4d} nm: r2 {np.mean(rr):.3f} ± {np.std(rr, ddof=1):.3f} px, peak fraction "
          f"{np.mean([r['pf'] for r in rows if r['k'] == k]):.3f}, peak {max(r['peak'] for r in rows if r['k'] == k):.2f} FS")
    dm.send(flat)
finally:
    dm.close(); cam.close(); sh.close(); p("DM reset to zero by the driver (close)")
a = np.array([r["a_nm"] for r in rows], float); r2 = np.array([r["r2"] for r in rows])
A = np.vstack([np.ones_like(a), a, a ** 2]).T; cf, *_ = np.linalg.lstsq(A, r2 ** 2, rcond=None)
res = r2 ** 2 - A @ cf; cov = np.linalg.inv(A.T @ A) * res.var(ddof=3)
astar = -cf[1] / (2 * cf[2]); g = np.array([0, -1 / (2 * cf[2]), cf[1] / (2 * cf[2] ** 2)]); se = float(np.sqrt(g @ cov @ g))
rmin = float(np.sqrt(cf[0] - cf[1] ** 2 / (4 * cf[2])))
z0 = [np.mean([r["r2"] for r in rows if r["k"] == k]) for k in range(len(SEQ)) if SEQ[k] == 0]
p(f"vertex a* = {astar:+.1f} ± {se:.1f} nm of mirror surface (wavefront {2 * astar:+.0f} nm on the Fizeau pupil); "
  f"r2 at the vertex {rmin:.2f} px; r2 at a = 0 over the passes {', '.join(f'{v:.3f}' for v in z0)} px")
json.dump({"seq": SEQ, "exposure_us": EXP, "rows": rows, "fit_r2sq": cf.tolist(), "a_star_nm_surface": astar, "a_star_se": se,
           "r2_vertex_px": rmin, "r2_zero_passes": z0}, open(OUT / f"focus_scan_{ST}.json", "w"), indent=1)
fig, ax = plt.subplots(figsize=(7, 5)); sc = ax.scatter(a, r2, c=[r["t_s"] for r in rows], cmap="viridis", s=18)
aa = np.linspace(-110, 110, 200); ax.plot(aa, np.sqrt(np.clip(cf[0] + cf[1] * aa + cf[2] * aa ** 2, 0, None)), "r-",
                                          label=f"fit: vertex {astar:+.0f} ± {se:.0f} nm, r2 {rmin:.2f} px")
ax.axhline(1.91, color="#888", ls="--", lw=1, label="17 Nov 2026 17:07 spot, before the re-alignment (1.91 px)")
plt.colorbar(sc, label="seconds since the flat was sent"); ax.legend(fontsize=8)
ax.set_xlabel("DM defocus added to the Fizeau flat (nm RMS of mirror surface, Noll 4)"); ax.set_ylabel("Alvium spot second-moment radius r2 (px, 2.74 um)")
ax.set_title(f"Alvium spot size against DM defocus, 18 Nov 2026 {ST[:2]}:{ST[2:4]}, HeNe, field lens in,\n"
             f"after the re-alignment (fibre, DM xy, sphere); wheel 6, {EXP:.0f} us, {NF} frames per state", fontsize=9)
ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(OUT / f"focus_scan_{ST}.png", dpi=105)
