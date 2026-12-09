"""Motorised stages of the Dummy LOR bench: S330 tip-tilt (PSM, pupil steering mirror) and L505 linear stage
(FCO, focus compensator), behind one small interface.

    from lor_mait.dummy_wfs.stages import make_stage
    psm = make_stage(cfg["devices"]["psm"])          # backend from the configuration: pi_gcs | sim | none
    psm.open(); print(psm.limits(), psm.position()); psm.move({"A": 0.0}); psm.close()

Backends (key `backend` of the device in dummy_wfs/config/lab_config.yaml):
- `pi_gcs`: Physik Instrumente controller through PIPython (GCS commands). Keys: `controller` (e.g. "E-727"),
  `interface` (`tcp` with `host` [and `port`, default 50000] | `usb` with `serial_number` | `rs232` with `com_port`
  and `baud`), `axes` (list of axis names, e.g. ["A", "B"] or ["1"]), `units` (for the log), optional
  `reference_mode` (`FRF` | `FNL` | `FPL`, for stages that need homing). Not tried on hardware yet (4 Dec 2026):
  the controllers of the S330 and L505 are still to be identified (notes/open_questions.md Q-006).
- `sim`: simulated stage (axes `axes` or `sim_axes`, travel `sim_travel: {axis: [min, max]}`), for tests and dry
  runs.
- `afg`: open-loop piezo axes driven by the DC offset of a Tektronix AFG1000 through PI amplifiers (`AFGStage`).
- `none`: not driven: make_stage returns None and the callers skip the device.

Every move waits for on-target and reads the position back; `move` returns the positions read back.
"""
from __future__ import annotations

import time
from typing import Protocol

import numpy as np


class Stage(Protocol):
    name: str
    axes: list[str]
    units: str

    def open(self) -> str: ...
    def close(self) -> None: ...
    def limits(self) -> dict[str, tuple[float, float]]: ...
    def position(self) -> dict[str, float]: ...
    def move(self, target: dict[str, float], timeout_s: float = 30.0) -> dict[str, float]: ...
    def needs_reference(self) -> bool: ...
    def reference(self, timeout_s: float = 120.0) -> dict[str, float]: ...
    def is_referenced(self) -> dict[str, bool]: ...


def mid_travel(stage: Stage) -> dict[str, float]:
    """Middle of the travel of every axis, from the limits the controller reports."""
    return {ax: 0.5 * (lo + hi) for ax, (lo, hi) in stage.limits().items()}


class SimStage:
    """Simulated stage: instant moves, travel from the configuration, reference flag per axis."""

    def __init__(self, cfg: dict, name: str = "sim"):
        self.cfg = cfg
        self.name = name
        self.axes = [str(a) for a in (cfg.get("axes") or cfg.get("sim_axes") or ["1"])]
        self.units = cfg.get("units", "")
        trav = cfg.get("sim_travel") or {}
        self._lim = {ax: tuple(map(float, trav.get(ax, (0.0, 10.0)))) for ax in self.axes}
        self._pos = {ax: self._lim[ax][0] for ax in self.axes}
        self._ref = {ax: not cfg.get("reference_mode") for ax in self.axes}
        self.moves: list[dict[str, float]] = []
        self.opened = False

    def open(self) -> str:
        self.opened = True
        return f"SIM {self.cfg.get('model', '')} axes {self.axes}"

    def close(self) -> None:
        self.opened = False

    def limits(self) -> dict[str, tuple[float, float]]:
        return dict(self._lim)

    def position(self) -> dict[str, float]:
        return dict(self._pos)

    def move(self, target: dict[str, float], timeout_s: float = 30.0) -> dict[str, float]:
        for ax, v in target.items():
            lo, hi = self._lim[ax]
            if not self._ref[ax]:
                raise RuntimeError(f"{self.name}: axis {ax} not referenced")
            if not lo <= v <= hi:
                raise ValueError(f"{self.name}: axis {ax} target {v} outside [{lo}, {hi}]")
            self._pos[ax] = float(v)
        self.moves.append(dict(target))
        return self.position()

    def needs_reference(self) -> bool:
        return bool(self.cfg.get("reference_mode"))

    def reference(self, timeout_s: float = 120.0) -> dict[str, float]:
        for ax in self.axes:
            self._ref[ax] = True
            self._pos[ax] = self._lim[ax][0] if self.cfg.get("reference_mode") == "FNL" else self._pos[ax]
        return self.position()

    def is_referenced(self) -> dict[str, bool]:
        return dict(self._ref)


