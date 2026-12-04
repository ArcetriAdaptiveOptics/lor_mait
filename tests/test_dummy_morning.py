"""Dummy LOR morning routine without hardware: simulated stages, setup and calibration files, camera setup on a fake."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lor_mait.dummy_wfs import board_setup as BS  # noqa: E402
from lor_mait.dummy_wfs.stages import SimStage, make_stage, mid_travel  # noqa: E402


def test_make_stage_backends():
    assert make_stage({"backend": "none"}) is None
    s = make_stage({"backend": "none", "sim_axes": ["A", "B"], "sim_travel": {"A": [-5, 5], "B": [-2, 2]}},
                   simulate=True)
    assert isinstance(s, SimStage) and s.axes == ["A", "B"]
    assert mid_travel(s) == {"A": 0.0, "B": 0.0}
    with pytest.raises(ValueError):
        make_stage({"backend": "magic"})


def test_sim_stage_needs_reference_and_limits():
    s = SimStage({"sim_axes": ["1"], "sim_travel": {"1": [0, 13]}, "reference_mode": "FRF"})
    s.open()
    with pytest.raises(RuntimeError):
        s.move({"1": 6.5})
    s.reference()
    assert s.is_referenced() == {"1": True}
    assert s.move({"1": 6.5}) == {"1": 6.5}
    with pytest.raises(ValueError):
        s.move({"1": 14})


def test_resolve_position():
    lim = {"A": (-5.0, 5.0), "B": (0.0, 10.0)}
    assert BS.resolve_position("mid", ["A", "B"], lim) == {"A": 0.0, "B": 5.0}
    assert BS.resolve_position({"A": 1.0, "B": "mid"}, ["A", "B"], lim) == {"A": 1.0, "B": 5.0}
    with pytest.raises(ValueError):
        BS.resolve_position({"A": 6.0}, ["A", "B"], lim)
    with pytest.raises(ValueError):
        BS.resolve_position({"C": 0.0}, ["A", "B"], lim)


def test_pick_and_load_setup(tmp_path):
    (tmp_path / "20261201_0900_a.yaml").write_text("devices: {psm: {position: mid}}\n")
    (tmp_path / "20261203_0900_b.yaml").write_text("devices: {psm: {position: mid}, ref_wfs_cam: {roi: [0, 0, 64, 64]}}\n")
    assert BS.pick_setup("last", {}, tmp_path).name == "20261203_0900_b.yaml"
    assert BS.pick_setup("default", {"board_setup_default": "20261201_0900_a.yaml"}, tmp_path).name.endswith("_a.yaml")
    assert BS.pick_setup("default", {}, tmp_path).name.endswith("_b.yaml")          # no default -> newest
    with pytest.raises(FileNotFoundError):
        BS.pick_setup("default", {"board_setup_default": "missing.yaml"}, tmp_path)
    bad = tmp_path / "bad.yaml"; bad.write_text("devices: {ref_wfs_cam: {roi: [0, 0, 64]}}\n")
    with pytest.raises(ValueError):
        BS.load_setup(bad)


def test_repo_default_setup_loads():
    cfg = yaml.safe_load((ROOT / "dummy_wfs/config/lab_config.yaml").read_text(encoding="utf-8"))
    s = BS.load_setup(BS.pick_setup("default", cfg))
    # the default changes with the bench (4 Dec 15:54: pupil centred, FCO at min |Z4|): it must resolve inside the travel
    d = cfg["devices"]
    for name in ("fco", "psm"):
        lim = {str(k): tuple(v) for k, v in d[name]["sim_travel"].items()} if isinstance(d[name]["sim_travel"], dict)             else {str(ax): tuple(d[name]["sim_travel"]) for ax in d[name]["sim_axes"]}
        BS.resolve_position(s["devices"][name]["position"], [str(a) for a in d[name]["sim_axes"]], lim)


def _psm_cal(**kw):
    d = {"kind": "psm_pupil", "created": "2026-12-01", "psm_axes": ["A", "B"], "psm_units": "mrad",
         "pupil_units": "px", "reference_psm": {"A": 0, "B": 0}, "reference_pupil": [2256, 2256],
         "matrix": [[100.0, 2.0], [-1.0, 98.0]]}
    d.update(kw)
    return d


def test_calibrations(tmp_path):
    import datetime as dt
    assert BS.load_calibration("psm", {}, folder=tmp_path)["status"] == "MISSING"
    (tmp_path / "20261201_1000_psm.yaml").write_text(yaml.safe_dump(_psm_cal()))
    c = BS.load_calibration("psm", {}, folder=tmp_path, today=dt.date(2026, 12, 4))
    assert c["status"] == "OK" and c["age_days"] == 3
    assert np.allclose(np.array(c["inverse"]) @ np.array(c["data"]["matrix"]), np.eye(2))
    (tmp_path / "20261202_1000_psm.yaml").write_text(yaml.safe_dump(_psm_cal(matrix=[[1, 2], [2, 4]])))
    assert BS.load_calibration("psm", {}, folder=tmp_path)["status"] == "INVALID"          # newest is singular
    assert BS.load_calibration("psm", {"calibration_default": {"psm": "20261201_1000_psm.yaml"}},
                               folder=tmp_path)["status"] == "OK"
    f = tmp_path / "fco"; f.mkdir()
    (f / "x.yaml").write_text(yaml.safe_dump({"kind": "fco_z4", "fco_axis": "1", "fco_units": "mm",
                                              "z4_units": "nm", "slope": 0.0, "z4_zero_position": 6.5}))
    assert BS.load_calibration("fco", {}, folder=f)["status"] == "INVALID"                  # zero slope


class _Feat:
    def __init__(self, v, lo=0, hi=4512, inc=1):
        self.v, self.lo, self.hi, self.inc = v, lo, hi, inc

    def get(self): return self.v
    def set(self, v): self.v = v
    def get_range(self): return self.lo, self.hi
    def get_increment(self): return self.inc


class _FakeVimba:
    """Only what apply_camera_setup uses of VimbaCamera."""

    def __init__(self):
        self.cam = type("C", (), {})()
        for n, v, inc in (("OffsetX", 0, 8), ("OffsetY", 0, 2), ("Width", 4512, 8), ("Height", 4512, 2)):
            setattr(self.cam, n, _Feat(v, 0, 4512, inc))
        self.cam.WidthMax = _Feat(4512); self.cam.HeightMax = _Feat(4512)
        self.cam.Gain = _Feat(0.0, 0.0, 24.0)
        self.fmt, self.exp = "Mono8", 1000.0

    def set_pixel_format(self, f): self.fmt = f
    def pixel_format(self): return self.fmt
    def set_full_frame(self):
        self.cam.OffsetX.set(0); self.cam.OffsetY.set(0); self.cam.Width.set(4512); self.cam.Height.set(4512)
    def auto_off(self): pass
    def set_exposure_us(self, us): self.exp = us; return us
    def get_exposure_us(self): return self.exp
    def has(self, n): return hasattr(self.cam, n)
    def packet_size(self): return 9000


def test_apply_camera_setup_reads_back_and_snaps():
    cam = _FakeVimba()
    r = BS.apply_camera_setup(cam, {"pixel_format": "Mono8", "exposure_us": 4987, "gain_db": 3.0,
                                    "roi": [1003, 1001, 1001, 1001]})
    assert r["read_back"]["roi"] == [1000, 1000, 1000, 1000]          # increments 8 / 2
    assert r["read_back"]["exposure_us"] == 4987 and r["read_back"]["gain_db"] == 3.0
    assert any("ROI read back" in w for w in r["warnings"])
    r = BS.apply_camera_setup(cam, {"exposure_us": 4987, "gain_db": 30.0, "roi": None})
    assert r["read_back"]["roi"] == [0, 0, 4512, 4512] and r["read_back"]["gain_db"] == 24.0
    assert any("clipped" in w for w in r["warnings"])


def test_frame_stats():
    img = np.zeros((10, 10)); img[0, 0] = 255
    s = BS.frame_stats(img, 255)
    assert s["max_over_fs"] == 1.0 and s["saturated_fraction"] == 0.01 and s["n_saturated"] == 1


def test_routine_simulated(tmp_path):
    sys.path.insert(0, str(ROOT / "dummy_wfs" / "scripts"))
    import morning_routine as MR
    cfg = yaml.safe_load((ROOT / "dummy_wfs/config/lab_config.yaml").read_text(encoding="utf-8"))
    cfg["session"]["log_dir"] = str(tmp_path)                      # run folder in tmp, not in data/
    cf = tmp_path / "cfg.yaml"; cf.write_text(yaml.safe_dump(cfg))
    rc = MR.main(["--simulate", "--config", str(cf), "--stretch-cycles", "2", "--note", "pytest"])
    run = next(tmp_path.glob("*/*_dummy_morning_sim"))
    res = json.loads((run / "routine.json").read_text())
    assert rc == 0
    s = res["summary"]
    assert s["1_fco_homing"] == "OK" and s["2_psm_stretch"] == "OK" and s["3_board_setup"] == "OK"
    assert len(res["steps"]["2_psm_stretch"]["moves"]) == 2 * 2 * 2          # cycles x axes x ends
    setup = BS.load_setup(BS.pick_setup("default", cfg))["devices"]
    for name in ("psm", "fco"):                                       # read back = the positions of the default setup
        want = BS.resolve_position(setup[name]["position"], [str(a) for a in cfg["devices"][name]["sim_axes"]],
                                   {str(a): (0.0, 26.0) for a in cfg["devices"][name]["sim_axes"]})
        got = res["steps"]["3_board_setup"]["devices"][name]["read_back"]
        if setup[name]["position"] == "mid":
            continue                                                  # mid of the simulated travel, not of (0, 26)
        assert got == pytest.approx(want)
    assert res["steps"]["3_board_setup"]["devices"]["ref_wfs_cam"]["status"] == "SKIPPED"
    has = {lp: any((ROOT / "dummy_wfs/calibration" / lp).glob("*.yaml")) for lp in ("psm", "fco")}
    assert s["4_cal_psm"] == ("OK" if has["psm"] else "MISSING") and s["4_cal_fco"] == ("OK" if has["fco"] else "MISSING")


def test_full_scale():
    assert BS.full_scale("Mono8") == 255 and BS.full_scale("Mono12") == 4095 and BS.full_scale("Mono10") == 1023
    with pytest.raises(ValueError):
        BS.full_scale("RGB8")


class _FakeAFG:
    """SCPI subset of the AFG1062 used by AFGStage; records every write. Every `empty_every`-th query answers ""
    (as the real one does now and then, 4 Dec 2026)."""

    def __init__(self, imp="9.9E+37", empty_every=0):
        self.empty_every, self.nq = empty_every, 0
        self.s = {1: {"on": False, "off": 5.0, "shape": "SIN", "imp": imp}, 2: {"on": False, "off": 5.0, "shape": "DC", "imp": imp}}
        self.writes, self.timeout = [], 0

    def query(self, c):
        import re
        self.nq += 1
        if self.empty_every and self.nq % self.empty_every == 0:
            return ""
        if c == "*IDN?": return "TEKTRONIX,AFG1062,2328557,SCPI:99.0 FV:V1.1.0"
        if c == "SYSTem:ERRor?": return '0,"No error"'
        n = int(re.search(r"\d", c).group()); ch = self.s[n]
        if "STATe?" in c: return "1" if ch["on"] else "0"
        if "IMPedance?" in c: return ch["imp"]
        if "SHAPe?" in c: return ch["shape"]
        if "OFFSet?" in c: return f"{ch['off']:.6e}"
        raise ValueError(c)

    def write(self, c):
        import re
        self.writes.append(c); n = int(re.search(r"\d", c).group()); ch = self.s[n]; v = c.split()[-1]
        if "STATe" in c: ch["on"] = v == "ON"
        elif "SHAPe" in c: ch["shape"] = v
        elif "OFFSet" in c: ch["off"] = float(v)

    def close(self): pass


def _afg(monkeypatch, fake):
    import types
    from lor_mait.dummy_wfs.stages import AFGStage
    monkeypatch.setitem(sys.modules, "pyvisa", types.SimpleNamespace(ResourceManager=lambda: types.SimpleNamespace(open_resource=lambda r: fake)))
    s = AFGStage({"resource": "USB0::X", "expected_idn_contains": "AFG1062", "channels": {"A": 1, "B": 2},
                  "v_min": 0, "v_max": 10, "max_step_V": 0.5, "step_delay_s": 0})
    return s


def test_afg_stage_ramps_and_limits(monkeypatch):
    fake = _FakeAFG(); s = _afg(monkeypatch, fake); s.open()
    got = s.move({"A": 5.0})
    assert got["A"] == 5.0 and fake.s[1]["on"] and fake.s[1]["shape"] == "DC"
    w = [c for c in fake.writes if c.startswith("SOURce1:VOLT") or c.startswith("OUTPut1")]
    assert w[0].endswith("OFFSet 0.0000") and w[1] == "OUTPut1:STATe ON"           # off -> on at 0 V, then ramp
    steps = [float(c.split()[-1]) for c in w[2:]]
    assert len(steps) == 10 and max(np.diff([0.0] + steps)) <= 0.5 + 1e-9 and steps[-1] == 5.0
    with pytest.raises(ValueError):
        s.move({"A": 10.5})
    off = s.switch_off()
    assert off["A"] == 0.0 and not fake.s[1]["on"] and not fake.s[2]["on"]


def test_afg_stage_refuses_50_ohm(monkeypatch):
    s = _afg(monkeypatch, _FakeAFG(imp="50"))
    with pytest.raises(RuntimeError, match="high-Z"):
        s.open()


def test_afg_stage_survives_empty_answers(monkeypatch):
    fake = _FakeAFG(empty_every=4); s = _afg(monkeypatch, fake); s.open()
    assert s.move({"A": 5.0, "B": 2.0}) == {"A": 5.0, "B": 2.0}
    assert any("retry" in l for l in s.log)


def test_frame_stats_hot_pixel():
    """An isolated full-scale pixel is a hot pixel, a saturated spot (neighbours bright) is light."""
    img = np.zeros((20, 20)); img[3, 4] = 4095                      # hot pixel
    s = BS.frame_stats(img, 4095)
    assert s["n_saturated"] == 1 and s["n_hot"] == 1 and s["n_saturated_light"] == 0 and s["max_light_over_fs"] == 0.0
    img[10:13, 10:13] = 4095                                         # saturated spot
    s = BS.frame_stats(img, 4095)
    assert s["n_hot"] == 1 and s["n_saturated_light"] == 9


def _synthetic_shs(scale=1.0, pupil=(0.3, -0.2), n=13, rot_deg=0.5, shape=(2200, 2200)):
    """Gaussian spots on a lattice of pitch scale * design pitch, flux = Gaussian envelope centred at `pupil`
    (lenslet units from the lenslet of index (0, 0) at the image centre)."""
    from lor_mait.dummy_wfs.shs import LensletArray
    p = LensletArray().pitch_px * scale
    th = np.radians(rot_deg); A = p * np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    c = np.array(shape[::-1]) / 2.0
    img = np.zeros(shape)
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    for i in range(-n // 2, n // 2 + 1):
        for j in range(-n // 2, n // 2 + 1):
            fl = np.exp(-((i - pupil[0]) ** 2 + (j - pupil[1]) ** 2) / (2 * 3.0 ** 2))
            if fl < 0.05:
                continue
            x, y = c + A @ np.array([i, j])
            sl = (slice(int(y) - 12, int(y) + 13), slice(int(x) - 12, int(x) + 13))
            img[sl] += 3000 * fl * np.exp(-((xx[sl] - x) ** 2 + (yy[sl] - y) ** 2) / (2 * 2.5 ** 2))
    return img


def test_shs_synthetic_grid():
    from lor_mait.dummy_wfs.shs import analyse
    r = analyse(_synthetic_shs(scale=0.97, pupil=(0.3, -0.2)), 4095, thr=0.03)
    assert abs(r["scale_vs_lenslet"] - 0.97) < 2e-3
    assert r["z4_nm"] < 0                                            # spots closer than the lenslets: converging, Z4 < 0
    assert abs(r["rotation_deg"] - 0.5) < 0.1
    frac = (np.array(r["pupil_frac"]) - np.array([0.3, -0.2])) % 1.0
    assert np.all(np.minimum(frac, 1 - frac) < 0.05)                 # pupil offset found modulo one lenslet
    r1 = analyse(_synthetic_shs(scale=1.03), 4095, thr=0.03)
    assert r1["z4_nm"] > 0
