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
        cid = self.cfg.get("camera_id")
        if not cid:                       # other benches' cameras are on the same network
            raise RuntimeError("devices.cam1.camera_id is not set in lab_config.yaml")
        try:
            self._cam = self._sys.get_camera_by_id(cid)
        except Exception as e:
            raise RuntimeError(f"camera {cid} not found (cable? power? Vimba Viewer closed?)") from e
        self._cam.__enter__()
        # full_scale in the config assumes Mono12: never fall back silently to Mono8
        fmt = next((f for f in self._cam.get_pixel_formats() if str(f) == "Mono12"), None)
        if fmt is None:
            raise RuntimeError("camera does not offer Mono12")
        self._cam.set_pixel_format(fmt)
        self._setup_link()
        lo, hi = self._exposure_feature().get_range()
        self.set_exposure_us(min(max(float(self.cfg["exposure_us"]), lo * 1.001), hi))
        return f"camera {self._cam.get_id()} ({self._cam.get_model()})"

    def _setup_link(self) -> None:
        """Jumbo packets and the throughput limit, as in cam_viewer.py: without them full Alvium frames arrive
        incomplete (garbage rows, 6 Nov 2026, log 20261106 §14). The limit raises the minimum exposure (183 us)."""
        c = self._cam
        if hasattr(c, "GVSPAdjustPacketSize"):
            c.GVSPAdjustPacketSize.run()
            while not c.GVSPAdjustPacketSize.is_done():
                time.sleep(0.05)
        if "link_limit_MBps" in self.cfg and hasattr(c, "DeviceLinkThroughputLimitMode"):
            c.DeviceLinkThroughputLimitMode.set("On")
            c.DeviceLinkThroughputLimit.set(int(float(self.cfg["link_limit_MBps"]) * 1e6))

    def exposure_range_us(self) -> tuple[float, float]:
        lo, hi = self._exposure_feature().get_range()
        return float(lo), float(hi)

    def _exposure_feature(self):
        for name in self.EXPOSURE_FEATURES:
            if hasattr(self._cam, name):
                return getattr(self._cam, name)
        raise RuntimeError("camera has no exposure feature")

    def set_exposure_us(self, us: float) -> None:
        self._exposure_feature().set(float(us))

    def get_exposure_us(self) -> float:
        return float(self._exposure_feature().get())

    def grab(self, tries: int = 8) -> np.ndarray:
        """One complete frame (incomplete ones are dropped; the status is compared with the enum: str() of an IntEnum
        is the number in Python 3.11, log 20261106 §14)."""
        try:
            from vmbpy import FrameStatus
        except ImportError:
            from vimba import FrameStatus
        for _ in range(tries):
            frame = self._cam.get_frame(timeout_ms=10000)
            if frame.get_status() == FrameStatus.Complete:
                return np.squeeze(frame.as_numpy_ndarray()).astype(float)
        raise RuntimeError(f"camera {self.cfg.get('camera_id')}: no complete frame in {tries}")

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
    """Optocraft SHS through SHSWorks (must be running, TCP/IP enabled).

    SHSWorks "ISO 10110-5" Zernikes (Fringe, C0..C8, equal amplitude at the rim) are
    converted to Noll/Zemax Standard RMS terms: each low-order Fringe term is one
    Noll term divided by its normalisation, so the conversion is exact.
    """

    MEASUREMENT_FIELD = 33                        # SHS camera frame field

    # Fringe index -> (SHSWorks name fragment, Noll index, Noll normalisation)
    ISO_TO_NOLL = {0: ("Piston", 1, 1.0), 1: ("Tilt x", 2, 2.0), 2: ("Tilt y", 3, 2.0),
                   3: ("Defocus", 4, 3 ** 0.5), 4: ("Ast. 0", 6, 6 ** 0.5),
                   5: ("Ast. 45", 5, 6 ** 0.5), 6: ("Coma x", 8, 8 ** 0.5),
                   7: ("Coma y", 7, 8 ** 0.5), 8: ("Sph", 11, 5 ** 0.5)}

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._c = None
        self._z0 = self._nz = 0
        self._map = {}                                # pf index -> (Noll name, factor)

    def golden_check(self) -> list[str]:
        """Differences between SHSWorks and the frozen configuration lab/shs_golden/golden.yaml (A-26, 6 Nov 2026);
        a tuned exposure is allowed. Uses its own short TCP/IP connection, before the sensor connects."""
        from relay_align.lab import shs_golden as sg
        from relay_align.lab.shs_robust import ShsLink
        s = ShsLink(host=self.cfg["host"], port=self.cfg["port"], timeout_s=self.cfg.get("timeout_s", 30))
        s.connect()
        try:
            return [b for b in sg.check(s, sg.load()) if not b.startswith("camera SHU")]
        finally:
            s.close()

    def open(self) -> str:
        from relay_align.lab.vendor.shsworks_tcpip import ShsClient
        if self.cfg.get("require_golden", False):
            bad = self.golden_check()
            if bad:
                raise RuntimeError("SHSWorks is not on the frozen configuration (run "
                                   "'python -m relay_align.lab.shs_golden apply', then 'tune'): " + "; ".join(bad))
        self._c = ShsClient(server_port=self.cfg["port"], server_host=self.cfg["host"], quiet=True)
        self._c.connect()
        # the vendor client waits forever: a hung SHSWorks must become an error
        self._c._sockobj.settimeout(self.cfg.get("timeout_s", 30))
        self._z0 = self._c.get_first_zernike_index()
        self._nz = self._c.get_number_of_zernikes()
        self._c.select_pf_items(list(range(self._z0, self._z0 + self._nz)))
        names = self._c.get_pf_names()
        zn = names[self._z0:self._z0 + self._nz] if len(names) > self._z0 else names
        if self.cfg["zernike_nomenclature"] != "iso":
            raise ValueError("only SHSWorks 'ISO 10110-5' Zernikes are supported")
        scale = self.cfg["zernike_units_to_nm"] * self.cfg["zernike_sign"]
        self._map = {}
        for k, name in enumerate(zn):
            if k not in self.ISO_TO_NOLL:
                continue
            frag, noll, norm = self.ISO_TO_NOLL[k]
            if frag not in str(name):                 # nomenclature changed in SHSWorks?
                raise RuntimeError(f"SHSWorks Zernike #{k} is '{name}', expected '{frag}...': "
                                   "set Zernike type ISO 10110-5 in SHSWorks")
            self._map[self._z0 + k] = (f"Z{noll}", scale / norm)
        if self._nz < 9:
            raise RuntimeError(f"SHSWorks gives {self._nz} Zernikes: set degree >= 2 (9 terms)")
        return (f"SHSWorks {self._c.get_shsworks_version()}, {self._nz} Zernike items: "
                + ", ".join(str(n) for n in zn[:12]))

    def zernikes_nm(self) -> dict[str, float]:
        """Noll RMS coefficients in nm, Zemax sign convention."""
        self._c.select_field(self.MEASUREMENT_FIELD)   # grab goes to the ACTIVE field
        self._c.grab_org()
        vals = self._c.evaluation()
        return {name: float(vals[i]) * f for i, (name, f) in self._map.items()}

    def freerun(self) -> bool:
        """State of 'Keep SHS in freerun' (grabs work with it on, as in plico)."""
        return bool(self._c.get_shs_freerun_state())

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


