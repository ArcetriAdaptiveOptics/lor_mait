"""Fringe (SHSWorks "ISO 10110-5") -> Noll RMS conversions of the bench, against an independent reference.

Reference: .claude/skills/conventions-audit/scripts/zernike_tools.py (numerical projection of each unit Fringe term
on the Noll basis; theta from x, counter-clockwise; Fringe index from 1). Bench converters (Fringe index from 0):
- relay_align/lab/shs_robust.noll_nm (C3-C17, um -> nm, used by the differential DM tests);
- relay_align/lab/devices.ShsWorksSensor.ISO_TO_NOLL (C0-C8).
The overall sign (zernike_sign, -1 = Zemax) is a separate, deliberate convention and is set to +1 here.
Added 7 Nov 2026 with the conventions-audit skill (kit_claude_code_banco_LOR).
"""
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".claude" / "skills" / "conventions-audit" / "scripts"))
sys.path.insert(0, str(ROOT))

import zernike_tools as zt  # noqa: E402
from relay_align.lab.devices import ShsWorksSensor  # noqa: E402
from relay_align.lab.shs_robust import noll_nm  # noqa: E402

TOL = 1e-6


def _robust(fringe_coefs: dict) -> dict:
    """{Fringe j from 1: coef} -> {Noll j: coef} through shs_robust.noll_nm, same units, sign +1."""
    vec = [0.0] * 18
    for jf, c in fringe_coefs.items():
        vec[jf - 1] = c / 1000.0                       # noll_nm takes um and returns nm
    return {int(name[1:]): v for name, v in noll_nm(vec, sign=1.0).items()}


def _devices(fringe_coefs: dict) -> dict:
    out = {}
    for jf, c in fringe_coefs.items():
        _, jn, norm = ShsWorksSensor.ISO_TO_NOLL[jf - 1]
        out[jn] = out.get(jn, 0.0) + c / norm
    return out


def _compare(conv, jf, ignore=()):
    ref = {j: v for j, v in zt.fringe_to_noll_reference({jf: 1.0}).items() if j not in ignore}
    got = conv({jf: 1.0})
    bad = []
    for jn in sorted(set(ref) | set(got)):
        a, b = ref.get(jn, 0.0), got.get(jn, 0.0)
        if abs(a - b) > TOL:
            bad.append(f"Fringe {jf} {zt.fringe_to_nm(jf)} -> Noll {jn} {zt.noll_to_nm(jn)}: "
                       f"expected {a:+.6f}, converter {b:+.6f}")
    return bad


def test_reference_tools_selftest():
    zt._selftest()


@pytest.mark.parametrize("jf", range(4, 19))           # C3-C17; noll_nm does not return piston / tilt
def test_shs_robust_noll_nm(jf):
    bad = _compare(_robust, jf, ignore=(1, 2, 3))
    assert not bad, "\n".join(bad)


@pytest.mark.parametrize("jf", range(1, 10))           # C0-C8
def test_devices_iso_to_noll(jf):
    bad = _compare(_devices, jf)
    assert not bad, "\n".join(bad)


@pytest.mark.parametrize("jf, jn, factor", [
    (4, 4, 1 / math.sqrt(3)),   # defocus
    (5, 6, 1 / math.sqrt(6)),   # astigmatism 0 deg: Fringe Z5 -> Noll Z6
    (6, 5, 1 / math.sqrt(6)),   # astigmatism 45 deg: Fringe Z6 -> Noll Z5
    (7, 8, 1 / math.sqrt(8)),   # coma x
    (9, 11, 1 / math.sqrt(5)),  # spherical
])
def test_known_pairs(jf, jn, factor):
    for conv in (_robust, _devices):
        out = conv({jf: 1.0})
        assert abs(out.get(jn, 0.0) - factor) < TOL, f"{conv.__name__}: Fringe {jf} -> Noll {jn}: {out}"
