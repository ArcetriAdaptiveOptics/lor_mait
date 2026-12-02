"""SHS noise and stability: the four figures and the summary numbers of report shs_repeatability (rewrite of 11 Nov
2026, writing session, review/review_20261111_shs_repeatability.md P1). Stored data only, no hardware.

Figures (next to this script):
  fig_allan.png        Allan deviation of the 40-min run (5 Nov, HeNe), log-log, with 1/sqrt(N) lines and error bars
  fig_timeseries.png   the same run against time: single frames, 16-frame means, straight-line drift, spot level
  fig_sessions.png     every stored SHS reading of the DM Fizeau flat, 5-11 Nov, by session and source
  fig_sensitivity.png  change of Z4-Z11 caused by each factor (settings, light, source, time), with errors
Numbers: shs_noise_figs.out (stdout) and shs_noise_figs.json.

All coefficients are the SHSWorks Zernikes converted to Noll (nm RMS of wavefront, Zemax sign) as stored by the bench
scripts, on the fixed 2.6 mm disk of the frozen configuration. Inputs (read-only):
  5 Nov  data/20261105/shs_robust/stability_125139.json      40 min, HeNe, one frame / 15 s
         data/20261105/shs_robust/validate_123330.json, validate_124516.json   online A/B/A blocks (HeNe)
         data/20261105/shs_robust/offline_cases_D_121613.json  same 12 raw frames, threshold 300 / 450 / 600
         data/20261105/shs_robust/offline_cases_S_122520.json  same 6 raw frames scaled in brightness (k)
         data/20261105/shs_bb/bb_check_154829.json, bb_check_163105.json      SLS201 lamp (fibre straight to the port)
  6 Nov  data/20261106/20261106_134400_shs_noFL_ref/result.json             lamp (fibre straight to the port)
         data/20261106/laser/laser_status_165120.json, laser_status_170955.json  laser diode
         data/20261106/shs_flat/shs_aba_174319.json                         laser diode, A states
  9 Nov  data/20261109/crosscheck/shs_dark_tune_140306.out                  laser diode, 4 evaluations (integers, Z4-Z8)
         data/20261109/shs_flat/shs_aba_140616.json, shs_aba_183527.json   diode / lamp (through the wheel), A states
  11 Nov data/20261111/20261111_180559_shs_conerim_d ... _202354_shs_conerim_g/result.json  lamp, DM on the Fizeau flat
         (rejected by measure only for the spot count, 886-887 against the 875 +- 2 gate set on 9 Nov)
"""
import json
import re
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
D = lambda p: ROOT / p
ZS = ["Z4", "Z5", "Z6", "Z7", "Z8", "Z11"]
NAME = {"Z4": "Z4 defocus", "Z5": "Z5 astigmatism 45°", "Z6": "Z6 astigmatism 0°", "Z7": "Z7 coma", "Z8": "Z8 coma",
        "Z11": "Z11 spherical"}
COL = dict(zip(ZS, ("#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#7f7f7f")))
res = {}
P = lambda *a: print(*a)


def allan(x, n):
    m = len(x) // n
    if m < 2:
        return np.nan, 0
    g = np.asarray(x[: m * n]).reshape(m, n).mean(axis=1)
    return float(np.sqrt(0.5 * np.mean(np.diff(g) ** 2))), m - 1


