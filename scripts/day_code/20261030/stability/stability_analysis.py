"""30 Oct one-hour stability of the GC flat (scripts/flat_stability_shs.py run 20261030_132725_flat_stability):
field 43, SHSWorks Zernikes and Thor temperature vs time; drifts (linear fits) and scatter. Own analysis.
Usage (from relay_align/): python data/20261030/stability/stability_analysis.py"""
import json
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; RUN = H.parent / "20261030_132725_flat_stability"
S = [json.loads(l) for l in (RUN / "samples.jsonl").read_text().splitlines() if l.strip()]
t = np.array([s["t_unix"] for s in S]); t = (t - t[0]) / 60
f43 = np.array([s["field43_rms_nm"] for s in S])
Z = {k: np.array([s["zernike_nm"].get(k, np.nan) for s in S]) for k in ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")}
def tmean(s):
    v = [p["temp_c"] for p in s.get("thor", []) if p.get("connected") and p.get("temp_c") is not None]
    return np.mean(v) if v else np.nan
T = np.array([tmean(s) for s in S]); ok = np.isfinite(T)
out = {"n": len(S), "minutes": float(t[-1]), "field43_mean_nm": float(f43.mean()), "field43_std_nm": float(f43.std()),
       "thor_first_sample_min": float(t[ok][0]) if ok.any() else None, "T_range_C": [float(np.nanmin(T)), float(np.nanmax(T))] if ok.any() else None}
print(f"{len(S)} samples over {t[-1]:.1f} min; field 43 {f43.mean():.1f} +- {f43.std():.1f} nm (min {f43.min():.1f}, max {f43.max():.1f})")
for k, v in {"field43": f43, **Z}.items():
    p = np.polyfit(t, v, 1); r = v - np.polyval(p, t)
    out[k] = {"mean": float(v.mean()), "std": float(v.std()), "drift_nm_per_h": float(p[0] * 60), "resid_std": float(r.std())}
    print(f"  {k:7s} mean {v.mean():+7.1f}  std {v.std():5.1f}  drift {p[0]*60:+6.1f} nm/h  scatter about the line {r.std():5.1f} nm")
if ok.any():
    print(f"Thor: first reading at {t[ok][0]:.1f} min; T {np.nanmin(T):.2f}-{np.nanmax(T):.2f} C over {ok.sum()} samples")
    if ok.sum() > 10:
        out["Z4_vs_T_corr"] = float(np.corrcoef(Z["Z4"][ok], T[ok])[0, 1])
(H / "stability_analysis.json").write_text(json.dumps(out, indent=1))
fig, ax = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
ax[0].plot(t, f43, ".-", lw=.6, ms=3); ax[0].set_ylabel("field 43 [nm]"); ax[0].set_title("30 Oct 13:28-14:27, GC flat held, SHS every 30 s (SHSWorks values)", fontsize=9)
for k in ("Z4", "Z5", "Z6", "Z8", "Z11"):
    ax[1].plot(t, Z[k], ".-", lw=.6, ms=3, label=k)
ax[1].set_ylabel("nm (Noll, Zemax sign)"); ax[1].legend(fontsize=7, ncol=5)
ax[2].plot(t[ok], T[ok], "o-", ms=3, color="#c0392b"); ax[2].set_ylabel("Thor T, mean of ports [C]"); ax[2].set_xlabel("minutes from 13:28")
for a_ in ax: a_.grid(alpha=.3)
fig.tight_layout(); fig.savefig(H / "stability_20261030.png", dpi=100)
