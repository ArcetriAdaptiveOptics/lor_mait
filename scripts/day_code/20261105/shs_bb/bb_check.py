"""SHS check after the switch HeNe -> broadband SLS201 (5 Nov 2026, log 20261105 §15). Bench, read-mostly.
(Note: the figure / .out of 154829 label the SLS201 frame "100 ms"; it was taken at 158.5 ms. Label fixed afterwards.)

1. SHSWorks vs golden.yaml (the exposure is expected to differ: 100 ms set by the user).
2. Dark at the current exposure (shutter) into field 34, saved; its level and noise.
3. N light frames grabbed, saved and evaluated with the golden parameters (code, spots, max grey, Zernikes).
4. Own analysis of frame 0 and of a HeNe frame of this morning (frames/114548_gain1, 32 ms): histogram of the
   brightest pixel per lenslet cell, spot FWHM from second moments of the bright spots.
5. The saved frames re-evaluated at threshold 300 and 450 (golden value restored at the end).
usage: python bb_check.py [N]
Output: bb_check_<HHMMSS>.json/.out/.png, frames_bb_<HHMMSS>/
"""
import datetime as dt
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as sg
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm, read_frame

N = int(sys.argv[1]) if len(sys.argv) > 1 else 6
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")
PX = 3.45e-3; P = 0.075 / PX
stamp = dt.datetime.now().strftime("%H%M%S"); FR = OUT / f"frames_bb_{stamp}"; log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text()); g = sg.load()


def cell_peaks(img):
    cy, cx = int(round(img.shape[0] - 5.155 / PX)), int(round(6.506 / PX))
    pk = []
    for i in range(-18, 19):
        for j in range(-18, 19):
            if np.hypot(i, j) * 0.075 > 1.3 or np.hypot(i, j) * 0.075 < 0.3:
                continue
            r0, c0 = int(cy + i * P - P / 2), int(cx + j * P - P / 2)
            pk.append(img[r0:r0 + int(P), c0:c0 + int(P)].max())
    return np.array(pk)


def fwhm(img, thr):
    from scipy.ndimage import maximum_filter
    sel = (img == maximum_filter(img, 15)) & (img > thr)
    ys, xs = np.nonzero(sel); w = []
    yy, xx = np.mgrid[-7:8, -7:8]
    for y, x in zip(ys, xs):
        if 7 <= y < img.shape[0] - 7 and 7 <= x < img.shape[1] - 7:
            c = np.clip(img[y - 7:y + 8, x - 7:x + 8] - 0.1 * img[y, x], 0, None)
            s = c.sum(); mx, my = (c * xx).sum() / s, (c * yy).sum() / s
            var = (c * ((xx - mx) ** 2 + (yy - my) ** 2)).sum() / s / 2
            w.append(2.355 * np.sqrt(var))
    return np.array(w)


