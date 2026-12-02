"""Check 1 (7 Nov 2026, writing session, stored data only): does the window dependence of the Fresnel F/# come from
the exposure changes of the 6 Nov cone scans?

Inputs (read only): data/20261106/fnum/<scan>/scan.jsonl, the light FITS x*.fits and the shutter darks dark/x*.fits;
Fresnel per-image R_g of the 6 Nov fit (data/20261106/fnum/fresnel_fit_<scan>.json, free blur, scalar dark) and of the
refit with pixel-by-pixel darks (fresnel_fit_<scan>_blurfree_darkpix.json, next to this script, fresnel_fit_dark.py).

1. Residuals of R_g (Fresnel), of R50 (50 % edge, fn_scan.py) and of R_mom (second-moment sigma x median R50/sigma)
   and the fitted blur vs stage position, from a straight line over 16-49.95 mm; exposure boundaries marked.
2. Piecewise: a line per exposure block (F per block), two segments 16-35 / 36-50 mm, and model comparison
   (single line, quadratic, cubic, line + offset per exposure block) by residual sum of squares and BIC.
3. Frame diagnostics from the FITS: dark level and its structure under the beam, residual background (light - dark in
   the corners), total net flux in the beam and flux / exposure vs time, peak level, halo just outside the edge,
   CCD smear in the beam columns.
Writes exposure_check.out (appended below the prediction), exposure_check.json, exposure_check_resid.png,
exposure_check_frames.png.
"""
import json
from pathlib import Path

import numpy as np
from astropy.io import fits

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
FN = ROOT / "data/20261106/fnum"
SCANS = {"diode": "fn_scan_diode_shsflat_174921", "lamp": "fn_scan_mask_sls201_130202"}
PIX = 4.65e-3
lines = []


def say(s=""):
    print(s, flush=True); lines.append(s)


def rows_ok(scan):
    rows = [json.loads(l) for l in (FN / scan / "scan.jsonl").read_text().splitlines() if l.strip()]
    return [r for r in rows if r["saturated_px"] == 0 and not r["saturated_at_min_exposure"] and not r.get("touches_border")
            and r.get("d_edge_mm") and r["d_edge_mm"] > 0.5]


def linfit(x, y):
    A = np.column_stack([x, np.ones_like(x)]); c, *_ = np.linalg.lstsq(A, y, rcond=None)
    r = y - A @ c; n = len(x)
    cov = np.linalg.inv(A.T @ A) * (r @ r) / max(n - 2, 1)
    return c, np.sqrt(np.diag(cov)), r


def models(x, y, blocks):
    """rss and BIC of: line, quadratic, cubic, line + offset per exposure block, line + offsets only at given splits."""
    n = len(x); res = {}
    xc = x - x.mean()
    for name, A in {"line": np.column_stack([xc, np.ones(n)]),
                    "quadratic": np.column_stack([xc, xc ** 2, np.ones(n)]),
                    "cubic": np.column_stack([xc, xc ** 2, xc ** 3, np.ones(n)]),
                    "line+offset per exposure block": np.column_stack([xc] + [(blocks == b).astype(float) for b in np.unique(blocks)])}.items():
        c, *_ = np.linalg.lstsq(A, y, rcond=None); rss = float(np.sum((y - A @ c) ** 2)); k = A.shape[1]
        res[name] = {"k": k, "rss_um2": rss * 1e6, "rms_um": float(np.sqrt(rss / n) * 1e3), "BIC": float(n * np.log(rss / n) + k * np.log(n))}
        if name.startswith("line+offset"):
            off = c[1:] - c[1]
            res[name]["block_offsets_um"] = (off * 1e3).tolist()
    return res