# =========================================================== 1. 40-minute run: noise, Allan deviation, drift
st = json.loads(D("data/20261105/shs_robust/stability_125139.json").read_text())
rows = [r for r in st["rows"] if r["valid"]]
t = np.array([r["t"] for r in rows]) / 60.0
mg = np.array([r["items"]["max_gray"] for r in rows]) / 4095
Z = {z: np.array([r["noll"][z] for r in rows]) for z in ZS}
Ns = [1, 2, 4, 8, 16, 32]
res["run40"] = {"n_valid": len(rows), "n_total": len(st["rows"]), "span_min": float(t[-1] - t[0])}
P(f"40-min run (5 Nov, HeNe): {len(rows)}/{len(st['rows'])} valid frames, {t[-1] - t[0]:.1f} min, one frame / 15 s")
P("Zernike  mean    sd   " + " ".join(f"sA({n})" for n in Ns) + "  ndiff(32)  sA(32)/white  drift[nm/h] +- se   r(spot level) r(lag 1)")
for z in ZS:
    x = Z[z]
    sa = [allan(x, n) for n in Ns]
    A = np.vstack([t, np.ones_like(t)]).T
    coef, *_ = np.linalg.lstsq(A, x, rcond=None)
    resid = x - A @ coef
    se = np.sqrt(np.sum(resid ** 2) / (len(x) - 2) / np.sum((t - t.mean()) ** 2))
    r_mg = float(np.corrcoef(x, mg)[0, 1])
    r_l1 = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    res["run40"][z] = dict(mean=float(x.mean()), sd=float(x.std(ddof=1)), allan={n: s for n, (s, _) in zip(Ns, sa)},
                          ndiff={n: k for n, (_, k) in zip(Ns, sa)}, drift=float(coef[0] * 60), drift_se=float(se * 60),
                          r_level=r_mg, r_lag1=r_l1)
    P(f"{z:5s} {x.mean():+6.1f} {x.std(ddof=1):5.1f}  " + " ".join(f"{s:5.1f}" for s, _ in sa)
      + f"     {sa[-1][1]}       {sa[-1][0] / (sa[0][0] / np.sqrt(32)):5.2f}       {coef[0] * 60:+6.1f} +- {se * 60:4.1f}"
      + f"      {r_mg:+.2f}        {r_l1:+.2f}")
P("  sA(N) relative uncertainty ~ 1/sqrt(2 ndiff): N 16 -> " f"{1 / np.sqrt(2 * allan(Z['Z4'], 16)[1]):.0%}, N 32 -> "
  f"{1 / np.sqrt(2 * allan(Z['Z4'], 32)[1]):.0%}")
P(f"  spot level (max grey / full scale): {mg.min():.2f}-{mg.max():.2f}, sd {mg.std(ddof=1):.3f}")

# ---- Figure: Allan deviation
fig, ax = plt.subplots(figsize=(7.6, 5.4))
xm = np.array(Ns) * 15 / 60
for z in ZS:
    s = np.array([res["run40"][z]["allan"][n] for n in Ns])
    nd = np.array([res["run40"][z]["ndiff"][n] for n in Ns])
    ax.errorbar(xm * (1 + 0.025 * (ZS.index(z) - 2.5)), s, yerr=s / np.sqrt(2 * nd), fmt="o-", color=COL[z], ms=5,
                capsize=2, lw=1.4, label=NAME[z])
    ax.plot(xm, s[0] / np.sqrt(Ns), ":", color=COL[z], lw=1)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks(xm, [f"{n}\n{m:g} min" for n, m in zip(Ns, xm)]); ax.minorticks_off()
ax.set_yticks([0.3, 0.5, 1, 2, 3, 5, 10, 20], ["0.3", "0.5", "1", "2", "3", "5", "10", "20"])
ax.set_xlabel("number of frames averaged (one frame every 15 s)")
ax.set_ylabel("Allan deviation [nm RMS of wavefront]")
ax.set_title("SHS, nothing touched for 40 min (5 Nov, HeNe, 152 frames)\n"
             "dotted lines: what pure frame-to-frame (white) noise would give", fontsize=10)
ax.grid(True, which="both", alpha=0.3); ax.legend(fontsize=8, ncol=2, loc="lower left")
fig.tight_layout(); fig.savefig(OUT / "fig_allan.png", dpi=130); plt.close(fig)

# ---- Figure: time series
fig, ax = plt.subplots(3, 1, figsize=(9, 8.2), sharex=True, gridspec_kw={"height_ratios": [3, 3, 1.4]})
k = 16; m = len(t) // k
darks = [d["t"] / 60 for d in st.get("darks", []) if isinstance(d, dict) and "t" in d] or [0.0, 10.1, 20.1, 30.1]
for a, grp in zip(ax[:2], (ZS[:3], ZS[3:])):
    for z in grp:
        y = Z[z] - Z[z].mean()
        a.plot(t, y, ".", color=COL[z], ms=3.5, alpha=0.7)
        a.plot(t[: m * k].reshape(m, k).mean(1), y[: m * k].reshape(m, k).mean(1), "s-", color=COL[z], ms=6,
               lw=1.6, label=f"{NAME[z]}: sd {Z[z].std(ddof=1):.1f} nm, 16-frame means")
    for d in darks:
        a.axvline(d, color="k", ls=":", lw=0.8)
    a.axhline(0, color="k", lw=0.5); a.grid(alpha=0.3); a.legend(fontsize=8, loc="upper right")
    a.set_ylabel("coefficient minus its mean [nm]")