# =============================================================== deformable mirror
class AlpaoDM:
    """ALPAO DM through the ASDK SWIG wrapper (Gbit interface, or the SDK simulator).

    The SDK looks for <serial>.acfg in ./, ../, then $ACECFG: we point ACECFG to a
    private folder holding only our mirror, and refuse to open it if the .acfg
    does not name the expected IP (other DMs share the lab network).
    """

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._dm = None
        self.n_act = 0

    def _check_acfg(self, cfg_dir: Path) -> str:
        serial = self.cfg["serial"]
        for d in (Path.cwd(), Path.cwd().parent):
            if (d / f"{serial}.acfg").exists():
                raise RuntimeError(f"{d / serial}.acfg would shadow {cfg_dir}: remove it")
        acfg = (cfg_dir / f"{serial}.acfg").read_text().split()
        kv = dict(zip(acfg[::2], acfg[1::2]))
        if kv.get("interface") == "sim":
            return "simulated interface"
        ip = kv.get("ip")
        if ip in self.cfg.get("forbidden_ips", []) or ip != self.cfg["ip"]:
            raise RuntimeError(f"{serial}.acfg points to {ip}, expected {self.cfg['ip']}: refusing")
        return f"{kv.get('interface')} {ip}"

    def open(self) -> str:
        import importlib
        import os
        import sys
        sdk = Path(self.cfg["sdk_dir"])
        cfg_dir = Path(self.cfg["config_dir"])
        where = self._check_acfg(cfg_dir)
        os.environ["ACECFG"] = str(cfg_dir)
        os.add_dll_directory(str(sdk))
        # ASDK loads ait_<interface>.dll with a plain LoadLibrary: it needs PATH
        os.environ["PATH"] = str(sdk) + os.pathsep + os.environ.get("PATH", "")
        if str(sdk) not in sys.path:
            sys.path.insert(0, str(sdk))
        asdk = importlib.import_module(f"asdk{sys.version_info.major}{sys.version_info.minor}")
        self._dm = asdk.DM(self.cfg["serial"])
        self.n_act = int(self._dm.Get("NbOfActuator"))
        if self.n_act == 0:
            raise RuntimeError(f"{self.cfg['serial']} did not initialise (check power and network)")
        return f"DM {self.cfg['serial']} ({where}), {self.n_act} actuators"

    def get(self, name: str) -> float:
        return float(self._dm.Get(name))

    def send(self, cmd) -> None:
        """Normalised commands, one per actuator, clipped to +-max_cmd."""
        cmd = np.clip(np.asarray(cmd, float), -self.cfg["max_cmd"], self.cfg["max_cmd"])
        if cmd.shape != (self.n_act,):
            raise ValueError(f"expected {self.n_act} commands, got {cmd.shape}")
        self._dm.Send(cmd.tolist())

    def reset(self) -> None:
        self._dm.Reset()

    def close(self) -> None:
        if self._dm is not None:
            self._dm.Reset()
            self._dm = None                           # the wrapper releases on deletion


def make_dm(cfg: dict) -> AlpaoDM:
    """The DM is kept out of make_devices until it is inserted in the bench."""
    return AlpaoDM(cfg["devices"]["dm"])


def make_devices(cfg: dict, bench=None) -> dict:
    """Instrument objects from the config; `bench` (SimBench) forces simulation."""
    d = cfg["devices"]
    if bench is not None:
        return {"cam1": SimCamera(d["cam1"], bench), "shs": SimShs(d["shs"], bench),
                "stages": SimStages(d["stages"], bench)}
    devs = {"cam1": VimbaCamera(d["cam1"]), "shs": ShsWorksSensor(d["shs"])}
    if d["stages"]["backend"] != "none":              # SHS on a fixed mount: no stages
        devs["stages"] = KinesisStack(d["stages"])
    return devs
