"""OpticStudio: v4 config 4 (no window, no field lens) with the DM moved to 281.25 mm from OAP2.

1. Chief-ray points (global frame of the surface after OAP2, as the GLCS of v0) for DM at 225.38 and 281.25:
   fiber, OAP1, DM, OAP2, intermediate focus, sphere, fold -> Y shift of OAP1 + fiber needed to keep the DM AOI,
   OAP1-DM distance.
2. Scan of the sphere position d: real-ray F/#, exit pupil from the focus, sphere -> focus path length.
"""
import numpy as np
import zospy as zp

FN = r"C:\Users\labot\git\relay_align\references\zemax\260318_DMS_LAS_v4.zmx"
zos = zp.ZOS(); oss = zos.connect("standalone"); oss.load(FN)
MT = zp.constants.Editors.MFE.MeritOperandType
MC = zp.constants.Editors.MFE.MeritColumn
lde, mce, mfe = oss.LDE, oss.MCE, oss.MFE
mce.SetCurrentConfiguration(4)
oss.SystemData.Wavelengths.GetWavelength(1).Wavelength = 0.6328
by = {}
for i in range(lde.NumberOfSurfaces):
    c = lde.GetSurfaceAt(i).Comment.strip()
    by.setdefault(c, i)
I = {"OAP1": by["OAP1"], "DM": by["DM"], "OAP2": by["OAP2"], "focus1": by["hole clearance"],
     "sphere": by["Spherical M"], "fold": by["FOLD M"]}
REF = I["OAP2"] + 1          # CB after OAP2 = frame of the v0 GLCS
img = lde.NumberOfSurfaces - 1
s16 = lde.GetSurfaceAt(by["pupil plane"]); s16.ThicknessCell.MakeSolveFixed()
i_cb = I["sphere"] - 2
print("surfaces", I, "ref frame", REF, "image", img, "| sphere CB thickness", lde.GetSurfaceAt(i_cb).Thickness)


def gmat(n):
    r = lde.GetGlobalMatrix(n)
    vals = [float(v) for v in r[1:]] if isinstance(r, tuple) and len(r) == 13 else [float(v) for v in r]
    R = np.array(vals[:9]).reshape(3, 3); o = np.array(vals[9:12])
    return R, o


# operands: chief ray local x,y,z at each surface of interest
mfe.RemoveOperandsAt(1, mfe.NumberOfOperands)
cells = {}
for name, n in list(I.items()) + [("image", img)]:
    for q in ("REAX", "REAY", "REAZ"):
        op = mfe.AddOperand(); op.ChangeType(getattr(MT, q))
        op.GetOperandCell(MC.Param1).IntegerValue = n
        op.GetOperandCell(MC.Param2).IntegerValue = 1
        cells[(name, q)] = op
RAYS = {"chief": (0, 0, 0, 0), "py+": (0, 0, 0, 1), "py-": (0, 0, 0, -1), "px+": (0, 0, 1, 0), "px-": (0, 0, -1, 0),
        "hy": (0, 1, 0, 0), "hx": (1, 0, 0, 0)}
for name, (hx, hy, px, py) in RAYS.items():
    for q in ("REAX", "REAY", "REAZ", "REAA", "REAB", "REAC"):
        op = mfe.AddOperand(); op.ChangeType(getattr(MT, q))
        op.GetOperandCell(MC.Param1).IntegerValue = img
        op.GetOperandCell(MC.Param2).IntegerValue = 1
        for col, val in ((MC.Param3, hx), (MC.Param4, hy), (MC.Param5, px), (MC.Param6, py)):
            op.GetOperandCell(col).DoubleValue = float(val)
        cells[(name, "img", q)] = op


def closest(p1, d1, p2, d2):
    w0 = p1 - p2; a, b, c, dd, e = d1 @ d1, d1 @ d2, d2 @ d2, d1 @ w0, d2 @ w0
    den = a * c - b * b
    return (b * e - c * dd) / den, (a * e - b * dd) / den


