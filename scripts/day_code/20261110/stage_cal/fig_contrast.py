"""Figure for log 20261110 §1: IDS3010 channel 1 at rest (noise run) and its signal contrast along the MTS50 travel.
Reads stage_cal_noise_181426.csv and stage_cal_contrast_181550.csv; writes fig_contrast.png."""
import csv
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parent
rd = lambda f: list(csv.DictReader(open(OUT / f)))
n = rd("stage_cal_noise_181426.csv"); c = rd("stage_cal_contrast_181550.csv")
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
ax[0].plot([float(r["t_s"]) for r in n], [float(r["ids_um"]) * 1e3 for r in n], ".-")
ax[0].set_xlabel("time [s]"); ax[0].set_ylabel("interferometer reading [nm]")
ax[0].set_title("(a) stage at rest (0 mm): reading over 20 s", loc="left", fontsize=10); ax[0].grid(alpha=.3)
x = [float(r["stage_mm"]) for r in c]; y = [float(r["contrast_permille"]) / 10 for r in c]
ax[1].plot(x[:10], y[:10], "o-", label="going out 0 -> 50 mm"); ax[1].plot(x[9:], y[9:], "s--", label="coming back 50 -> 0 mm")
ax[1].set_xlabel("stage position (encoder) [mm]"); ax[1].set_ylabel("signal contrast [%], mean of 5 readings")
ax[1].set_title("(b) interferometer signal contrast along the travel", loc="left", fontsize=10)
ax[1].legend(); ax[1].grid(alpha=.3); ax[1].set_ylim(0, 35)
fig.tight_layout(); fig.savefig(OUT / "fig_contrast.png", dpi=90); print("saved")