dr = res["run40"]["Z4"]
ax[0].plot(t, dr["drift"] / 60 * (t - t.mean()), "--", color=COL["Z4"], lw=1.2)
ax[0].text(0.5, -32, f"dashed: straight-line fit of Z4, {dr['drift']:+.0f} ± {dr['drift_se']:.0f} nm/h", fontsize=8,
           color=COL["Z4"])
ax[0].set_ylim(-36, 40); ax[1].set_ylim(-16, 18)
ax[0].set_title("(a) defocus and astigmatism   (b) coma and spherical   (c) spot level", fontsize=10)
ax[2].plot(t, mg, ".-", color="k", ms=3, lw=0.6)
ax[2].axhspan(0.62, 0.90, color="g", alpha=0.08)
ax[2].set_ylabel("spot level\n(max grey / full scale)"); ax[2].set_xlabel("time from the start of the run [min]")
ax[2].grid(alpha=0.3)
for a, l in zip(ax, "abc"):
    a.text(0.005, 0.97, f"({l})", transform=a.transAxes, va="top", fontsize=10, fontweight="bold")
fig.tight_layout(); fig.savefig(OUT / "fig_timeseries.png", dpi=130); plt.close(fig)


# =========================================================== 2. the DM Fizeau flat in every stored session
def stats(M):
    M = np.asarray(M, float)
    n = np.sum(np.isfinite(M), axis=0)
    mean = np.nanmean(M, axis=0)
    sd = np.nanstd(M, axis=0, ddof=1) if len(M) > 1 else np.full(M.shape[1], np.nan)
    return mean, sd / np.sqrt(np.maximum(n, 1)), int(len(M))


def from_rows(rows, key):
    return [[r[key].get(z, np.nan) if isinstance(r[key], dict) else np.nan for z in ZS] for r in rows]


S = []  # (label, day, source, mean, se, n, note)


def add(label, day, src, M, note=""):
    mean, se, n = stats(M)
    S.append(dict(label=label, day=day, src=src, mean=mean, se=se, n=n, note=note))


v_rows = []
for f in ("validate_123330.json", "validate_124516.json"):
    for b in json.loads(D(f"data/20261105/shs_robust/{f}").read_text())["blocks"]:
        if b["name"] == "A":
            v_rows += [r for r in b["rows"] if r["valid"]]
add("5 Nov 12:33-12:50\nHeNe", "5 Nov", "HeNe", from_rows(v_rows, "noll"), "reference blocks of the online test")
add("5 Nov 12:51-13:31\nHeNe", "5 Nov", "HeNe", from_rows(rows, "noll"), "40-min run")
for f, lab in (("bb_check_154829", "5 Nov 15:48"), ("bb_check_163105", "5 Nov 16:31")):
    d = json.loads(D(f"data/20261105/shs_bb/{f}.json").read_text())
    add(f"{lab}\nlamp*", "5 Nov", "lamp", from_rows([r for r in d["rows"] if r["code"] == 1], "noll"))
d = json.loads(D("data/20261106/20261106_134400_shs_noFL_ref/result.json").read_text())
add("6 Nov 13:44\nlamp*", "6 Nov", "lamp", from_rows([r for r in d["rows"] if r["valid"]], "noll_nm"))
for f, lab in (("laser_status_165120", "6 Nov 16:51"), ("laser_status_170955", "6 Nov 17:30")):
    d = json.loads(D(f"data/20261106/laser/{f}.json").read_text())
    add(f"{lab}\ndiode", "6 Nov", "diode", [[r.get(z, np.nan) for z in ZS] for r in d["shs"]["rows"] if r["code"] == 1])


def aba(f):
    d = json.loads(D(f).read_text())
    return [[s["zernike_shsworks_nm"].get(z, np.nan) for z in ZS] for s in d["states"] if s["cmd"] == "A"]


add("6 Nov 17:43\ndiode", "6 Nov", "diode", aba("data/20261106/shs_flat/shs_aba_174319.json"), "3 states x 6 frames")
tune = []
for line in D("data/20261109/crosscheck/shs_dark_tune_140306.out").read_text().splitlines():
    mm = re.search(r"Z4-Z8 nm: (\{.*\})", line)
    if mm:
        dd = eval(mm.group(1))
        tune.append([dd.get(z, np.nan) for z in ZS])
