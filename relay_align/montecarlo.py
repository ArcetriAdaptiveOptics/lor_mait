# -*- coding: utf-8 -*-
"""Monte Carlo of the closed-loop alignment procedure.

The loop only knows the sensitivity matrix J (as on the real bench); the
"bench" it acts on is either the linear model itself or the Zemax model.
Each iteration: measure (with noise) -> truncated-SVD solve -> round to the
mount resolution -> apply. Backend-agnostic: the bench is two callables.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Sequence

import numpy as np

from relay_align.sensitivity import solve

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"


@dataclass
class LoopSpec:
    compensators: list[str]          # "element.dof"
    targets: list[str]               # observable names driven to nominal
    resolution: np.ndarray           # per compensator
    noise: np.ndarray                # per target, 1-sigma measurement noise
    tolerance: np.ndarray | None = None   # per target: stop when all |r| < tol
    gain: float = 0.7
    max_iter: int = 8


@dataclass
class TrialResult:
    errors: dict[str, float]
    history: list[dict[str, float]] = field(default_factory=list)
    moves: list[np.ndarray] = field(default_factory=list)
    iterations: int = 0
    converged: bool = False


def target_value(y: dict[str, float], t: str) -> float:
    """Observable value; "a - b" targets are differences (relative alignment)."""
    if " - " in t:
        a, b = t.split(" - ")
        return y[a] - y[b]
    return y[t]


def target_rows(J: np.ndarray, names: list[str], targets: Sequence[str]) -> np.ndarray:
    rows = []
    for t in targets:
        if " - " in t:
            a, b = t.split(" - ")
            rows.append(J[names.index(a)] - J[names.index(b)])
        else:
            rows.append(J[names.index(t)])
    return np.array(rows)


def draw_errors(dofs: Sequence[str], sigma: Callable[[str], float],
                rng: np.random.Generator) -> dict[str, float]:
    """Gaussian placement errors for every DoF."""
    return {d: float(rng.normal(0.0, sigma(d))) for d in dofs}


def run_loop(spec: LoopSpec, J_sub: np.ndarray, nominal: dict[str, float],
             apply: Callable[[dict[str, float]], None],
             measure: Callable[[], dict[str, float]],
             rng: np.random.Generator, errors: dict[str, float]) -> TrialResult:
    """Runs the alignment loop on a bench already perturbed by `errors`.

    `apply` receives absolute compensator offsets (added on top of errors by
    the caller's bench); `measure` returns all observables.
    """
    res = TrialResult(errors=errors)
    x = np.zeros(len(spec.compensators))
    y = measure()
    res.history.append(y)
    for it in range(spec.max_iter):
        noisy = np.array([target_value(y, t) for t in spec.targets]) + rng.normal(0, spec.noise)
        r = noisy - np.array([target_value(nominal, t) for t in spec.targets])
        if spec.tolerance is not None and np.all(np.abs(r) < spec.tolerance):
            res.converged = True
            break
        if spec.tolerance is not None:          # deadband: leave in-tolerance targets alone
            r = np.where(np.abs(r) < spec.tolerance, 0.0, r)
        dx = spec.gain * solve(J_sub, r, spec.resolution, spec.noise)
        steps = np.round(dx / spec.resolution)
        if not np.any(steps):
            break
        x = x + steps * spec.resolution
        apply(dict(zip(spec.compensators, x)))
        y = measure()
        res.history.append(y)
        res.moves.append(steps)
        res.iterations = it + 1
    return res


class LinearBench:
    """Linear stand-in for the bench: y = nominal + J (errors + compensators)."""

    def __init__(self, J: np.ndarray, names: list[str], dofs: list[str],
                 nominal: dict[str, float]):
        self.J, self.names, self.dofs, self.nominal = J, names, dofs, nominal
        self.err = np.zeros(len(dofs))
        self.comp = np.zeros(len(dofs))

    def set_errors(self, errors: dict[str, float]) -> None:
        self.err = np.array([errors.get(d, 0.0) for d in self.dofs])
        self.comp = np.zeros(len(self.dofs))

    def apply(self, comp: dict[str, float]) -> None:
        self.comp = np.array([comp.get(d, 0.0) for d in self.dofs])

    def measure(self) -> dict[str, float]:
        y = self.J @ (self.err + self.comp)
        return {n: self.nominal[n] + v for n, v in zip(self.names, y)}
