"""
zernike_tools.py - strumenti per verificare convenzioni Zernike e risposte attese.

Indipendente dal codice del banco: serve come riferimento "fuori banda" per
controllare convertitori (es. ISO/Fringe -> Noll) e per calcolare la risposta
attesa di modi comandati su una pupilla e misurati su un'altra.

Convenzioni implementate (verificale sempre contro la documentazione del vendor):
- Noll: indice j >= 1, normalizzazione RMS = 1 sul disco unitario,
  j pari -> cos(m theta), j dispari -> sin(m theta) (m > 0).
- Fringe (University of Arizona, usata da molti software come "ISO 10110-5"/"Fringe"):
  indice j >= 1, normalizzazione di picco (termine = R_n^m(rho) * cos/sin, vale 1 al bordo),
  ordinamento per gruppi (n + |m|)/2, dentro il gruppo m decrescente, cos poi sin.
- theta misurato dall'asse x, antiorario. rho in [0, 1].

Uso rapido:
    python zernike_tools.py selftest
    python zernike_tools.py table 25
    python zernike_tools.py subpupil --k 0.82 --jmax 22
"""
from __future__ import annotations

import argparse
import math
from typing import Callable, Dict, List, Tuple

import numpy as np


# ----------------------------------------------------------------- indici
def noll_to_nm(j: int) -> Tuple[int, int]:
    """Indice Noll -> (n, m) con m firmato: m > 0 coseno, m < 0 seno."""
    if j < 1:
        raise ValueError("Noll j parte da 1")
    n = 0
    while (n + 1) * (n + 2) // 2 < j:
        n += 1
    k = j - n * (n + 1) // 2 - 1          # posizione nel radiale n (0-based)
    # valori |m| ammessi nell'ordine n, in ordine crescente, ciascuno (tranne 0) due volte
    ms = []
    for mm in range(n % 2, n + 1, 2):
        ms += [mm] if mm == 0 else [mm, mm]
    mabs = ms[k]
    if mabs == 0:
        return n, 0
    return n, (mabs if j % 2 == 0 else -mabs)


