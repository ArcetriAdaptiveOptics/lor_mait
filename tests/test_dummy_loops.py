"""Dummy LOR alignment loops (lor_mait.dummy_wfs.loops) on a simulated bench: SimStage PSM and FCO, synthetic REF WFS
frames whose pupil follows the PSM through a known matrix and whose spot pitch follows the FCO (no hardware)."""
from __future__ import annotations

import numpy as np

from lor_mait.dummy_wfs import loops
from lor_mait.dummy_wfs.shs import LensletArray, synthetic_frame, z4_from_pitch
from lor_mait.dummy_wfs.stages import make_stage

M_TRUE = np.array([[-0.09, -0.24], [-0.17, 0.07]])        # lenslet / V, as measured on 4 Dec 2026
P0 = LensletArray().pitch_px


class FakeBench:
    def __init__(self, pitch_at_0=136.5, pitch_slope=-0.41, u5=(-0.07, -0.37)):
        self.psm = make_stage({"backend": "sim", "sim_axes": ["A", "B"], "sim_travel": {"A": [0, 10], "B": [0, 10]}, "units": "V"}, "PSM", True)
        self.fco = make_stage({"backend": "sim", "sim_axes": ["1"], "sim_travel": {"1": [0, 26]}, "units": "mm"}, "FCO", True)
        self.psm.open(); self.fco.open()
        self.psm.move({"A": 5.0, "B": 5.0}); self.fco.move({"1": 13.0})
        self.pitch_at_0, self.pitch_slope, self.u5 = pitch_at_0, pitch_slope, np.array(u5)

    def grab(self):
        p = self.psm.position(); x = self.fco.position()["1"]
        u = self.u5 + M_TRUE @ (np.array([p["A"], p["B"]]) - 5.0)
        return synthetic_frame(scale=(self.pitch_at_0 + self.pitch_slope * x) / P0, pupil=tuple(u), n=17)


def test_pupil_loop_converges_to_corner():
    b = FakeBench()
    cal = {"psm_axes": ["A", "B"], "matrix": (M_TRUE * 1.1).tolist()}          # 10 % calibration error
    r = loops.centre_pupil(b.psm, b.grab, 4095, cal, tol=0.03, nframes=1, log=lambda *a: None)
    assert r["status"] == "OK" and len(r["iterations"]) <= 4
    assert np.all(np.abs(r["final_error"]) < 0.03)


def test_focus_loop_reaches_target_inside_travel():
    b = FakeBench()
    target = z4_from_pitch(136.5 - 0.41 * 5.0)                                 # Z4 of FCO 5 mm
    cal = {"fco_axis": "1", "slope": z4_from_pitch(P0 - 0.41) - z4_from_pitch(P0)}   # nm per mm
    r = loops.focus(b.fco, b.grab, 4095, cal, target_z4_nm=target, tol_nm=30, nframes=1, log=lambda *a: None)
    assert r["status"] == "OK" and abs(r["final_fco"] - 5.0) < 0.2


def test_focus_loop_reports_limit_when_target_outside_travel():
    b = FakeBench()
    cal = {"fco_axis": "1", "slope": z4_from_pitch(P0 - 0.41) - z4_from_pitch(P0)}
    r = loops.focus(b.fco, b.grab, 4095, cal, target_z4_nm=0.0, tol_nm=30, nframes=1, log=lambda *a: None)
    assert r["status"] == "LIMIT" and r["final_fco"] == 0.0                   # Z4 = 0 at about -9 mm, as on 4 Dec


def test_wrap():
    assert np.allclose(loops.wrap([0.6, -0.6, 0.5, 0.0]), [-0.4, 0.4, -0.5, 0.0])
