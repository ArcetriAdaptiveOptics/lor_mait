# -*- coding: utf-8 -*-
"""Builds a guided session (config + guide + model + instruments or simulator)."""

from __future__ import annotations

from pathlib import Path

from lor_mait.las.devices import make_devices
from lor_mait.las.labmodel import LabModel, load_yaml
from lor_mait.las.procedure import Lab
from lor_mait.las.simbench import SimBench

__author__ = "lor_mait contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"

from lor_mait.paths import ROOT, resolve


def placement_sigma(cfg: dict) -> dict[str, float]:
    sim = cfg["simulation"]
    bench = load_yaml(resolve(sim["bench"]))
    ps = bench[sim["placement"]]
    out = {}
    for el, spec in bench["elements"].items():
        group = "fiber" if el.startswith("fiber") else "OAP" if el.startswith("OAP") else el
        for d in spec["dofs"]:
            out[f"{el}.{d}"] = ps.get(group, {}).get(d, 0.0)
    return out


def build(config: Path, guide: Path, simulate: bool, seed: int | None = None):
    cfg, steps = load_yaml(config), load_yaml(guide)["steps"]
    skip = set(cfg.get("skip_steps") or [])           # hardware not on this bench
    steps = [s for s in steps if s["id"] not in skip]
    lm = LabModel(cfg, ROOT)
    bench = None
    if simulate:
        bench = SimBench(lm, placement_sigma(cfg), cfg["simulation"]["seed"] if seed is None else seed)
    lab = Lab(cfg, ROOT, lm, make_devices(cfg, bench), bench)
    lab.log("session_start", simulate=simulate, config=str(config), guide=str(guide))
    return lab, steps
