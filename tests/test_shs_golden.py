"""Hardware-free tests of the frozen SHS configuration (relay_align.lab.shs_golden) and the SHSWorks link helpers."""
from pathlib import Path

import numpy as np

from relay_align.lab import shs_golden as sg
from relay_align.lab.shs_robust import noll_nm, read_frame


def test_golden_yaml_has_no_auto_and_writes_par(tmp_path):
    g = sg.load()
    for k in ("bSFAutoOffset", "bSFAutoThreshold", "bSFAutoSpotSize", "bSFDynamicAdaption", "bSFDynamicAdaptionOffset",
              "dSFIntClipping", "bRECBadSpotCorrection"):
        assert g["par"][k] == 0, k
    assert g["par"]["nRECZernikeAreaType"] == 1 and g["par"]["nSFSpotAzimutalCorr"] == 2
    p = tmp_path / "g.par"
    h = sg.write_par(g, p)
    txt = p.read_bytes().decode("cp1252")
    assert txt.startswith("SHSWorks Version") and "SHS_PAR start" in txt and txt.rstrip().endswith("SHS_PAR end")
    assert "[nSFSpotThreshold]" in txt and "\r\n" in txt
    assert h == sg.sha256(p) and len(h) == 64
    assert sg.write_par(g, tmp_path / "g2.par") == h          # deterministic


def test_gate():
    g = {"full_scale": 4095, "gates": {"n_spots": 900, "n_spots_tol": 0, "zfit_diam_mm": 2.6,
                                       "max_gray_frac": [0.5, 0.9], "rec_rms_err_max_um": 1.0}}
    ok = {"code": 1, "msg": "Ok!", "items": {"n_spots": 900, "zfit_diam_mm": 2.6, "max_gray": 3000, "rec_rms_err": 0.01}}
    assert sg.gate(ok, g) == []
    assert sg.gate({**ok, "code": 47, "msg": "Error: absolut tilt"}, g)[0].startswith("code 47")
    assert any("n_spots" in w for w in sg.gate({**ok, "items": {**ok["items"], "n_spots": 899}}, g))
    assert any("max grey" in w for w in sg.gate({**ok, "items": {**ok["items"], "max_gray": 4094}}, g))


def test_noll_conversion():
    z = noll_nm([0, 0, 0, 3 ** 0.5 / 1000, 6 ** 0.5 / 1000, 0, 0, 0, 0])   # 1 nm Noll Z4 and Z6 in Fringe um
    assert abs(z["Z4"] + 1) < 1e-12 and abs(z["Z6"] + 1) < 1e-12 and z["Z5"] == 0


def test_read_big(tmp_path):
    a = (np.arange(12, dtype=np.int32).reshape(3, 4))
    f = tmp_path / "x.big"
    f.write_bytes(np.array([4, 3, 4], "<i2").tobytes() + np.array([0], "<i4").tobytes() + a.astype("<i4").tobytes())
    assert np.array_equal(read_frame(f), a.astype(float))


def test_load_source_overrides():
    g0 = sg.load()
    g = sg.load(source="SLS201")
    assert g["source"] == "SLS201" and g0["source"] is None
    assert g["gates"]["n_spots"] == g["sources"]["SLS201"]["n_spots"]
    assert g["camera"]["exposure_us"] == g["sources"]["SLS201"]["exposure_us"]
    assert g["par"] == g0["par"]                                  # the .par parameters do not depend on the source
    assert sg.load(source="HeNe")["gates"]["n_spots"] == g0["gates"]["n_spots"]
    import pytest
    with pytest.raises(KeyError):
        sg.load(source="nope")


def test_noll_higher_orders():
    c = [0.0] * 18
    c[9] = 8 ** 0.5 / 1000; c[16] = 10 ** 0.5 / 1000                # 1 nm Noll Z10 (cos 3t) and Z14 (cos 4t)
    z = noll_nm(c)
    assert abs(z["Z10"] + 1) < 1e-12 and abs(z["Z14"] + 1) < 1e-12 and z["Z9"] == 0 and z["Z15"] == 0
    assert len(noll_nm(c[:9])) == 6                               # order 4: C0-C8 only


class _FakeShs:
    """SHS with a linear spot level that saturates at the raw full scale and a dark of `dark` grey levels; SHSWorks
    reports the dark-subtracted level and fails (code 2) when nothing is above `fail_below`."""
    def __init__(self, shu, rate, dark, fail_below=0.0, full=4095):
        self.shu, self.rate, self.dark, self.fail_below, self.full = shu, rate, dark, fail_below, full

    def use_items(self, items): pass
    def cam(self): return {"SHU": self.shu}
    def set_cam(self, k, v): self.shu = float(v)
    def grab(self, field=33): pass
    def _raw(self): return min(self.full, self.dark + self.rate * self.shu)

    def evaluate(self):
        lvl = self._raw() - self.dark
        return {"code": 1, "items": {"max_gray": lvl}} if lvl >= self.fail_below else {"code": 2, "items": {}}

    def grab_save(self, p, field=33):
        a = np.full((2, 2), self._raw(), dtype="<i4")
        Path(p).write_bytes(np.array([2, 2, 4], "<i2").tobytes() + np.array([0], "<i4").tobytes() + a.tobytes())
        return p


def test_tune_saturated_with_large_dark():
    # 18 Nov 2026: at 5 s the dark was ~1300 grey, spots saturated, level read ~0.65: the tune must go down
    g = sg.load(); f = _FakeShs(shu=4.4e6, rate=4095 * 0.78 / 380000, dark=1300)
    e = sg.tune(f, g, target_frac=0.78, iters=8)
    assert e < 1e6


def test_tune_failed_evaluation_too_dark_goes_up():
    g = sg.load(); f = _FakeShs(shu=200, rate=4095 * 0.78 / 2200, dark=40, fail_below=400)
    e = sg.tune(f, g, target_frac=0.78, iters=8)
    assert 1500 < e < 3000
