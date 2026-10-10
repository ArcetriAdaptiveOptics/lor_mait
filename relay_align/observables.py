# -*- coding: utf-8 -*-
"""Lab observables simulated on the Zemax model.

Each observable mirrors something measured on the 2019 DSM simulator bench:
Zernike from shear plate / SHS / PSF fit, spot centroid on a camera, beam
footprint on the DM (pupil mask) and on the holed flat (hole shadow in the
out-of-focus pupil image).
"""

from __future__ import annotations

from typing import Iterable

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-10"

ZTERMS = (4, 5, 6, 7, 8, 9, 10, 11)
ZNAMES = {4: "focus", 5: "astig45", 6: "astig0", 7: "comaY", 8: "comaX",
          9: "trefY", 10: "trefX", 11: "sph"}

# footprint observables: (label, surface comment) -> chief ray x, y on that surface
FOOTPRINTS = (("DM", "DM"), ("HOLE", "FOLD M"))


def observable_names(channels: Iterable[str], planes: Iterable[str]) -> list[str]:
    names: list[str] = []
    for ch in channels:
        for pl in planes:
            names += [f"{ch}.{pl}.Z{j}" for j in ZTERMS]
            names += [f"{ch}.{pl}.x_um", f"{ch}.{pl}.y_um"]
        names += [f"{ch}.final.l_mrad", f"{ch}.final.m_mrad"]
        names += [f"{ch}.{lab}.fx_mm" for lab, _ in FOOTPRINTS]
        names += [f"{ch}.{lab}.fy_mm" for lab, _ in FOOTPRINTS]
    return names


def measure(bm, channels: Iterable[str], planes: dict[str, dict]) -> dict[str, float]:
    """Evaluates all observables for the current state of a BenchModel."""
    out: dict[str, float] = {}
    full = bm.models["full"]
    for ch in channels:
        for pl in planes:
            model, surf = bm.model_for(pl)
            wave = model.set_channel(ch)
            z, rms = model.zernike(surf, wave)
            for j in ZTERMS:
                out[f"{ch}.{pl}.Z{j}"] = z.get(j, 0.0)
            out[f"{ch}.{pl}.rms_nm"] = rms
            x, y, l, m = model.chief_ray(surf, wave)
            out[f"{ch}.{pl}.x_um"] = x * 1e3
            out[f"{ch}.{pl}.y_um"] = y * 1e3
            if pl == "final":
                out[f"{ch}.final.l_mrad"] = l * 1e3
                out[f"{ch}.final.m_mrad"] = m * 1e3
        wave = full.set_channel(ch)
        for lab, comment in FOOTPRINTS:
            x, y, _, _ = full.chief_ray(full.surface_index(comment), wave)
            out[f"{ch}.{lab}.fx_mm"] = x
            out[f"{ch}.{lab}.fy_mm"] = y
    return out
