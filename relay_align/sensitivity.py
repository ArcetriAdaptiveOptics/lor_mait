# -*- coding: utf-8 -*-
"""Sensitivity (Jacobian) estimation and conditioning analysis.

The linear algebra here is backend-agnostic: `jacobian` only needs a callable
returning a dict of observables, so it is tested without Zemax.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-10"

Dof = tuple[str, str]  # (element, dof)


def dof_list(bench: dict, include_reference: bool = True) -> list[Dof]:
    out: list[Dof] = []
    for name, el in bench["elements"].items():
        if el.get("reference") and not include_reference:
            continue
        out += [(name, d) for d in el["dofs"]]
    return out


def step_for(dof: str, bench: dict) -> float:
    s = bench["steps"]
    return s["tilt_rad"] if dof.startswith("r") else s["translation_mm"]


def jacobian(set_dof: Callable[[str, str, float], None],
             measure: Callable[[], dict[str, float]],
             dofs: Sequence[Dof], steps: Sequence[float],
             names: Sequence[str]) -> np.ndarray:
    """Central-difference Jacobian d(observable)/d(dof), shape (n_obs, n_dof)."""
    J = np.zeros((len(names), len(dofs)))
    for k, ((el, d), h) in enumerate(zip(dofs, steps)):
        set_dof(el, d, +h)
        plus = measure()
        set_dof(el, d, -h)
        minus = measure()
        set_dof(el, d, 0.0)
        J[:, k] = [(plus[n] - minus[n]) / (2 * h) for n in names]
    return J


def resolution(dof: str, element: dict, mounts: dict) -> float:
    """Smallest practical motion of a DoF: micrometer step or a screw-turn fraction."""
    m = mounts[element["dofs"][dof]]
    if "resolution_mm" in m:
        return m["resolution_mm"]
    return m["pitch_mm"] / m["lever_mm"] / m.get("turn_fraction", 16)


def turns_per_rad(dof: str, element: dict, mounts: dict) -> float | None:
    m = mounts[element["dofs"][dof]]
    if "pitch_mm" not in m:
        return None
    return m["lever_mm"] / m["pitch_mm"]


@dataclass
class SvdReport:
    singular: np.ndarray
    condition: float
    modes: np.ndarray          # columns: right singular vectors (DoF space)
    weak: list[int]            # indices of modes below threshold


def analyse(J: np.ndarray, col_scale: np.ndarray, row_scale: np.ndarray,
            rel_threshold: float = 1e-2) -> SvdReport:
    """SVD of the scaled Jacobian.

    Columns are scaled by the DoF resolution (so a unit is one "click"), rows by
    the observable noise/tolerance (so a unit is one "measurable step").
    """
    Js = (J * col_scale[None, :]) / row_scale[:, None]
    _, s, vt = np.linalg.svd(Js, full_matrices=False)
    s_max = s[0] if s.size and s[0] > 0 else 1.0
    weak = [i for i, v in enumerate(s) if v < rel_threshold * s_max]
    cond = s_max / s[-1] if s.size and s[-1] > 0 else np.inf
    return SvdReport(s, cond, vt.T, weak)


def solve(J: np.ndarray, residual: np.ndarray, col_scale: np.ndarray,
          row_scale: np.ndarray, n_modes: int | None = None) -> np.ndarray:
    """Truncated-SVD least squares: DoF correction that cancels `residual`."""
    Js = (J * col_scale[None, :]) / row_scale[:, None]
    u, s, vt = np.linalg.svd(Js, full_matrices=False)
    k = len(s) if n_modes is None else n_modes
    r = residual / row_scale
    x = vt[:k].T @ ((u[:, :k].T @ r) / s[:k])
    return -x * col_scale