s = ShsLink(timeout_s=180); s.connect(); s.use_items(list(PF)); res = {"rows": []}
with DialogWatch() as dw:
    bad = sg.check(s, g); res["check"] = bad
    p("check vs golden:", bad if bad else "OK")
    cam = s.cam(); res["cam"] = cam; p("camera", cam, "GenICam gain", s.genicam("Gain"))
    s.grab()
    sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.save_field(FR / "dark.big", 34)
    s.grab()
    for i in range(N):
        s.grab_save(FR / f"light_{i:02d}.big"); ev = s.evaluate(); why = sg.gate(ev, g)
        z = noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}
        res["rows"].append({"code": ev["code"], "msg": ev["msg"][:80], "why": why, "items": ev["items"], "noll": z})
        it = ev["items"]
        p(f"  {i} code {ev['code']} spots {it.get('n_spots')} maxgray {it.get('max_gray')} "
          f"({(it.get('max_gray') or 0)/g['full_scale']:.2f} FS) zfit {it.get('zfit_diam_mm')} "
          + " ".join(f"{k} {v:+7.1f}" for k, v in z.items()) + ("" if not why else f"  <- {why}"))
    # offline thresholds on the same frames
    thr0 = s.par("nSFSpotThreshold"); res["thr"] = {}
    try:
        for thr in (300, 450):
            s.set_par_checked("nSFSpotThreshold", thr); rr = []
            for i in range(N):
                ev = s.load_eval(FR / f"light_{i:02d}.big")
                rr.append({"code": ev["code"], "n": ev["items"].get("n_spots"),
                           "noll": noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}})
            ok = [r for r in rr if r["code"] == 1]; res["thr"][thr] = rr
            Z = np.array([[r["noll"][k] for k in ZK] for r in ok]) if ok else np.zeros((0, 6))
            p(f"thr {thr}: ok {len(ok)}/{N} spots {sorted(set(r['n'] for r in ok))} mean "
              + (" ".join(f"{k} {v:+6.1f}" for k, v in zip(ZK, Z.mean(0))) if len(ok) else "-")
              + (" | sd " + " ".join(f"{v:4.1f}" for v in Z.std(0, ddof=1)) if len(ok) > 1 else ""))
    finally:
        s.set_par_checked("nSFSpotThreshold", thr0); s.grab()
    res["dialogs"] = dw.closed
s.close()

# own analysis
dark = read_frame(FR / "dark.big"); img = read_frame(FR / "light_00.big") - dark
res["dark"] = {"mean": float(dark.mean()), "sd": float(dark.std()), "p99.99": float(np.percentile(dark, 99.99))}
p(f"dark: mean {dark.mean():.2f} sd {dark.std():.2f} p99.99 {np.percentile(dark, 99.99):.0f} ADU")
he_f = ROOT / "data/20261105/shs_robust/frames/114548_gain1"
he = read_frame(he_f / "light_00.big") - np.load(he_f / "dark_mean.npy")
fig, ax = plt.subplots(1, 3, figsize=(16, 5))
for lab, im in ((f"SLS201 {float(cam['SHU'])/1000:.0f} ms", img), ("HeNe 32 ms (11:45)", he)):
    pk = cell_peaks(im); w = fwhm(im, 450)
    res[lab] = {"peak_median": float(np.median(pk)), "peak_p5": float(np.percentile(pk, 5)),
                "peak_min": float(pk.min()), "fwhm_median_px": float(np.median(w)), "n_bright": int(len(w))}
    p(f"{lab}: lenslet-cell peak median {np.median(pk):.0f}, 5% {np.percentile(pk, 5):.0f}, min {pk.min():.0f} ADU; "
      f"spot FWHM median {np.median(w):.2f} px ({len(w)} spots above 450)")
    ax[0].hist(pk, bins=np.logspace(1, np.log10(4096), 60), alpha=0.5, label=lab)
    ax[1].hist(w, bins=np.linspace(2, 10, 60), alpha=0.5, label=lab)
ax[0].set_xscale("log"); ax[0].axvline(450, c="k", ls="--"); ax[0].axvline(300, c="gray", ls=":")
ax[0].set_xlabel("brightest pixel per lenslet cell - dark [ADU]"); ax[0].legend()
ax[1].set_xlabel("spot FWHM [px] (second moments)"); ax[1].legend()
cy, cx = int(round(img.shape[0] - 5.155 / PX)), int(round(6.506 / PX))
a = ax[2].imshow(np.clip(img[cy - 60:cy + 60, cx + 250:cx + 370], 1, None), cmap="magma",
                 norm=matplotlib.colors.LogNorm(1, 4095)); ax[2].set_title("SLS201, edge of the pupil (+x)")
fig.colorbar(a, ax=ax[2]); fig.tight_layout(); fig.savefig(OUT / f"bb_check_{stamp}.png", dpi=110)
(OUT / f"bb_check_{stamp}.json").write_text(json.dumps(res, indent=1, default=str))
(OUT / f"bb_check_{stamp}.out").write_text("\n".join(log) + "\n")
