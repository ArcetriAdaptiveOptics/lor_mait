"""Repeatable SHS (Optocraft SHR4-075-GE + SHSWorks 12.003) measurements through the TCP/IP data link.

Rules (.claude/CLAUDE_SHSWorks_ripetibilita.md, log 20261105): no Auto / Dynamic parameter while measuring; every
parameter written is read back and compared; every evaluation error code is kept (never logged as a valid
measurement); raw frames are saved so that any evaluation can be repeated offline (load the .big, evaluate).

`ShsLink` subclasses the vendored SDK client (relay_align/lab/vendor/shsworks_tcpip, not edited) and adds:
  - a JID check on every answer (the SDK does not check it) and a socket timeout;
  - `evaluate()` that returns the error code instead of raising, with the pass-fail items by index;
  - write-and-verify for .par parameters and camera tokens;
  - raw frames: `grab_save()` / `load_eval()` (field 33 ORG as .big), darks in field 34.
The frozen configuration ("golden") is lab/shs_golden/golden.par + golden_camera.json (relay_align.lab.shs_golden).
"""
from __future__ import annotations

import math
import re
import time
from pathlib import Path

import numpy as np

from relay_align.lab.vendor.shsworks_tcpip import ShsClient
from relay_align.lab.vendor.shsworks_tcpip.answer_processing import _split_answer, _to_number
from relay_align.lab.vendor.shsworks_tcpip.shsworks_error import SHSWorksError

FIELD_MEAS, FIELD_DARK = 33, 34
# pass-fail items used for the quality gating (manual 3.5, SHSWorks 11.022 and 12.x numbering)
PF = {0: "wf_pv", 1: "wf_rms", 2: "rec_rms_err", 3: "corr_pv", 4: "corr_rms", 5: "zern_pv", 6: "zern_rms",
      7: "abs_tilt_mrad", 9: "abs_tilt_x_mrad", 10: "abs_tilt_y_mrad", 15: "R_wf_mm", 44: "area_cov",
      45: "max_gray", 46: "n_spots", 105: "temp_cam_C", 108: "zern_resid_rms", 172: "rec_max_err",
      254: "sf_cx_mm", 255: "sf_cy_mm", 256: "sf_w_mm", 257: "sf_h_mm", 266: "zfit_diam_mm", 267: "zfit_cx_mm",
      268: "zfit_cy_mm"}
ZERN_NAMES = ["C0", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]   # ISO 10110-5 (Fringe), um


