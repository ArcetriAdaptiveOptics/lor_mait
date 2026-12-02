"""Figure for log 20261111 section 4: F from each best-focus estimator, runs 2 and 3 (from p2_v2_estimators.out), and the
interferometer contrast along the stage travel today (stage_cal/stage_cal_contrast_160415.csv). Output p2_summary.png."""
import csv, re
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent
NAME = {"r2": "spot size", "S": "sharpness"}
def read(run):
    out = []
    for l in (HERE / run / "p2_v2_estimators.out").read_text().splitlines():
        m = re.match(r"(r2|S) (.+?)\s+\| ([\d.]+) \+- ([\d.]+), .*\|", l)
        if m: out.append((f"{NAME[m[1]]}, {m[2].replace('run 5-point', '5 points (run)')}", float(m[3]), float(m[4])))
    return out
fig, ax = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [1.7, 1]})
a, b = read("run_144145"), read("run_152134"); y = range(len(b))
ax[0].errorbar([q[1] for q in a], [i + 0.15 for i in y], xerr=[q[2] for q in a], fmt="s", color="tab:gray", label="run 2 (scans off-centre)")
ax[0].errorbar([q[1] for q in b], [i - 0.15 for i in y], xerr=[q[2] for q in b], fmt="o", color="tab:blue", label="run 3 (scans centred)")
ax[0].set_yticks(list(y)); ax[0].set_yticklabels([q[0] for q in b], fontsize=8); ax[0].invert_yaxis()
ax[0].axvline(16.89, color="tab:green", ls="--", label="model F/16.89"); ax[0].axvline(17.2, color="tab:purple", ls="--", label="cone-size value F/17.2")
ax[0].set_xlim(16.7, 17.6); ax[0].set_xlabel("F-number from the defocus rate (bars: statistical error, 16 DM states; one run 2 point off scale)"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
ax[0].set_title("(a) the same data, ten ways of extracting the best focus", loc="left", fontsize=10)
r = list(csv.DictReader(open(HERE.parent / "stage_cal" / "stage_cal_contrast_160415.csv")))
ax[1].plot([float(q["stage_mm"]) for q in r], [float(q["contrast_permille"]) / 10 for q in r], "o")
ax[1].set_xlabel("stage position [mm]"); ax[1].set_ylabel("interferometer signal contrast [%]"); ax[1].grid(alpha=.3)
ax[1].set_title("(b) laser interferometer signal along the stage travel, 16:04", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(HERE / "p2_summary.png", dpi=90)
