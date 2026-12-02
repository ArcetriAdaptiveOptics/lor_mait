# 18 Nov 2026 copy of data/20261117/flat/kl_flatten_shs.py (log 20261118 §10): HeNe golden, tune 8 steps.
# -*- coding: utf-8 -*-
"""[17 Nov 2026: copy of data/20261106/shs_flat/kl_flatten_shs.py; added --pre-wait-min: after the bias is applied the
script waits that long before tuning and calibrating (the DM settles for ~20 min after a command, C-69); added
--remove-focus: defocus (r^2 on the lenslet grid) fitted and removed from every SHS map with piston/tip/tilt, so the
loop neither measures nor corrects focus (the SHS reads Z4 -700 nm with the field lens, a conjugation offset).]
[Copy of scripts/kl_flatten_shs.py for 6 Nov 2026 (log 20261106 §15). Changes: no SHSWorks setup / freerun /
camera calls (frozen configuration, golden check instead, exposure line ignored); filter wheel set to --wheel
(default 2) first; with the DM at the bias, the SHS exposure is tuned to --tune-frac (0.72) of full scale
(shs_golden.tune) and a shutter dark is taken (shs_golden.take_dark) before any evaluation; the IM pack is saved
in the run folder only (bench/kl_im_shs of October untouched); ROOT = parents[3].]

Close a KL modal loop: Optocraft SHS senses, BAX699 corrects.

The KL commands are bench/KL_20261015/KLCmd_1um.fits. The SHS pupil is not
the interferometer pupil, so an interaction matrix is measured (or loaded):
push-pull of each kept KL mode on top of a bias command. The loop then nulls
the SHS wave-front with piston/tip/tilt removed (same map pipeline as
dm_flatten_shs.py; field 43 is the PTT-subtracted WFE RMS).

The IM pack is written to --save-im-dir (default bench/kl_im_shs/) so the next
run can skip push-pull with --im-dir.

usage:
  python scripts/kl_flatten_shs.py --bias logs/.../flat_cmd.fits
  python scripts/kl_flatten_shs.py --im-dir bench/kl_im_shs --bias ...
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from dm_flatten_shs import ShapeDM, ShsWavefront, actuator_xy, measure, rms, stroke
from dm_hold import load_cmd, read_fits

from relay_align.lab.devices import AlpaoDM


def save_vector_fits(path: Path, vec: np.ndarray, **header) -> None:
    hdr = fits.Header()
    for key, val in header.items():
        hdr[key] = val
    fits.PrimaryHDU(np.asarray(vec, float).reshape(-1), header=hdr).writeto(path, overwrite=True)


def load_kl() -> tuple[np.ndarray, dict]:
    """KLCmd_1um: shape (n_modes, 97), command per 1 um RMS."""
    path = ROOT / "bench" / "KL_20261015" / "KLCmd_1um.fits"
    with fits.open(path) as hdul:
        kl = np.array(hdul[0].data, dtype=float)
    meta = json.loads((path.parent / "kl_meta.json").read_text(encoding="utf-8"))
    return kl, meta


def load_bias(path: Path) -> np.ndarray:
    cmd, _hdr = load_cmd(path)
    return np.asarray(cmd, float).ravel()


def select_modes(kl: np.ndarray, produced_rms: np.ndarray, max_modes: int = 30) -> tuple[np.ndarray, np.ndarray]:
    """Lowest KL modes the DM actually makes, poked so |delta cmd| stays <= 0.04.

    Poke amplitude is in um of the interferometer KL. Modes whose 40 nm poke
    would already exceed 0.04 of command are left out (the high-order tail).
    """
    absmax = np.max(np.abs(kl), axis=1)
    poke_um = np.minimum(0.10, 0.04 / np.maximum(absmax, 1e-9))
    keep = np.flatnonzero((produced_rms >= 0.97) & (poke_um >= 0.04))
    keep = keep[:max_modes]
    return keep, poke_um[keep]


def save_im_pack(dir_path: Path, im: np.ndarray, mask: np.ndarray, modes: np.ndarray,
                 poke_um: np.ndarray, svals: np.ndarray, n_kept: int, meta: dict) -> None:
    """Reusable IM pack: im.fits, mask.fits, meta.json (modes, SVD cut, …)."""
    dir_path.mkdir(parents=True, exist_ok=True)
    hdr = fits.Header()
    hdr["TN"] = meta.get("tn", "")
    hdr["NMODES"] = (int(modes.size), "KL columns")
    fits.PrimaryHDU(im.astype(np.float64), header=hdr).writeto(dir_path / "im.fits", overwrite=True)
    fits.PrimaryHDU(mask.astype(np.uint8)).writeto(dir_path / "mask.fits", overwrite=True)
    fits.PrimaryHDU(svals.astype(np.float64)).writeto(dir_path / "singular_values.fits", overwrite=True)
    (dir_path / "meta.json").write_text(json.dumps({
        **meta,
        "modes": [int(m) for m in modes],
        "poke_um": [float(p) for p in poke_um],
        "n_kept": int(n_kept),
        "im_shape": list(im.shape),
        "n_mask": int(mask.sum()),
    }, indent=2), encoding="utf-8")


def load_im_pack(dir_path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict]:
    dir_path = Path(dir_path)
    with fits.open(dir_path / "im.fits") as hdul:
        im = np.array(hdul[0].data, dtype=float)
    with fits.open(dir_path / "mask.fits") as hdul:
        mask = np.array(hdul[0].data, dtype=bool)
    meta = json.loads((dir_path / "meta.json").read_text(encoding="utf-8"))
    modes = np.asarray(meta["modes"], int)
    poke_um = np.asarray(meta["poke_um"], float)
    return im, mask, modes, poke_um, meta


def prepare_shs(wfs, setup: str, say) -> None:
    if setup:
        say("load_setup: " + wfs._c.load_setup(setup))
        time.sleep(1.0)
    wfs._c.set_shs_freerun_state(0)
    time.sleep(0.5)
    say("open_cameras: " + wfs._c.open_cameras())
    time.sleep(2.0)
    say("freerun on: " + wfs._c.set_shs_freerun_state(1))
    time.sleep(2.0)


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "lab" / "lab_config.yaml"))
    ap.add_argument("--gain", type=float, default=0.5)
    ap.add_argument("--max-iter", type=int, default=12)
    ap.add_argument("--settle", type=float, default=0.4)
    ap.add_argument("--nframes", type=int, default=2)
    ap.add_argument("--svd", type=float, default=0.05)
    ap.add_argument("--max-modes", type=int, default=30)
    ap.add_argument("--max-missing", type=float, default=0.08)
    ap.add_argument("--bias", default=str(ROOT / "bench" / "flatPosition.fits"),
                    help="operating-point command (.fits or .txt) for IM and loop")
    ap.add_argument("--wheel", type=int, default=2, help="FW102C position (6 Nov: laser diode, OD 1.21)")
    ap.add_argument("--tune-frac", type=float, default=0.72)
    ap.add_argument("--remove-focus", action="store_true",
                    help="remove defocus (r^2) as well as piston/tip/tilt from every SHS map: the loop ignores focus")
    ap.add_argument("--pre-wait-min", type=float, default=0.0, help="wait after applying the bias (DM settling)")
    ap.add_argument("--im-dir", default=None,
                    help="load saved IM pack (im.fits, mask.fits, meta.json); skip push-pull")
    ap.add_argument("--save-im-dir", default="",
                    help="where to copy the reusable IM pack after calibration")
    ap.add_argument("--append-session", type=Path, default=None,
                    help="append result section to this markdown session log")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    dcfg = dict(cfg["devices"]["dm"])
    kl, meta = load_kl()
    bias_path = Path(a.bias)
    bias = load_bias(bias_path)
    if kl.shape[1] != bias.size:
        raise SystemExit(f"KL columns {kl.shape[1]} != bias {bias.size}")
    produced = np.array(meta["produced_rms"], float)

    load_im = a.im_dir is not None
    saved_mask = None
    if load_im:
        im, saved_mask, modes, poke_um, im_meta = load_im_pack(a.im_dir)
        say_modes = modes
    else:
        modes, poke_um = select_modes(kl, produced, a.max_modes)
        say_modes = modes
        im = None
        im_meta = {}

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / cfg["session"]["log_dir"] / stamp[:8] / f"{stamp}_kl_flatten"
    out.mkdir(parents=True)
    logf = open(out / "run.log", "a", encoding="utf-8")

    def say(msg: str) -> None:
        line = f"{dt.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    say(f"kl_flatten_shs {stamp}  modes {say_modes.tolist()}")
    say(f"poke um: " + ", ".join(f"{m}:{p:.3f}" for m, p in zip(modes, poke_um)))
    say(f"bias {bias_path} absmax {np.max(np.abs(bias)):.4f} rms {rms(bias):.4f}")
    if load_im:
        say(f"loading IM pack from {a.im_dir} (no push-pull)")
    save_vector_fits(out / f"{stamp}_bias.fits", bias, TN=stamp, SOURCE=str(bias_path.resolve()),
                     DM=dcfg["serial"], UNITS="normalised")

    alpao = AlpaoDM(dcfg)
    dm = ShapeDM(alpao)
    wfs = ShsWavefront(cfg["devices"]["shs"], a.nframes)
    summary: dict = {"time": stamp, "args": {k: (str(v) if isinstance(v, Path) else v)
                                             for k, v in vars(a).items()},
                     "modes": modes.tolist(),
                     "poke_um": poke_um.tolist(), "max_cmd": dcfg["max_cmd"],
                     "im_loaded": load_im}
    try:
        say("open DM: " + alpao.open())
        from relay_align.lab.fw102c import FW102C
        wc = cfg["devices"]["filter_wheel"]; fw = FW102C(wc["ftdi_serial"], wc["positions"]); fw.open()
        say(f"filter wheel -> {fw.move(a.wheel)} (OD {wc['od'].get(a.wheel)})"); fw.close()
        dm.set_shape(np.clip(bias, -dm.max_cmd, dm.max_cmd)); time.sleep(1.0)
        if a.pre_wait_min > 0:
            say(f"bias applied, waiting {a.pre_wait_min} min for the DM to settle")
            t_end = time.time() + 60 * a.pre_wait_min
            while time.time() < t_end:
                time.sleep(min(60.0, max(0.0, t_end - time.time())))
                say(f"  settling, {max(0.0, t_end - time.time()) / 60:.1f} min left")
        from relay_align.lab import shs_golden as sg
        from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink
        g = sg.load(source="HeNe"); sl = ShsLink(timeout_s=30); sl.connect(); sl.use_items(list(PF))   # 18 Nov: per-source golden
        try:
            with DialogWatch():
                bad = [b for b in sg.check(sl, g) if not b.startswith("camera SHU")]
                if bad:
                    raise RuntimeError(f"SHSWorks not on the frozen configuration: {bad}")
                sg.take_dark(sl, cfg["devices"]["shutter"]["serial"]); sl.grab()
                e = sg.tune(sl, g, target_frac=a.tune_frac, iters=8)
                say(f"SHS exposure tuned at the bias: {e:.0f} us (target {a.tune_frac} of full scale)")
                sg.take_dark(sl, cfg["devices"]["shutter"]["serial"]); sl.grab()
                say("SHS dark taken at that exposure (shutter)")
                summary["shs_exposure_us"] = e; summary["wheel"] = a.wheel
        finally:
            sl.close()
        say("open SHS: " + wfs.open())
        a.setup = "frozen (lab/shs_golden/golden.yaml)"
        dm.settle_s = a.settle
        wfs.max_missing = a.max_missing

        def send(cmd: np.ndarray) -> np.ndarray:
            cmd = np.clip(np.asarray(cmd, float), -dm.max_cmd, dm.max_cmd)
            dm.set_shape(cmd)
            return cmd

        send(bias)
        if load_im:
            n_pix = wfs.set_mask(mask=saved_mask)
            say(f"pupil mask from IM pack: {n_pix} points, grid {wfs.shape}")
            if im.shape[0] != n_pix:
                raise RuntimeError(
                    f"loaded IM rows {im.shape[0]} != mask points {n_pix}; recalibrate with push-pull")
        else:
            n_pix = wfs.set_mask(n=5, erode=1)
            say(f"pupil mask at bias: {n_pix} points, grid {wfs.shape}")
        if a.remove_focus:              # 17 Nov: SHS not conjugate with the field lens (Z4 -700 nm): leave focus alone
            yy, xx = np.nonzero(wfs.mask); xc, yc = xx - xx.mean(), yy - yy.mean()
            wfs._ptt = np.column_stack([wfs._ptt, xc ** 2 + yc ** 2])
            say("defocus removed from the SHS maps as well as piston/tip/tilt (--remove-focus)")
        fits.PrimaryHDU(wfs.mask.astype(np.uint8)).writeto(out / f"{stamp}_mask.fits", overwrite=True)

        before = measure(wfs, 4)
        say(f"at bias: {before['rms_nm']:.1f} nm rms (PTT removed), {before['ptv_nm']:.0f} nm PtV "
            f"(noise {before['noise_rms_nm']:.1f} nm)")
        if "zernike_nm" in before:
            say("Zernikes nm: " + ", ".join(f"{k} {v:.1f}" for k, v in before["zernike_nm"].items()))
        stats43 = wfs._c.get_field_stats(43, "ORG")
        say(f"field 43 WFE (PTT subtracted) at bias: "
            f"RMS {float(stats43.get('RMS', 0))*1000:.2f} nm")
        fits.PrimaryHDU(wfs.to_map(before["vec"]).astype(np.float32)).writeto(
            out / f"{stamp}_wf_bias.fits", overwrite=True)

        if not load_im:
            say(f"push-pull of {modes.size} KL modes (calibrating IM)")
            im = np.zeros((before["vec"].size, modes.size))
            t0 = time.perf_counter()
            for j, (mode, amp) in enumerate(zip(modes, poke_um)):
                row = kl[mode]
                send(bias + amp * row)
                plus = wfs.acquire_map(nframes=a.nframes)
                send(bias - amp * row)
                minus = wfs.acquire_map(nframes=a.nframes)
                send(bias)
                im[:, j] = (plus - minus) / (2.0 * amp)
                say(f"  KL {mode:2d} poke {amp:.3f} um  response {rms(im[:, j]):.0f} nm/um  "
                    f"missing {wfs.n_missing} outliers {wfs.n_outliers}")
            say(f"interaction matrix in {time.perf_counter() - t0:.0f} s")
        else:
            say(f"using loaded IM shape {im.shape}")

        im_hdr = fits.Header()
        im_hdr["TN"] = stamp
        im_hdr["KLMODES"] = (", ".join(str(m) for m in modes), "KL indices")
        fits.PrimaryHDU(im.astype(np.float64), header=im_hdr).writeto(
            out / f"{stamp}_im.fits", overwrite=True)

        u, s, vt = np.linalg.svd(im, full_matrices=False)
        n_kept = int(np.sum(s > a.svd * s[0]))
        n_kept = max(n_kept, 1)
        if load_im and "n_kept" in im_meta:
            # keep SVD cut from calibration unless it exceeds current rank
            n_kept = min(int(im_meta["n_kept"]), s.size)
            n_kept = max(n_kept, 1)
        s_inv = np.zeros_like(s)
        s_inv[:n_kept] = 1.0 / s[:n_kept]
        # um of KL per nm of wave-front
        recon = (vt.T * s_inv) @ u.T
        say(f"SVD kept {n_kept}/{s.size}, condition {s[0] / s[n_kept - 1]:.2f}, "
            f"s0 {s[0]:.4g} s_last {s[-1]:.4g}")
        save_vector_fits(out / f"{stamp}_singular_values.fits", s, TN=stamp)

        if not load_im:
            pack_meta = {
                "tn": stamp,
                "bias_file": str(bias_path.resolve()),
                "shs_setup": a.setup,
                "svd": a.svd,
                "nframes": a.nframes,
                "settle": a.settle,
                "kl_basis": "bench/KL_20261015/KLCmd_1um.fits",
                "note": "SHS KL IM; rows = PTT-removed WF pixels, cols = KL modes",
            }
            if a.save_im_dir:
                save_im_pack(Path(a.save_im_dir), im, wfs.mask, modes, poke_um, s, n_kept, pack_meta)
            save_im_pack(out / "im_pack", im, wfs.mask, modes, poke_um, s, n_kept, pack_meta)
            say(f"IM pack saved to {out / 'im_pack'}")

        alpha = np.zeros(modes.size)
        history = []
        say(f"loop gain {a.gain}, max {a.max_iter} iterations")
        for it in range(a.max_iter):
            wf = wfs.acquire_map(nframes=a.nframes)
            r = rms(wf)
            delta = -a.gain * (recon @ wf)
            alpha = alpha + delta
            cmd = send(bias + alpha @ kl[modes])
            # the command that was really sent, so a clip does not wind the integrator up
            alpha, *_ = np.linalg.lstsq(kl[modes].T, cmd - bias, rcond=None)
            h = {"iter": it, "rms_nm": r, "missing": wfs.n_missing,
                 "alpha_um": alpha.tolist(), **stroke(cmd, dm.max_cmd)}
            history.append(h)
            say(f"  iter {it:2d}: WF {r:7.1f} nm  max|cmd| {h['max_abs']:.4f}  "
                f"at clip {h['n_at_clip']}  missing {wfs.n_missing}")
            if it >= 2 and abs(history[-2]["rms_nm"] - r) < 0.02 * max(history[-2]["rms_nm"], 1.0) \
                    and abs(history[-3]["rms_nm"] - history[-2]["rms_nm"]) < 0.02 * max(history[-3]["rms_nm"], 1.0):
                say("  converged")
                break

        flat = dm.get_shape()
        save_vector_fits(out / f"{stamp}_flat_cmd.fits", flat, TN=stamp,
                         BIAS=str(bias_path.resolve()), DM=dcfg["serial"],
                         UNITS="normalised", ORIGIN="KL SHS loop")
        after = measure(wfs, 4)
        stats43_after = wfs._c.get_field_stats(43, "ORG")
        say(f"flattened: {after['rms_nm']:.1f} nm rms, {after['ptv_nm']:.0f} nm PtV "
            f"(noise {after['noise_rms_nm']:.1f} nm)")
        if "zernike_nm" in after:
            say("Zernikes nm: " + ", ".join(f"{k} {v:.1f}" for k, v in after["zernike_nm"].items()))
        say(f"field 43 WFE (PTT subtracted) flattened: "
            f"RMS {float(stats43_after.get('RMS', 0))*1000:.2f} nm")
        fits.PrimaryHDU(wfs.to_map(after["vec"]).astype(np.float32)).writeto(
            out / f"{stamp}_wf_flat.fits", overwrite=True)

        artifacts = sorted(p.name for p in out.iterdir() if p.is_file())
        say("artifacts: " + ", ".join(artifacts))

        summary.update({
            "tn": stamp,
            "bias_file": str(bias_path.resolve()),
            "shs_setup": a.setup,
            "artifacts": artifacts,
            "n_points": int(wfs.mask.sum()),
            "n_modes_kept": n_kept,
            "singular_values": s.tolist(),
            "history": history,
            "before": {k: v for k, v in before.items() if k != "vec"},
            "after": {k: v for k, v in after.items() if k != "vec"},
            "field43_before": {k: float(stats43[k]) for k in stats43 if isinstance(stats43[k], (int, float))},
            "field43_after": {k: float(stats43_after[k]) for k in stats43_after
                              if isinstance(stats43_after[k], (int, float))},
            "stroke": stroke(flat, dm.max_cmd),
            "delta_from_bias": stroke(flat - bias, dm.max_cmd),
            "flat_cmd_fits": str((out / f"{stamp}_flat_cmd.fits").resolve()),
        })
        _plots(out, wfs, before, after, flat, bias, s, n_kept, history, modes, im, stamp)
        say(f"RESULT {before['rms_nm']:.1f} -> {after['rms_nm']:.1f} nm rms (PTT removed)")
        say(f"RESULT delta from bias: max|dcmd| {summary['delta_from_bias']['max_abs']:.4f} "
            f"rms {summary['delta_from_bias']['rms']:.4f}")
        _append_session(a.append_session, stamp, out, summary, before, after, stats43, stats43_after)
    except BaseException as e:
        say(f"ABORTED: {type(e).__name__}: {e}")
        raise
    finally:
        def _json_default(o):
            if isinstance(o, Path):
                return str(o)
            return float(o)

        (out / "summary.json").write_text(
            json.dumps(summary, indent=1, default=_json_default), encoding="utf-8")
        wfs.close()
        alpao.close()
        say(f"DM reset and released; results in {out}")
        logf.close()


def _append_session(path: Path | None, tn: str, out: Path, summary: dict,
                    before, after, stats43, stats43_after) -> None:
    if path is None or not path.parent.exists():
        return
    f43_b = float(stats43.get("RMS", 0)) * 1000
    f43_a = float(stats43_after.get("RMS", 0)) * 1000
    lines = [
        "",
        f"## KL IM + flatten ({tn})",
        "",
        f"- **tn:** `{tn}`",
        f"- **Run directory:** `logs/{out.name}/`",
        f"- **Bias (operating point):** `{summary['bias_file']}`",
        f"- **SHS setup:** `{summary.get('shs_setup')}`",
        f"- **Flat command (FITS):** `{summary['flat_cmd_fits']}`",
        "",
        "### Files written",
        "",
    ]
    for name in summary.get("artifacts", []):
        lines.append(f"- `{name}`")
    lines += [
        "",
        "### Wave-front (PTT removed, field 42 pipeline)",
        "",
        f"| stage | rms [nm] | ptv [nm] |",
        f"|---|---:|---:|",
        f"| at bias | {before['rms_nm']:.2f} | {before['ptv_nm']:.0f} |",
        f"| after loop | {after['rms_nm']:.2f} | {after['ptv_nm']:.0f} |",
        "",
        "### Field 43 — WFE RMS (PTT subtracted)",
        "",
        f"| stage | RMS [nm] |",
        f"|---|---:|",
        f"| at bias | {f43_b:.4f} |",
        f"| after loop | **{f43_a:.4f}** |",
        "",
        f"- Loop modes: {summary.get('modes')}",
        f"- SVD modes kept: {summary.get('n_modes_kept')}",
        f"- IM loaded (no push-pull): {summary.get('im_loaded')}",
        "",
    ]
    path.write_text(path.read_text(encoding="utf-8") + "\n".join(lines) + "\n", encoding="utf-8")


def _plots(out, wfs, before, after, cmd, bias, svals, n_kept, history, modes, im, tn: str) -> None:
    fig, ax = plt.subplots(2, 3, figsize=(15, 9))
    lim = max(np.nanmax(np.abs(before["vec"])), 1.0)
    for a, d, t in ((ax[0, 0], before, "at bias"), (ax[0, 1], after, "KL loop")):
        ims = a.imshow(wfs.to_map(d["vec"]), origin="lower", cmap="RdBu_r", vmin=-lim, vmax=lim)
        a.set_title(f"{t}: {d['rms_nm']:.1f} nm rms\n(piston/tip/tilt removed)")
        fig.colorbar(ims, ax=a, label="nm")
    x, y = actuator_xy()
    delta = cmd - bias
    mc = float(np.max(np.abs(delta))) or 1e-3
    sc = ax[0, 2].scatter(x, y, c=delta, s=220, cmap="RdBu_r", vmin=-mc, vmax=mc, edgecolors="k")
    ax[0, 2].set_aspect("equal")
    ax[0, 2].set_title(f"command minus bias\nmax|dcmd| {mc:.4f}")
    fig.colorbar(sc, ax=ax[0, 2], label="normalised command")
    ax[1, 0].semilogy(svals / svals[0], "o-")
    ax[1, 0].axvline(n_kept - 0.5, color="r")
    ax[1, 0].set_title(f"KL interaction singular values (kept {n_kept})")
    ax[1, 0].set_xlabel("mode")
    ax[1, 1].plot([h["rms_nm"] for h in history], "o-")
    ax[1, 1].set_xlabel("iteration")
    ax[1, 1].set_ylabel("wave-front rms [nm]")
    ax[1, 1].set_title("loop (measurement before the step)")
    ax[1, 2].plot([rms(im[:, j]) for j in range(im.shape[1])], "o-")
    ax[1, 2].set_xticks(range(im.shape[1]))
    ax[1, 2].set_xticklabels([str(m) for m in modes], fontsize=7, rotation=90)
    ax[1, 2].set_ylabel("nm RMS per um of KL")
    ax[1, 2].set_title("SHS response of each KL mode")
    fig.tight_layout()
    fig.savefig(out / f"{tn}_kl_flatten.png", dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
