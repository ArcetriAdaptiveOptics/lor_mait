"""First stage-scale estimate of the MTS50 (GC1350 stage) against the IDS3010, 30-49.95 mm (log 20261110 §2).
Reads the step lines of stage_cal_steps_185034.out (the run ended at the 590 s timeout on its last step, before the CSV;
every step was logged as it happened). Each step: channel 1 zeroed, stage moved 1 mm, IDS step vs encoder step.
Output: steps_analysis.png / .out next to this script.
"""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(__file__).resolve().parent
pat = re.compile(r"^\S+\s+\d+\s+([\d.]+) ->\s+([\d.]+)\s+encoder step\s+([+-][\d.]+) um\s+IDS step\s+([+-][\d.]+) um.*"
                 r"\(std (\d+) nm, attempt (\d+)\) \[(\d+), (\d+)")
rows = [tuple(float(g) for g in m.groups()) for m in map(pat.match, (OUT / "stage_cal_steps_185034.out").read_text().splitlines()) if m]
a, b, de, di, sd, att, code, con = map(np.array, zip(*rows))
r = di / de; fwd = b > a; mid = (a + b) / 2
lines = []


def p(*x):
    s = " ".join(str(y) for y in x); print(s); lines.append(s)


p(f"steps measured: {r.size} ({fwd.sum()} going out, {(~fwd).sum()} coming back); skipped: 46-49.95 mm going out and 49.95->49 back")
for name, m in (("all", np.ones_like(r, bool)), ("going out", fwd), ("coming back", ~fwd)):
    p(f"{name:12s}: IDS/encoder mean {r[m].mean():.5f}, sd {r[m].std(ddof=1):.5f}, sem {r[m].std(ddof=1) / np.sqrt(m.sum()):.5f}, "
      f"range {r[m].min():.4f}-{r[m].max():.4f}  (N {m.sum()})")
first = att == 1
p(f"first attempt only: mean {r[first].mean():.5f} (N {first.sum()}); retried steps: mean {r[~first].mean():.5f} (N {(~first).sum()})")
# same 1 mm interval measured going out and coming back: difference = measurement error (the stage interval is the same)
pairs = []
for x in np.unique(np.minimum(a, b)):
    f = fwd & (np.minimum(a, b) == x); g = ~fwd & (np.minimum(a, b) == x)
    if f.any() and g.any():
        pairs.append((x, r[f][0], r[g][0]))
pairs = np.array(pairs)
dd = pairs[:, 1] - pairs[:, 2]
p(f"intervals measured both ways: {len(pairs)}; out - back ratio difference sd {dd.std(ddof=1):.5f} "
  f"-> single-step error ~{dd.std(ddof=1) / np.sqrt(2):.5f} (about {dd.std(ddof=1) / np.sqrt(2) * 1e3:.1f} um per mm)")
p(f"correlation out vs back over the intervals: {np.corrcoef(pairs[:, 1], pairs[:, 2])[0, 1]:+.2f}")
p(f"best-signal steps (IDS std < 20 nm): ratios {np.round(r[sd < 20], 4).tolist()}, mean {r[sd < 20].mean():.5f}")

fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
ax[0].plot(mid[fwd], (r[fwd] - 1) * 100, "o-", label="going out (30 -> 46 mm)")
ax[0].plot(mid[~fwd], (r[~fwd] - 1) * 100, "s--", label="coming back (49 -> 31 mm)")
ax[0].scatter(mid[~first], (r[~first] - 1) * 100, s=120, facecolors="none", edgecolors="k", label="step repeated after a signal loss")
ax[0].axhline(0, color="k", lw=1); ax[0].axhline((r.mean() - 1) * 100, color="tab:red", ls=":", label=f"mean of all steps {(r.mean() - 1) * 100:+.2f} %")
ax[0].set_xlabel("stage position, centre of the 1 mm step [mm]"); ax[0].set_ylabel("(interferometer step / encoder step - 1) [%]")
ax[0].set_title("(a) each 1 mm step: interferometer against stage encoder", loc="left", fontsize=10); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
ax[1].scatter(con / 10, (r - 1) * 100, c=np.where(fwd, "tab:blue", "tab:orange"))
ax[1].set_xlabel("fringe contrast at the end of the step [%]"); ax[1].set_ylabel("(interferometer / encoder - 1) [%]")
ax[1].set_title("(b) step error against signal quality (blue out, orange back)", loc="left", fontsize=10); ax[1].grid(alpha=.3)
fig.tight_layout(); fig.savefig(OUT / "steps_analysis.png", dpi=90)
(OUT / "steps_analysis.out").write_text("\n".join(lines) + "\n")
