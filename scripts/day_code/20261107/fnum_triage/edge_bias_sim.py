"""Scalar paraxial through-focus simulation of a converging beam (F/16.9) with apodised / obstructed pupil.
Computes beam diameter with several edge definitions at z = 12..50 mm from focus and the F/# from slope fits.
Own computation (illustrative), not a bench result."""
import numpy as np

def j0(x):
    # Abramowitz & Stegun 9.4.1 / 9.4.3
    x = np.asarray(x, float); ax = np.abs(x); out = np.empty_like(ax)
    m = ax <= 3.0
    t = (ax[m] / 3.0) ** 2
    out[m] = (1 - 2.2499997*t + 1.2656208*t**2 - 0.3163866*t**3 + 0.0444479*t**4
              - 0.0039444*t**5 + 0.0002100*t**6)
    a = ax[~m]; u = 3.0 / a
    f0 = (0.79788456 - 0.00000077*u - 0.00552740*u**2 - 0.00009512*u**3 + 0.00137237*u**4
          - 0.00072805*u**5 + 0.00014476*u**6)
    th = (a - 0.78539816 - 0.04166397*u - 0.00003954*u**2 + 0.00262573*u**3 - 0.00054125*u**4
          - 0.00029333*u**5 + 0.00013558*u**6)
    out[~m] = f0 * np.cos(th) / np.sqrt(a)
    return out

F = 16.9
NA = 1 / (2 * F)
rho = np.linspace(0, 1, 6001)[1:]
drho = rho[1] - rho[0]

def profile(z_mm, lam_mm, edge, eps):
    W = z_mm / (8 * lam_mm * F**2)            # waves of defocus at pupil edge
    A = np.sqrt(1 - (1 - edge) * rho**2) * (rho >= eps)
    Rg = z_mm / (2 * F)
    r = np.linspace(0, 1.4 * Rg, 1400)
    k = 2 * np.pi / lam_mm
    # chunked Hankel transform
    U = np.empty(r.size, complex)
    ph = A * np.exp(-2j * np.pi * W * rho**2) * rho * drho
    for i in range(0, r.size, 200):
        U[i:i+200] = j0(np.outer(k * NA * r[i:i+200], rho)) @ ph
    return r, np.abs(U)**2

def diam(r, I, how):
    w = 2 * np.pi * r
    if how.startswith('thr'):
        lvl = float(how[3:]) * I.max()
        idx = np.where(I >= lvl)[0][-1]
        # linear interp outward
        i0, i1 = idx, idx + 1
        return 2 * (r[i0] + (lvl - I[i0]) * (r[i1] - r[i0]) / (I[i1] - I[i0]))
    if how == 'D4s':
        return 2 * np.sqrt(2) * np.sqrt(np.sum(I * r**2 * w) / np.sum(I * w))
    if how.startswith('EE'):
        frac = float(how[2:]) / 100
        c = np.cumsum(I * w); c /= c[-1]
        return 2 * np.interp(frac, c, r)
    raise ValueError

zs = np.arange(12, 51, 2.0)
hows = ['thr0.5', 'thr0.25', 'thr0.135', 'D4s', 'EE90', 'EE95']
cases = [('HeNe, uniform', [632.8e-6], 1.0, 0.0),
         ('HeNe, edge/centre 0.6', [632.8e-6], 0.6, 0.0),
         ('HeNe, edge/centre 0.3', [632.8e-6], 0.3, 0.0),
         ('HeNe, edge 0.45 + obstr 0.15', [632.8e-6], 0.45, 0.15),
         ('broadband 450-750 nm, edge 0.45', list(np.linspace(450e-6, 750e-6, 13)), 0.45, 0.0)]
print('True F = %.2f; geometric D(z) = z/F' % F)
print('%-34s' % 'case / definition' + ''.join('%10s' % h for h in hows))
for name, lams, edge, eps in cases:
    D = {h: [] for h in hows}
    for z in zs:
        Isum = None
        for lam in lams:
            r, I = profile(z, lam, edge, eps)
            Isum = I if Isum is None else Isum + I
        for h in hows:
            D[h].append(diam(r, Isum, h))
    row_all, row_ratio, row_lo, row_hi = [], [], [], []
    for h in hows:
        d = np.array(D[h])
        s = np.polyfit(zs, d, 1)[0]
        row_all.append(1 / s)
        row_ratio.append(np.mean(d / (zs / F)))
        lo = zs <= 22; hi = zs >= 40
        row_lo.append(1 / np.polyfit(zs[lo], d[lo], 1)[0])
        row_hi.append(1 / np.polyfit(zs[hi], d[hi], 1)[0])
    print('%-34s' % (name + ' fit 12-50'), ''.join('%10.2f' % v for v in row_all))
    print('%-34s' % ('   window 12-22'), ''.join('%10.2f' % v for v in row_lo))
    print('%-34s' % ('   window 40-50'), ''.join('%10.2f' % v for v in row_hi))
    print('%-34s' % ('   <D/Dgeom>'), ''.join('%10.3f' % v for v in row_ratio))