class ShsLink(ShsClient):
    def __init__(self, host: str = "localhost", port: int = 29800, timeout_s: float = 30.0):
        super().__init__(server_port=port, quiet=True, server_host=host)
        self.timeout_s = timeout_s

    # ------------------------------------------------------------------ transport
    def connect(self):
        super().connect()
        self._sockobj.settimeout(self.timeout_s)

    def send_command(self, mid, *args):
        jid = self.jid                                    # _command_str uses self.jid before the increment
        ans = super().send_command(mid, *args)
        got = _split_answer(ans)[1]
        if not got.startswith("JID=") or int(got[4:]) != jid:
            raise SHSWorksError(f"JID mismatch: sent {jid}, answer {ans!r}")
        return ans

    def raw(self, mid: int, *args) -> str:
        """Command not wrapped by the SDK (46-55): JID checked, error code checked."""
        return self.send_command(mid, *args)

    # ------------------------------------------------------------------ state
    def state(self) -> str:
        return _split_answer(self.raw(55))[4]

    def version(self) -> str:
        return self.get_shsworks_version()

    def cam(self) -> dict:
        return self.get_cam_settings()["SHS"]

    def genicam(self, name: str) -> str:
        return _split_answer(self.raw(46, f"SHS:{name}"))[4].split("=", 1)[1]

    def set_genicam(self, name: str, value) -> str:
        self.raw(47, f"SHS:{name}={value}")
        return self.genicam(name)

    def set_cam(self, token: str, value, rtol: float = 0.02) -> float:
        """Write one SHS camera token (SHU, AVE, GAI, ASH, TRI), read it back, raise if different.
        GAI goes through the GenICam feature 'Gain' (MID 47): the MID 10 token GAI is NOT applied to the camera
        (log 20261105, gain_check.py) although MID 09 reads it back for a while."""
        if token == "GAI":
            got = float(self.set_genicam("Gain", value))
            time.sleep(0.3)
            if not math.isclose(got, float(value), rel_tol=rtol):     # MID 09 GAI follows only after a grab
                raise RuntimeError(f"camera gain: wrote {value}, GenICam reads {got}")
            return got
        self.set_cam_setting("SHS", token, value)
        got = self.cam()[token]
        if not math.isclose(float(got), float(value), rel_tol=rtol, abs_tol=1e-9):
            raise RuntimeError(f"camera {token}: wrote {value}, reads {got}")
        return got

    def par(self, name: str):
        return self.get_par(name)

    def pars(self, names) -> dict:
        return {n: self.get_par(n) for n in names}

    def set_par_checked(self, name: str, value, rtol: float = 1e-6):
        self.set_par(name, value)
        got = self.get_par(name)
        ok = (math.isclose(float(got), float(value), rel_tol=rtol, abs_tol=1e-12)
              if isinstance(got, (int, float)) else str(got) == str(value))
        if not ok:
            raise RuntimeError(f"par {name}: wrote {value}, reads {got}")
        return got

    def temperature(self) -> float:
        return float(self.cam()["TEM"])

    # ------------------------------------------------------------------ pass-fail items
    def use_items(self, items) -> list[int]:
        """Activate exactly these pass-fail items (+ the Zernikes); returns the active index list."""
        z0, nz = self.get_first_zernike_index(), self.get_number_of_zernikes()
        want = sorted(set(items) | set(range(z0, z0 + nz)))
        cur = set(self.get_pf_indices())
        for i in sorted(cur - set(want)):
            self.set_pf_item_use(i, 0)
        for i in want:
            if i not in cur:
                self.set_pf_item_use(i, 1)
        got = self.get_pf_indices()
        if sorted(got) != want:
            raise RuntimeError(f"pass-fail items: wanted {want}, active {got}")
        self._items, self._z0, self._nz = got, z0, nz
        return got

    # ------------------------------------------------------------------ measurement
    def evaluate(self) -> dict:
        """MID 04. Returns {'code', 'msg', 'items' {name: value}, 'zern_um' [C0..], 't'}; never raises on an
        evaluation error (code != 1), the caller gates on 'code'."""
        t = time.time()
        try:
            ans = self.send_command(4)
        except SHSWorksError as e:
            m = re.search(r"(-?\d+)=([^\n|]*)", str(e).split("\n", 1)[-1])
            return {"code": int(m.group(1)) if m else -999, "msg": str(e), "items": {}, "zern_um": [], "t": t}
        parts = _split_answer(ans)
        code, msg = parts[3].split("=", 1)
        vals = parts[4].split(";") if len(parts) > 4 and parts[4] else []
        out, zern = {}, []
        for idx, v in zip(self._items, vals):
            try:
                x = _to_number(v.strip())
            except ValueError:
                x = float("nan")
            if self._z0 <= idx < self._z0 + self._nz:
                zern.append(float(x))
            else:
                out[PF.get(idx, f"pf{idx}")] = float(x)
        return {"code": int(code), "msg": msg, "items": out, "zern_um": zern, "t": t}

    def grab(self, field: int = FIELD_MEAS) -> None:
        self.select_field(field)
        self.grab_org()
        if field != FIELD_MEAS:
            self.select_field(FIELD_MEAS)

    def save_field(self, path: Path, field: int = FIELD_MEAS) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.select_field(field)
        self.save_file(str(path), "ORG")
        if field != FIELD_MEAS:
            self.select_field(FIELD_MEAS)
        return path

    def grab_save(self, path: Path, field: int = FIELD_MEAS) -> Path:
        self.grab(field)
        return self.save_field(path, field)

    def load_frame(self, path: Path, field: int = FIELD_MEAS) -> None:
        self.select_field(field)
        self.load_file(str(path), "ORG")
        if field != FIELD_MEAS:
            self.select_field(FIELD_MEAS)

    def load_eval(self, path: Path) -> dict:
        """Re-evaluate a saved raw frame with the current parameters."""
        self.load_frame(path)
        return self.evaluate()


