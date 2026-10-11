# -*- coding: utf-8 -*-
"""Zemax model wrapper: load a private copy, perturb mechanical DoF, read metrics.

Every adjustable element is wrapped with coordinate breaks so that each DoF is a
rigid-body motion about the element's mechanical pivot:

    A  (anchor, zero CB)            frame at the element vertex
    P1 (decenter to pivot, thick pz)
    P2 (dx, dy, rx, ry)             the perturbation, decenter then tilt
    P3 (decenter back, thick -pz+dz)
    element surface
    R  (CB, coordinate return XYZ to A; its thickness is driven by the return)
    T  (dummy, carries the original element thickness)

Fibers are moved with a per-configuration CB right after the object surface
(lateral) and the per-configuration object thickness (axial).
"""

from __future__ import annotations

import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import zospy as zp

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-10"



def _lde():
    return zp.constants.Editors.LDE


def _mce():
    return zp.constants.Editors.MCE.MultiConfigOperandType


def _mfe():
    return zp.constants.Editors.MFE.MeritOperandType

_CB_PAR = {"dx": 1, "dy": 2, "rx": 3, "ry": 4, "rz": 5, "order": 6}


@dataclass
class _Wrap:
    """Surface indices of a wrapped element (valid once all insertions are done)."""
    anchor: int
    p1: int
    p2: int
    p3: int
    element: int
    ret: int
    pz: float


def _par(surface: Any, n: int) -> Any:
    return surface.GetSurfaceCell(getattr(_lde().SurfaceColumn, f"Par{n}"))


def open_session(mode: str = "standalone") -> tuple[Any, Any]:
    """Opens ONE OpticStudio session; reuse it for every model of a run.

    The API licence may sit behind a VPN that blocks bursts of connections:
    never call this in a loop or retry automatically.
    """
    zos = zp.ZOS()
    return zos, zos.connect(mode)


