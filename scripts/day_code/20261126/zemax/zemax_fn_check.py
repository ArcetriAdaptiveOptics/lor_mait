"""Cross-check of the expected output F-number with the field lens at 632.8 nm (user request, 26 Nov 2026, log 20261126 §2).

Read-only on the models (nothing is saved): data/20261102/zemax/LAS_final_FL105_633nm_align.zmx (field lens IN at 105 mm)
and data/20261021/zemax/LAS_final_noFL_633nm_align.zmx (field lens OUT). Both have the aperture set by the fibre cone
(object-space NA 0.07345), not by the DM mask; ray aiming Real; on-axis field.

For each model, after a Quick Focus (spot radial, centroid, on the last thickness, as in data/20261102/zemax/zemax_fl105.py):
 1. F-numbers: WFNO (OpticStudio working F/#), and 1 / (2 sin u) from the real marginal rays in x (sagittal) and y
    (tangential) at the image; beam diameter on the DM (marginal rays at the DM surface), and F x D_DM (the product
    that stays constant if the bench mask sets a different beam size on the DM).
 2. Simulated defocus-rate measurement (the method of 25 Nov, log 20261125 §3): the DM is given a weak curvature
    (radius +-100 / +-200 m), the focus is found again by Quick Focus (shift dz of the last thickness), and the
    defocus coefficient a of the wavefront (OPD at the pupil edge minus centre, in mm, after removing the nominal
    OPD) is read at the ORIGINAL image plane. Defocus geometry: dz = 8 F^2 a, so F_rate = sqrt(|dz / a| / 8), from
    a straight-line fit of dz against a over the four curvatures, separately for x and y pupil edges.
 3. Field-lens model only: F against the field-lens position 95-115 mm after the fold mirror (LOR planes fixed,
    Quick Focus), to show how much a lens placed off the design position changes the expected value.
Outputs zemax_fn_check.json / .out next to this script. Run from the repo root with the relay_align_lab env.
"""
import json
from pathlib import Path

import numpy as np
import zospy as zp

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
MODELS = {"field lens in (105 mm)": ROOT / "data/20261102/zemax/LAS_final_FL105_633nm_align.zmx",
          "field lens out": ROOT / "data/20261021/zemax/LAS_final_noFL_633nm_align.zmx"}
DM, FOLDCB, FLREAR = 11, 29, 31

zos = zp.ZOS(); oss = zos.connect("standalone")
MT = zp.constants.Editors.MFE.MeritOperandType
MC = zp.constants.Editors.MFE.MeritColumn
L = []


def say(s):
    print(s, flush=True); L.append(s)


def quick_focus():
    qf = oss.Tools.OpenQuickFocus()
    qf.Criterion = zp.constants.Tools.General.QuickFocusCriterion.SpotSizeRadial
    qf.UseCentroid = True; qf.RunAndWaitForCompletion(); qf.Close()


def ops_eval(spec):
    """spec: list of (name, type, {param index: value}); returns {name: value}."""
    mfe = oss.MFE; mfe.RemoveOperandsAt(1, mfe.NumberOfOperands); o = {}
    for name, typ, params in spec:
        op = mfe.AddOperand(); op.ChangeType(getattr(MT, typ))
        for k, v in params.items():
            cell = op.GetOperandCell(getattr(MC, f"Param{k}"))
            if isinstance(v, int):
                cell.IntegerValue = v
            else:
                cell.DoubleValue = float(v)
        o[name] = op
    mfe.CalculateMeritFunction(); r = {k: v.Value for k, v in o.items()}
    mfe.RemoveOperandsAt(1, mfe.NumberOfOperands); return r


def fnums(img):
    spec = [("WFNO", "WFNO", {})]
    for k, (px, py) in {"x+": (1, 0), "x-": (-1, 0), "y+": (0, 1), "y-": (0, -1)}.items():
        for q in ("REAA", "REAB", "REAC"):
            spec.append((f"{k}{q}", q, {1: img, 2: 1, 5: float(px), 6: float(py)}))
    for k, (px, py, q) in {"dx+": (1, 0, "REAX"), "dx-": (-1, 0, "REAX"), "dy+": (0, 1, "REAY"), "dy-": (0, -1, "REAY")}.items():
        spec.append((k, q, {1: DM, 2: 1, 5: float(px), 6: float(py)}))
    r = ops_eval(spec)
    d = {k: np.array([r[f"{k}{q}"] for q in ("REAA", "REAB", "REAC")]) for k in ("x+", "x-", "y+", "y-")}
    fx = 1 / (2 * np.sin(np.arccos(np.clip(d["x+"] @ d["x-"], -1, 1)) / 2))
    fy = 1 / (2 * np.sin(np.arccos(np.clip(d["y+"] @ d["y-"], -1, 1)) / 2))
    return {"WFNO": r["WFNO"], "F_x": fx, "F_y": fy, "D_DM_x": abs(r["dx+"] - r["dx-"]), "D_DM_y": abs(r["dy+"] - r["dy-"])}


def opd_edges():
    """OPD (waves, reference sphere on the current image plane) at pupil centre and edges, on axis."""
    spec = [(f"{n}", "OPDC", {2: 1, 5: float(px), 6: float(py)}) for n, (px, py) in
            {"c": (0, 0), "x": (1, 0), "y": (0, 1), "xm": (-1, 0), "ym": (0, -1)}.items()]
    return ops_eval(spec)


