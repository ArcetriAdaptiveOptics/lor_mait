"""Hardware-free tests of the rotated DM Zernike basis (relay_align.lab.dm_modes)."""
import numpy as np

from relay_align.lab import dm_modes as dmm


def _ideal(n=10, npts=400):
    """Ideal 'commands' = Zernike values on random points of the unit disc (rows Noll 1..10)."""
    rng = np.random.default_rng(1)
    r, t = np.sqrt(rng.random(npts)), 2 * np.pi * rng.random(npts)
    rows = [np.ones_like(r), 2 * r * np.cos(t), 2 * r * np.sin(t), np.sqrt(3) * (2 * r**2 - 1),
            np.sqrt(6) * r**2 * np.sin(2 * t), np.sqrt(6) * r**2 * np.cos(2 * t),
            np.sqrt(8) * (3 * r**3 - 2 * r) * np.sin(t), np.sqrt(8) * (3 * r**3 - 2 * r) * np.cos(t),
            np.sqrt(8) * r**3 * np.sin(3 * t), np.sqrt(8) * r**3 * np.cos(3 * t)]
    return np.array(rows[:n]), r, t


def test_rotation_matches_rotated_pattern():
    zc, r, t = _ideal()
    a = 7.0
    rot = dmm.rotate_basis(zc, a)
    ar = np.radians(a)
    assert np.allclose(rot[5], np.sqrt(6) * r**2 * np.cos(2 * (t - ar)))         # Z6 rotated
    assert np.allclose(rot[8], np.sqrt(8) * r**3 * np.sin(3 * (t - ar)))         # Z9 rotated
    assert np.allclose(rot[3], zc[3]) and np.allclose(rot[0], zc[0])             # m = 0 unchanged


def test_inverse_and_identity():
    zc, *_ = _ideal()
    assert np.allclose(dmm.rotate_basis(dmm.rotate_basis(zc, 3.2), -3.2), zc)
    assert np.allclose(dmm.rotate_basis(zc, 0.0), zc)


def test_command_and_bench_file_shape():
    zc = dmm.load_zernike_cmd()
    assert zc.shape == (10, 97)
    c = dmm.command(zc, {5: 100.0})
    assert np.allclose(c, 100e-9 * zc[4])
