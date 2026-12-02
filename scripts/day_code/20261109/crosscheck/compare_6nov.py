"""Cross-check 9 Nov vs 6 Nov (log 20261109 §2): the same A/B/A tests with the same source (laser diode 632 nm).
Reads the stored results only:
  SHS map RMS: data/20261106/shs_flat/shs_aba_174319.json vs data/20261109/shs_flat/shs_aba_140616.json
  Strehl at 632 nm: strehl_lambda.json of data/20261106/strehl/strehl_174601 and data/20261109/strehl/strehl_140935
  relative flux: 1 / exposure for a peak of 0.45-0.75 (GC, Alvium; wheel positions unchanged), SHS exposure for
  0.72-0.78 of full scale (113.9 ms on 6 Nov, log 20261106 §15; 275.0 ms on 9 Nov, shs_dark_tune_140307.out)
Output: compare_6nov.png / .out next to this script.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
lines = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)


aba = {d: json.loads((ROOT / f).read_text()) for d, f in
       (("6 Nov", "data/20261106/shs_flat/shs_aba_174319.json"), ("9 Nov", "data/20261109/shs_flat/shs_aba_140616.json"))}
st = {d: json.loads((ROOT / f).read_text()) for d, f in
      (("6 Nov", "data/20261106/strehl/strehl_174601/result.json"), ("9 Nov", "data/20261109/strehl/strehl_140935/result.json"))}
lam = {d: json.loads((ROOT / f).read_text()) for d, f in
       (("6 Nov", "data/20261106/strehl/strehl_174601/strehl_lambda.json"),
        ("9 Nov", "data/20261109/strehl/strehl_140935/strehl_lambda.json"))}


def sr632(d, cam):
    """Per state SR at 632 nm from strehl_lambda.json (structure searched, not assumed)."""
    j = lam[d]
    c = j["cams"][cam] if "cams" in j else j[cam]
    states = c["states"] if isinstance(c, dict) and "states" in c else c
    out = []
    for s in states:
        v = s.get("SR") or s.get("sr") or s
        key = next(k for k in v if str(k).startswith("0.632"))
        out.append((s.get("cmd"), float(v[key]) if not isinstance(v[key], dict) else float(v[key]["mean"])))
    return out


fig, ax = plt.subplots(1, 4, figsize=(18, 4.6))
cols = {"6 Nov": "tab:gray", "9 Nov": "tab:blue"}
# (a) SHS map RMS per state
for d, j in aba.items():
    ks = [s["k"] for s in j["states"]]; r = [s["rms_nm"] for s in j["states"]]
    ax[0].plot(ks, r, "o-", color=cols[d], label=d)
    for s in j["states"]:
        ax[0].annotate(s["cmd"], (s["k"], s["rms_nm"]), textcoords="offset points", xytext=(4, 4), fontsize=8)
    p(f"SHS {d}: A {np.mean([s['rms_nm'] for s in j['states'] if s['cmd'] == 'A']):.1f} nm, "
      f"B {np.mean([s['rms_nm'] for s in j['states'] if s['cmd'] == 'B']):.1f} nm")
ax[0].set_xlabel("state in time order (A = Fizeau flat, B = SHS flat)"); ax[0].set_ylabel("SHS map RMS [nm wavefront]")
ax[0].set_title("(a) SHS wavefront RMS, 6 maps per state", loc="left", fontsize=10); ax[0].legend(); ax[0].grid(alpha=.3)
# (b), (c) Strehl at 632 nm
for a_, cam, name in ((ax[1], "gc", "GC1350, output focus"), (ax[2], "alv", "Alvium, intermediate focus")):
    for d in ("6 Nov", "9 Nov"):
        v = sr632(d, cam)
        a_.plot(range(len(v)), [x[1] for x in v], "o-", color=cols[d], label=d)
        for k, (c, x) in enumerate(v):
            a_.annotate(c, (k, x), textcoords="offset points", xytext=(4, 4), fontsize=8)
        p(f"SR632 {cam} {d}: A {np.mean([x for c, x in v if c == 'A']):.3f}, B {np.mean([x for c, x in v if c == 'B']):.3f}")
    a_.set_xlabel("state in time order (A, B as in a)"); a_.set_ylabel("Strehl ratio at 632 nm (own model)")
    a_.set_title(f"({'b' if cam == 'gc' else 'c'}) {name}", loc="left", fontsize=10); a_.legend(); a_.grid(alpha=.3)
# (d) relative flux 9 Nov / 6 Nov
flux = {}
for cam in ("gc", "alv"):
    e = {d: np.mean([s["exposure_us"] / max(s["peak"], 1e-9) for s in st[d]["cams"][cam]["states"]]) for d in st}
    flux[cam] = e["6 Nov"] / e["9 Nov"]       # exposure per unit peak: lower = more light
flux["shs"] = 113.9 / 275.0
for k, v in flux.items():
    p(f"flux 9 Nov / 6 Nov, {k}: {v:.2f}")
names = {"alv": "Alvium\n(intermediate focus)", "gc": "GC1350\n(output focus)", "shs": "SHS\n(output)"}
order = ["alv", "gc", "shs"]
ax[3].bar(range(3), [flux[k] for k in order], color=["tab:green", "tab:red", "tab:red"])
for i, k in enumerate(order):
    ax[3].annotate(f"{flux[k]:.2f}", (i, flux[k]), textcoords="offset points", xytext=(0, 3), ha="center")
ax[3].axhline(1, color="k", lw=1, ls="--"); ax[3].set_xticks(range(3)); ax[3].set_xticklabels([names[k] for k in order])
ax[3].set_ylabel("light 9 Nov / light 6 Nov"); ax[3].set_ylim(0, 1.3); ax[3].grid(axis="y", alpha=.3)
ax[3].set_title("(d) light on each detector, 9 Nov / 6 Nov", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "compare_6nov.png", dpi=90)
(OUT / "compare_6nov.out").write_text("\n".join(lines) + "\n")
p("saved", OUT / "compare_6nov.png")
