# -*- coding: utf-8 -*-
"""Monte Carlo of the alignment loop on the linear model (offline).

usage: python scripts/run_mc.py bench.yaml out/prefix N [seed] [turn_fraction] [profile] [max_iter]

profile: placement_sigma (default, after coarse alignment) or placement_sigma_ruler

The same machinery runs on Zemax through the worker (see mc_zemax_job.py).
"""

import json
import sys

import numpy as np
import yaml

from relay_align.montecarlo import (LinearBench, LoopSpec, draw_errors, run_loop,
                                    target_rows)
from relay_align.sensitivity import resolution

ZS = range(4, 12)


def setup(bench_file, prefix, turn_fraction=None, alignment="alignment"):
    bench = yaml.safe_load(open(bench_file, encoding="utf-8"))
    if turn_fraction:
        for m in bench["mounts"].values():
            if "pitch_mm" in m:
                m["turn_fraction"] = float(turn_fraction)
    d = np.load(prefix + ".npz")
    J, names, dofs = d["J"], list(d["names"]), list(d["dofs"])
    nominal = json.load(open(prefix + ".nominal.json"))
    NOMINAL.clear()
    NOMINAL.update(nominal)
    al = bench[alignment]
    comp, targ = al["compensators"], al["targets"]
    res = np.array([resolution(c.split(".")[1], bench["elements"][c.split(".")[0]],
                               bench["mounts"]) for c in comp])
    nz = al["noise"]
    noise = np.array([nz.get("overrides", {}).get(t) or
                      (nz["Z"] if ".Z" in t else nz["um"] if t.endswith("_um") else nz["mm"])
                      for t in targ])
    tz = al["tolerance"]
    tol = np.array([tz.get("overrides", {}).get(t) or
                    (tz["Z"] if ".Z" in t else tz["um"] if t.endswith("_um") else tz["mm"])
                    for t in targ])
    spec = LoopSpec(comp, targ, res, noise, tol, al.get("gain", 0.7), al["max_iter"])
    J_sub = target_rows(J, names, targ)[:, [dofs.index(c) for c in comp]]
    return bench, J, names, dofs, nominal, spec, J_sub


def sigma_fn(bench, profile="placement_sigma"):
    ps = bench[profile]

    def sigma(dof):
        el, d = dof.split(".")
        group = "fiber" if el.startswith("fiber") else "OAP" if el.startswith("OAP") else el
        return ps.get(group, {}).get(d, 0.0)
    return sigma


NOMINAL = {}


def wfe(y, ch, plane):
    """RMS of Z4-Z11; Z4 relative to nominal (the SHS lens sets the focus reference)."""
    z4 = y[f"{ch}.{plane}.Z4"] - NOMINAL.get(f"{ch}.{plane}.Z4", 0.0)
    return float(np.sqrt(z4 ** 2 + sum(y[f"{ch}.{plane}.Z{j}"] ** 2 for j in ZS if j != 4)))


def summarize(trials, label):
    rows = []
    for t in trials:
        y0, y1 = t.history[0], t.history[-1]
        rows.append([wfe(y0, "LO", "final"), wfe(y1, "LO", "final"),
                     wfe(y1, "REF", "final"), t.iterations,
                     np.hypot(y1["LO.HOLE.fx_mm"], y1["LO.HOLE.fy_mm"]),
                     np.hypot(y1["REF.trapped.x_um"] - y1["LO.trapped.x_um"],
                              y1["REF.trapped.y_um"] - y1["LO.trapped.y_um"])])
    a = np.array(rows)
    pct = lambda c: np.percentile(a[:, c], [50, 95])
    print(f"== {label}: {len(a)} trials")
    print(f"LO WFE Z4-Z11 before  [nm] median/95%: {pct(0)}")
    print(f"LO WFE Z4-Z11 after   [nm] median/95%: {pct(1)}")
    print(f"REF WFE after (incl. 460 nm design astig): {pct(2)}")
    print(f"iterations median/95%: {pct(3)}  max {a[:, 3].max():.0f}")
    print(f"hole shadow offset [mm] median/95%: {pct(4)}")
    print(f"REF-LO spot offset at trapped focus [um] median/95%: {pct(5)}")
    print(f"converged within tolerance: {np.mean([t.converged for t in trials]):.1%}")
    return a


def main(bench_file, prefix, n, seed=1, turn_fraction=None, profile="placement_sigma",
         max_iter=None, alignment="alignment"):
    bench, J, names, dofs, nominal, spec, J_sub = setup(bench_file, prefix, turn_fraction,
                                                        alignment)
    if max_iter:
        spec.max_iter = int(max_iter)
    rng = np.random.default_rng(int(seed))
    lb = LinearBench(J, names, dofs, nominal)
    sig = sigma_fn(bench, profile)
    trials = []
    for _ in range(int(n)):
        err = draw_errors(dofs, sig, rng)
        lb.set_errors(err)
        trials.append(run_loop(spec, J_sub, nominal, lb.apply, lb.measure, rng, err))
    tf = turn_fraction or 16
    tag = f"t{tf}" + ("" if profile == "placement_sigma" else "_" + profile.split("_")[-1])
    tag += "" if alignment == "alignment" else "_" + alignment.split("_")[-1]
    a = summarize(trials, f"linear model, tilt step 1/{tf} turn, {profile}, {alignment}")
    np.save(f"{prefix}.mc_linear_{tag}.npy", a)


if __name__ == "__main__":
    main(*sys.argv[1:9])
