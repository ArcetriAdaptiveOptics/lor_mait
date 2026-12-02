"""How far is the UVC webcam (replacing the Alvium at the intermediate focus) from the focus of the DM Fizeau flat?
(26 Nov 2026, user request, log 20261126 §8.)

The beam on the webcam is a defocused disk (about 50 px across at 1920x1080, data/20261126/usbcam_focus/uvc_first.png).
DM = Fizeau flat + a x row Noll 4 of bench/ZernikeCmd.fits (a in nm RMS of mirror surface on the Fizeau pupil), a in SEQ
(repeated zeros show drift); 5 webcam frames per state, 2 s after the command. Per state: disk diameter
D = 2 sqrt(area / pi) of the pixels above half of (99th percentile - background) in a 300 px box around the disk, and
the second-moment radius r2. Far from focus D is proportional to the distance from focus: D(a) = s |a - a0|; a
straight-line fit D = s (a - a0) over the states gives a0, the DM defocus that would focus the beam on the webcam,
and the sign of s tells which DM sign brings the focus towards the webcam.
Distance of the webcam from the focus (geometric, own estimate): dz = F_int x D(0) x pixel, with F_int = 7.1 (OpticStudio
intermediate F-number 6.99 / 7.23 sag / tan, log 20261029 §6) and pixel 2.90 um (IMX415 1.45 um, 3840 -> 1920 px
scaled; assumption, not verified). The DM hold of the Fizeau flat is released first (STOP) and re-started at the end.
The camera runs in a worker process in the plico env (uvc_worker.py, OpenCV).
usage: python usbcam_focus_scan.py [EXPLOG2=-10] -> usbcam_focus_<HHMMSS>.out / .json / .png next to this script (bench)
"""
import datetime as dt
import json
import subprocess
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
from relay_align.lab.devices import AlpaoDM  # noqa: E402

E = float(sys.argv[1]) if len(sys.argv) > 1 else -10.0
SEQ = [0, 150, -150, 0, 300, -300, 0]
NF, WAIT = 5, 2.0
F_INT, PIX_UM = 7.1, 2.90
FLAT = ROOT / "data/20261104/20261104_155713_dm_hold/flatPosition.fits"
PLICO = Path(r"C:\Users\labot\miniconda3\envs\plico\python.exe")
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
ST = dt.datetime.now().strftime("%H%M%S"); FR = OUT / f"frames_{ST}"; FR.mkdir()


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S} " + " ".join(str(x) for x in a); print(s, flush=True)
    with open(OUT / f"usbcam_focus_{ST}.out", "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


def disk(m):
    bg = np.median(m); sm = ndimage.uniform_filter(m, 9); y, x = np.unravel_index(np.argmax(sm), sm.shape)
    b = m[max(y - 150, 0):y + 150, max(x - 150, 0):x + 150] - bg; top = np.percentile(b, 99)
    lab, n = ndimage.label(b > 0.5 * top); big = lab == (1 + np.argmax(ndimage.sum(np.ones_like(b), lab, range(1, n + 1))))
    D = 2 * np.sqrt(big.sum() / np.pi)
    w = np.clip(b, 0, None) * ndimage.binary_dilation(big, iterations=5); Y, X = np.indices(b.shape); s = w.sum()
    x0, y0 = (w * X).sum() / s, (w * Y).sum() / s
    return float(D), float(np.sqrt((w * ((X - x0) ** 2 + (Y - y0) ** 2)).sum() / s)), float(top), (float(x0 + x - 150), float(y0 + y - 150))


hold = sorted(ROOT.glob("data/20261126/*_dm_hold"))[-1]
(hold / "STOP").write_text("usbcam_focus_scan.py takes the DM\n"); time.sleep(3)
p("dm_hold released:", "released" in (hold / "run.log").read_text(), hold.name)
wk = subprocess.Popen([str(PLICO), str(OUT / "uvc_worker.py"), str(E)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
p("camera worker:", wk.stdout.readline().strip())
flat, _ = load_cmd(FLAT); z4 = np.asarray(fits.getdata(ROOT / "bench/ZernikeCmd.fits"), float)[3]
dm = AlpaoDM(cfg["devices"]["dm"]); rows = []
try:
    p("DM", dm.open()); dm.send(flat); time.sleep(5); t0 = time.time()
    for k, a in enumerate(SEQ):
        dm.send(flat + a * 1e-9 * z4); time.sleep(WAIT)
        f = FR / f"state{k:02d}_a{a:+d}.npy"; wk.stdin.write(f"grab {NF} {f}\n"); rep = wk.stdout.readline().strip()
        D, r2, top, c = disk(np.load(f))
        rows.append({"k": k, "a_nm": a, "t_s": time.time() - t0, "D_px": D, "r2_px": r2, "top": top, "centre": c, "reply": rep})
        p(f"state {k} a {a:+4d} nm: D {D:6.1f} px, r2 {r2:5.1f} px, level {top:5.1f}, centre ({c[0]:.0f}, {c[1]:.0f}) [{rep}]")
    dm.send(flat)
finally:
    dm.close(); wk.stdin.write("quit\n"); wk.stdin.flush(); wk.wait(10)
    subprocess.Popen([sys.executable, str(ROOT / "scripts" / "dm_hold.py"), str(FLAT), "--note", "Fizeau flat, re-held after usbcam_focus_scan.py"],
                     stdout=open(OUT / f"dm_hold_after_{ST}.txt", "w"), stderr=subprocess.STDOUT)
    p("DM closed (reset by the driver) and the Fizeau flat re-held by a new dm_hold")
a = np.array([r["a_nm"] for r in rows], float); D = np.array([r["D_px"] for r in rows])
s, c0 = np.polyfit(a, D, 1); a0 = -c0 / s; D0 = np.mean([r["D_px"] for r in rows if r["a_nm"] == 0])
dz_mm = F_INT * D0 * PIX_UM * 1e-3
p(f"fit D = {s:+.4f} px/nm x a {c0:+.1f}: D = 0 at a0 = {a0:+.0f} nm of mirror surface; D(0) = {D0:.1f} px")
p(f"geometric estimate: webcam {dz_mm:.2f} mm from the focus of the Fizeau flat (F_int {F_INT}, pixel {PIX_UM} um assumed); "
  f"{'positive' if a0 > 0 else 'negative'} DM defocus brings the focus onto the webcam")
json.dump({"seq": SEQ, "explog2": E, "rows": rows, "slope_px_per_nm": s, "a0_nm": a0, "D0_px": D0, "dz_mm": dz_mm,
           "F_int": F_INT, "pixel_um": PIX_UM}, open(OUT / f"usbcam_focus_{ST}.json", "w"), indent=1)
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(a, D, c=[r["t_s"] for r in rows], cmap="viridis", s=30, label="disk diameter (colour = time)")
aa = np.linspace(min(a.min(), a0) - 50, max(a.max(), a0) + 50, 50); ax.plot(aa, np.abs(s * (aa - a0)), "r-",
                                                                          label=f"|s (a - a0)|, a0 = {a0:+.0f} nm")
ax.set_xlabel("DM defocus added to the Fizeau flat (nm RMS of mirror surface, Noll 4)")
ax.set_ylabel("beam diameter on the USB webcam (px at 1920x1080, ~2.9 um)"); ax.legend(fontsize=8)
ax.set_title(f"26 Nov 2026 {ST[:2]}:{ST[2:4]}, HeNe, field lens in, USB webcam at the intermediate focus (in place of the Alvium):\n"
             f"beam diameter against DM defocus; estimate {dz_mm:.2f} mm from focus", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / f"usbcam_focus_{ST}.png", dpi=100)
