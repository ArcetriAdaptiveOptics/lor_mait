# -*- coding: utf-8 -*-
"""Runs the whole student guide on the simulated bench, pressing 'do it for me'."""

import numpy as np
import pytest

from relay_align.lab import analysis as an
from relay_align.lab.procedure import run_step
from relay_align.lab.session import ROOT, build

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"

CONFIG = ROOT / "lab" / "lab_config.yaml"
GUIDE = ROOT / "guide" / "dsm_las_student_guide.yaml"


def drive(lab, spec, max_prompts=800):
    gen = run_step(lab, spec)
    p = next(gen)
    for _ in range(max_prompts):
        if p.done:
            return p
        if p.warning and "not converged" in p.warning:
            raise AssertionError(f"{spec['id']}: {p.text}")
        if p.sim:
            p.sim()
        p = next(gen)
    raise AssertionError(f"{spec['id']}: no goal after {max_prompts} prompts")


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_full_guide_on_simulator(seed, tmp_path):
    lab, steps = build(CONFIG, GUIDE, simulate=True, seed=seed)
    lab.log_dir = tmp_path
    for spec in steps:
        last = drive(lab, spec)
        assert last.done, spec["id"]
    y = lab.bench.y()
    assert abs(y["LO.final.Z5"]) < 20 and abs(y["LO.final.Z6"]) < 20
    assert np.hypot(y["LO.trapped.x_um"], y["LO.trapped.y_um"]) < 150


def test_spot_and_pupil_analysis():
    yy, xx = np.indices((200, 200))
    img = 50 + 3000 * np.exp(-((xx - 120.3) ** 2 + (yy - 80.7) ** 2) / (2 * 3.0 ** 2))
    s = an.spot_stats(img, pixel_um=5.5)
    assert abs(s.x_um / 5.5 - 120.3) < 0.05 and abs(s.y_um / 5.5 - 80.7) < 0.05
    assert abs(s.fwhm_um / 5.5 - 2.3548 * 3.0) < 0.3
    m = (np.hypot(xx - 100, yy - 100) < 40) & ~(np.hypot(xx - 104, yy - 100) < 6)
    p = an.pupil_stats(m.astype(float))
    assert abs(p.diameter_lenslets - 80) < 2
    assert abs(p.hole_dx_pct - 5.0) < 1.0 and abs(p.hole_dy_pct) < 1.0