def frame_diag(scan, r):
    L = fits.getdata(FN / scan / f"x{r['x_mm']:07.3f}.fits").astype(float)
    D = fits.getdata(FN / scan / "dark" / f"x{r['x_mm']:07.3f}.fits").astype(float)
    corner = lambda a: np.r_[a[:40, :40].ravel(), a[:40, -40:].ravel(), a[-40:, :40].ravel(), a[-40:, -40:].ravel()]
    net = L - D; bk = np.median(corner(net)); net -= bk
    cx, cy = r["centroid_px"]; R = r["d_edge_mm"] / 2 / PIX
    Y, X = np.indices(L.shape); rr = np.hypot(X - cx, Y - cy)
    beam = rr < 1.15 * R; halo = (rr > 1.2 * R) & (rr < 1.6 * R); inner = (rr > 0.3 * R) & (rr < 0.8 * R)
    level = np.median(net[inner])
    # smear: columns crossing the beam centre, rows beyond 1.6 R above and below, vs columns well outside the beam
    cols_in = np.abs(np.arange(L.shape[1]) - cx) < 0.4 * R
    rows_out = (np.abs(np.arange(L.shape[0]) - cy) > 1.6 * R)
    far = np.abs(np.arange(L.shape[1]) - cx) > 1.6 * R
    smear = np.nan
    if rows_out.sum() > 20 and far.sum() > 20:
        smear = float(np.mean(net[np.ix_(rows_out, cols_in)]) - np.mean(net[np.ix_(rows_out, far)]))
    return {"x_mm": r["x_mm"], "time": r["time"], "exp_s": r["exposure_us"] * 1e-6,
            "dark_mean": float(D.mean()), "dark_corner_med": float(np.median(corner(D))),
            "dark_beam_minus_corner": float(D[beam].mean() - np.median(corner(D))),
            "dark_beam_std": float(D[beam].std()),
            "resid_bkg_light_minus_dark": float(bk), "flux_adu": float(net[beam].sum()),
            "flux_per_s": float(net[beam].sum() / (r["exposure_us"] * 1e-6)),
            "level_inner_adu": float(level), "peak_9999": float(np.percentile(net[beam], 99.99)),
            "halo_over_level": float(np.mean(net[halo]) / level), "smear_over_level": float(smear / level)}


