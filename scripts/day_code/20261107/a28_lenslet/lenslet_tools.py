"""Shack-Hartmann measurement model shared by the A-28 lenslet scripts (7 Nov 2026, writing session, no instrument).

What the real SHS does, and what is modelled here:
- each lenslet (square, side = 1 pitch = 75 um) measures the AVERAGE slope of the wavefront over its square
  (centroid of the spot = mean gradient over the sub-aperture, geometric optics). The average x slope over the square
  equals exactly [integral of W along the right edge - integral along the left edge] / (side x side), so it is computed
  here from W sampled on the lenslet edges (Simpson rule, Q + 1 points per edge);
- SHSWorks then rebuilds the wavefront zonally (golden.yaml nRECType: 2, "zonal"; the algorithm is not documented in
  our files). Two standard least-squares zonal reconstructors are provided:
    Southwell: phase at the lenslet centres, (phi_j - phi_i) / h = (s_i + s_j) / 2 for neighbours i, j;
    Fried:     phase at the lenslet corners, each lenslet slope = difference of the two corner pairs; the phase at the
               lenslet centre is the mean of its 4 corners (waffle removed by the minimum-norm solution);
- a third, simpler variant: W averaged over the lenslet area (2D Simpson).
Units: lenslet canvas indices (x = column, y = row), slopes in [W units] per lenslet pitch, so the reconstructed phase
is directly in W units.
"""
import numpy as np

Q = 6                                                     # sub-intervals per lenslet side (even, Simpson)
OFFS = np.linspace(-0.5, 0.5, Q + 1)
_w = np.ones(Q + 1); _w[1:-1:2] = 4; _w[2:-1:2] = 2
SW = _w / _w.sum()                                        # Simpson weights, sum 1


def dilate4(mask, n=1):
    """4-neighbour dilation (inverse of the erosion used by dm_flatten_shs.set_mask)."""
    m = mask.copy()
    for _ in range(n):
        v = m.copy()
        v[1:, :] |= m[:-1, :]; v[:-1, :] |= m[1:, :]; v[:, 1:] |= m[:, :-1]; v[:, :-1] |= m[:, 1:]
        m = v
    return m


def southwell(R):
    """Linear operator Rec (N x 2N): phase at the N lenslets of the boolean canvas R (row-major order) from
    [sx; sy] (slopes per pitch). Minimum-norm least squares (zero-mean phase)."""
    iy, ix = np.nonzero(R)
    N = ix.size
    idx = -np.ones(R.shape, int); idx[iy, ix] = np.arange(N)
    rowsA, rowsS = [], []
    for (dy, dx, off) in ((0, 1, 0), (1, 0, N)):          # x pairs use sx (offset 0), y pairs use sy (offset N)
        a = R[:R.shape[0] - dy, :R.shape[1] - dx] & R[dy:, dx:]
        yy, xx = np.nonzero(a)
        i = idx[yy, xx]; j = idx[yy + dy, xx + dx]
        for ii, jj in zip(i, j):
            ra = np.zeros(N); ra[jj] = 1; ra[ii] = -1
            rs = np.zeros(2 * N); rs[off + ii] = 0.5; rs[off + jj] = 0.5
            rowsA.append(ra); rowsS.append(rs)
    A = np.array(rowsA); S = np.array(rowsS)
    return np.linalg.pinv(A, rcond=1e-10) @ S


def fried(R):
    """Fried geometry: phase on the lenslet corners; returns Rec (N x 2N) giving the phase at the lenslet centres
    (mean of the 4 corners)."""
    iy, ix = np.nonzero(R)
    N = ix.size
    C = np.zeros((R.shape[0] + 1, R.shape[1] + 1), bool)
    for dy in (0, 1):
        for dx in (0, 1):
            C[iy + dy, ix + dx] = True
    cy, cx = np.nonzero(C)
    Nc = cx.size
    cid = -np.ones(C.shape, int); cid[cy, cx] = np.arange(Nc)
    A = np.zeros((2 * N, Nc)); Cav = np.zeros((N, Nc))
    for n, (y, x) in enumerate(zip(iy, ix)):
        c00, c10, c01, c11 = cid[y, x], cid[y, x + 1], cid[y + 1, x], cid[y + 1, x + 1]   # (row, col): c10 = x+1
        A[n, [c10, c11]] += 0.5; A[n, [c00, c01]] -= 0.5           # sx
        A[N + n, [c01, c11]] += 0.5; A[N + n, [c00, c10]] -= 0.5   # sy
        Cav[n, [c00, c10, c01, c11]] = 0.25
    return Cav @ np.linalg.pinv(A, rcond=1e-10)


def subgrid(ix, iy):
    """Sub-sample positions (N, Q+1, Q+1) [lenslet, y offset b, x offset a] in canvas index units."""
    X = ix[:, None, None] + OFFS[None, None, :] + 0 * OFFS[None, :, None]
    Y = iy[:, None, None] + OFFS[None, :, None] + 0 * OFFS[None, None, :]
    return X, Y


def measure(V):
    """V (N, Q+1, Q+1, M) samples of W on each lenslet sub-grid -> dict: point (centre), area (mean over the square),
    sx, sy (mean slopes over the square, per pitch)."""
    c = Q // 2
    return dict(point=V[:, c, c, :],
                area=np.einsum("b,a,nbam->nm", SW, SW, V),
                sx=np.einsum("b,nbm->nm", SW, V[:, :, -1, :] - V[:, :, 0, :]),
                sy=np.einsum("a,nam->nm", SW, V[:, -1, :, :] - V[:, 0, :, :]))
