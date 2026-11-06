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