class RelayModel:
    """Private copy of the bench model loaded in an existing OpticStudio session."""

    def __init__(self, bench: dict, work_dir: Path, oss: Any, wrap: bool = True,
                 truncate_at: str | None = None):
        self.bench = bench
        src = Path(bench["model"])
        work_dir.mkdir(parents=True, exist_ok=True)
        for f in src.parent.glob(src.stem + ".*"):
            shutil.copy2(f, work_dir / f.name)
        self.path = work_dir / src.name
        self.oss = oss
        self.oss.load(str(self.path))
        self._wraps: dict[str, _Wrap] = {}
        self._fiber_rows: dict[str, Any] = {}
        self._fiber_thic_row = None
        self._fiber_thic0: dict[int, float] = {}
        self._state: dict[tuple[str, str], float] = {}
        self._apply_variant(bench.get("variant", {}))
        self._insert_planes()
        if truncate_at:
            self._truncate(truncate_at)
        if not wrap:
            return
        self._install_fiber_mover()
        mirrors = {n: e for n, e in bench["elements"].items()
                   if e["kind"] == "mirror" and self._has_surface(e["surface"])}
        # 1) insert every surface first: ILDERow objects are bound to an index,
        #    so nothing may be inserted after values are written
        for name, el in mirrors.items():
            self._insert_wrap(name, el["surface"])
        # 2) resolve indices by comment and write values
        for name, el in mirrors.items():
            self._finalize_wrap(name, el.get("pivot_mm", [0, 0, 0]))

    def _apply_variant(self, variant: dict) -> None:
        """Lab configuration differing from the design file.

        variant: {wavelength_um: w, air_surfaces: [comments],
                  thickness_delta_mm: {comment: delta}} sets every wavelength of
        every configuration to w, turns the listed lens surfaces into air with
        zero curvature (same spacings) and shifts the given thicknesses (e.g. to
        put the final plane on the focus of the lab configuration).
        """
        mce, lde = self.oss.MCE, self.oss.LDE
        ncfg = mce.NumberOfConfigurations
        rows = [mce.GetOperandAt(i) for i in range(1, mce.NumberOfOperands + 1)]
        wl = variant.get("wavelength_um")
        if wl:
            waves = self.oss.SystemData.Wavelengths
            for k in range(1, waves.NumberOfWavelengths + 1):
                waves.GetWavelength(k).Wavelength = wl
            for row in rows:
                if row.Type == _mce().WAVE:
                    for c in range(1, ncfg + 1):
                        row.GetOperandCell(c).DoubleValue = wl
        air = set(variant.get("air_surfaces", []))
        idx = [i for i in range(lde.NumberOfSurfaces) if lde.GetSurfaceAt(i).Comment.strip() in air]
        for i in idx:
            srf = lde.GetSurfaceAt(i)
            srf.Material = ""
            srf.Radius = 0.0                    # 0 = infinite radius in the ZOS-API
        for comment, delta in variant.get("thickness_delta_mm", {}).items():
            srf = lde.GetSurfaceAt(self.surface_index(comment))
            srf.Thickness = srf.Thickness + delta
        for row in rows:
            if row.Param1 in idx and row.Type in (_mce().GLSS, _mce().CRVT):
                for c in range(1, ncfg + 1):
                    cell = row.GetOperandCell(c)
                    if row.Type == _mce().GLSS:
                        cell.Value = ""
                    else:
                        cell.DoubleValue = 0.0

    def _has_surface(self, comment: str) -> bool:
        lde = self.oss.LDE
        return any(lde.GetSurfaceAt(i).Comment.strip() == comment
                   for i in range(lde.NumberOfSurfaces))

    def _truncate(self, plane: str) -> None:
        """Makes a measurement plane the image surface (camera at that focus).

        Zernike on an intermediate surface (analysis 'surface' option) drops the
        defocus term, so intermediate foci are measured on a truncated copy.
        """
        lde = self.oss.LDE
        first = self.surface_index(self.bench["planes"][plane]["surface"]) + 1
        last = lde.NumberOfSurfaces - 2
        lde.RemoveSurfacesAt(first, last - first + 1)

    # ------------------------------------------------------------------ lookup
    def surface_index(self, comment: str) -> int:
        lde = self.oss.LDE
        if comment.upper() == "IMAGE":
            return lde.NumberOfSurfaces - 1
        hits = [i for i in range(lde.NumberOfSurfaces)
                if lde.GetSurfaceAt(i).Comment.strip() == comment]
        if len(hits) != 1:
            raise KeyError(f"surface comment {comment!r} found {len(hits)} times")
        return hits[0]

    def _new_cb(self, index: int, comment: str) -> Any:
        s = self.oss.LDE.InsertNewSurfaceAt(index)
        s.ChangeType(s.GetSurfaceTypeSettings(_lde().SurfaceType.CoordinateBreak))
        s.Comment = comment
        return s

    # ------------------------------------------------------------------ setup
    def _insert_planes(self) -> None:
        """Adds beam-normal dummy planes: {dummy_after: comment, offset: n}."""
        for name, spec in self.bench["planes"].items():
            if "dummy_after" not in spec:
                continue
            i = self.surface_index(spec["dummy_after"]) + 1 + spec.get("offset", 0)
            s = self.oss.LDE.InsertNewSurfaceAt(i)
            s.Comment = f"ra plane {name}"
            spec["surface"] = s.Comment

    def _install_fiber_mover(self) -> None:
        self._new_cb(1, "ra fiber shift")
        mce = self.oss.MCE
        for i in range(1, mce.NumberOfOperands + 1):
            row = mce.GetOperandAt(i)
            if row.Type == _mce().THIC and row.Param1 == 0:
                self._fiber_thic_row = row
        if self._fiber_thic_row is None:
            raise RuntimeError("object thickness is not a multi-config operand")
        for axis, par in (("x", 1), ("y", 2)):
            row = mce.AddOperand()
            row.ChangeType(_mce().PRAM)
            row.Param1 = 1
            row.Param2 = par
            self._fiber_rows[axis] = row
        for cfg in range(1, mce.NumberOfConfigurations + 1):
            self._fiber_thic0[cfg] = self._fiber_thic_row.GetOperandCell(cfg).DoubleValue
            for row in self._fiber_rows.values():
                row.GetOperandCell(cfg).DoubleValue = 0.0

    def _insert_wrap(self, name: str, comment: str) -> None:
        i = self.surface_index(comment)
        for k, tag in enumerate(("A", "P1", "P2", "P3")):
            self._new_cb(i + k, f"ra {name} {tag}")
        self._new_cb(i + 5, f"ra {name} R")       # coordinate return needs a CB
        t = self.oss.LDE.InsertNewSurfaceAt(i + 6)   # R's thickness is driven by
        t.Comment = f"ra {name} T"                   # the return: carry it here

    def _finalize_wrap(self, name: str, pivot: list[float]) -> None:
        idx = {t: self.surface_index(f"ra {name} {t}") for t in ("A", "P1", "P2", "P3", "R")}
        w = _Wrap(idx["A"], idx["P1"], idx["P2"], idx["P3"], idx["P3"] + 1, idx["R"], pivot[2])
        lde = self.oss.LDE
        element, ret = lde.GetSurfaceAt(w.element), lde.GetSurfaceAt(w.ret)
        carrier = lde.GetSurfaceAt(self.surface_index(f"ra {name} T"))
        carrier.Thickness = element.Thickness      # carry the element thickness
        element.Thickness = 0.0
        td = ret.TiltDecenterData
        td.CoordinateReturn = _lde().CoordinateReturnType.OrientationXYZ
        td.CoordinateReturnToSurface = w.anchor
        if str(ret.TiltDecenterData.CoordinateReturn) == "None":
            raise RuntimeError(f"coordinate return not accepted on {name} R")
        px, py, pz = pivot
        p1, p3 = lde.GetSurfaceAt(w.p1), lde.GetSurfaceAt(w.p3)
        _par(p1, _CB_PAR["dx"]).DoubleValue = px
        _par(p1, _CB_PAR["dy"]).DoubleValue = py
        p1.Thickness = pz
        _par(p3, _CB_PAR["dx"]).DoubleValue = -px
        _par(p3, _CB_PAR["dy"]).DoubleValue = -py
        p3.Thickness = -pz
        self._wraps[name] = w

    # ------------------------------------------------------------------ DoF
    def set_dof(self, element: str, dof: str, value: float) -> None:
        """Sets an absolute DoF offset from nominal (mm for x/y/z, rad for rx/ry)."""
        el = self.bench["elements"][element]
        if el["kind"] == "fiber":
            cfg = self.bench["channels"][el["channel"]]["config"]
            if dof == "z":
                self._fiber_thic_row.GetOperandCell(cfg).DoubleValue = self._fiber_thic0[cfg] + value
            else:
                # moving the fiber by +d == moving everything after it by -d
                self._fiber_rows[dof].GetOperandCell(cfg).DoubleValue = -value
        else:
            w = self._wraps.get(element)
            if w is None:          # element not present in a truncated copy
                return
            p2 = self.oss.LDE.GetSurfaceAt(w.p2)
            if dof in ("x", "y"):
                _par(p2, _CB_PAR["d" + dof]).DoubleValue = value
            elif dof in ("rx", "ry"):
                _par(p2, _CB_PAR[dof]).DoubleValue = math.degrees(value)
            elif dof == "z":
                self.oss.LDE.GetSurfaceAt(w.p3).Thickness = -w.pz + value
            else:
                raise KeyError(dof)
        self._state[(element, dof)] = value

    def is_truncated_at(self, plane: str) -> bool:
        return self.oss.LDE.NumberOfSurfaces - 2 == self.surface_index(
            self.bench["planes"][plane]["surface"])

    def reset(self) -> None:
        for (element, dof) in list(self._state):
            self.set_dof(element, dof, 0.0)
        self._state.clear()

    # ------------------------------------------------------------------ metrics
    def _op(self, name: str, *args: float) -> float:
        a = list(args) + [0.0] * (8 - len(args))
        return self.oss.MFE.GetOperandValue(getattr(_mfe(), name), *a)

    def chief_ray(self, surface: int, wave: int) -> tuple[float, float, float, float]:
        """Chief ray x, y (mm) and direction cosines l, m at a surface (local)."""
        return (self._op("REAX", surface, wave), self._op("REAY", surface, wave),
                self._op("REAA", surface, wave), self._op("REAB", surface, wave))

    def zernike(self, surface: int, wave: int, terms: int = 11) -> tuple[dict[int, float], float]:
        """Standard Zernike coefficients (nm) and RMS WFE to centroid (nm)."""
        d = zp.analyses.wavefront.ZernikeStandardCoefficients(
            sampling="64x64", maximum_term=terms, wavelength=wave, field=1,
            surface=surface).run(self.oss).data
        wl_nm = d.wavelength.value * 1e3
        coeffs = {int(k): v.value * wl_nm for k, v in d.coefficients.items()}
        rms = d.from_integration_of_the_rays.rms_to_centroid.value * wl_nm
        return coeffs, rms

    def set_channel(self, channel: str) -> int:
        ch = self.bench["channels"][channel]
        self.oss.MCE.SetCurrentConfiguration(ch["config"])
        return ch["wave"]


class BenchModel:
    """Full model plus one truncated copy per intermediate measurement plane.

    All copies live in the same OpticStudio application (one licence); DoF are
    applied to every copy so they always describe the same physical bench.
    """

    def __init__(self, bench: dict, work_dir: Path, oss: Any):
        self.bench = bench
        self.models: dict[str, RelayModel] = {"full": RelayModel(bench, work_dir / "full", oss)}
        for plane, spec in bench["planes"].items():
            if spec.get("truncate"):
                sys2 = oss.ZOS.create_new_system()
                self.models[plane] = RelayModel(bench, work_dir / plane, sys2,
                                                truncate_at=plane)

    def model_for(self, plane: str) -> tuple[RelayModel, int]:
        """Model and surface index where a plane is observed."""
        m = self.models.get(plane, self.models["full"])
        surf = self.bench["planes"][plane]["surface"]
        idx = m.surface_index("IMAGE") if plane in self.models else m.surface_index(surf)
        return m, idx

    def set_dof(self, element: str, dof: str, value: float) -> None:
        for m in self.models.values():
            m.set_dof(element, dof, value)

    def reset(self) -> None:
        for m in self.models.values():
            m.reset()