class PIStage:
    """PI controller through PIPython (GCS). Lazy import: PIPython is needed only when this backend is used."""

    def __init__(self, cfg: dict, name: str = "pi"):
        self.cfg = cfg
        self.name = name
        self.axes = [str(a) for a in cfg.get("axes", [])]
        self.units = cfg.get("units", "")
        self.dev = None

    def open(self) -> str:
        try:
            from pipython import GCSDevice
        except ImportError as e:  # pragma: no cover - depends on the environment
            raise RuntimeError("PIPython is not installed in this python (pip install pipython)") from e
        c = self.cfg
        dev = GCSDevice(c.get("controller") or "")
        itf = c.get("interface")
        if itf == "tcp":
            dev.ConnectTCPIP(ipaddress=c["host"], ipport=int(c.get("port", 50000)))
        elif itf == "usb":
            dev.ConnectUSB(serialnum=str(c["serial_number"]))
        elif itf == "rs232":
            dev.ConnectRS232(comport=int(c["com_port"]), baudrate=int(c.get("baud", 115200)))
        else:
            raise ValueError(f"{self.name}: interface {itf!r} (tcp | usb | rs232)")
        self.dev = dev
        idn = dev.qIDN().strip()
        want = c.get("expected_idn_contains")
        if want and want not in idn:
            dev.CloseConnection()
            self.dev = None
            raise RuntimeError(f"{self.name}: connected to {idn!r}, expected {want!r} (wrong controller?)")
        if not self.axes:
            self.axes = list(dev.axes)
        servo = dev.qSVO(self.axes)
        off = [a for a, on in servo.items() if not on]
        if off:
            dev.SVO(off, [True] * len(off))
        return idn

    def close(self) -> None:
        if self.dev is not None:
            self.dev.CloseConnection()
            self.dev = None

    def limits(self) -> dict[str, tuple[float, float]]:
        lo, hi = self.dev.qTMN(self.axes), self.dev.qTMX(self.axes)
        return {ax: (float(lo[ax]), float(hi[ax])) for ax in self.axes}

    def position(self) -> dict[str, float]:
        return {ax: float(v) for ax, v in self.dev.qPOS(self.axes).items()}

    def _wait(self, axes: list[str], timeout_s: float) -> None:
        t_end = time.time() + timeout_s
        while time.time() < t_end:
            if all(self.dev.qONT(axes).values()):
                return
            time.sleep(0.02)
        raise TimeoutError(f"{self.name}: axes {axes} not on target within {timeout_s} s")

    def move(self, target: dict[str, float], timeout_s: float = 30.0) -> dict[str, float]:
        lim = self.limits()
        for ax, v in target.items():
            lo, hi = lim[ax]
            if not lo <= v <= hi:
                raise ValueError(f"{self.name}: axis {ax} target {v} outside [{lo}, {hi}]")
        axes = list(target)
        self.dev.MOV(axes, [float(target[a]) for a in axes])
        self._wait(axes, timeout_s)
        return self.position()

    def needs_reference(self) -> bool:
        return bool(self.cfg.get("reference_mode"))

    def is_referenced(self) -> dict[str, bool]:
        return {ax: bool(v) for ax, v in self.dev.qFRF(self.axes).items()}

    def reference(self, timeout_s: float = 120.0) -> dict[str, float]:
        mode = self.cfg.get("reference_mode")
        cmd = {"FRF": self.dev.FRF, "FNL": self.dev.FNL, "FPL": self.dev.FPL}[mode]
        cmd(self.axes)
        t_end = time.time() + timeout_s
        while time.time() < t_end:
            if self.dev.IsControllerReady() and all(self.is_referenced().values()):
                return self.position()
            time.sleep(0.1)
        raise TimeoutError(f"{self.name}: reference move ({mode}) not done within {timeout_s} s")


