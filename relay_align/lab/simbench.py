# -*- coding: utf-8 -*-
"""Simulated bench for training and tests.

Uses the Zemax sensitivity matrix as the 'true' bench and hides the things the
student does not know (knob directions, camera orientation, where the hole
appears on camera 1), so the guided procedure must discover them by poking.
"""

from __future__ import annotations

import math

import numpy as np

from relay_align.lab.labmodel import LabModel

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"

NA_TRAPPED = 0.0688            # 9.22 mm stop semi-diameter / 134 mm
UM_PER_NM_Z4 = 1.28            # trapped-focus shift per nm of Z4 (fiber z: 10 um -> 7.8 nm)
HOLE_RADIUS_UM = 2500.0


class SimBench:
    def __init__(self, lm: LabModel, sigma: dict[str, float], seed: int = 0):
        self.lm = lm
        rng = self.rng = np.random.default_rng(seed)
        self.x = np.array([rng.normal(0, sigma.get(d, 0.0)) for d in lm.dofs])
        self.knob_sign = {k: float(rng.choice([-1, 1])) for k in lm.knobs}
        rot = rng.choice([0, 1, 2, 3])
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][rot]
        flip = rng.choice([1, -1])
        self.cam_R = np.array([[c, -s], [s, c]]) @ np.diag([flip, 1])
        self.hole_cam_um = np.array([5632.0, 5632.0]) + rng.normal(0, 300, 2)
        cs = lm.cfg["devices"]["cam1_slide"]
        self.hole_plane_mm = cs["hole_plane_reading_mm"] + rng.normal(0, 0.03)
        self.slide_mm = cs["hole_plane_reading_mm"]
        self.lit = "LO"
        self.exposure_us = lm.cfg["devices"]["cam1"]["exposure_us"]
        self.nd = 1.0
        self.stage_mm = 30.0
        self.stage_focus_mm = 30.0 + rng.normal(0, 0.8)
        self.field_lens = False

    # ------------------------------------------------------------ student hands
    def turn(self, knob: str, steps: float) -> None:
        k = self.lm.knobs[knob]
        j = self.lm.dofs.index(k["dof"])
        self.x[j] += self.knob_sign[knob] * steps * k["step"]

    def y(self) -> dict[str, float]:
        v = self.lm.J @ self.x
        return {n: self.lm.nominal[n] + v[i] for i, n in enumerate(self.lm.names)}

    # ------------------------------------------------------------ camera 1
    def camera_frame(self, size: int = 2048) -> np.ndarray:
        y = self.y()
        ch = self.lit
        pos = self.cam_R @ np.array([y[f"{ch}.trapped.x_um"], y[f"{ch}.trapped.y_um"]])
        pos = pos + self.hole_cam_um
        cfg = self.lm.cfg["devices"]["cam1"]
        pix = cfg["pixel_um"] / cfg["magnification"]
        z_focus_um = (y[f"{ch}.trapped.Z4"] - self.lm.nominal[f"{ch}.trapped.Z4"]) * UM_PER_NM_Z4
        dz = z_focus_um - (self.slide_mm - self.hole_plane_mm) * 1e3
        fwhm = math.hypot(4.7, 0.6 * 2 * NA_TRAPPED * dz)
        sig_px = max(fwhm / 2.3548 / pix, 0.4)
        cx, cy = pos / pix
        img = 60 + self.rng.normal(0, 6, (size, size))
        h = int(10 * sig_px) + 3                        # draw the spot only around itself
        x0, x1 = max(int(cx) - h, 0), min(int(cx) + h, size)
        y0, y1 = max(int(cy) - h, 0), min(int(cy) + h, size)
        if x1 > x0 and y1 > y0:
            yy, xx = np.mgrid[y0:y1, x0:x1]
            g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * sig_px ** 2))
            flux = 2.0e3 * self.exposure_us * self.nd   # counts integrated over the spot
            img[y0:y1, x0:x1] += flux * g / (2 * np.pi * sig_px ** 2)
        return np.clip(img, 0, cfg["full_scale"])

    # ------------------------------------------------------------ SHS
    def _through_hole(self) -> float:
        y = self.y()
        d = math.hypot(y["LO.trapped.x_um"], y["LO.trapped.y_um"])
        return 0.5 * math.erfc((d - HOLE_RADIUS_UM) / 60.0)

    def shs_zernikes_nm(self) -> dict[str, float]:
        y, nom = self.y(), self.lm.nominal
        z = {f"Z{j}": y[f"LO.final.Z{j}"] for j in range(4, 12)}
        z["Z4"] = y["LO.final.Z4"] - nom["LO.final.Z4"]
        z4_per_mm = self.lm.cfg["final"]["z4_nm_per_mm"]
        z["Z4"] += (self.stage_mm - self.stage_focus_mm) * z4_per_mm
        if self.field_lens:
            z["Z4"] -= self.lm.cfg["final"]["shift_mm"] * z4_per_mm
            z["Z11"] -= 15.5
        noise = self.rng.normal(0, 2.0, len(z))
        return {k: v + n for (k, v), n in zip(z.items(), noise)}

    def shs_intensity(self, n: int = 64) -> np.ndarray:
        y = self.y()
        fnum = 17.74 if self.field_lens else 16.93
        cfg = self.lm.cfg["devices"]["shs"]
        diam = cfg["relay_lens_f_mm"] / fnum / cfg["lenslet_pitch_mm"]
        sc = self.lm.cfg["observables"]["shs.hole_dx_pct"]["scale"]
        hx = y["LO.HOLE.fx_mm"] * sc / 100 * diam
        hy = y["LO.HOLE.fy_mm"] * sc / 100 * diam
        yy, xx = np.indices((n, n)) - (n - 1) / 2
        pupil = np.hypot(xx, yy) < diam / 2
        hole = np.hypot(xx - hx, yy - hy) < 0.094 * diam / 2
        m = (pupil & ~hole).astype(float) * self._through_hole()
        return m * (1 + self.rng.normal(0, 0.02, m.shape))

    # ------------------------------------------------------------ stages
    def stage_move(self, mm: float) -> None:
        self.stage_mm = mm
