# -*- coding: utf-8 -*-
"""Backend-free tests of the sensitivity machinery."""

import numpy as np

from relay_align.sensitivity import analyse, jacobian, solve

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-10"

A = np.array([[1.0, 2.0, 3.0],
              [0.5, -1.0, -0.5],
              [2.0, 0.0, 2.0],
              [0.0, 1.0, 1.0]])   # col3 = col1 + col2 -> one null mode
NAMES = ["o0", "o1", "o2", "o3"]
DOFS = [("e", "a"), ("e", "b"), ("e", "c")]


class FakeModel:
    def __init__(self):
        self.x = np.zeros(3)

    def set_dof(self, el, d, v):
        self.x["abc".index(d)] = v

    def measure(self):
        y = A @ self.x + 0.01 * np.sum(self.x ** 2)   # mild nonlinearity
        return dict(zip(NAMES, y))


def test_jacobian_matches_linear_part():
    m = FakeModel()
    J = jacobian(m.set_dof, m.measure, DOFS, [1e-3] * 3, NAMES)
    assert np.allclose(J, A, atol=1e-6)


def test_null_mode_is_detected():
    rep = analyse(A, np.ones(3), np.ones(4))
    assert rep.weak == [2]
    null = rep.modes[:, 2]
    assert np.allclose(A @ null, 0, atol=1e-12)


def test_truncated_solve_cancels_residual():
    x_true = np.array([0.3, -0.2, 0.0])
    r = A @ x_true
    dx = solve(A, r, np.ones(3), np.ones(4), n_modes=2)
    assert np.allclose(A @ (x_true + dx), 0, atol=1e-12)