summary = {}
fig, AX = plt.subplots(2, 4, figsize=(19, 8.5))
fig2, BX = plt.subplots(2, 4, figsize=(19, 8.5))
for row, (src, scan) in enumerate(SCANS.items()):
    ok = rows_ok(scan)
    x = np.array([r["x_mm"] for r in ok]); expo = np.array([r["exposure_us"] * 1e-6 for r in ok])
    R50 = np.array([r["d_edge_mm"] / 2 for r in ok]); sig = np.array([r["sigma_mm"] for r in ok])
    Rmom = sig * np.median(R50 / sig)
    f6 = json.loads((FN / f"fresnel_fit_{scan}.json").read_text()); b6 = next(iter(f6["bands"].values()))
    assert np.allclose(f6["x_mm"], x)
    Rg = np.array(b6["Rg_mm"]); blur = np.array(b6["blur_sigma_um"])
    q = {"R_g Fresnel (6 Nov fit, scalar dark)": Rg, "R50 (50 % edge)": R50, "R_mom (moments x median k)": Rmom}
    fp = OUT / f"fresnel_fit_{scan}_blurfree_darkpix.json"
    if fp.exists():
        bp = next(iter(json.loads(fp.read_text())["bands"].values()))
        q["R_g Fresnel (pixel darks)"] = np.array(bp["Rg_mm"]); blur_pix = np.array(bp["blur_sigma_um"])
    else:
        blur_pix = None
    blocks = np.unique(expo, return_inverse=True)[1]
    bounds = [0.5 * (x[i] + x[i + 1]) for i in range(len(x) - 1) if expo[i] != expo[i + 1]]
    say(f"===== {src}: {scan}, {len(x)} images 16-49.95 mm, exposure blocks (s): "
        + ", ".join(f"{e:.3f} [{x[expo == e].min():.0f}-{x[expo == e].max():.0f}]" for e in np.unique(expo)))
    say(f"exposure boundaries at x = {', '.join(f'{b:.1f}' for b in bounds)} mm")
    S = {"x_mm": x.tolist(), "exposure_s": expo.tolist(), "boundaries_mm": bounds, "quantities": {}}
    for name, y in q.items():
        c, e, res = linfit(x, y)
        scale = 2 if name.startswith("R_g") or name.startswith("R50") or name.startswith("R_mom") else 1
        F = 1 / (2 * abs(c[0]))
        d = {"F_all": F, "resid_um": (res * 1e3).tolist(), "rms_um": float(res.std() * 1e3)}
        # per exposure block
        pb = []
        for bi in np.unique(blocks):
            s_ = blocks == bi
            if s_.sum() >= 3:
                cb, eb, _ = linfit(x[s_], y[s_])
                pb.append({"exp_s": float(expo[s_][0]), "x": [float(x[s_].min()), float(x[s_].max())], "n": int(s_.sum()),
                           "F": float(1 / (2 * abs(cb[0]))), "F_err": float(eb[0] / (2 * cb[0] ** 2))})
        d["per_block"] = pb
        segs = {}
        for lo, hi in ((16, 35), (36, 50), (16, 28), (29, 40), (41, 50)):
            s_ = (x >= lo - 1e-3) & (x <= hi + 1e-3)
            cb, eb, rb = linfit(x[s_], y[s_])
            segs[f"{lo}-{hi}"] = {"F": float(1 / (2 * abs(cb[0]))), "F_err": float(eb[0] / (2 * cb[0] ** 2)), "n": int(s_.sum()),
                                  "rms_um": float(rb.std() * 1e3)}
        d["segments"] = segs
        d["models"] = models(x, y, blocks)
        # jump at each exposure boundary: offset between lines fitted on the 4 points either side, at the boundary
        jumps = []
        for bnd in bounds:
            l_ = (x < bnd) & (x > bnd - 4.5); r_ = (x > bnd) & (x < bnd + 4.5)
            if l_.sum() >= 3 and r_.sum() >= 3:
                # common slope, two offsets
                A = np.column_stack([x[l_ | r_] - bnd, l_[l_ | r_].astype(float), r_[l_ | r_].astype(float)])
                cc, *_ = np.linalg.lstsq(A, y[l_ | r_], rcond=None); rr_ = y[l_ | r_] - A @ cc
                se = np.sqrt(np.diag(np.linalg.inv(A.T @ A)) * (rr_ @ rr_) / max(len(rr_) - 3, 1))
                jumps.append({"at_mm": bnd, "jump_um": float((cc[2] - cc[1]) * 1e3), "err_um": float(np.hypot(se[1], se[2]) * 1e3)})
        # same test at the non-boundary midpoints (control)
        ctrl = []
        for bnd in np.arange(17.5, 48.6, 1.0):
            if min(abs(bnd - b) for b in bounds) < 0.6:
                continue
            l_ = (x < bnd) & (x > bnd - 4.5); r_ = (x > bnd) & (x < bnd + 4.5)
            if l_.sum() >= 3 and r_.sum() >= 3:
                A = np.column_stack([x[l_ | r_] - bnd, l_[l_ | r_].astype(float), r_[l_ | r_].astype(float)])
                cc, *_ = np.linalg.lstsq(A, y[l_ | r_], rcond=None)
                ctrl.append(float((cc[2] - cc[1]) * 1e3))
        d["jumps_at_boundaries"] = jumps; d["jumps_elsewhere_um"] = ctrl
        S["quantities"][name] = d
        say(f"-- {name}: F (all) {F:.3f}, line residual rms {d['rms_um']:.1f} um")
        say("   F per exposure block: " + "; ".join(f"{p['exp_s']:.2f} s [{p['x'][0]:.0f}-{p['x'][1]:.0f}] {p['F']:.2f}+-{p['F_err']:.2f}" for p in pb))
        say("   F per segment: " + "; ".join(f"{k} {v['F']:.3f}+-{v['F_err']:.3f}" for k, v in segs.items()))
        say("   models (rms um / BIC): " + "; ".join(f"{k} {v['rms_um']:.2f}/{v['BIC']:.1f} (k={v['k']})" for k, v in d["models"].items()))
        say("   jump at exposure boundaries [um]: " + ", ".join(f"{j['at_mm']:.1f}: {j['jump_um']:+.1f}+-{j['err_um']:.1f}" for j in jumps))
        say(f"   same jump test at the {len(ctrl)} non-boundary positions: rms {np.std(ctrl):.1f} um, max |jump| {np.max(np.abs(ctrl)):.1f} um")
    say(f"-- blur (6 Nov fit) / R_g: median 16-30 mm {np.median(blur[x <= 30] / 1e3 / Rg[x <= 30]):.3f}, 31-49.95 mm "
        f"{np.median(blur[x > 30] / 1e3 / Rg[x > 30]):.3f}")
    # frames
    fd = [frame_diag(scan, r) for r in ok]
    S["frames"] = fd
    t = np.array([np.datetime64(f["time"][:19]) for f in fd]); tm = (t - t[0]).astype("timedelta64[s]").astype(float) / 60
    fps = np.array([f["flux_per_s"] for f in fd]); fps_n = fps / np.median(fps)
    say(f"-- frames: flux/exposure (normalised to the median) range {fps_n.min():.3f}-{fps_n.max():.3f} over {tm[-1]:.1f} min; "
        f"peak 99.99 % {min(f['peak_9999'] for f in fd):.0f}-{max(f['peak_9999'] for f in fd):.0f} ADU")
    say(f"   dark mean {min(f['dark_mean'] for f in fd):.2f}-{max(f['dark_mean'] for f in fd):.2f} ADU; dark under the beam minus corners "
        f"{min(f['dark_beam_minus_corner'] for f in fd):+.2f} to {max(f['dark_beam_minus_corner'] for f in fd):+.2f} ADU "
        f"(signal level inside the beam {min(f['level_inner_adu'] for f in fd):.0f}-{max(f['level_inner_adu'] for f in fd):.0f} ADU)")
    say(f"   residual background light-dark in the corners {min(f['resid_bkg_light_minus_dark'] for f in fd):+.2f} to "
        f"{max(f['resid_bkg_light_minus_dark'] for f in fd):+.2f} ADU; halo 1.2-1.6 R / level "
        f"{min(f['halo_over_level'] for f in fd):.4f}-{max(f['halo_over_level'] for f in fd):.4f}; smear / level "
        f"{np.nanmin([f['smear_over_level'] for f in fd]):+.5f} to {np.nanmax([f['smear_over_level'] for f in fd]):+.5f}")
    rg_res = np.array(S["quantities"]["R_g Fresnel (6 Nov fit, scalar dark)"]["resid_um"])
    say(f"   correlation of the R_g residual with flux/exposure: r = {np.corrcoef(rg_res, fps_n)[0, 1]:+.2f}; with exposure: "
        f"r = {np.corrcoef(rg_res, np.log(expo))[0, 1]:+.2f}; with halo: r = {np.corrcoef(rg_res, [f['halo_over_level'] for f in fd])[0, 1]:+.2f}; "
        f"R50 residual with flux: r = {np.corrcoef(S['quantities']['R50 (50 % edge)']['resid_um'], fps_n)[0, 1]:+.2f}")
    summary[src] = S

    # ---- figure 1: residuals
    a = AX[row]
    cols = {"R_g Fresnel (6 Nov fit, scalar dark)": "#eb6834", "R_g Fresnel (pixel darks)": "#8a3ffc", "R50 (50 % edge)": "#2a78d6",
            "R_mom (moments x median k)": "#1a9e5c"}
    for name, d in S["quantities"].items():
        a[0].plot(x, d["resid_um"], "o-", ms=3, lw=0.8, color=cols[name], label=f"{name}: F/{d['F_all']:.2f}")
    a[1].plot(x, blur, "o-", ms=3, color="#eb6834", label="blur, 6 Nov fit")
    if blur_pix is not None:
        a[1].plot(x, blur_pix, "s--", ms=3, color="#8a3ffc", label="blur, pixel-dark refit")
    a[1].plot(x, 0.03 * Rg * 1e3, ":", color="#6b6a63", label="0.03 x R_g (for scale)")
    for name, d in S["quantities"].items():
        for p in d["per_block"]:
            a[2].errorbar(np.mean(p["x"]) + (list(S["quantities"]).index(name) - 1.5) * 0.25, p["F"], yerr=p["F_err"], xerr=(p["x"][1] - p["x"][0]) / 2,
                          fmt="o", ms=3, color=cols[name], capsize=0, lw=0.8)
        for k, v in d["segments"].items():
            if k in ("16-35", "36-50"):
                lo, hi = (float(s_) for s_ in k.split("-"))
                a[2].plot([lo, hi], [v["F"]] * 2, color=cols[name], lw=2.5, alpha=0.5)
    a[2].set_ylim(14.5, 20.5); a[2].axhline(16.89, color="#6b6a63", ls=":", lw=1)
    a[3].plot(tm, fps_n, "o-", ms=3, color="#d6a12a", label="net flux / exposure (norm.)")
    a[3].plot(tm, np.array([f["peak_9999"] for f in fd]) / 4095 / 0.5, "s-", ms=3, color="#6b6a63", label="peak (99.99 %) / (0.5 full scale)")
    for i in range(len(x) - 1):
        if expo[i] != expo[i + 1]:
            a[3].axvline(0.5 * (tm[i] + tm[i + 1]), color="#bbbbbb", lw=0.8)
    for j in range(3):
        for bnd in bounds:
            a[j].axvline(bnd, color="#bbbbbb", lw=0.8)
        a[j].set_xlabel("stage position x [mm]")
    a[0].set_ylabel("residual from a straight line [um]"); a[0].set_title(f"({'ab'[row]}1) {src}: radius residuals; grey lines = exposure changes", loc="left", fontsize=9)
    a[1].set_ylabel("Gaussian blur sigma [um]"); a[1].set_title(f"({'ab'[row]}2) {src}: blur fitted by the Fresnel fit", loc="left", fontsize=9)
    a[2].set_ylabel("F/#"); a[2].set_title(f"({'ab'[row]}3) {src}: F/# per exposure block (dots) and 16-35 / 36-50 mm (bars); dotted: 16.89", loc="left", fontsize=9)
    a[3].set_xlabel("time from first image [min]"); a[3].set_ylabel("ratio"); a[3].set_title(f"({'ab'[row]}4) {src}: flux and peak vs time; grey = exposure changes", loc="left", fontsize=9)
    for j in (0, 1, 3):
        a[j].legend(frameon=False, fontsize=7)
    # ---- figure 2: frame diagnostics vs x
    b = BX[row]
    b[0].plot(x, [f["dark_mean"] for f in fd], "o-", ms=3, label="dark mean (whole frame)")
    b[0].plot(x, [f["dark_corner_med"] for f in fd], "s-", ms=3, label="dark, corner median")
    b[0].plot(x, [f["dark_corner_med"] + f["dark_beam_minus_corner"] for f in fd], "^-", ms=3, label="dark, mean under the beam")
    b[0].set_ylabel("ADU"); b[0].set_title(f"({'ab'[row]}1) {src}: shutter darks (same exposure)", loc="left", fontsize=9)
    b[1].plot(x, [f["resid_bkg_light_minus_dark"] for f in fd], "o-", ms=3, color="#eb6834")
    b[1].set_ylabel("ADU"); b[1].set_title(f"({'ab'[row]}2) {src}: light - dark in the corners", loc="left", fontsize=9)
    b[2].plot(x, [f["halo_over_level"] * 100 for f in fd], "o-", ms=3, color="#2a78d6", label="halo 1.2-1.6 R")
    b[2].plot(x, [f["smear_over_level"] * 100 for f in fd], "s-", ms=3, color="#1a9e5c", label="smear in beam columns")
    b[2].set_ylabel("% of the beam level"); b[2].set_title(f"({'ab'[row]}3) {src}: light outside the edge", loc="left", fontsize=9)
    b[3].plot(x, [f["level_inner_adu"] for f in fd], "o-", ms=3, color="#d6a12a", label="median level 0.3-0.8 R")
    b[3].plot(x, [f["peak_9999"] for f in fd], "s-", ms=3, color="#6b6a63", label="99.99 % of the beam")
    b[3].set_ylabel("ADU (net)"); b[3].set_title(f"({'ab'[row]}4) {src}: signal level per image", loc="left", fontsize=9)
    for j in range(4):
        for bnd in bounds:
            b[j].axvline(bnd, color="#bbbbbb", lw=0.8)
        b[j].set_xlabel("stage position x [mm]")
    for j in (0, 2, 3):
        b[j].legend(frameon=False, fontsize=7)
for F_, A_ in ((fig, AX), (fig2, BX)):
    for a_ in A_.ravel():
        a_.grid(color="#e4e3dc", lw=0.6)
        for s_ in ("top", "right"):
            a_.spines[s_].set_visible(False)
    F_.tight_layout()
fig.savefig(OUT / "exposure_check_resid.png", dpi=105); fig2.savefig(OUT / "exposure_check_frames.png", dpi=105)
(OUT / "exposure_check.json").write_text(json.dumps(summary, indent=1, default=float))
with (OUT / "exposure_check.out").open("a") as fh:
    fh.write("\n".join(lines) + "\n")
