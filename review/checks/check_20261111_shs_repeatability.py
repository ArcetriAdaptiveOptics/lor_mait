"""Review check, 11 Nov 2026: SHS noise, averaging and session-to-session repeatability from stored data only.

Inputs (read-only):
  data/20261105/shs_robust/stability_125139.json   40 min, HeNe, frozen config, DM flat, one frame / 15 s
  data/20261106/shs_flat/shs_aba_174319.json       A/B/A, laser diode, 6 Nov 17:43
  data/20261109/shs_flat/shs_aba_140616.json       A/B/A, laser diode, 9 Nov 14:06
  data/20261109/shs_flat/shs_aba_183527.json       A/B/A, SLS201 lamp, 9 Nov 18:35
  (A = Fizeau flat data/20261104/20261104_155713_dm_hold/flatPosition.fits in all three)

Outputs next to this script: check_20261111_shs_allan.png, check_20261111_shs_sessions.png,
check_20261111_shs_repeatability_results.json; stdout to check_20261111_shs_repeatability_stdout.txt.
"""
import json
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
ZS = ["Z4", "Z5", "Z6", "Z7", "Z8", "Z11"]
res = {}


def allan(x, n):
    """Non-overlapping Allan deviation for groups of n samples; returns (sigma, number of differences)."""
    m = len(x) // n
    if m < 2:
        return np.nan, 0
    g = np.asarray(x[: m * n]).reshape(m, n).mean(axis=1)
    d = np.diff(g)
    return float(np.sqrt(0.5 * np.mean(d ** 2))), m - 1


# ---------------------------------------------------------------- 1. 40-min run: noise, Allan, drift, flux
st = json.loads((ROOT / "data/20261105/shs_robust/stability_125139.json").read_text())
rows = [r for r in st["rows"] if r["valid"]]
t = np.array([r["t"] for r in rows]) / 60.0  # min
mg = np.array([r["items"]["max_gray"] for r in rows])
Z = {z: np.array([r["noll"][z] for r in rows]) for z in ZS}
Ns = [1, 2, 4, 8, 16, 32]
res["stability"] = {"n_valid": len(rows), "n_total": len(st["rows"]), "span_min": float(t[-1] - t[0])}
print(f"40-min run: {len(rows)}/{len(st['rows'])} valid frames over {t[-1]-t[0]:.1f} min")
print("Zernike  sd   sA(1) sA(2) sA(4) sA(8) sA(16) sA(32)  sA(32)/white  drift[nm/h]+-se  r(max_grey)  r(lag1)")
for z in ZS:
    x = Z[z]
    sa = [allan(x, n) for n in Ns]
    white = sa[0][0] / np.sqrt(32)
    A = np.vstack([t, np.ones_like(t)]).T
    coef, rr, *_ = np.linalg.lstsq(A, x, rcond=None)
    resid = x - A @ coef
    se = np.sqrt(np.sum(resid ** 2) / (len(x) - 2) / np.sum((t - t.mean()) ** 2))
    r_mg = float(np.corrcoef(x, mg)[0, 1])
    r_l1 = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    res["stability"][z] = {"sd": float(x.std(ddof=1)), "allan": {n: s for n, (s, _) in zip(Ns, sa)},
                           "allan_ndiff": {n: k for n, (_, k) in zip(Ns, sa)},
                           "drift_nm_per_h": float(coef[0] * 60), "drift_se": float(se * 60),
                           "r_maxgrey": r_mg, "r_lag1": r_l1}
    print(f"{z:5s} {x.std(ddof=1):5.1f} " + " ".join(f"{s:5.1f}" for s, _ in sa)
          + f"   {sa[-1][0]/white:5.2f}      {coef[0]*60:+6.1f} +- {se*60:4.1f}    {r_mg:+.2f}      {r_l1:+.2f}")
print("  (Allan groups of 32 frames: only", allan(Z['Z4'], 32)[1], "differences -> sA(32) uncertain by ~",
      f"{100/np.sqrt(2*allan(Z['Z4'], 32)[1]):.0f} %)")

fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
cols = plt.cm.tab10(np.arange(len(ZS)))
for c, z in zip(cols, ZS):
    s = [res["stability"][z]["allan"][n] for n in Ns]
    ax[0].loglog(np.array(Ns) * 15 / 60, s, "o-", color=c, label=z)
    ax[0].loglog(np.array(Ns) * 15 / 60, s[0] / np.sqrt(Ns), ":", color=c, lw=1)
ax[0].set_xticks(np.array(Ns) * 15 / 60, [f"{n}\n{n*15/60:g} min" for n in Ns])
ax[0].minorticks_off()
ax[0].set_xlabel("frames averaged (1 frame = 15 s)")
ax[0].set_ylabel("Allan deviation [nm RMS wavefront]")
ax[0].set_title("(a) 40 min, HeNe, 5 Nov: dotted = pure white noise (1/sqrt N)")
ax[0].grid(True, which="both", alpha=0.3)
ax[0].legend(ncol=2, fontsize=8)
for c, z in zip(cols[:3], ZS[:3]):
    ax[1].plot(t, Z[z] - Z[z].mean(), ".", color=c, ms=4, label=f"{z} - mean")
    k = 16
    m = len(t) // k
    ax[1].plot(t[: m * k].reshape(m, k).mean(1), (Z[z] - Z[z].mean())[: m * k].reshape(m, k).mean(1), "s-",
               color=c, ms=6)
ax[1].set_xlabel("time [min]")
ax[1].set_ylabel("nm")
ax[1].set_title("(b) single frames (dots) and means of 16 frames (squares)")
ax[1].legend(fontsize=8)
ax[1].grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "check_20261111_shs_allan.png", dpi=120)

