"""Pointing-neutral pairs: 55 nm of first-relay astigmatism with the camera-1 spot kept in place (own computation,
OpticStudio sensitivity matrix data/20261029/zemax/sens_now.npz). Usage: python data/20261030/aberr/first_relay_pairs.py"""
import numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[3]
d = np.load(R / "data/20261029/zemax/sens_now.npz", allow_pickle=True); J = d["J"]; names = [str(n) for n in d["names"]]; dofs = [str(x) for x in d["dofs"]]
r = {n: i for i, n in enumerate(names)}
def col(dof):
    s = 1.0 if dof.endswith((".x", ".y")) else 1e-3
    return J[:, dofs.index(dof)] * s
for ast, sp, pairs in (("Z5", "x_um", [("fiber_LO.x", "DM.ry"), ("fiber_LO.x", "OAP1.ry"), ("OAP1.ry", "DM.ry")]),
                       ("Z6", "y_um", [("fiber_LO.y", "DM.rx"), ("fiber_LO.y", "OAP1.rx"), ("OAP1.rx", "DM.rx")])):
    for a_, b_ in pairs:
        ca, cb = col(a_), col(b_)
        A = np.array([[ca[r["LO.trapped." + ast]], cb[r["LO.trapped." + ast]]], [ca[r["LO.trapped." + sp]], cb[r["LO.trapped." + sp]]]])
        u, v = np.linalg.solve(A, [55.0, 0.0])
        eff = u * ca + v * cb
        un = lambda n: "mm" if n.endswith((".x", ".y")) else "mrad"
        print(f"{ast}: {a_} {u:+.3f} {un(a_)} & {b_} {v:+.3f} {un(b_)} -> trapped {ast} {eff[r['LO.trapped.'+ast]]:+.0f} nm, trapped spot "
              f"({eff[r['LO.trapped.x_um']]:+.0f},{eff[r['LO.trapped.y_um']]:+.0f}) um; final {ast} {eff[r['LO.final.'+ast]]:+.0f} nm, final spot "
              f"({eff[r['LO.final.x_um']]:+.0f},{eff[r['LO.final.y_um']]:+.0f}) um, hole shift ({eff[r['LO.HOLE.fx_mm']]:+.3f},{eff[r['LO.HOLE.fy_mm']]:+.3f}) mm")