add("9 Nov 14:04\ndiode", "9 Nov", "diode", tune, "4 frames, integers, no Z11")
add("9 Nov 14:06\ndiode (!)", "9 Nov", "diode", aba("data/20261109/shs_flat/shs_aba_140616.json"),
    "SHSWorks jumps of 40-90 nm in two states (R-20261111-05)")
add("9 Nov 18:35\nlamp", "9 Nov", "lamp", aba("data/20261109/shs_flat/shs_aba_183527.json"), "3 states x 6 frames")
for f, lab in (("20261111_180559_shs_conerim_d", "11 Nov 18:06"), ("20261111_181525_shs_conerim_e", "11 Nov 18:15"),
               ("20261111_201427_shs_conerim_f", "11 Nov 20:14"), ("20261111_202354_shs_conerim_g", "11 Nov 20:24")):
    d = json.loads(D(f"data/20261111/{f}/result.json").read_text())
    add(f"{lab}\nlamp", "11 Nov", "lamp", from_rows([r for r in d["rows"] if r["code"] == 1], "noll_nm"),
        "3 frames; DM re-commanded 15-25 min before")

P("\nDM on the Fizeau flat, every stored session; SHSWorks Zernikes (Noll, nm), mean +- standard error, N frames/states")
P("session                     src    N  " + " ".join(f"{z:>12s}" for z in ZS))
for s in S:
    P(f"{s['label'].replace(chr(10), ' '):27s} {s['src']:5s} {s['n']:3d}  "
      + " ".join(f"{m:+6.1f}+-{e:4.1f}" for m, e in zip(s["mean"], s["se"])) + (f"   [{s['note']}]" if s["note"] else ""))
res["sessions"] = [dict(label=s["label"].replace("\n", " "), src=s["src"], n=s["n"], note=s["note"],
                        mean=dict(zip(ZS, s["mean"].tolist())), se=dict(zip(ZS, s["se"].tolist()))) for s in S]
good = [s for s in S if "(!)" not in s["label"]]
P("\nspread of the session means (the 9 Nov 14:06 run left out), nm:")
for grp, sel in (("all sources", good), ("lamp only", [s for s in good if s["src"] == "lamp"]),
                 ("diode only", [s for s in good if s["src"] == "diode"])):
    M = np.array([s["mean"] for s in sel])
    P(f"  {grp:12s} N {len(sel):2d}  sd " + " ".join(f"{z} {x:5.1f}" for z, x in zip(ZS, np.nanstd(M, 0, ddof=1)))
      + "   range " + " ".join(f"{z} {x:5.1f}" for z, x in zip(ZS, np.nanmax(M, 0) - np.nanmin(M, 0))))
    res[f"spread_{grp}"] = dict(sd=dict(zip(ZS, np.nanstd(M, 0, ddof=1).tolist())),
                                range=dict(zip(ZS, (np.nanmax(M, 0) - np.nanmin(M, 0)).tolist())))
lamp11 = [s for s in S if s["label"].startswith("11 Nov")]
P("11 Nov lamp, Z5 by time: " + ", ".join(f"{s['label'].split(chr(10))[0][7:]} {s['mean'][1]:+.1f}+-{s['se'][1]:.1f}"
                                          for s in lamp11))

# ---- Figure: sessions
SC = {"HeNe": "#c0392b", "lamp": "#1f6fb5", "diode": "#e67e22"}
fig, axs = plt.subplots(2, 3, figsize=(13.5, 7.4), sharex=True)
x = np.arange(len(S))
days = [s["day"] for s in S]
for a, z in zip(axs.ravel(), ZS):
    j = ZS.index(z)
    for i, s in enumerate(S):
        hollow = "(!)" in s["label"]
        a.errorbar(i, s["mean"][j], yerr=s["se"][j], fmt="o", ms=6, capsize=2, color=SC[s["src"]],
                   mfc="white" if hollow else SC[s["src"]])
    for i in range(1, len(S)):
        if days[i] != days[i - 1]:
            a.axvline(i - 0.5, color="k", lw=0.8, ls="--")
    sa16 = res["run40"][z]["allan"][16]
    a.set_title(NAME[z], fontsize=10); a.grid(alpha=0.3)
    a.text(0.02, 0.03, f"noise of a 16-frame mean: ±{sa16:.1f} nm", transform=a.transAxes, fontsize=7.5)
    a.set_ylabel("nm RMS of wavefront")
for a in axs[1]:
    a.set_xticks(x, [s["label"] for s in S], rotation=90, fontsize=7)
