"""Filter wheel: transmission of position 2 relative to position 1 (empty) on the SHS with the HeNe (Q-003 follow-up,
26 Nov 2026, log 20261126 §4).

On 18 Nov the GC1350 read every ND position 0.29 OD lower than lab_config.yaml relative to position 1 (log 20261118
§12); the user confirmed position 1 is empty (26 Nov). This test measures OD(2) - OD(1) with another camera (SHS raw
frames), at matched signal levels, alternating 1-2-1-2-1-2-1 to cancel the HeNe flux drift.

Method: SHS exposure t1 at position 1 tuned (shs_golden.tune) to a spot level of 0.60 of full scale; position 2 at
t2 = t1 * 10**0.92 (level 0.60 if OD 0.92, 0.31 if the table's 1.21 holds: both inside the linear range), plus one
block at t2 / 2 (linearity check). Darks (shutter closed, KSC101) at every exposure used, before and after. Per block
N raw frames (.big, saved); flux = sum of (frame - dark) over the pupil mask (pixels of the position-1 mean above 5 %
of its maximum, dilated); transmission T = (flux2 / t2) / (flux1 / t1), each position-2 block against the mean of
the two neighbouring position-1 blocks; OD = -log10 T. The exposure is restored and the wheel set back to 1 at the end.
usage: python wheel_ratio.py [N]  -> wheel_ratio.out / .json / .png and frames/ next to this script (bench)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as G  # noqa: E402
from relay_align.lab.fw102c import FW102C  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, read_frame  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
FR = OUT / "frames"; FR.mkdir(exist_ok=True)
L = []


def p(*a):
    t = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(t, flush=True); L.append(t)
    (OUT / "wheel_ratio.out").write_text("\n".join(L) + "\n", encoding="utf-8")


wc = cfg["devices"]["filter_wheel"]; fw = FW102C(wc["ftdi_serial"], wc["positions"]); fw.open()
s = ShsLink(timeout_s=60); s.connect(); s.use_items(list(PF))
g = G.load(source="HeNe")
shu0 = float(s.cam()["SHU"]); p("start: SHS exposure", shu0, "us; wheel", fw.move(1))
darks, blocks = {}, []


def dark(t, tag):
    s.set_cam("SHU", round(t))
    sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
    try:
        with sh.closed(0.5):
            s.grab()
            fs = [read_frame(s.grab_save(FR / f"dark_{tag}_{round(t)}_{k}.big")) for k in range(4)]
    finally:
        if not sh.is_open():
            sh.shutter_open()
        sh.close()
    d = np.mean(fs, axis=0); darks.setdefault(round(t), []).append(d); p(f"dark {tag} at {t:.0f} us: mean {d.mean():.1f}")


def block(pos, t, k):
    p("wheel ->", fw.move(pos), f"exposure {t:.0f} us"); s.set_cam("SHU", round(t)); s.grab(); time.sleep(0.3)
    fs = []
    for j in range(N):
        fs.append(read_frame(s.grab_save(FR / f"b{k:02d}_pos{pos}_{round(t)}_{j:02d}.big")))
    fs = np.array(fs); blocks.append({"k": k, "pos": pos, "t_us": t, "frames": fs, "time": time.time()})
    p(f"block {k}: pos {pos}, {N} frames, raw max {fs.max():.0f}, mean level {fs.mean():.1f}")


try:
    with DialogWatch():
        fw.move(1); s.set_cam("SHU", round(shu0))
        G.take_dark(s, cfg["devices"]["shutter"]["serial"])
        t1 = float(G.tune(s, g, target_frac=0.60, iters=8)); t2 = t1 * 10 ** 0.92
        p(f"t1 {t1:.0f} us (position 1, level 0.60), t2 {t2:.0f} us (position 2)")
        for t, tag in ((t1, "pre"), (t2, "pre"), (t2 / 2, "pre")):
            dark(t, tag)
        seq = [(1, t1), (2, t2), (1, t1), (2, t2), (1, t1), (2, t2 / 2), (1, t1), (2, t2), (1, t1)]
        for k, (pos, t) in enumerate(seq):
            block(pos, t, k)
        for t, tag in ((t1, "post"), (t2, "post"), (t2 / 2, "post")):
            dark(t, tag)
finally:
    try:
        fw.move(1); s.set_cam("SHU", round(shu0)); p("restored: wheel 1, exposure", shu0)
    finally:
        fw.close()

# analysis
D = {t: np.mean(v, axis=0) for t, v in darks.items()}
ref = np.mean([b["frames"].mean(0) - D[round(b["t_us"])] for b in blocks if b["pos"] == 1], axis=0)
from scipy import ndimage  # noqa: E402
mask = ndimage.binary_dilation(ndimage.uniform_filter(ref, 9) > 0.05 * ndimage.uniform_filter(ref, 9).max(), iterations=10)
for b in blocks:
    sub = b["frames"] - D[round(b["t_us"])]
    f = sub[:, mask].sum(1) / b["t_us"]; b["rate"] = f; b["rate_mean"] = f.mean(); b["rate_se"] = f.std(ddof=1) / np.sqrt(len(f))
    b["frac_sat"] = float((b["frames"] >= 0.97 * g["full_scale"]).mean())
    p(f"block {b['k']} pos {b['pos']} t {b['t_us']:.0f}: flux/us {b['rate_mean']:.1f} +- {b['rate_se']:.1f} "
      f"(frame sd {100 * f.std(ddof=1) / f.mean():.1f} %), saturated pixel fraction {b['frac_sat']:.2e}")
res = []
for i, b in enumerate(blocks):
    if b["pos"] == 2:
        a, c = blocks[i - 1], blocks[i + 1]; r1 = (a["rate_mean"] + c["rate_mean"]) / 2
        e1 = np.hypot(a["rate_se"], c["rate_se"]) / 2; T = b["rate_mean"] / r1
        eT = T * np.hypot(b["rate_se"] / b["rate_mean"], e1 / r1)
        res.append({"block": b["k"], "t_us": b["t_us"], "T": T, "T_se": eT, "OD": -np.log10(T), "OD_se": eT / T / np.log(10),
                    "neighbours_differ_pct": 100 * (c["rate_mean"] / a["rate_mean"] - 1)})
        p(f"position 2 block {b['k']} (t {b['t_us']:.0f} us): T {T:.4f} +- {eT:.4f}, OD {-np.log10(T):.3f} +- "
          f"{eT / T / np.log(10):.3f}; position-1 neighbours differ by {res[-1]['neighbours_differ_pct']:+.1f} %")
full = [r for r in res if abs(r["t_us"] - t2) < 1]
od = np.array([r["OD"] for r in full]); p(f"OD(2) - OD(1) at t2: {od.mean():.3f}, sd {od.std(ddof=1):.3f}, "
                                          f"SE {od.std(ddof=1) / np.sqrt(len(od)):.3f} (N {len(od)}); table {wc['od'].get(2)}")
(OUT / "wheel_ratio.json").write_text(json.dumps({"t1_us": t1, "t2_us": t2, "N": N, "results": res,
    "blocks": [{k: v for k, v in b.items() if k not in ("frames", "rate")} | {"rate": b["rate"].tolist()} for b in blocks]},
    indent=1, default=float))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
t0 = blocks[0]["time"]
for b in blocks:
    col = "tab:blue" if b["pos"] == 1 else ("tab:red" if abs(b["t_us"] - t2) < 1 else "tab:orange")
    x = (b["time"] - t0) / 60 + np.arange(len(b["rate"])) * 0.02
    y = b["rate"] * (1 if b["pos"] == 1 else 10 ** wc["od"][2])
    ax[0].plot(x, y, "o", ms=3, color=col)
ax[0].set_xlabel("minutes"); ax[0].set_ylabel("SHS flux per µs (position 2 multiplied by 10^1.21)")
ax[0].set_title("26 Nov 2026, HeNe (new tube), SHS raw frames: blue = wheel 1 (empty),\nred = wheel 2 at t2, orange = wheel 2 at t2/2;"
                " equal if the table OD 1.21 holds", fontsize=9)
ax[1].errorbar([r["block"] for r in res], [r["OD"] for r in res], yerr=[r["OD_se"] for r in res], fmt="o", color="tab:red", capsize=3)
ax[1].axhline(wc["od"][2], color="k", ls="--", label=f"lab_config.yaml (4 Nov, Alvium): {wc['od'][2]}")
ax[1].axhline(wc["od"][2] - 0.29, color="grey", ls=":", label="table - 0.29 (GC1350, 18 Nov)")
ax[1].set_xlabel("block number"); ax[1].set_ylabel("OD(position 2) - OD(position 1)"); ax[1].legend(fontsize=8)
ax[1].set_title("26 Nov 2026, HeNe, SHS: optical density of wheel position 2 relative to position 1", fontsize=9)
fig.tight_layout(); fig.savefig(OUT / "wheel_ratio.png", dpi=100)
