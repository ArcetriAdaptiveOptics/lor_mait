"""Do the frame-to-frame Zernike changes follow the flux? (5 Nov 2026, own analysis)
Frames 114548_gain1 and _gain10 (12 each); Zernikes from offline scan D, case D_in60_thr450 (golden candidate, fixed
threshold); flux = median spot peak (spot_peaks). Linear fit Z = a + b * (peak/median - 1): slope b [nm per 100 %],
its standard error, and the scatter left after removing the fit. Output flux_corr.out."""
import json, sys
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent; sys.path.insert(0, str(OUT.parents[2]))
from relay_align.lab.shs_robust import read_frame, spot_peaks
d = json.loads(sorted(OUT.glob("offline_cases_D_*.json"))[-1].read_text())
ZK = ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11"); out = []
for fol in ("frames/114548_gain1", "frames/114548_gain10"):
    rows = {r["file"]: r for r in d["cases"]["D_in60_thr450"]["rows"] if r["folder"] == fol and r["rep"] == 0}
    dk = np.load(OUT / fol / "dark_mean.npy")
    pk = np.array([np.median(spot_peaks(read_frame(OUT / fol / f), dk, (6.53, 5.156), 2.6, 0.6, 100)) for f in sorted(rows)])
    Z = np.array([[rows[f]["noll"][z] for z in ZK] for f in sorted(rows)])
    x = pk / np.median(pk) - 1
    A = np.vstack([np.ones_like(x), x]).T
    out.append(f"{fol}: median spot peak {np.median(pk):.0f} ADU, range {pk.min():.0f}-{pk.max():.0f} (sd {x.std(ddof=1)*100:.1f} %)")
    for j, z in enumerate(ZK):
        c, res, *_ = np.linalg.lstsq(A, Z[:, j], rcond=None)
        r = Z[:, j] - A @ c; s2 = r.var(ddof=2); cov = s2 * np.linalg.inv(A.T @ A)
        out.append(f"   {z}: slope {c[1]:+7.1f} +- {np.sqrt(cov[1,1]):5.1f} nm per 100 %   sd {Z[:, j].std(ddof=1):5.1f} -> {r.std(ddof=2):5.1f} nm   r {np.corrcoef(x, Z[:, j])[0,1]:+.2f}")
print("\n".join(out)); (OUT / "flux_corr.out").write_text("\n".join(out) + "\n")
