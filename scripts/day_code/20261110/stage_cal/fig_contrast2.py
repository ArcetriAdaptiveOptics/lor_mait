"""Figure for log 20261110 §1: IDS3010 channel 1 contrast and signal level along the MTS50 travel, before (18:15) and
after (18:23) the user's change at the bench. Reads stage_cal_contrast_181550.csv / _182316.csv + _184236.csv -> fig_contrast2.png"""
import csv
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parent
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for f, lab, col in (("stage_cal_contrast_181550.csv", "18:15, before the change", "tab:gray"),
                    ("stage_cal_contrast_182316.csv", "18:23, after the change", "tab:blue"),
                    ("stage_cal_contrast_184236.csv", "18:42, aligned at 25 mm", "tab:red")):
    c = list(csv.DictReader(open(OUT / f)))
    x = [float(r["stage_mm"]) for r in c]
    for a_, key in ((ax[0], "contrast_permille"), (ax[1], "baseline")):
        y = [float(r[key]) / 10 for r in c]
        a_.plot(x[:10], y[:10], "o-", color=col, label=lab + ", going out")
        a_.plot(x[9:], y[9:], "s--", color=col, alpha=.6, label=lab + ", coming back")
ax[0].set_ylabel("fringe contrast [%], mean of 5 readings"); ax[1].set_ylabel("signal level [% of full scale], mean of 5")
ax[0].set_title("(a) fringe contrast along the travel", loc="left", fontsize=10)
ax[1].set_title("(b) returned light along the travel (95-100 % = saturated)", loc="left", fontsize=10)
for a_ in ax:
    a_.set_xlabel("stage position (encoder) [mm]"); a_.grid(alpha=.3); a_.set_ylim(0, 100)
ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(OUT / "fig_contrast2.png", dpi=90); print("saved")