def nm_to_noll(n: int, m: int) -> int:
    for j in range(n * (n + 1) // 2 + 1, (n + 1) * (n + 2) // 2 + 1):
        if noll_to_nm(j) == (n, m):
            return j
    raise ValueError(f"(n,m)=({n},{m}) non valido")


def fringe_to_nm(j: int) -> Tuple[int, int]:
    """Indice Fringe -> (n, m) firmato (m > 0 cos, m < 0 sin)."""
    if j < 1:
        raise ValueError("Fringe j parte da 1")
    idx = 0
    g = 0
    while True:
        for mabs in range(g, -1, -1):
            n = 2 * g - mabs
            variants = [mabs] if mabs == 0 else [mabs, -mabs]
            for m in variants:
                idx += 1
                if idx == j:
                    return n, m
        g += 1


def nm_to_fringe(n: int, m: int) -> int:
    j = 1
    while True:
        if fringe_to_nm(j) == (n, m):
            return j
        j += 1
        if j > 10000:
            raise ValueError(f"(n,m)=({n},{m}) non trovato")


# ----------------------------------------------------------- polinomi
def radial(n: int, m: int, rho: np.ndarray) -> np.ndarray:
    m = abs(m)
    out = np.zeros_like(rho, dtype=float)
    for s in range((n - m) // 2 + 1):
        c = ((-1) ** s * math.factorial(n - s)
             / (math.factorial(s) * math.factorial((n + m) // 2 - s) * math.factorial((n - m) // 2 - s)))
        out += c * rho ** (n - 2 * s)
    return out


def rms_norm(n: int, m: int) -> float:
    """Fattore N per cui Z_rms = N * Z_peak (Noll)."""
    return math.sqrt(2 * (n + 1)) if m != 0 else math.sqrt(n + 1)


def zernike(n: int, m: int, rho: np.ndarray, theta: np.ndarray, norm: str = "rms") -> np.ndarray:
    ang = np.cos(m * theta) if m > 0 else (np.sin(-m * theta) if m < 0 else 1.0)
    z = radial(n, m, rho) * ang
    if norm == "rms":
        z = z * rms_norm(n, m)
    elif norm != "peak":
        raise ValueError("norm = 'rms' o 'peak'")
    return z


def noll(j, rho, theta):
    n, m = noll_to_nm(j)
    return zernike(n, m, rho, theta, "rms")


def fringe(j, rho, theta):
    n, m = fringe_to_nm(j)
    return zernike(n, m, rho, theta, "peak")


# --------------------------------------------------------------- griglie e fit
def disk_grid(npix: int = 201, inner: float = 0.0):
    """Punti su griglia cartesiana nel disco unitario (anello se inner > 0)."""
    x = np.linspace(-1, 1, npix)
    X, Y = np.meshgrid(x, x)
    R = np.hypot(X, Y)
    mask = (R <= 1.0) & (R >= inner)
    return X[mask], Y[mask]


def fit(values: np.ndarray, x: np.ndarray, y: np.ndarray, basis: Callable, js: List[int]) -> np.ndarray:
    """Fit ai minimi quadrati di values(x, y) sui termini js della base."""
    rho = np.hypot(x, y)
    th = np.arctan2(y, x)
    A = np.column_stack([basis(j, rho, th) for j in js])
    coef, *_ = np.linalg.lstsq(A, values, rcond=None)
    return coef


# ----------------------------------------------- conversione di riferimento
def fringe_to_noll_reference(fringe_coefs: Dict[int, float], jmax_noll: int = 45) -> Dict[int, float]:
    """Converte coefficienti Fringe (picco) in Noll (RMS) per proiezione numerica.
    Riferimento indipendente da usare per testare il convertitore del banco."""
    x, y = disk_grid(301)
    rho, th = np.hypot(x, y), np.arctan2(y, x)
    w = sum(c * fringe(j, rho, th) for j, c in fringe_coefs.items())
    js = list(range(1, jmax_noll + 1))
    c = fit(w, x, y, noll, js)
    return {j: v for j, v in zip(js, c) if abs(v) > 1e-9}


def roundtrip_test(converter: Callable[[Dict[int, float]], Dict[int, float]],
                   nfringe: int = 25, tol: float = 1e-6) -> List[str]:
    """Per ogni termine Fringe unitario confronta converter() con il riferimento.
    converter: dict {j_fringe: coef} -> dict {j_noll: coef}, stesse unità.
    Restituisce la lista dei problemi (vuota = test superato)."""
    problems = []
    for jf in range(1, nfringe + 1):
        ref = fringe_to_noll_reference({jf: 1.0})
        got = converter({jf: 1.0})
        keys = set(ref) | set(got)
        for jn in sorted(keys):
            a, b = ref.get(jn, 0.0), got.get(jn, 0.0)
            if abs(a - b) > tol:
                problems.append(f"Fringe {jf} {fringe_to_nm(jf)} -> Noll {jn} {noll_to_nm(jn)}: "
                                f"atteso {a:+.6f}, convertitore {b:+.6f}")
    return problems


# ------------------------------------------------ risposta su sottopupilla
def subpupil_matrix(jmax: int = 22, k: float = 1.0, dx: float = 0.0, dy: float = 0.0,
                    rot_deg: float = 0.0, transpose: bool = False, sx: float = 1.0, sy: float = 1.0,
                    inner: float = 0.0, npix: int = 201) -> np.ndarray:
    """Matrice M[i, j]: coefficiente Noll i misurato quando si comanda Noll j (ampiezza 1)
    definito sulla pupilla di comando (raggio 1), e la misura vede un disco di raggio k
    (in unità della pupilla di comando), centrato in (dx, dy), ruotato di rot_deg,
    eventualmente trasposto (x<->y) e con scale anamorfiche sx, sy.
    inner = raggio relativo dell'ostruzione centrale nella pupilla di misura.
    Indici da 1 a jmax (riga/colonna 0 = Noll 1, piston)."""
    xm, ym = disk_grid(npix, inner)           # coordinate nella pupilla di misura (raggio 1)
    if transpose:
        xm, ym = ym, xm
    a = math.radians(rot_deg)
    xr = math.cos(a) * xm - math.sin(a) * ym
    yr = math.sin(a) * xm + math.cos(a) * ym
    xc = k * sx * xr + dx                     # stessi punti nella pupilla di comando
    yc = k * sy * yr + dy
    rc, tc = np.hypot(xc, yc), np.arctan2(yc, xc)
    if np.any(rc > 1 + 1e-9):
        raise ValueError("la pupilla di misura esce da quella di comando")
    js = list(range(1, jmax + 1))
    M = np.zeros((jmax, jmax))
    xmm, ymm = disk_grid(npix, inner)
    for col, j in enumerate(js):
        w = noll(j, rc, tc)
        M[:, col] = fit(w, xmm, ymm, noll, js)
    return M


# --------------------------------------------------------------- CLI
def _selftest() -> None:
    # indici noti
    assert [noll_to_nm(j) for j in range(1, 12)] == [
        (0, 0), (1, 1), (1, -1), (2, 0), (2, -2), (2, 2), (3, -1), (3, 1), (3, -3), (3, 3), (4, 0)]
    assert [fringe_to_nm(j) for j in range(1, 10)] == [
        (0, 0), (1, 1), (1, -1), (2, 0), (2, 2), (2, -2), (3, 1), (3, -1), (4, 0)]
    for j in range(1, 37):
        assert nm_to_noll(*noll_to_nm(j)) == j
        assert nm_to_fringe(*fringe_to_nm(j)) == j
    # ortonormalità Noll (RMS = 1)
    x, y = disk_grid(401)
    rho, th = np.hypot(x, y), np.arctan2(y, x)
    G = np.array([[np.mean(noll(i, rho, th) * noll(j, rho, th)) for j in range(1, 16)] for i in range(1, 16)])
    assert np.allclose(G, np.eye(15), atol=5e-3), "Noll non ortonormale"
    # conversione di riferimento: Fringe Z5 (astig 0°, picco) -> Noll Z6 = 1/sqrt(6)
    c = fringe_to_noll_reference({5: 1.0})
    assert abs(c[6] - 1 / math.sqrt(6)) < 1e-6 and len(c) == 1
    # sottopupilla: diagonale = k^n esatto, astig e coma
    M = subpupil_matrix(jmax=11, k=0.8)
    assert abs(M[5, 5] - 0.8 ** 2) < 1e-6 and abs(M[7, 7] - 0.8 ** 3) < 1e-6
    # coma su sottopupilla -> tilt, sferica -> defocus
    assert abs(M[1, 7]) > 1e-3 and abs(M[3, 10]) > 1e-3
    print("selftest OK")


def _table(n: int) -> None:
    print(f"{'Fringe':>6} {'(n,m)':>8} {'Noll':>5} {'N=rms/peak':>11}")
    for jf in range(1, n + 1):
        nn, m = fringe_to_nm(jf)
        print(f"{jf:>6} {str((nn, m)):>8} {nm_to_noll(nn, m):>5} {rms_norm(nn, m):>11.4f}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest")
    t = sub.add_parser("table"); t.add_argument("n", type=int, nargs="?", default=25)
    s = sub.add_parser("subpupil")
    s.add_argument("--k", type=float, default=1.0)
    s.add_argument("--jmax", type=int, default=22)
    s.add_argument("--dx", type=float, default=0.0)
    s.add_argument("--dy", type=float, default=0.0)
    s.add_argument("--rot", type=float, default=0.0)
    s.add_argument("--sx", type=float, default=1.0)
    s.add_argument("--sy", type=float, default=1.0)
    s.add_argument("--inner", type=float, default=0.0)
    s.add_argument("--transpose", action="store_true")
    a = p.parse_args()
    if a.cmd == "selftest":
        _selftest()
    elif a.cmd == "table":
        _table(a.n)
    else:
        M = subpupil_matrix(a.jmax, a.k, a.dx, a.dy, a.rot, a.transpose, a.sx, a.sy, a.inner)
        print("Diagonale (Noll j, (n,m), M_jj) e trasferimenti principali > 1% :")
        for j in range(4, a.jmax + 1):
            col = M[:, j - 1]
            leaks = [f"Z{i + 1}:{col[i]:+.3f}" for i in range(a.jmax) if i != j - 1 and abs(col[i]) > 0.01]
            print(f"Z{j:<3} {str(noll_to_nm(j)):>8}  {col[j - 1]:.4f}   {' '.join(leaks)}")


if __name__ == "__main__":
    main()
