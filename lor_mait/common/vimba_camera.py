"""One Allied Vision GigE camera through Vimba (vmbpy for Vimba X, else VimbaPython of Vimba 6): single grabs and
streaming, shared by both benches (LAS: Alvium / GC1350 tools; Dummy LOR: Alvium at the REF WFS).

Lessons built in:
- incomplete frames are dropped; the status is compared with the enum, never with str() (Python 3.11 prints the
  number; log 20261106 §14);
- GVSPAdjustPacketSize at every open: the packet size is volatile and comes back at 576 or 1500 bytes after a power
  cycle, and full frames then arrive incomplete (2026-10-23; 4 Dec 2026, 46/69 complete at 1500 B against 61/61 at
  9000 B, log 20261204 §2). Needs jumbo frames on the PC network card;
- the throughput limit is optional (cfg link_limit_MBps): with jumbo packets on its own card the Alvium streams
  cleanly without it (5.96 frames/s Mono8), with 100 MB/s it drops to 4.78 frames/s (log 20261204 §2);
- the camera is chosen by ID or IP from the config, never "the first camera" (other benches' cameras share the
  network, CLAUDE.md rule 10); `expected_ip` is checked when given.

Config keys (dict, e.g. devices.cam1 of a lab_config.yaml):
    camera_id        ID (DEV_...) or IP, required
    expected_ip      optional: refuse a camera whose current IP differs
    pixel_format     e.g. "Mono8" / "Mono12"; None = leave as found
    exposure_us      optional initial exposure
    link_limit_MBps  optional: throughput limit On at this value; absent = mode left as found
    full_frame       true = offset 0, width / height max
    fps              optional: acquisition frame rate (enables the frame-rate setting)
"""
from __future__ import annotations

import socket
import struct
import threading
import time

import numpy as np


def vimba_api():
    """(System class, FrameStatus) of the installed Vimba Python API: vmbpy first, then vimba."""
    try:
        from vmbpy import FrameStatus, VmbSystem as System
    except ImportError:
        from vimba import FrameStatus, Vimba as System
    return System, FrameStatus


def ip_from_int(v: int) -> str:
    return socket.inet_ntoa(struct.pack(">I", int(v)))