class DialogWatch:
    """Background thread: clicks OK on SHSWorks modal 'Error' message boxes (they block the TCP/IP link until
    closed, manual 6.1.1.5) and records their text. Use while 'Settings/Plots/Misc./Print -> Messages' is on;
    the evaluation then returns its error code instead of hanging."""

    def __init__(self, exe: str = "SHSWorksCS.exe", period_s: float = 0.5):
        import subprocess
        import threading
        out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {exe}", "/FO", "CSV", "/NH"],
                             capture_output=True, text=True).stdout
        self.pid = int(out.split(",")[1].strip('"')) if exe in out else None
        self.period_s, self.closed, self._stop = period_s, [], threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def __enter__(self):
        if self.pid:
            self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        return False

    def _run(self):
        import ctypes
        import ctypes.wintypes as w
        u = ctypes.windll.user32
        def txt(h):
            n = u.GetWindowTextLengthW(h); b = ctypes.create_unicode_buffer(n + 1); u.GetWindowTextW(h, b, n + 1)
            return b.value
        def cls(h):
            k = ctypes.create_unicode_buffer(64); u.GetClassNameW(h, k, 64); return k.value
        PROC = ctypes.WINFUNCTYPE(ctypes.c_bool, w.HWND, w.LPARAM)
        while not self._stop.is_set():
            tops = []
            def cb(h, _):
                p = w.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
                if p.value == self.pid and u.IsWindowVisible(h) and cls(h) == "#32770" and txt(h).startswith("Error"):   # also "Error in subtracting dark measurement!" (17 Nov)
                    tops.append(h)
                return True
            u.EnumWindows(PROC(cb), 0)
            for h in tops:
                kids = []
                u.EnumChildWindows(h, PROC(lambda c, _: kids.append(c) or True), 0)
                msg = " ".join(txt(c) for c in kids if cls(c) == "Static" and txt(c))
                ok = [c for c in kids if cls(c) == "Button" and txt(c) in ("OK", "&OK")]
                if ok:
                    u.PostMessageW(ok[0], 0x00F5, 0, 0)            # BM_CLICK
                    self.closed.append((time.time(), msg))
            time.sleep(self.period_s)


def read_frame(path: Path) -> np.ndarray:
    """Raw SHS frame (.big) as float array. Header: nx, ny, dtype key (int16 each) + one int32 = 0 (10 bytes).
    Own reader: the vendored read_big reads the int32 as np.int_, 8 bytes with numpy 2 on Windows."""
    dt_ = {1: np.int8, 2: np.int16, 4: np.int32, 20: np.float32, 24: np.float64}
    with open(path, "rb") as f:
        nx, ny, key = np.fromfile(f, dtype="<i2", count=3)
        if int(np.fromfile(f, dtype="<i4", count=1)[0]) != 0:
            raise ValueError(f"{path}: unexpected .big header")
        d = np.fromfile(f, dtype=np.dtype(dt_[int(key)]).newbyteorder("<"), count=int(nx) * int(ny))
    return d.reshape(int(ny), int(nx)).astype(float)


def noll_nm(zern_um: list[float], sign: float = -1.0) -> dict:
    """SHSWorks ISO 10110-5 (Fringe, rim amplitude, um) -> Noll RMS nm, Zemax sign (as ShsWorksSensor).
    Fringe C(k) with rim amplitude 1 = Noll Z(j) / sqrt((2 - delta_m0)(n + 1)); Noll even j = cos, odd j = sin.
    C9-C17 (trefoil, secondary astigmatism / coma / spherical, quadrafoil) need nRECZernikeOrder >= 6 (C9-C15)
    or 8 (C16, C17); with order 4 SHSWorks returns C0-C8 only (added 6 Nov 2026, log 20261106)."""
    tab = {3: ("Z4", 3 ** 0.5), 4: ("Z6", 6 ** 0.5), 5: ("Z5", 6 ** 0.5), 6: ("Z8", 8 ** 0.5),
           7: ("Z7", 8 ** 0.5), 8: ("Z11", 5 ** 0.5),
           9: ("Z10", 8 ** 0.5), 10: ("Z9", 8 ** 0.5), 11: ("Z12", 10 ** 0.5), 12: ("Z13", 10 ** 0.5),
           13: ("Z16", 12 ** 0.5), 14: ("Z17", 12 ** 0.5), 15: ("Z22", 7 ** 0.5), 16: ("Z14", 10 ** 0.5),
           17: ("Z15", 10 ** 0.5)}
    return {n: sign * 1000.0 * zern_um[k] / f for k, (n, f) in tab.items() if k < len(zern_um)}


def spot_peaks(img: np.ndarray, dark: np.ndarray | float, centre_mm: tuple, diam_mm: float, inner_mm: float,
               thr: float, px_mm: float = 3.45e-3) -> np.ndarray:
    """Brightest pixel (dark subtracted) of each spot inside the annulus inner_mm..diam_mm around centre_mm
    (SHSWorks mm: x from the left, y from the bottom row), spots = local maxima in 15 px above thr. Own metric used
    to hold the spot peak level constant (log 20261105 §9: the result depends on threshold / spot peak only)."""
    from scipy.ndimage import maximum_filter
    a = img - dark
    ny, nx = a.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    r = np.hypot(xx * px_mm - centre_mm[0], (ny - yy) * px_mm - centre_mm[1])
    sel = (a == maximum_filter(a, 15)) & (a > thr) & (r < diam_mm / 2) & (r > inner_mm / 2)
    return a[sel]