h = [plt.Line2D([], [], marker="o", ls="", color=c, label=k) for k, c in SC.items()]
h.append(plt.Line2D([], [], marker="o", ls="", color=SC["diode"], mfc="white", label="SHSWorks values unreliable"))
fig.legend(handles=h, loc="upper center", ncol=4, fontsize=9)
fig.suptitle("Same DM command (Fizeau flat), every stored SHS reading 5-11 Nov; dashed lines: new day; "
             "* = lamp fibre straight to the port (5-6 Nov), later through the filter wheel", fontsize=9.5, y=0.955)
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(OUT / "fig_sessions.png", dpi=130); plt.close(fig)

# =========================================================== 3. sensitivity: change of Z4-Z11 per factor
F1, F2 = [], []


def paired(case, ref, folder_end, src):
    d = json.loads(D(src).read_text())
    def get(c):
        rr = [r for r in d["cases"][c]["rows"] if r["folder"].endswith(folder_end) and r.get("rep", 0) == 0
              and r["code"] == 1]
        rr.sort(key=lambda r: r["file"])
        return np.array([[r["noll"][z] for z in ZS] for r in rr])
    a, b = get(case), get(ref)
    dd = a - b
    return dd.mean(0), dd.std(0, ddof=1) / np.sqrt(len(dd)), len(dd)


for lab, case, ref, fe, src in (
        ("threshold 450 -> 300\n(same 889 spots)", "D_in60_thr300", "D_in60_thr450", "gain1",
         "data/20261105/shs_robust/offline_cases_D_121613.json"),
        ("threshold 450 -> 600\n(882 spots)", "D_in60_thr600", "D_in60_thr450", "gain1",
         "data/20261105/shs_robust/offline_cases_D_121613.json")):
    m_, e_, n_ = paired(case, ref, fe, src)
    F1.append((lab, m_, e_, f"offline, same {n_} raw frames"))
SS = json.loads(D("data/20261105/shs_robust/offline_cases_S_122520.json").read_text())


def scaled(case, k, refcase="S_thr450"):
    def get(c, kk):
        rr = [r for r in SS["cases"][c]["rows"] if r["folder"].endswith(f"k{kk:.1f}")]
        return np.array([[r["noll"][z] for z in ZS] for r in rr])
    dd = get(case, k) - get(refcase, 1.0)
    return dd.mean(0), dd.std(0, ddof=1) / np.sqrt(len(dd))


for lab, case, k in (("brightness x0.7,\nthreshold fixed\n(867 spots)", "S_thr450", 0.7),
                     ("brightness x1.3,\nthreshold fixed", "S_thr450", 1.3),
                     ("brightness x0.7,\nthreshold x0.7", "S_thr315", 0.7)):
    m_, e_ = scaled(case, k)
    F1.append((lab, m_, e_, "offline, same 6 raw frames scaled"))
blocks = {}
allA, sat = [], []
for f in ("validate_123330.json", "validate_124516.json"):
    for b in json.loads(D(f"data/20261105/shs_robust/{f}").read_text())["blocks"]:
        if "abA" in b:
            blocks.setdefault(b["name"], []).append(b["abA"])
        if b["name"] == "A":
            allA += [[r["noll"][z] for z in ZS] for r in b["rows"] if r["valid"]]
        elif b["name"].startswith("W") or b["name"].startswith("E40"):
            sat += [[r["noll"][z] for z in ZS] for r in b["rows"] if r["valid"] and r["items"].get("max_gray", 0) >= 4000]
for lab, key, i in (("exposure 32 -> 24 ms\n(x0.75)", "E24", 0), ("exposure 32 -> 40 ms\n(x1.25)", "E40", 0),
                    ("camera gain 1 -> 10\n(3.2 ms)", "G10", 0), ("ND filter (wheel 3)\n+ gain 10", "W3g10e70", 0)):
    ab = blocks[key][i]
    F1.append((lab, np.array(ab["d"]), np.array(ab["se"]), "online, 10 frames vs the 2 reference blocks around"))
allA, sat = np.array(allA), np.array(sat)
F1.append((f"saturated spots\n({len(sat)} frames)", sat.mean(0) - allA.mean(0),
           np.sqrt(sat.var(0, ddof=1) / len(sat) + allA.var(0, ddof=1) / len(allA)), "frames with max grey >= 4000"))
byl = {s["label"].replace("\n", " "): s for s in S}