class VimbaCamera:
    """Open with open(), then grab() single complete frames or start_streaming() into a latest-frame slot."""

    EXPOSURE_FEATURES = ("ExposureTime", "ExposureTimeAbs")

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self._sys = self._cam = None
        self.latest, self.n, self.bad = None, 0, 0
        self.lock = threading.Lock()

    # ------------------------------------------------------------------ open / close
    @property
    def cam(self):
        """The Vimba camera object (feature access, e.g. cam.DeviceTemperature.get())."""
        return self._cam

    def open(self) -> str:
        System, _ = vimba_api()
        self._sys = System.get_instance()
        self._sys.__enter__()
        cid = self.cfg.get("camera_id")
        if not cid:                                    # other benches' cameras are on the same network
            raise RuntimeError("camera_id is not set in the configuration")
        try:
            self._cam = self._sys.get_camera_by_id(cid)
        except Exception as e:
            raise RuntimeError(f"camera {cid} not found (cable? power? Vimba Viewer closed?)") from e
        self._cam.__enter__()
        self.check_ip()
        self.setup_link()
        if self.cfg.get("full_frame"):
            self.set_full_frame()
        if self.cfg.get("pixel_format"):
            self.set_pixel_format(self.cfg["pixel_format"])
        self.auto_off()
        if self.cfg.get("exposure_us") is not None:
            self.set_exposure_us(float(self.cfg["exposure_us"]))
        if self.cfg.get("fps") is not None:
            self.set_fps(float(self.cfg["fps"]))
        return f"camera {self._cam.get_id()} ({self._cam.get_model()})"

    def close(self) -> None:
        try:
            if self._cam is not None:
                if self._cam.is_streaming():
                    self._cam.stop_streaming()
                self._cam.__exit__(None, None, None)
        finally:
            if self._sys is not None:
                self._sys.__exit__(None, None, None)
            self._cam = self._sys = None

    # ------------------------------------------------------------------ settings
    def feature(self, name: str):
        return getattr(self._cam, name)

    def has(self, name: str) -> bool:
        return hasattr(self._cam, name)

    def check_ip(self) -> str | None:
        want = self.cfg.get("expected_ip")
        if not want or not self.has("GevCurrentIPAddress"):
            return None
        ip = ip_from_int(self._cam.GevCurrentIPAddress.get())
        if ip != want:
            raise RuntimeError(f"camera {self.cfg['camera_id']} is at {ip}, expected {want}: refusing")
        return ip

    def setup_link(self) -> None:
        """Jumbo packets (always) and the throughput limit (only when link_limit_MBps is configured)."""
        c = self._cam
        if hasattr(c, "GVSPAdjustPacketSize"):
            c.GVSPAdjustPacketSize.run()
            t0 = time.time()
            while not c.GVSPAdjustPacketSize.is_done() and time.time() - t0 < 10:
                time.sleep(0.05)
        if self.cfg.get("link_limit_MBps") is not None and hasattr(c, "DeviceLinkThroughputLimitMode"):
            c.DeviceLinkThroughputLimitMode.set("On")
            c.DeviceLinkThroughputLimit.set(int(float(self.cfg["link_limit_MBps"]) * 1e6))

    def packet_size(self) -> int | None:
        for name in ("GVSPPacketSize", "GevSCPSPacketSize"):
            if self.has(name):
                return int(self.feature(name).get())
        return None

    def set_full_frame(self) -> None:
        c = self._cam
        c.OffsetX.set(0); c.OffsetY.set(0)
        c.Width.set(c.WidthMax.get()); c.Height.set(c.HeightMax.get())

    def set_pixel_format(self, name: str) -> None:
        fmt = next((f for f in self._cam.get_pixel_formats() if str(f) == name), None)
        if fmt is None:                                # never fall back silently: full_scale depends on it
            raise RuntimeError(f"camera does not offer {name}")
        self._cam.set_pixel_format(fmt)

    def pixel_format(self) -> str:
        return str(self._cam.get_pixel_format())

    def auto_off(self) -> None:
        for name in ("ExposureAuto", "GainAuto"):
            if self.has(name):
                self.feature(name).set("Off")

    def _exposure_feature(self):
        for name in self.EXPOSURE_FEATURES:
            if hasattr(self._cam, name):
                return getattr(self._cam, name)
        raise RuntimeError("camera has no exposure feature")

    def exposure_range_us(self) -> tuple[float, float]:
        lo, hi = self._exposure_feature().get_range()
        return float(lo), float(hi)

    def set_exposure_us(self, us: float) -> float:
        """Clipped to the camera range; returns the value read back."""
        lo, hi = self.exposure_range_us()
        self._exposure_feature().set(float(np.clip(us, lo, hi)))
        return self.get_exposure_us()

    def get_exposure_us(self) -> float:
        return float(self._exposure_feature().get())

    def set_fps(self, fps: float) -> float:
        self._cam.AcquisitionFrameRateEnable.set(True)
        lo, hi = self._cam.AcquisitionFrameRate.get_range()
        self._cam.AcquisitionFrameRate.set(float(np.clip(fps, lo, hi)))
        return float(self._cam.AcquisitionFrameRate.get())

    # ------------------------------------------------------------------ frames
    def grab(self, tries: int = 8) -> np.ndarray:
        """One complete frame as float (incomplete ones are dropped)."""
        _, FrameStatus = vimba_api()
        for _ in range(tries):
            frame = self._cam.get_frame(timeout_ms=10000)
            if frame.get_status() == FrameStatus.Complete:
                return np.squeeze(frame.as_numpy_ndarray()).astype(float)
        raise RuntimeError(f"camera {self.cfg.get('camera_id')}: no complete frame in {tries}")

    def start_streaming(self, buffer_count: int = 6, dtype=np.float32, on_frame=None) -> None:
        """Stream into the latest-frame slot (frame()); incomplete frames are counted in `bad`.
        on_frame(img) is called from the Vimba thread for every complete frame, if given."""
        _, FrameStatus = vimba_api()

        def handler(cam, frame):
            if frame.get_status() == FrameStatus.Complete:
                img = np.squeeze(frame.as_numpy_ndarray()).astype(dtype)
                with self.lock:
                    self.latest, self.n = img, self.n + 1
                if on_frame is not None:
                    on_frame(img)
            else:
                with self.lock:
                    self.bad += 1
            cam.queue_frame(frame)

        self._cam.start_streaming(handler, buffer_count=buffer_count)

    def stop_streaming(self) -> None:
        if self._cam is not None and self._cam.is_streaming():
            self._cam.stop_streaming()

    def frame(self):
        """(latest complete frame or None, complete count, incomplete count)."""
        with self.lock:
            return self.latest, self.n, self.bad