# ---------------------------------------------------------------- 2. same DM command (Fizeau flat), three sessions
runs = [("6 Nov 17:43 diode", "data/20261106/shs_flat/shs_aba_174319.json"),
        ("9 Nov 14:06 diode", "data/20261109/shs_flat/shs_aba_140616.json"),
        ("9 Nov 18:35 lamp", "data/20261109/shs_flat/shs_aba_183527.json")]
ZO = ["Z4", "Z5", "Z6", "Z7", "Z8", "Z9", "Z10", "Z11"]
res["sessions"] = {}
print("\nFizeau flat (A states) in three sessions; own Noll fit of the SHS map (shs_aba.py), nm")
print("run                 n_A  map RMS  " + " ".join(f"{z:>12s}" for z in ZO))
sess = {}
for name, f in runs:
    d = json.loads((ROOT / f).read_text())
    A = [s for s in d["states"] if s["cmd"] == "A"]
    own = np.array([[s["zernike_own_nm"][z] for z in ZO] for s in A])
    shw = np.array([[s["zernike_shsworks_nm"][z] for z in ZS] for s in A])
    rms = np.array([s["rms_nm"] for s in A])
    noise = np.array([s["noise_nm"] for s in A])
    sess[name] = dict(own=own, shw=shw, rms=rms)
    res["sessions"][name] = {"file": f, "map_rms": rms.tolist(), "noise_one_map": noise.tolist(),
                             "own_mean": dict(zip(ZO, own.mean(0).tolist())),
                             "own_sd_between_A_states": dict(zip(ZO, own.std(0, ddof=1).tolist())),
                             "shsworks_mean": dict(zip(ZS, shw.mean(0).tolist())),
                             "shsworks_sd_between_A_states": dict(zip(ZS, shw.std(0, ddof=1).tolist()))}
    print(f"{name:18s} {len(A):3d}  {rms.mean():6.1f}   " + " ".join(
        f"{m:+6.1f}+-{s:4.1f}" for m, s in zip(own.mean(0), own.std(0, ddof=1))))
print("  (+- = sd of the 3 A states of the run, each state = mean of 6 maps)")

a, b = sess[runs[0][0]]["own"], sess[runs[1][0]]["own"]
dif = b.mean(0) - a.mean(0)
within = np.sqrt((a.var(0, ddof=1) + b.var(0, ddof=1)) / 3)
print("\nsame source (diode), 9 Nov - 6 Nov, own fit: " + " ".join(f"{z} {x:+.1f}" for z, x in zip(ZO, dif)))
print("  standard error of that difference from the within-run scatter: " + " ".join(
    f"{z} {x:.1f}" for z, x in zip(ZO, within)))
print(f"  RMS of the change over Z4-Z11: {np.sqrt(np.sum(dif**2)):.1f} nm; within-run expectation "
      f"{np.sqrt(np.sum(within**2)):.1f} nm")
res["diode_9nov_minus_6nov_own"] = dict(zip(ZO, dif.tolist()))
res["diode_diff_se"] = dict(zip(ZO, within.tolist()))
c, e = sess[runs[2][0]]["own"], sess[runs[1][0]]["own"]
dl = c.mean(0) - e.mean(0)
print("lamp - diode, same afternoon 9 Nov, own fit: " + " ".join(f"{z} {x:+.1f}" for z, x in zip(ZO, dl)))
res["lamp_minus_diode_9nov_own"] = dict(zip(ZO, dl.tolist()))

print("\nSame A states, SHSWorks Zernikes (the numbers the report quotes), nm")
for name, _ in runs:
    s = sess[name]["shw"]
    print(f"{name:18s} " + " ".join(f"{z} {m:+6.1f}+-{q:4.1f}" for z, m, q in zip(ZS, s.mean(0), s.std(0, ddof=1))))
ds = sess[runs[1][0]]["shw"].mean(0) - sess[runs[0][0]]["shw"].mean(0)
print("diode 9 Nov - 6 Nov, SHSWorks: " + " ".join(f"{z} {x:+.1f}" for z, x in zip(ZS, ds)))
res["diode_9nov_minus_6nov_shsworks"] = dict(zip(ZS, ds.tolist()))

fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
x = np.arange(len(ZO))
for i, (name, _) in enumerate(runs):
    o = sess[name]["own"]
    ax[0].errorbar(x + (i - 1) * 0.22, o.mean(0), yerr=o.std(0, ddof=1), fmt="o", capsize=3, label=name)
ax[0].set_xticks(x, ZO)
ax[0].axhline(0, color="k", lw=0.6)
ax[0].set_ylabel("nm RMS wavefront (own Noll fit of the SHS map)")
ax[0].set_title("(a) same DM command (Fizeau flat), three sessions\nbars = sd of the 3 A states within the run")
ax[0].legend(fontsize=8)
ax[0].grid(alpha=0.3)
x2 = np.arange(len(ZS))
for i, (name, _) in enumerate(runs):
    s = sess[name]["shw"]
    ax[1].errorbar(x2 + (i - 1) * 0.22, s.mean(0), yerr=s.std(0, ddof=1), fmt="o", capsize=3, label=name)
ax[1].set_xticks(x2, ZS)
ax[1].axhline(0, color="k", lw=0.6)
ax[1].set_ylabel("nm RMS wavefront (SHSWorks Zernikes, 2.6 mm disk)")
ax[1].set_title("(b) same states, SHSWorks coefficients")
ax[1].legend(fontsize=8)
ax[1].grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "check_20261111_shs_sessions.png", dpi=120)

(OUT / "check_20261111_shs_repeatability_results.json").write_text(json.dumps(res, indent=1, default=str))
print("\nwritten: check_20261111_shs_allan.png, check_20261111_shs_sessions.png, *_results.json")
