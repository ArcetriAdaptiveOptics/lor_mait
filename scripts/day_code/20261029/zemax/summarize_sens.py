"""Summary of the 29 Oct sensitivity matrices (sens_now_<TAG>.npz from sens_now.py): writes sens_now.npz / sens_now.json
(primary = TAG d192, the 19.2 mm stop) and prints the markdown tables used in README_sens.md (sens_tables.md).
Only re-formats OpticStudio output (scaling to nm per 0.1 mm / per 1 mrad is a unit change).
usage (from relay_align/): python data/20261029/zemax/summarize_sens.py
"""
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]
PRIMARY = "d192"
md = []


def load(tag):
    d = np.load(OUT / f"sens_now_{tag}.npz")
    nom = dict(zip(d["nominal_names"], d["nominal_values"]))
    return d, nom


def scale(dofs):
    return np.array([1e-3 if x.split(".")[-1].startswith("r") else 0.1 for x in dofs])


for tag in ("d192", "fn1689"):
    if not (OUT / f"sens_now_{tag}.npz").exists():
        continue
    d, nom = load(tag)
    J, names, dofs = d["J"], list(d["names"]), list(d["dofs"])
    if tag == PRIMARY:
        nominal = np.array([nom[n] for n in names])
        np.savez(OUT / "sens_now.npz", J=J, names=np.array(names), dofs=d["dofs"], nominal=nominal,
                 steps=d["steps"])
        src = json.load(open(OUT / f"sens_now_{tag}.json"))
        src["source"] = f"sens_now_{tag}.npz"
        json.dump(src, open(OUT / "sens_now.json", "w"), indent=1)
    md.append(f"\n### {tag}: nominal (OpticStudio)\n\n| term | trapped [nm] | final [nm] |\n|---|---:|---:|")
    for j in list(range(4, 12)) + ["rms_nm"]:
        k = f"Z{j}" if isinstance(j, int) else j
        md.append(f"| {k} | {nom['LO.trapped.' + k]:.2f} | {nom['LO.final.' + k]:.2f} |")
    # linearity
    md.append(f"\n### {tag}: linearity (central difference, step h vs 2h)\n\n| DoF | max relative difference | row |\n|---|---:|---|")
    for k, dd in enumerate(d["lin_dofs"]):
        a, b = J[:, dofs.index(dd)], d["J_lin_2x"][:, k]
        m = np.abs(a) > 1e-3 * np.abs(a).max()
        rel = np.where(m, np.abs(b - a) / np.where(m, np.abs(a), 1), 0)
        md.append(f"| {dd} | {rel.max():.1e} | {names[int(np.argmax(rel))]} |")
    # largest sensitivities
    S = J * scale(dofs)[None, :]
    for plane in ("final", "trapped"):
        md.append(f"\n### {tag}: largest sensitivities, {plane} plane (nm per 0.1 mm or per 1 mrad; |value| >= 1 nm, "
                  f"top 6 per term)\n\n| term | DoF: sensitivity |\n|---|---|")
        for z in (5, 6, 7, 8):
            row = S[names.index(f"LO.{plane}.Z{z}")]
            order = [i for i in np.argsort(-np.abs(row)) if abs(row[i]) >= 1.0][:6]
            md.append(f"| Z{z} | " + ", ".join(f"{dofs[i]} {row[i]:+.1f}" for i in order) + " |")
    # full scaled matrix for the Zernike rows
    md.append(f"\n### {tag}: full Z5-Z8 rows (nm per 0.1 mm / per 1 mrad)\n")
    md.append("| DoF | " + " | ".join(f"{p[0].upper()} Z{z}" for p in ("trapped", "final") for z in (5, 6, 7, 8)) + " |")
    md.append("|---|" + "---:|" * 8)
    for i, dd in enumerate(dofs):
        md.append(f"| {dd} | " + " | ".join(f"{S[names.index(f'LO.{p}.Z{z}'), i]:+.2f}"
                                             for p in ("trapped", "final") for z in (5, 6, 7, 8)) + " |")

# ratio of the two apertures and comparison with the old v1 matrix (common LO rows / DoF)
if (OUT / "sens_now_fn1689.npz").exists():
    a, _ = load("d192"); b, _ = load("fn1689")
    md.append("\n### ratio fn1689 / d192 of the main entries (|d192| > 5 nm per step)\n\n| row | DoF | ratio |\n|---|---|---:|")
    Sa = a["J"] * scale(list(a["dofs"]))[None, :]
    for r in ("LO.final.Z4", "LO.final.Z6", "LO.final.Z7", "LO.trapped.Z5"):
        i = list(a["names"]).index(r)
        for k in np.argsort(-np.abs(Sa[i]))[:2]:
            md.append(f"| {r} | {a['dofs'][k]} | {b['J'][i, k] / a['J'][i, k]:.3f} |")
old = np.load(ROOT / "out" / "dsm_las_v1_align.npz")
a, _ = load(PRIMARY)
on, od = list(old["names"]), list(old["dofs"])
md.append("\n### old v1 align matrix (12 Oct) vs now (d192), Z rows, nm per 0.1 mm / per 1 mrad\n\n"
          "| row | DoF | v1 | now |\n|---|---|---:|---:|")
S = a["J"] * scale(list(a["dofs"]))[None, :]
So = old["J"] * scale(od)[None, :]
for r in ("LO.trapped.Z5", "LO.trapped.Z6", "LO.final.Z4", "LO.final.Z5", "LO.final.Z6", "LO.final.Z7", "LO.final.Z8"):
    i, io = list(a["names"]).index(r), on.index(r)
    for k in np.argsort(-np.abs(S[i]))[:3]:
        dd = a["dofs"][k]
        md.append(f"| {r} | {dd} | {So[io, od.index(dd)]:+.1f} | {S[i, k]:+.1f} |")
(OUT / "sens_tables.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