def state():
    mfe.CalculateMeritFunction()
    Rr, orf = gmat(REF)
    pts = {}
    for name, n in list(I.items()) + [("image", img)]:
        R, o = gmat(n)
        loc = np.array([cells[(name, q)].Value for q in ("REAX", "REAY", "REAZ")])
        pts[name] = Rr.T @ (R @ loc + o - orf)
    R, o = gmat(0); pts["fiber"] = Rr.T @ (o - orf)
    Ri, oi = gmat(img)
    rays = {}
    for n in RAYS:
        p = np.array([cells[(n, "img", q)].Value for q in ("REAX", "REAY", "REAZ")])
        d = np.array([cells[(n, "img", q)].Value for q in ("REAA", "REAB", "REAC")])
        rays[n] = (Ri @ p + oi, Ri @ d)
    pc, dc = rays["chief"]
    ts, ang = [], []
    for n in ("py+", "py-", "px+", "px-"):
        p, d = rays[n]; ts.append(closest(pc, dc, p, d)[0]); ang.append(np.arccos(np.clip(d @ dc, -1, 1)))
    focus = pc + np.mean(ts) * dc
    fn = 1 / (2 * np.sin(np.mean(ang)))
    xp = []
    for n in ("hy", "hx"):
        p, d = rays[n]; t1, _ = closest(pc, dc, p, d); xp.append(((pc + t1 * dc) - focus) @ dc)
    Rs, os_ = gmat(I["sphere"])
    sph = Rs @ np.array([cells[("sphere", q)].Value for q in ("REAX", "REAY", "REAZ")]) + os_
    fold = gmat(I["fold"])
    Rf, of = fold
    fld = Rf @ np.array([cells[("fold", q)].Value for q in ("REAX", "REAY", "REAZ")]) + of
    path = np.linalg.norm(fld - sph) + np.linalg.norm(focus - fld)
    return pts, fn, xp, path, np.linalg.norm(focus - fld)


print("\n1. chief-ray points in the frame after OAP2 [mm] (x, y, z)")
geo = {}
for t in (225.38, 281.2499131691639):
    s16.Thickness = -t
    pts, *_ = state()
    geo[t] = pts
    print(f"  DM->OAP2 thickness {t:.2f}")
    for k in ("fiber", "OAP1", "DM", "OAP2", "focus1", "sphere", "fold"):
        print(f"    {k:7s} {np.round(pts[k], 3)}")
a, b = geo[225.38], geo[281.2499131691639]
leg = (b["DM"] - a["DM"]); print("  DM displacement", np.round(leg, 3), "|", round(np.linalg.norm(leg), 3), "mm")
u = (a["OAP1"] - a["DM"]); u /= np.linalg.norm(u)          # DM -> OAP1 direction (unchanged with the AOI)
# OAP1 constrained to move only along global Y: solve DM_new + s u = OAP1_old + (0, dy, 0)
A = np.array([u, [0, -1, 0]]).T
s, dy = np.linalg.lstsq(A[[0, 2]] if abs(u[0]) < 1e-9 else A, (a["OAP1"] - b["DM"])[[0, 2]] if abs(u[0]) < 1e-9 else a["OAP1"] - b["DM"], rcond=None)[0]
newO = b["DM"] + s * u
print(f"  OAP1 + fiber shift along Y: {dy:+.3f} mm; new OAP1 point {np.round(newO, 3)}; "
      f"OAP1-DM chief distance {np.linalg.norm(a['OAP1'] - a['DM']):.3f} -> {s:.3f} mm")

print("\n2. sphere scan, DM->OAP2 281.25 (F/# real rays; exit pupil from focus, <0 before; paths along chief)")
for d in (560, 570, 580, 590, 600, 604.09, 610, 620, 640, 660):
    lde.GetSurfaceAt(i_cb).Thickness = d
    pts, fn, xp, path, fold_f = state()
    print(f"  d {d:7.2f}: F/{fn:6.3f}  exit pupil {xp[0]/1000:+8.2f} m (y) {xp[1]/1000:+8.2f} m (x)  "
          f"sphere->focus {path:7.1f}  fold->focus {fold_f:7.1f}")
print("\n   same scan, DM->OAP2 225.38")
s16.Thickness = -225.38
for d in (604.09, 620, 640, 660):
    lde.GetSurfaceAt(i_cb).Thickness = d
    pts, fn, xp, path, fold_f = state()
    print(f"  d {d:7.2f}: F/{fn:6.3f}  exit pupil {xp[0]/1000:+8.2f} m (y) {xp[1]/1000:+8.2f} m (x)  "
          f"sphere->focus {path:7.1f}  fold->focus {fold_f:7.1f}")
