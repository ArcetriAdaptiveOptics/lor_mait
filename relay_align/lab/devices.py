# -*- coding: utf-8 -*-
"""Lab instruments: camera 1 (Allied Vision via Vimba), SHS (SHSWorks TCP/IP),
SHS stages (two Thorlabs KMTS50E/M in cascade), plus simulated twins.

Every class has open() / close() and a few plain methods, so the guided
procedure does not care whether it talks to hardware or to the simulator.
"""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import numpy as np

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"


# =============================================================== camera 1
class VimbaCamera:
    """Allied Vision camera opened directly (vmbpy for Vimba X, else VimbaPython)."""

    EXPOSURE_FEATURES = ("ExposureTime", "ExposureTimeAbs")

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._sys = self._cam = None

    def open(self) -> str:
        try:
            from vmbpy import VmbSystem as System
        except ImportError:
            from vimba import Vimba as System          # Vimba 6 / VimbaPython
        self._sys = System.get_instance()
        self._sys.__enter__()
        cams = self._sys.get_all_cameras()
        if not cams:
            raise RuntimeError("no Allied Vision camera found (cable? power? Vimba Viewer closed?)")
        cid = self.cfg.get("camera_id")
        self._cam = self._sys.get_camera_by_id(cid) if cid else cams[0]
        self._cam.__enter__()
        for name in ("PixelFormat",):
            try:
                getattr(self._cam, name).set("Mono12")
            except Exception:
                pass
        self.set_exposure_us(self.cfg["exposure_us"])
        return f"camera {self._cam.get_id()} ({self._cam.get_model()})"

    def _exposure_feature(self):
        for name in self.EXPOSURE_FEATURES:
            if hasattr(self._cam, name):
                return getattr(self._cam, name)
        raise RuntimeError("camera has no exposure feature")

    def set_exposure_us(self, us: float) -> None:
        self._exposure_feature().set(float(us))

    def get_exposure_us(self) -> float:
        return float(self._exposure_feature().get())

    def grab(self) -> np.ndarray:
        frame = self._cam.get_frame(timeout_ms=5000)
        return np.squeeze(frame.as_numpy_ndarray()).astype(float)

    def close(self) -> None:
        if self._cam is not None:
            self._cam.__exit__(None, None, None)
        if self._sys is not None:
            self._sys.__exit__(None, None, None)


class SimCamera:
    def __init__(self, cfg: dict, bench):
        self.cfg, self.bench = cfg, bench

    def open(self) -> str:
        return "simulated camera 1"

    def set_exposure_us(self, us: float) -> None:
        self.bench.exposure_us = float(us)

    def get_exposure_us(self) -> float:
        return self.bench.exposure_us

    def grab(self) -> np.ndarray:
        return self.bench.camera_frame()

    def close(self) -> None:
        pass


# =============================================================== SHS
class ShsWorksSensor:
    """Optocraft SHS through SHSWorks (must be running, TCP/IP enabled)."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._c = None
        self._z0 = self._nz = 0

    def open(self) -> str:
        from relay_align.lab.vendor.shsworks_tcpip import ShsClient
        self._c = ShsClient(server_port=self.cfg["port"], server_host=self.cfg["host"], quiet=True)
        self._c.connect()
        self._z0 = self._c.get_first_zernike_index()
        self._nz = self._c.get_number_of_zernikes()
        self._c.select_pf_items(list(range(self._z0, self._z0 + self._nz)))
        names = self._c.get_pf_names()
        zn = names[self._z0:self._z0 + self._nz] if len(names) > self._z0 else names
        return (f"SHSWorks {self._c.get_shsworks_version()}, {self._nz} Zernike items: "
                + ", ".join(str(n) for n in zn[:12]))

    def zernikes_nm(self) -> dict[str, float]:
        self._c.grab_org()
        vals = self._c.evaluation()
        scale = self.cfg["zernike_units_to_nm"]
        return {name: float(vals[self._z0 + k]) * scale
                for k, name in enumerate(self.cfg["zernike_names"][:self._nz])}

    def intensity_map(self) -> np.ndarray:
        from relay_align.lab.vendor.read_write_big_bix import read_bix
        tmp = Path(self.cfg.get("temp_dir") or tempfile.gettempdir())
        tmp.mkdir(parents=True, exist_ok=True)
        f = tmp / "relay_align_intensity.bix"
        self._c.select_field(self.cfg["intensity_field"])
        self._c.save_file(str(f), "ORG")
        data, *_ = read_bix(str(f))
        return np.ma.filled(data.astype(float), 0.0)

    def close(self) -> None:
        if self._c is not None:
            self._c.close()


class SimShs:
    def __init__(self, cfg: dict, bench):
        self.cfg, self.bench = cfg, bench

    def open(self) -> str:
        return "simulated SHS"

    def zernikes_nm(self) -> dict[str, float]:
        return self.bench.shs_zernikes_nm()

    def intensity_map(self) -> np.ndarray:
        return self.bench.shs_intensity()

    def close(self) -> None:
        pass


# =============================================================== SHS stages
class KinesisStack:
    """Two Thorlabs KMTS50E/M in cascade: total position = stage 1 + stage 2."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._m = []

    def open(self) -> str:
        from pylablib.devices import Thorlabs
        self._m = [Thorlabs.KinesisMotor(s, scale=self.cfg.get("scale", "stage"))
                   for s in self.cfg["serials"]]
        return "stages " + ", ".join(self.cfg["serials"]) + f" at {self.position_mm():.3f} mm"

    def position_mm(self) -> float:
        return float(sum(m.get_position() for m in self._m))

    def move_to_mm(self, target: float) -> None:
        travel = self.cfg["travel_mm"]
        if not 0 <= target <= travel * len(self._m):
            raise ValueError(f"target {target:.2f} mm outside 0-{travel * len(self._m):.0f} mm")
        first = min(target, travel)
        for m, p in zip(self._m, (first, target - first)):
            m.move_to(p)
        for m in self._m:
            m.wait_move()

    def close(self) -> None:
        for m in self._m:
            m.close()


class SimStages:
    def __init__(self, cfg: dict, bench):
        self.cfg, self.bench = cfg, bench

    def open(self) -> str:
        return "simulated stages"

    def position_mm(self) -> float:
        return self.bench.stage_mm

    def move_to_mm(self, target: float) -> None:
        time.sleep(0.05)
        self.bench.stage_move(target)

    def close(self) -> None:
        pass


def make_devices(cfg: dict, bench=None) -> dict:
    """Instrument objects from the config; `bench` (SimBench) forces simulation."""
    d = cfg["devices"]
    if bench is not None:
        return {"cam1": SimCamera(d["cam1"], bench), "shs": SimShs(d["shs"], bench),
                "stages": SimStages(d["stages"], bench)}
    return {"cam1": VimbaCamera(d["cam1"]), "shs": ShsWorksSensor(d["shs"]),
            "stages": KinesisStack(d["stages"])}
