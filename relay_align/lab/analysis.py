# -*- coding: utf-8 -*-
"""Image analysis for the lab sensors (pure numpy, no hardware)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"


@dataclass
class SpotStats:
    found: bool
    x_um: float           # centroid, camera axes, object-plane micrometres
    y_um: float
    fwhm_um: float        # from the second moments (Gaussian equivalent)
    peak_fraction: float  # peak / full scale
    saturated: int        # number of saturated pixels


def spot_stats(img: np.ndarray, pixel_um: float, magnification: float = 1.0,
               full_scale: float = 4095.0, snr_min: float = 8.0) -> SpotStats:
    """Centroid and size of the brightest spot of a camera frame."""
    img = np.asarray(img, dtype=float)
    border = np.concatenate([img[:8].ravel(), img[-8:].ravel(),
                             img[:, :8].ravel(), img[:, -8:].ravel()])
    bkg, noise = np.median(border), max(np.std(border), 1.0)
    data = img - bkg
    peak = data.max()
    saturated = int(np.sum(img >= full_scale))
    if peak < snr_min * noise:
        return SpotStats(False, np.nan, np.nan, np.nan, img.max() / full_scale, saturated)
    w = np.where(data > 0.1 * peak, data, 0.0)
    yy, xx = np.indices(img.shape)
    tot = w.sum()
    cx, cy = (w * xx).sum() / tot, (w * yy).sum() / tot
    scale = pixel_um / magnification
    # FWHM from the area above half maximum (robust, no assumption on the wings)
    fwhm = 2 * np.sqrt(np.sum(data > 0.5 * peak) / np.pi) * scale
    return SpotStats(True, cx * scale, cy * scale, fwhm, img.max() / full_scale, saturated)


@dataclass
class PupilStats:
    found: bool
    diameter_lenslets: float
    hole_dx_pct: float    # obscuration centre - pupil centre, % of pupil diameter
    hole_dy_pct: float
    total: float          # summed intensity (relative units)


def pupil_stats(intensity: np.ndarray, threshold: float = 0.3) -> PupilStats:
    """Pupil size and centring of the central obscuration on an SHS intensity map.

    `intensity` is one value per lenslet (NaN or 0 where no light).
    """
    m = np.nan_to_num(np.asarray(intensity, dtype=float))
    total = float(m.sum())
    if total <= 0:
        return PupilStats(False, 0.0, np.nan, np.nan, 0.0)
    level = threshold * np.percentile(m[m > 0], 90)
    lit = m > level
    yy, xx = np.indices(m.shape)
    area = lit.sum()
    if area < 20:
        return PupilStats(False, 0.0, np.nan, np.nan, total)
    # outer disc: fill the hole by taking the convex extent row by row
    disc = np.zeros_like(lit)
    for r in range(m.shape[0]):
        cols = np.where(lit[r])[0]
        if cols.size:
            disc[r, cols.min():cols.max() + 1] = True
    pcx, pcy = xx[disc].mean(), yy[disc].mean()
    diameter = 2 * np.sqrt(disc.sum() / np.pi)
    dark = disc & ~lit
    # keep only the dark pixels near the centre (ignore ragged edges)
    near = np.hypot(xx - pcx, yy - pcy) < 0.35 * diameter
    dark = dark & near
    if dark.sum() == 0:
        return PupilStats(True, diameter, np.nan, np.nan, total)
    w = level - np.where(dark, m, level)          # darker pixels weigh more
    hx, hy = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
    return PupilStats(True, diameter, 100 * (hx - pcx) / diameter,
                      100 * (hy - pcy) / diameter, total)


def best_focus(positions: np.ndarray, fwhm: np.ndarray) -> tuple[float, float]:
    """Vertex of a parabola fitted to fwhm^2 versus position; returns (pos, fwhm_min)."""
    p = np.asarray(positions, float)
    f2 = np.asarray(fwhm, float) ** 2
    a, b, c = np.polyfit(p, f2, 2)
    if a <= 0:                                    # no minimum inside the scan
        k = int(np.argmin(f2))
        return float(p[k]), float(np.sqrt(f2[k]))
    x0 = -b / (2 * a)
    return float(x0), float(np.sqrt(max(c - b * b / (4 * a), 0.0)))


def circle_centre(points: np.ndarray) -> tuple[float, float, float]:
    """Least-squares circle through >= 3 points; returns (xc, yc, radius)."""
    pts = np.asarray(points, float)
    A = np.column_stack([2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))])
    b = (pts ** 2).sum(axis=1)
    (xc, yc, c), *_ = np.linalg.lstsq(A, b, rcond=None)
    return float(xc), float(yc), float(np.sqrt(c + xc ** 2 + yc ** 2))