res = {}
for tag, path in MODELS.items():
    oss.load(str(path)); lde = oss.LDE; img = lde.NumberOfSurfaces - 1; last = img - 1
    wl_mm = oss.SystemData.Wavelengths.GetWavelength(1).Wavelength * 1e-3
    nf = oss.SystemData.Fields.NumberOfFields
    quick_focus(); t0 = lde.GetSurfaceAt(last).Thickness
    f0 = fnums(img); r = {"model": str(path.relative_to(ROOT)), "n_fields": nf, "last_t0": t0, **f0}
    r["FxD_x"], r["FxD_y"] = f0["F_x"] * f0["D_DM_x"], f0["F_y"] * f0["D_DM_y"]
    say(f"== {tag}: {path.name}, {nf} field(s), wl {wl_mm*1e6:.1f} nm")
    say(f"   WFNO {f0['WFNO']:.3f}; real cone F_x {f0['F_x']:.3f}, F_y {f0['F_y']:.3f}, mean {(f0['F_x']+f0['F_y'])/2:.3f}; "
        f"beam on DM {f0['D_DM_x']:.3f} x {f0['D_DM_y']:.3f} mm; F*D_DM {r['FxD_x']:.2f} / {r['FxD_y']:.2f} mm")
    # 2. simulated defocus-rate measurement
    o0 = opd_edges(); rows = []
    for Rm in (200.0, -200.0, 100.0, -100.0):
        lde.GetSurfaceAt(DM).Radius = Rm * 1e3
        lde.GetSurfaceAt(last).Thickness = t0
        o = opd_edges()     # at the original image plane
        ax = ((o["x"] + o["xm"]) / 2 - o["c"] - ((o0["x"] + o0["xm"]) / 2 - o0["c"])) * wl_mm
        ay = ((o["y"] + o["ym"]) / 2 - o["c"] - ((o0["y"] + o0["ym"]) / 2 - o0["c"])) * wl_mm
        quick_focus(); dz = lde.GetSurfaceAt(last).Thickness - t0
        rows.append({"R_dm_m": Rm, "a_x_mm": ax, "a_y_mm": ay, "dz_mm": dz})
        say(f"   DM radius {Rm:+7.1f} m: defocus a_x {ax*1e6:+9.1f} nm, a_y {ay*1e6:+9.1f} nm, focus shift {dz:+8.4f} mm")
    lde.GetSurfaceAt(DM).Radius = float("inf"); lde.GetSurfaceAt(last).Thickness = t0
    dz = np.array([q["dz_mm"] for q in rows])
    for ax_ in ("x", "y"):
        a = np.array([q[f"a_{ax_}_mm"] for q in rows]); k = np.polyfit(a, dz, 1)[0]
        r[f"F_rate_{ax_}"] = float(np.sqrt(abs(k) / 8)); r[f"slope_{ax_}"] = float(k)
    a_m = np.array([(q["a_x_mm"] + q["a_y_mm"]) / 2 for q in rows]); k = np.polyfit(a_m, dz, 1)[0]
    r["F_rate_mean"] = float(np.sqrt(abs(k) / 8)); r["rate_rows"] = rows
    say(f"   simulated defocus rate: F_x {r['F_rate_x']:.3f}, F_y {r['F_rate_y']:.3f}, both edges {r['F_rate_mean']:.3f} "
        f"(dz/a = {k:.1f})")
    # 3. field-lens position
    if "in" in tag:
        c0, rear0 = lde.GetSurfaceAt(FOLDCB).Thickness, lde.GetSurfaceAt(FLREAR).Thickness; pos = []
        for p in (95.0, 100.0, 105.0, 110.0, 115.0):
            lde.GetSurfaceAt(FOLDCB).Thickness = p; lde.GetSurfaceAt(FLREAR).Thickness = rear0 - (p - c0)
            quick_focus(); f = fnums(img)
            pos.append({"fl_pos_mm": p, "WFNO": f["WFNO"], "F_mean": (f["F_x"] + f["F_y"]) / 2,
                        "last_t": lde.GetSurfaceAt(last).Thickness})
            say(f"   field lens at {p:5.1f} mm after the fold: WFNO {f['WFNO']:.3f}, real cone mean {pos[-1]['F_mean']:.3f}, "
                f"focus moves {pos[-1]['last_t'] - t0:+.2f} mm")
            lde.GetSurfaceAt(last).Thickness = t0
        r["fl_position"] = pos
    res[tag] = r

fi, fo = res["field lens in (105 mm)"], res["field lens out"]
for k in ("WFNO", "F_rate_mean"):
    say(f"ratio in / out, {k}: {fi[k] / fo[k]:.4f}")
say(f"ratio in / out, real cone mean: {(fi['F_x'] + fi['F_y']) / (fo['F_x'] + fo['F_y']):.4f}")
res["ratio_WFNO"] = fi["WFNO"] / fo["WFNO"]
(OUT / "zemax_fn_check.json").write_text(json.dumps(res, indent=1, default=float))
(OUT / "zemax_fn_check.out").write_text("\n".join(L) + "\n", encoding="utf-8")
