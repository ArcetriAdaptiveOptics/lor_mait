"""
stats_tools.py - statistica minima per misure di banco.

Funzioni (importabili):
    allan_deviation(x, taus)            deviazione di Allan non sovrapposta per medie di N campioni
    weighted_mean(values, errors)       media pesata, errore, chi2, chi2 ridotto
    paired_difference(a, b)             differenza appaiata (stessi campioni, due elaborazioni)
    aba_compare(blocks)                 blocchi A B A B' A ...: ogni B contro la media degli A vicini
    differential_response(means, errs, signs, amplitude)
                                        stati +A/-A alternati: rimuove offset e deriva lineare
    frames_needed(sigma_frame, target)  N per avere errore standard <= target (rumore bianco)
    significance(delta, err)            |delta|/err

CLI:
    python stats_tools.py selftest
    python stats_tools.py allan file.csv [colonna]
"""
from __future__ import annotations

import math
import sys
from typing import Dict, List, Sequence

import numpy as np


def allan_deviation(x: Sequence[float], taus: Sequence[int] | None = None) -> Dict[int, float]:
    """Deviazione di Allan per medie di N campioni consecutivi.
    Rumore bianco: scende come 1/sqrt(N). Se smette di scendere c'è deriva: mediare oltre non serve."""
    x = np.asarray(x, float)
    if taus is None:
        taus = [t for t in (1, 2, 4, 8, 16, 32, 64, 128) if len(x) // t >= 3]
    out = {}
    for t in taus:
        m = len(x) // t
        if m < 3:
            continue
        g = x[: m * t].reshape(m, t).mean(axis=1)
        out[t] = float(np.sqrt(0.5 * np.mean(np.diff(g) ** 2)))
    return out


def weighted_mean(values: Sequence[float], errors: Sequence[float]) -> Dict[str, float]:
    v, e = np.asarray(values, float), np.asarray(errors, float)
    w = 1 / e ** 2
    mu = float(np.sum(w * v) / np.sum(w))
    err = float(1 / math.sqrt(np.sum(w)))
    chi2 = float(np.sum(w * (v - mu) ** 2))
    dof = max(len(v) - 1, 1)
    return {"mean": mu, "err": err, "chi2": chi2, "dof": dof, "chi2_red": chi2 / dof,
            # se chi2_red > 1 l'errore della media va gonfiato: dispersione oltre gli errori dichiarati
            "err_scaled": err * math.sqrt(max(chi2 / dof, 1.0))}


def paired_difference(a: Sequence[float], b: Sequence[float]) -> Dict[str, float]:
    d = np.asarray(b, float) - np.asarray(a, float)
    return {"mean": float(d.mean()), "sd": float(d.std(ddof=1)), "se": float(d.std(ddof=1) / math.sqrt(len(d))),
            "n": len(d)}


def aba_compare(blocks: List[Dict]) -> List[Dict]:
    """blocks: lista ordinata nel tempo di {'label': str, 'is_ref': bool, 'mean': float, 'se': float}.
    Ogni blocco non di riferimento è confrontato con la media dei riferimenti immediatamente prima e dopo."""
    res = []
    for i, b in enumerate(blocks):
        if b["is_ref"]:
            continue
        prev = next((blocks[k] for k in range(i - 1, -1, -1) if blocks[k]["is_ref"]), None)
        nxt = next((blocks[k] for k in range(i + 1, len(blocks)) if blocks[k]["is_ref"]), None)
        refs = [r for r in (prev, nxt) if r is not None]
        if not refs:
            continue
        rmean = np.mean([r["mean"] for r in refs])
        rse = math.sqrt(sum(r["se"] ** 2 for r in refs)) / len(refs)
        d = b["mean"] - rmean
        se = math.sqrt(b["se"] ** 2 + rse ** 2)
        res.append({"label": b["label"], "delta": float(d), "se": se, "z": abs(d) / se if se > 0 else float("inf")})
    return res


def differential_response(means: Sequence[float], errs: Sequence[float], signs: Sequence[int],
                          amplitude: float) -> Dict[str, float]:
    """Stati alternati s_j = +1/-1 (es. + - + - +), medie M_j con errori.
    Per ogni stato interno: D_j = s_j * (M_j - (M_{j-1} + M_{j+1})/2) stima 2*R*A,
    perché offset statico e deriva lineare si cancellano (stati equispaziati nel tempo).
    Restituisce R = media pesata(D_j) / (2A), con chi2 tra le stime."""
    M, E, S = map(np.asarray, (means, errs, signs))
    D, DE = [], []
    for j in range(1, len(M) - 1):
        D.append(S[j] * (M[j] - 0.5 * (M[j - 1] + M[j + 1])))
        DE.append(math.sqrt(E[j] ** 2 + 0.25 * (E[j - 1] ** 2 + E[j + 1] ** 2)))
    wm = weighted_mean(D, DE)
    # le D_j consecutive condividono uno stato: sono correlate, il chi2 è indicativo
    return {"R": wm["mean"] / (2 * amplitude), "R_err": wm["err_scaled"] / (2 * amplitude),
            "chi2": wm["chi2"], "n_estimates": len(D), "D": [float(d) for d in D]}


def frames_needed(sigma_frame: float, target_se: float) -> int:
    """Valido solo se l'Allan deviation scende come 1/sqrt(N) fino a quella N: verificalo."""
    return int(math.ceil((sigma_frame / target_se) ** 2))


def significance(delta: float, err: float) -> float:
    return abs(delta) / err if err > 0 else float("inf")


def _selftest() -> None:
    rng = np.random.default_rng(1)
    x = rng.normal(0, 10, 4096)
    a = allan_deviation(x)
    assert abs(a[1] - 10) < 1 and abs(a[16] - 2.5) < 0.6, a
    wm = weighted_mean([1.0, 1.2, 0.9], [0.1, 0.1, 0.1])
    assert abs(wm["mean"] - 1.0333) < 1e-3
    # risposta differenziale con offset e deriva lineare
    A, R, off, drift = 60.0, 1.31, -19.0, 3.0
    s = [1, -1, 1, -1, 1]
    M = [off + sj * R * A + drift * t for t, sj in enumerate(s)]
    d = differential_response(M, [1] * 5, s, A)
    assert abs(d["R"] - R) < 1e-9, d
    assert frames_needed(10, 2.5) == 16
    print("selftest OK")


def main() -> None:
    if len(sys.argv) >= 2 and sys.argv[1] == "selftest":
        _selftest()
    elif len(sys.argv) >= 3 and sys.argv[1] == "allan":
        import csv
        col = sys.argv[3] if len(sys.argv) > 3 else None
        with open(sys.argv[2], newline="") as f:
            rows = list(csv.DictReader(f))
        cols = [col] if col else [c for c in rows[0] if _isnum(rows[0][c])]
        for c in cols:
            v = [float(r[c]) for r in rows if _isnum(r[c])]
            ad = allan_deviation(v)
            print(c, "  ".join(f"N={k}: {val:.3g}" for k, val in ad.items()))
    else:
        print(__doc__)


def _isnum(s: str) -> bool:
    try:
        float(s)
        return True
    except (TypeError, ValueError):
        return False


if __name__ == "__main__":
    main()
