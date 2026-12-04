# -*- coding: utf-8 -*-
"""Plots and numbers of the morning routine (scripts/morning_routine.py). Reads stored data only (no hardware).

usage: python scripts/morning_report.py [RUN_DIR ...]      (default: every data/*/*_morning run)

Per run (written into the run folder):
  morning.png   (a)-(f) Zernikes Z4-Z11 against time since the DM command, (g) air and SHS camera temperature,
                (h) spot level and spot count; reference window shaded
  morning.out   reference mean, sd, standard error, drift across the reference window, settling time
History (written to data/<day of the last run>/morning/):
  morning_history.png / .out   the reference of every morning run next to the earlier SHS readings of the same DM
                               command (data/20261111/shs_noise/shs_noise_figs.json)
  morning_settling.png         settling curves of every run, overlaid
Frames are accepted if every shs_golden gate passes except the spot count, and the spot count is within 2 of the
most common value of the run (the SLS201 gate in golden.yaml is out of date, A-42).
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
ZS = ["Z4", "Z5", "Z6", "Z7", "Z8", "Z11"]
NAME = {"Z4": "Z4 defocus", "Z5": "Z5 astigmatism 45°", "Z6": "Z6 astigmatism 0°", "Z7": "Z7 coma y",
        "Z8": "Z8 coma x", "Z11": "Z11 spherical"}
HIST = ROOT / "data/20261111/shs_noise/shs_noise_figs.json"


def accepted(rows):
    ns = [r["items"].get("n_spots") for r in rows if r["code"] == 1]
    mode = max(set(ns), key=ns.count) if ns else None
    ok = [r for r in rows if r["code"] == 1 and abs(r["items"].get("n_spots", 0) - mode) <= 2
          and all(w.startswith("n_spots") for w in r["why"])]
    return ok, mode


def rmean(y, n=8):
    return np.convolve(y, np.ones(n) / n, mode="valid")


def analyse(run: Path) -> dict:
    d = json.loads((run / "routine.json").read_text())
    meta, rows = d["meta"], d["rows"]
    ok, mode = accepted(rows)
    t = np.array([r["t_min"] for r in ok]); ref = np.array([r["phase"] == "ref" for r in ok])
    Z = {z: np.array([r["noll_nm"][z] for r in ok]) for z in ZS}
    ml = np.array([r["items"]["max_gray"] / 4095 for r in ok])
    L = [f"run {run.name}: source {meta['source']}, exposure {meta.get('exposure_us', 0):.0f} us"
         f" (reference {meta.get('exposure_ref_us', meta.get('exposure_us', 0)):.0f} us), DM command {meta.get('t_cmd')}",
         f"frames {len(rows)}, accepted {len(ok)} (spot count {mode} ± 2; rejected for other reasons: "
         f"{sum(1 for r in rows if r not in ok)})",
         f"reference: {ref.sum()} frames, {t[ref].min():.1f}-{t[ref].max():.1f} min after the command; "
         f"spot level {ml[ref].mean():.3f} FS",
         "coef   ref mean    sd    SE   drift across the reference window (nm, ± SE)   settled at (min)"]
    res = {"run": run.name, "source": meta["source"], "t_cmd": meta.get("t_cmd"), "n_spots": mode,
           "n_ref": int(ref.sum()), "level_ref": float(ml[ref].mean()), "mean": {}, "sd": {}, "se": {}, "drift": {},
           "settle_min": {}}
    for z in ZS:
        y, tr = Z[z][ref], t[ref]
        m, sd = y.mean(), y.std(ddof=1); se = sd / np.sqrt(len(y))
        A = np.column_stack([tr - tr.mean(), np.ones_like(tr)])
        c, rss = np.linalg.lstsq(A, y, rcond=None)[:2]
        s_slope = np.sqrt(rss[0] / (len(y) - 2) / np.sum((tr - tr.mean()) ** 2)) if len(rss) else np.nan
        span = tr.max() - tr.min()
        # settled at: first time after which the 8-frame running mean stays within 3 nm of the reference mean
        rm = rmean(Z[z]); trm = t[7:]
        off = np.nonzero(np.abs(rm - m) > 3)[0]
        st = trm[0] if off.size == 0 else (trm[off[-1] + 1] if off[-1] + 1 < len(trm) else np.nan)
        res["mean"][z], res["sd"][z], res["se"][z] = float(m), float(sd), float(se)
        res["drift"][z] = [float(c[0] * span), float(s_slope * span)]
        res["settle_min"][z] = float(st)
        L.append(f"{z:4s} {m:+8.1f} {sd:6.1f} {se:5.1f}   {c[0] * span:+6.1f} ± {s_slope * span:4.1f}"
                 f"   {'ok' if abs(c[0] * span) < 3 else 'NOT SETTLED'}            {st:5.1f}")
    air = np.array([r["air_C"] for r in ok if r.get("air_C") is not None], float)
    tem = np.array([r["TEM"] for r in ok], float)
    L.append(f"air {air.min():.2f}-{air.max():.2f} C, SHS camera {tem.min():.1f}-{tem.max():.1f} C" if air.size else "air: no reading")
    res["air"] = [float(air.min()), float(air.max())] if air.size else None
    (run / "morning.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))

    fig, axs = plt.subplots(4, 2, figsize=(12, 11), sharex=True)
    nsp = np.array([r["items"]["n_spots"] for r in ok])
    for a, z in zip(axs.ravel()[:6], ZS):
        for k, c in zip(sorted(set(nsp)), ("#e67e22", "#1f6fb5", "#9467bd", "#2ca02c", "#7f7f7f")):
            a.plot(t[nsp == k], Z[z][nsp == k], ".", color=c, ms=4, label=f"one frame, {k:.0f} spots")
        a.plot(t[7:], rmean(Z[z]), "-", color="k", lw=1.2, label="mean of 8 frames")
        a.axvspan(t[ref].min(), t[ref].max(), color="#2ca02c", alpha=0.12, label="reference window")
        a.axhline(res["mean"][z], color="#2ca02c", lw=1)
        a.set_title(f"{NAME[z]}: reference {res['mean'][z]:+.1f} ± {res['se'][z]:.1f} nm", fontsize=10)
        a.set_ylabel("nm RMS of wavefront"); a.grid(alpha=0.3)
    axs[0, 0].legend(fontsize=8)
    a = axs[3, 0]
    ta = [r["t_min"] for r in ok if r.get("air_C") is not None]
    a.plot(ta, air, "-", color="#c0392b")
    a.set_ylabel("air temperature (°C)", color="#c0392b"); a.grid(alpha=0.3)
    b = a.twinx(); b.plot(t, tem, "-", color="#7f7f7f"); b.set_ylabel("SHS camera temperature (°C)", color="#7f7f7f")
    a.set_title("air (red, IDS3010 sensor) and SHS camera (grey)", fontsize=10)
    a.set_xlabel("minutes since the DM command")
    a = axs[3, 1]
    a.plot(t, ml, ".", color="#9467bd")
    a.set_ylabel("spot level (max grey / full scale)", color="#9467bd"); a.grid(alpha=0.3)
    b = a.twinx(); b.plot(t, nsp, "-", color="#e67e22", lw=1); b.set_ylabel("spot count", color="#e67e22")
    a.set_title("spot level (dots) and spot count (orange line)", fontsize=10)
    a.set_xlabel("minutes since the DM command")
    when = dt.datetime.strptime(run.name[:15], "%Y%m%d_%H%M%S").strftime("%d %b %Y %H:%M")
    fig.suptitle(f"Morning routine of {when}, source {meta['source']}: DM Fizeau flat read by the SHS, {len(ok)} frames"
                 + (f"\n{meta['note']}" if meta.get("note") else ""), fontsize=11)   # rule 13: date and condition in the image
    fig.tight_layout(rect=(0, 0, 1, 0.97)); fig.savefig(run / "morning.png", dpi=120); plt.close(fig)
    return res


def label(r):
    return f"{r['run'][6:8]}/{r['run'][4:6]} {r['run'][9:11]}:{r['run'][11:13]}"


def history(R: list[dict], runs: list[Path], out: Path) -> None:
    H = json.loads(HIST.read_text())["sessions"]
    SC = {"HeNe": "#c0392b", "lamp": "#1f6fb5", "diode": "#e67e22", "SLS201": "#1f6fb5"}
    pts = [(s["label"], s["src"], s["mean"], s["se"], "(!)" in s["label"]) for s in H]
    pts += [(f"{label(r)} morning", r["source"], r["mean"], r["se"], False) for r in R]
    nh = len(H)
    fig, axs = plt.subplots(2, 3, figsize=(14, 7.6), sharex=True)
    for a, z in zip(axs.ravel(), ZS):
        for i, (lab, src, m, se, bad) in enumerate(pts):
            c = SC.get(src, "k")
            a.errorbar(i, m.get(z, np.nan), yerr=se.get(z, np.nan), fmt="s" if i >= nh else "o", ms=6 if i < nh else 8,
                       capsize=2, color=c, mfc="white" if bad else c, mec="k" if i >= nh else c)
        a.axvline(nh - 0.5, color="k", lw=1)
        a.set_title(NAME[z], fontsize=10); a.grid(alpha=0.3); a.set_ylabel("nm RMS of wavefront")
    for a in axs[1]:
        a.set_xticks(range(len(pts)), [p[0] for p in pts], rotation=90, fontsize=7)
    h = [plt.Line2D([], [], marker="o", ls="", color=c, label=k) for k, c in (("HeNe", SC["HeNe"]), ("lamp", SC["lamp"]), ("diode", SC["diode"]))]
    h.append(plt.Line2D([], [], marker="o", ls="", color=SC["diode"], mfc="white", label="SHSWorks values unreliable"))
    h.append(plt.Line2D([], [], marker="s", ls="", color=SC["lamp"], mec="k", ms=8, label="morning routine (lamp)"))
    fig.legend(handles=h, loc="upper center", ncol=5, fontsize=9)
    fig.suptitle("Same DM command (Fizeau flat) read by the SHS: earlier readings 5-11 Nov (left of the black line) "
                 "and the morning routine (right); bars = standard error; * = lamp fibre straight to the port",
                 fontsize=10, y=0.955)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(out / "morning_history.png", dpi=120); plt.close(fig)
    L = ["morning routine readings (reference means, nm, ± SE):"]
    for r in R:
        L.append(f"{r['run']}  spots {r['n_spots']:.0f}  level {r['level_ref']:.3f}  "
                 + " ".join(f"{z} {r['mean'][z]:+6.1f}±{r['se'][z]:.1f}" for z in ZS))
    if len(R) > 1:
        M = np.array([[r["mean"][z] for z in ZS] for r in R])
        L.append("spread (sd) between runs:     " + " ".join(f"{z} {x:.1f}" for z, x in zip(ZS, M.std(0, ddof=1))))
        L.append("last minus first run:         " + " ".join(
            f"{z} {R[-1]['mean'][z] - R[0]['mean'][z]:+.1f}±{np.hypot(R[-1]['se'][z], R[0]['se'][z]):.1f}" for z in ZS))
    (out / "morning_history.out").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))

    fig, axs = plt.subplots(2, 3, figsize=(14, 7), sharex=True)
    cols = plt.cm.viridis(np.linspace(0, 0.85, len(R)))
    for c, r, run in zip(cols, R, runs):
        ok, _ = accepted(json.loads((run / "routine.json").read_text())["rows"])
        t = np.array([x["t_min"] for x in ok])
        for a, z in zip(axs.ravel(), ZS):
            a.plot(t[7:], rmean(np.array([x["noll_nm"][z] for x in ok])), "-", color=c, lw=1.2, label=label(r))
    for a, z in zip(axs.ravel(), ZS):
        a.set_title(NAME[z], fontsize=10); a.grid(alpha=0.3); a.set_ylabel("nm RMS (mean of 8 frames)")
    for a in axs[1]:
        a.set_xlabel("minutes since the DM command")
    axs[0, 0].legend(fontsize=8, title="DM command at")
    fig.suptitle("Settling of the SHS reading after the DM command (Fizeau flat), every morning run", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(out / "morning_settling.png", dpi=120); plt.close(fig)


def main() -> None:
    runs = [Path(a) for a in sys.argv[1:]] or sorted(ROOT.glob("data/*/*_morning"))
    runs = [r for r in runs if (r / "routine.json").exists()]
    runs = [r for r in runs if json.loads((r / "routine.json").read_text())["rows"]]   # 18 Nov: skip aborted runs (no frames)
    R = [analyse(r) for r in runs]
    out = runs[-1].parent / "morning"; out.mkdir(exist_ok=True)
    history(R, runs, out)


if __name__ == "__main__":
    main()
