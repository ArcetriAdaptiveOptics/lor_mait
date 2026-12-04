# -*- coding: utf-8 -*-
"""Bridge between the Zemax sensitivity matrix and the lab: knobs and observables.

A knob STEP (one micrometer division or 1/32 of a turn) is the unit the student
uses; this module expresses the model matrix in those units.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from lor_mait.paths import resolve

__author__ = "lor_mait contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"


class LabModel:
    def __init__(self, cfg: dict, root: Path):
        self.cfg = cfg
        d = np.load(resolve(cfg["model"]["matrix"]))
        self.J, self.names, self.dofs = d["J"], list(d["names"]), list(d["dofs"])
        self.nominal = json.load(open(resolve(cfg["model"]["nominal"])))
        self.knobs = cfg["knobs"]
        self.obs = cfg["observables"]

    def knob_column(self, knob: str) -> np.ndarray:
        """Model response of ALL model observables to one knob step."""
        k = self.knobs[knob]
        return self.J[:, self.dofs.index(k["dof"])] * k["step"]

    def predicted(self, targets: list[str], knobs: list[str]) -> np.ndarray:
        """Expected lab-observable change per knob step (rows: targets)."""
        out = np.zeros((len(targets), len(knobs)))
        for j, kn in enumerate(knobs):
            col = self.knob_column(kn)
            ref = self.knobs[kn]["dof"].startswith("fiber_REF")
            for i, t in enumerate(targets):
                o = self.obs[t]
                name = o["model"].replace("LO.", "REF.", 1) if ref else o["model"]
                out[i, j] = o["scale"] * col[self.names.index(name)]
        return out

    def tolerance(self, target: str) -> float:
        return self.obs[target]["tol"]

    def noise(self, target: str) -> float:
        return self.obs[target]["noise"]

    def max_steps(self, knob: str) -> int:
        lp = self.cfg["loop"]
        return lp["max_steps_tilt"] if self.knobs[knob]["unit"] == "step" else lp["max_steps_micrometer"]

    def poke_size(self, knob: str, targets: list[str]) -> int:
        """Smallest poke whose largest effect is ~poke_target_snr times the noise."""
        col = self.predicted(targets, [knob])[:, 0]
        snr = np.abs(col) / np.array([self.noise(t) for t in targets])
        best = snr.max()
        if best <= 0:
            return 1
        n = int(np.ceil(self.cfg["loop"]["poke_target_snr"] / best))
        return int(np.clip(n, 1, self.max_steps(knob) // 3))


def load_yaml(path: Path) -> dict:
    import yaml
    return yaml.safe_load(open(resolve(path), encoding="utf-8"))   # resolve: old lab/ bench/ out/ paths too