class AFGStage:
    """Open-loop piezo axes driven by the DC offset of a Tektronix AFG1000 (Dummy LOR: S-330 tip-tilt through two
    PI E-504.00F amplifiers, gain 10, input 0-10 V nominal, DC-OFFSET knobs at 0; user, 4 Dec 2026).

    Configuration (devices.psm): `resource` (VISA), `expected_idn_contains`, `channels` {axis: AFG channel},
    `units` V, `v_min` / `v_max` (hard limits of the AFG voltage, default 0 / 10), `max_step_V` (largest single
    change, moves are ramped, default 0.5), `step_delay_s` (default 0.02).
    Safety: refuses to run unless every channel load is high-Z (with a 50 ohm setting the open-circuit voltage at
    the amplifier input would be twice the value set); sets DC function and the offset before switching an output on;
    never sets a voltage outside [v_min, v_max]; every value is read back. No position sensor: position() is the
    AFG offset read back (the command), not the mirror angle. close() leaves the outputs as they are (the mirror
    holds); switch_off() ramps every axis down to v_min (0 V, what the amplifier sees with the output off), then
    switches the outputs off. An output that is off is switched on at v_min and ramped from there.
    """

    def __init__(self, cfg: dict, name: str = "afg"):
        self.cfg = cfg
        self.name = name
        self.ch = {str(k): int(v) for k, v in (cfg.get("channels") or {"A": 1, "B": 2}).items()}
        self.axes = list(self.ch)
        self.units = cfg.get("units", "V")
        self.vmin, self.vmax = float(cfg.get("v_min", 0.0)), float(cfg.get("v_max", 10.0))
        self.max_step = float(cfg.get("max_step_V", 0.5))
        self.delay = float(cfg.get("step_delay_s", 0.02))
        self.inst = None
        self.log: list[str] = []

    # --------------------------------------------------------------- low level
    def _q(self, cmd: str) -> str:
        """Query; the AFG1062 now and then answers with an empty string (4 Dec 15:36-15:38, error and offset
        queries, a few seconds into a sequence of writes): retried up to 5 times, 50 ms apart."""
        for k in range(5):
            r = self.inst.query(cmd).strip()
            if r:
                if k:
                    self.log.append(f"{cmd}: empty answer, retry {k} ok")
                return r
            time.sleep(0.05)
        if cmd == "SYSTem:ERRor?":
            return ""
        raise RuntimeError(f"{self.name}: no answer to {cmd!r} after 5 tries")

    def _w(self, cmd: str) -> None:
        self.inst.write(cmd)
        # the AFG1062 sometimes answers the first query after a write with an empty string (4 Dec 15:36, after
        # OUTPut ON and after an offset write that did take effect): retry; if still empty, the read-back of the
        # value (in _set / move) is the check
        err = self._q("SYSTem:ERRor?")                  # "" if no answer after the retries of _q
        self.log.append(f"{cmd} -> {err or 'no answer'}")
        if err and not err.startswith("0"):
            raise RuntimeError(f"{self.name}: '{cmd}' -> {err}")

    def output_on(self) -> dict[str, bool]:
        return {ax: self._q(f"OUTPut{c}:STATe?") in ("1", "ON") for ax, c in self.ch.items()}

    # --------------------------------------------------------------- interface
    def open(self) -> str:
        import pyvisa
        rm = pyvisa.ResourceManager()
        self.inst = rm.open_resource(self.cfg["resource"])
        self.inst.timeout = 3000
        idn = self._q("*IDN?")
        want = self.cfg.get("expected_idn_contains")
        if want and want not in idn:
            self.inst.close(); self.inst = None
            raise RuntimeError(f"{self.name}: connected to {idn!r}, expected {want!r}")
        # errors left in the queue by earlier sessions would be read by the first write and stop it (4 Dec 15:36:
        # a -102 from an unsupported query of an earlier script): read them all, which empties the queue. Not *CLS:
        # on the AFG1062 the first query after *CLS returns an empty string (15:36).
        self.stale_errors = []
        for _ in range(20):
            e = self._q("SYSTem:ERRor?")
            if e.startswith("0"):
                break
            self.stale_errors.append(e)
        for ax, c in self.ch.items():
            imp = float(self._q(f"OUTPut{c}:IMPedance?"))
            if imp < 1e6:
                self.inst.close(); self.inst = None
                raise RuntimeError(f"{self.name}: channel {c} load set to {imp} ohm, not high-Z: refusing "
                                   "(the voltage at the amplifier would be twice the value set)")
        return idn

    def close(self) -> None:
        if self.inst is not None:
            self.inst.close()
            self.inst = None

    def limits(self) -> dict[str, tuple[float, float]]:
        return {ax: (self.vmin, self.vmax) for ax in self.axes}

    def position(self) -> dict[str, float]:
        return {ax: float(self._q(f"SOURce{c}:VOLTage:LEVel:IMMediate:OFFSet?")) for ax, c in self.ch.items()}

    def _set(self, ax: str, v: float) -> float:
        c = self.ch[ax]
        self._w(f"SOURce{c}:VOLTage:LEVel:IMMediate:OFFSet {v:.4f}")
        return float(self._q(f"SOURce{c}:VOLTage:LEVel:IMMediate:OFFSet?"))

    def _enable(self, ax: str, v_start: float) -> None:
        """DC function and offset v_start set while the output is off, then output on."""
        c = self.ch[ax]
        if self._q(f"SOURce{c}:FUNCtion:SHAPe?").upper() != "DC":
            self._w(f"SOURce{c}:FUNCtion:SHAPe DC")
        self._set(ax, v_start)
        self._w(f"OUTPut{c}:STATe ON")

    def move(self, target: dict[str, float], timeout_s: float = 30.0) -> dict[str, float]:
        for ax, v in target.items():
            if not self.vmin <= v <= self.vmax:
                raise ValueError(f"{self.name}: axis {ax} target {v} V outside [{self.vmin}, {self.vmax}]")
        on = self.output_on(); pos = self.position()
        for ax, v in target.items():
            if not on[ax]:
                # output off: the amplifier input sees 0 V; switch on at 0 V (= what it sees now) and ramp from there
                self._enable(ax, max(self.vmin, 0.0)); pos[ax] = self.position()[ax]
            cur = pos[ax]
            n = max(1, int(np.ceil(abs(v - cur) / self.max_step)))
            for k in range(1, n + 1):
                self._set(ax, cur + (v - cur) * k / n)
                time.sleep(self.delay)
        got = self.position()
        for ax, v in target.items():
            if abs(got[ax] - v) > 1e-3:
                raise RuntimeError(f"{self.name}: axis {ax} read back {got[ax]} V, set {v} V")
        return got

    def switch_off(self) -> dict[str, float]:
        """Ramp every axis to v_min (0 V at the amplifier input, as with the output off), then outputs off."""
        if any(self.output_on().values()):
            self.move({ax: self.vmin for ax, on in self.output_on().items() if on})
        for ax, c in self.ch.items():
            self._w(f"OUTPut{c}:STATe OFF")
        return self.position()

    def needs_reference(self) -> bool:
        return False

    def reference(self, timeout_s: float = 120.0) -> dict[str, float]:
        return self.position()

    def is_referenced(self) -> dict[str, bool]:
        return {ax: True for ax in self.axes}


def make_stage(cfg: dict, name: str = "", simulate: bool = False) -> Stage | None:
    """The stage of a device entry of the configuration; None when its backend is `none`.
    With simulate=True a SimStage is returned for any backend other than none."""
    backend = (cfg or {}).get("backend", "none")
    name = name or cfg.get("model", "stage")
    if backend == "none" and not simulate:
        return None
    if simulate or backend == "sim":
        return SimStage(cfg, name)
    if backend == "pi_gcs":
        return PIStage(cfg, name)
    if backend == "afg":
        return AFGStage(cfg, name)
    raise ValueError(f"{name}: unknown backend {backend!r}")