def diff(a, b, lab, note):
    A, B = byl[a], byl[b]
    F2.append((lab, A["mean"] - B["mean"], np.sqrt(A["se"] ** 2 + B["se"] ** 2), note))


diff("5 Nov 15:48 lamp*", "5 Nov 12:51-13:31 HeNe", "lamp - HeNe\n5 Nov, 2.6 h apart", "")
diff("6 Nov 13:44 lamp*", "6 Nov 17:30 diode", "lamp - diode\n6 Nov, 3.8 h apart", "")
diff("9 Nov 18:35 lamp", "9 Nov 14:04 diode", "lamp - diode\n9 Nov, 4.5 h apart", "")
diff("9 Nov 14:04 diode", "6 Nov 17:30 diode", "diode: 9 Nov - 6 Nov\n(power cycle)", "")
diff("9 Nov 18:35 lamp", "6 Nov 13:44 lamp*", "lamp: 9 Nov - 6 Nov\n(injection changed)", "")
diff("11 Nov 18:06 lamp", "9 Nov 18:35 lamp", "lamp: 11 Nov - 9 Nov\n(power cycles)", "")
diff("11 Nov 20:24 lamp", "11 Nov 18:06 lamp", "lamp: 11 Nov, same day\n2.3 h later", "")

P("\nEffect of each factor, nm (difference +- standard error)")
for title, F in (("settings and light (5 Nov, HeNe)", F1), ("source and time (DM on the Fizeau flat)", F2)):
    P(f" {title}")
    for lab, m_, e_, note in F:
        P(f"  {lab.replace(chr(10), ' '):42s} " + " ".join(f"{z} {a:+6.1f}+-{b:4.1f}" for z, a, b in zip(ZS, m_, e_))
          + f"   max|d| {np.nanmax(np.abs(m_)):5.1f}")
res["factors_settings"] = [dict(label=l.replace("\n", " "), d=dict(zip(ZS, m.tolist())), se=dict(zip(ZS, e.tolist())),
                                note=n) for l, m, e, n in F1]
res["factors_time_source"] = [dict(label=l.replace("\n", " "), d=dict(zip(ZS, m.tolist())), se=dict(zip(ZS, e.tolist())))
                              for l, m, e, n in F2]

# ---- Figure: sensitivity bars
fig, axs = plt.subplots(2, 1, figsize=(13.5, 9.6))
band = max(res["run40"][z]["allan"][16] for z in ZS[:3])
for a, F, title, ylim in ((axs[0], F1, "(a) settings and light level, 5 Nov, HeNe, DM on the Fizeau flat", (-60, 60)),
                          (axs[1], F2, "(b) source and time: same DM command (Fizeau flat), different source / session",
                           (-60, 60))):
    xx = np.arange(len(F)); w = 0.13
    for j, z in enumerate(ZS):
        mm_ = np.array([f[1][j] for f in F]); ee = np.array([f[2][j] for f in F])
        a.bar(xx + (j - 2.5) * w, np.clip(mm_, *ylim), w, color=COL[z], label=NAME[z], yerr=ee, capsize=1.5,
              error_kw=dict(lw=0.8))
        for i in np.where(np.abs(mm_) > ylim[1])[0]:
            a.text(xx[i] + (j - 2.5) * w, np.sign(mm_[i]) * (ylim[1] - 4), f"{mm_[i]:+.0f}", fontsize=6.5, ha="center",
                   rotation=90)
    a.axhspan(-band, band, color="grey", alpha=0.18, label=f"±{band:.1f} nm: noise of a 16-frame mean (Z4-Z6)")
    a.axhline(0, color="k", lw=0.6)
    a.set_xticks(xx, [f[0].replace(" -> ", "\n-> ") if f[0].count("\n") < 2 else f[0] for f in F], fontsize=7.5)
    a.set_ylim(*ylim); a.grid(alpha=0.3, axis="y"); a.set_title(title, fontsize=10)
    a.set_ylabel("change of the coefficient [nm]")
axs[0].legend(ncol=4, fontsize=8, loc="upper right")
fig.tight_layout(); fig.savefig(OUT / "fig_sensitivity.png", dpi=130); plt.close(fig)

(OUT / "shs_noise_figs.json").write_text(json.dumps(res, indent=1, default=float))
P("\nwritten: fig_allan.png, fig_timeseries.png, fig_sessions.png, fig_sensitivity.png, shs_noise_figs.json")
