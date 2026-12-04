# -*- coding: utf-8 -*-
"""Cross-check interferometer ZernikeCmd.fits against the SHS and estimate
the DM stroke needed to cancel the relay aberrations (no tip/tilt).

Measurement:
  SHSWorks field 43 = corrected wave-front (Zernike terms chosen in
  Settings/Evaluation/Polynomials subtracted from field 42). Field 42 is
  kept for comparison. Zernike PF items are ISO 10110-5 converted to Noll.

ZernikeCmd.fits (opticalib): shape (n_modes, 97), command per metre of modal
wave-front. A poke of A metres is cmd = A * ZernikeCmd[i].

usage:
  python scripts/zernike_shs_crosscheck.py [--amp-nm 200] [--settle 1.5]
                                           [--nframes 2] [--no-apply]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import yaml

from relay_align.lab.devices import AlpaoDM, ShsWorksSensor
from relay_align.lab.vendor.read_write_big_bix import read_bix

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
sys.path.insert(0, str(ROOT / "scripts"))
from dm_hold import load_cmd, read_fits

DM97_ROWS = (5, 7, 9, 11, 11, 11, 11, 11, 9, 7, 5)
WF_RAW, WF_CORR = 42, 43
# opticalib getCommandsForZernikeModeOnDM: first n Noll/OS A modes (1-based)
NOLL_GUESS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
IF_NAMES = [f"IF-Z{j}" for j in NOLL_GUESS]
SHS_KEYS = ["Z1", "Z2", "Z3", "Z4", "Z5", "Z6", "Z7", "Z8", "Z11"]
# user: minimise aberrations, not pointing — drop piston/tip/tilt from the solve
SOLVE_SHS = ["Z4", "Z5", "Z6", "Z7", "Z8", "Z11"]
SOLVE_IF = [3, 4, 5, 6, 7, 8, 9]          # Noll 4..10 if the guess is right


def cmd_to_grid(cmd: np.ndarray) -> np.ndarray:
    g = np.full((11, 11), np.nan)
    k = 0
    for r, n in enumerate(DM97_ROWS):
        c0 = (11 - n) // 2
        for c in range(n):
            g[r, c0 + c] = cmd[k]
            k += 1
    return g


def stroke(cmd: np.ndarray) -> dict:
    a = np.asarray(cmd, float)
    return {
        "min": float(a.min()), "max": float(a.max()), "ptv": float(np.ptp(a)),
        "rms": float(np.sqrt((a ** 2).mean())), "mean": float(a.mean()),
        "absmax": float(np.max(np.abs(a))),
        "n_gt_0.1": int(np.sum(np.abs(a) > 0.1)),
        "n_gt_0.2": int(np.sum(np.abs(a) > 0.2)),
        "n_at_clip_0.3": int(np.sum(np.abs(a) >= 0.3 - 1e-9)),
    }


def save_field_png(shs, field: int, path: Path, title: str, cfg: dict) -> dict:
    tmp = Path(cfg["devices"]["shs"].get("temp_dir", "C:/Users/Public/relay_align_tmp"))
    tmp.mkdir(parents=True, exist_ok=True)
    bix = tmp / f"zernike_xcheck_{path.stem}.bix"
    shs._c.select_field(field)
    shs._c.save_file(str(bix), "ORG")
    data, *_ = read_bix(str(bix))
    wf = np.ma.filled(data.astype(float), np.nan)
    stats = {k: float(v) for k, v in shs._c.get_field_stats(field, "ORG").items()}
    fig, ax = plt.subplots(figsize=(5, 4))
    finite = np.isfinite(wf)
    vmax = np.nanpercentile(np.abs(wf[finite]), 98) if finite.any() else 1.0
    vmax = max(vmax, 1e-6)
    im = ax.imshow(wf, origin="lower", cmap="RdBu_r", vmin=-vmax, vmax=vmax)
    ax.set_title(f"{title}\nfield {field}  RMS={stats.get('RMS', np.nan):.4g}")
    plt.colorbar(im, ax=ax, label="um")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    np.save(path.with_suffix(".npy"), wf)
    stats["map_rms_um"] = float(np.sqrt(np.nanmean(wf ** 2)))
    return stats


def measure(shs, cfg, nframes: int, out: Path | None, tag: str) -> dict:
    zs, s42, s43 = [], [], []
    last42 = last43 = None
    for k in range(nframes):
        z = shs.zernikes_nm()
        zs.append(z)
        s42.append({k: float(v) for k, v in shs._c.get_field_stats(WF_RAW, "ORG").items()})
        s43.append({k: float(v) for k, v in shs._c.get_field_stats(WF_CORR, "ORG").items()})
        if out is not None and k == nframes - 1:
            last42 = save_field_png(shs, WF_RAW, out / f"wf42_{tag}.png",
                                    f"wave-front [{tag}]", cfg)
            last43 = save_field_png(shs, WF_CORR, out / f"wf43_{tag}.png",
                                    f"corrected wave-front [{tag}]", cfg)
    keys = sorted(zs[0], key=lambda k: int(k[1:]))
    zmean = {k: float(np.mean([z[k] for z in zs])) for k in keys}
    return {
        "zernike_nm": zmean,
        "wavefront": {k: float(np.mean([s[k] for s in s42])) for k in s42[0]},
        "wavefront_corrected": {k: float(np.mean([s[k] for s in s43])) for k in s43[0]},
        "wf42_last": last42, "wf43_last": last43,
    }


def scaled_mode(Z: np.ndarray, i: int, amp_m: float, max_cmd: float) -> tuple[np.ndarray, float]:
    """Return poke vector and the amplitude actually used (m) after clip-safe scaling."""
    raw = Z[i] * amp_m
    peak = float(np.max(np.abs(raw)))
    if peak > 0.8 * max_cmd:
        amp_m = amp_m * (0.8 * max_cmd / peak)
        raw = Z[i] * amp_m
    return raw, amp_m


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--zernike", default=str(ROOT / "las" / "calibration" / "ZernikeCmd.fits"))
    ap.add_argument("--flat", default=str(ROOT / "las" / "calibration" / "flatPosition.fits"))
    ap.add_argument("--amp-nm", type=float, default=200.0,
                    help="push-pull amplitude of each IF mode (nm of modal WF)")
    ap.add_argument("--settle", type=float, default=1.5)
    ap.add_argument("--nframes", type=int, default=2)
    ap.add_argument("--no-apply", action="store_true",
                    help="do not send the estimated command, stay on the IFF flat")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    dcfg = cfg["devices"]["dm"]
    max_cmd = float(dcfg["max_cmd"])
    zhdr, Z = read_fits(Path(a.zernike))
    Z = np.asarray(Z, float)
    if Z.ndim == 1:
        Z = Z.reshape(1, -1)
    n_modes, n_act = Z.shape
    flat, _ = load_cmd(Path(a.flat))
    amp0 = a.amp_nm * 1e-9

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / cfg["session"]["log_dir"] / stamp[:8] / f"{stamp}_zernike_shs_xcheck"
    out.mkdir(parents=True)
    log = open(out / "run.log", "w", encoding="utf-8")

    def say(msg: str) -> None:
        line = f"{dt.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    say(f"ZernikeCmd {Path(a.zernike).resolve()} shape {Z.shape} header {zhdr}")
    say("opticalib convention: each row = DM command for 1 m RMS of that mode")
    say(f"IFF bias: {Path(a.flat).name}  {stroke(flat)}")
    say(f"poke amplitude request {a.amp_nm:.0f} nm  max_cmd ±{max_cmd}")

    # actuator maps at 1 µm modal WF
    fig, axes = plt.subplots(2, 5, figsize=(12, 5))
    for i, ax in enumerate(axes.ravel()):
        if i >= n_modes:
            ax.axis("off")
            continue
        g = cmd_to_grid(Z[i] * 1e-6)
        v = np.nanmax(np.abs(g)) or 1.0
        im = ax.imshow(g, cmap="RdBu_r", vmin=-v, vmax=v)
        ax.set_title(f"{IF_NAMES[i] if i < len(IF_NAMES) else i}\n"
                     f"|cmd|/µm={np.max(np.abs(Z[i])*1e-6):.3f}", fontsize=8)
        ax.set_xticks([])
        ax.set_yticks([])
        plt.colorbar(im, ax=ax, fraction=0.046)
    fig.suptitle("ZernikeCmd.fits — command for 1 µm of each interferometer mode")
    fig.tight_layout()
    fig.savefig(out / "zernike_cmd_maps_1um.png", dpi=130)
    plt.close(fig)

    shs = ShsWorksSensor(cfg["devices"]["shs"])
    dm = AlpaoDM(dcfg)
    say("SHS: " + shs.open())
    say("DM:  " + dm.open())

    def send(cmd: np.ndarray, why: str) -> np.ndarray:
        cmd = np.clip(np.asarray(cmd, float), -max_cmd, max_cmd)
        if cmd.shape != (n_act,):
            raise ValueError(cmd.shape)
        dm.send(cmd)
        time.sleep(a.settle)
        say(f"  send {why}: absmax={np.max(np.abs(cmd)):.4f}")
        return cmd

    try:
        send(flat, "IFF flat bias")
        base = measure(shs, cfg, a.nframes, out, "iff_flat")
        say(f"baseline field42 RMS={base['wavefront']['RMS']:.4g} um  "
            f"field43 RMS={base['wavefront_corrected']['RMS']:.4g} um")
        say("SHS Zernikes [nm]: " +
            ", ".join(f"{k} {base['zernike_nm'][k]:+.1f}" for k in SHS_KEYS
                      if k in base["zernike_nm"]))

        # coupling: SHS nm per metre of IF mode (push-pull)
        A = np.zeros((len(SHS_KEYS), n_modes))
        used_amp = np.zeros(n_modes)
        per_mode = []
        for i in range(n_modes):
            poke, amp = scaled_mode(Z, i, amp0, max_cmd)
            used_amp[i] = amp
            name = IF_NAMES[i] if i < len(IF_NAMES) else f"mode{i}"
            say(f"--- {name}  poke {amp * 1e9:.0f} nm  absmax={np.max(np.abs(poke)):.4f}")
            send(flat + poke, f"{name} +")
            plus = measure(shs, cfg, a.nframes, out if i in (3, 4, 5) else None, f"{name}_plus")
            send(flat - poke, f"{name} -")
            minus = measure(shs, cfg, a.nframes, None, f"{name}_minus")
            send(flat, "back to IFF flat")
            resp = {}
            for j, k in enumerate(SHS_KEYS):
                dp = (plus["zernike_nm"].get(k, 0.0) - minus["zernike_nm"].get(k, 0.0)) / (2 * amp)
                A[j, i] = dp
                resp[k] = float(dp)
            d43 = (plus["wavefront_corrected"]["RMS"] + minus["wavefront_corrected"]["RMS"]) / 2
            per_mode.append({
                "if_mode": name, "amp_m": amp, "amp_nm": amp * 1e9,
                "shs_nm_per_m": resp,
                "plus_z": plus["zernike_nm"], "minus_z": minus["zernike_nm"],
                "plus_wf43_rms_um": plus["wavefront_corrected"]["RMS"],
                "minus_wf43_rms_um": minus["wavefront_corrected"]["RMS"],
                "mean_wf43_rms_um": d43,
            })
            peak = max(SHS_KEYS, key=lambda k: abs(resp[k]))
            say(f"  SHS peak {peak} {resp[peak]*amp*1e-9:+.1f} nm "
                f"for this poke  (gain {resp[peak]:.3g} nm/m)")

        send(flat, "IFF flat before solve")
        after_pp = measure(shs, cfg, a.nframes, out, "iff_flat_after_pp")

        # least squares on higher-order SHS terms
        shs_idx = [SHS_KEYS.index(k) for k in SOLVE_SHS if k in SHS_KEYS]
        if_idx = [i for i in SOLVE_IF if i < n_modes]
        A_sub = A[np.ix_(shs_idx, if_idx)]
        z_now = np.array([after_pp["zernike_nm"].get(SHS_KEYS[j], 0.0) for j in shs_idx])
        # A_sub @ modal_m = z_shs_nm  →  modal_m that *produces* current residual
        modal_m, *_ = np.linalg.lstsq(A_sub, z_now, rcond=None)
        # command that cancels it: bias - Z @ modal
        modal_full = np.zeros(n_modes)
        modal_full[if_idx] = modal_m
        delta = -(Z.T @ modal_full)
        cmd_hat = np.clip(flat + delta, -max_cmd, max_cmd)
        n_clip = int(np.sum(np.abs(flat + delta) > max_cmd + 1e-12))

        say("solve SHS " + ",".join(SOLVE_SHS) + " with IF modes " +
            ",".join(IF_NAMES[i] if i < len(IF_NAMES) else str(i) for i in if_idx))
        say(f"modal amplitudes to cancel [nm]: " +
            ", ".join(f"{IF_NAMES[i]} {modal_full[i]*1e9:+.1f}" for i in if_idx))
        say(f"delta command wrt IFF flat: {stroke(delta)}")
        say(f"IFF+delta (clip ±{max_cmd}): {stroke(cmd_hat)}  actuators clipped: {n_clip}")

        z_pred = z_now - A_sub @ modal_m
        say("predicted leftover SHS [nm]: " +
            ", ".join(f"{SOLVE_SHS[k]} {z_pred[k]:+.1f}" for k in range(len(shs_idx))))

        applied = None
        if not a.no_apply:
            send(cmd_hat, "estimated IFF+Zernike cancel")
            applied = measure(shs, cfg, a.nframes, out, "estimated")
            say(f"applied field43 RMS={applied['wavefront_corrected']['RMS']:.4g} um")
            say("applied SHS [nm]: " +
                ", ".join(f"{k} {applied['zernike_nm'][k]:+.1f}" for k in SHS_KEYS
                          if k in applied["zernike_nm"]))
            send(flat, "restore IFF flat")
            time.sleep(0.3)

        # plots
        fig, ax = plt.subplots(figsize=(8, 4.5))
        im = ax.imshow(A * 1e-9, aspect="auto", cmap="RdBu_r")  # nm SHS / nm IF
        ax.set_xticks(range(n_modes))
        ax.set_xticklabels(IF_NAMES[:n_modes] if n_modes <= len(IF_NAMES)
                           else [str(i) for i in range(n_modes)], rotation=45, ha="right")
        ax.set_yticks(range(len(SHS_KEYS)))
        ax.set_yticklabels(SHS_KEYS)
        ax.set_title("Coupling: SHS Noll (nm) per nm of interferometer mode")
        plt.colorbar(im, ax=ax, label="nm_SHS / nm_IF")
        fig.tight_layout()
        fig.savefig(out / "coupling_matrix.png", dpi=130)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(8, 4))
        x = np.arange(len(SOLVE_SHS))
        ax.bar(x - 0.2, z_now, width=0.4, label="SHS at IFF flat")
        if applied is not None:
            ax.bar(x + 0.2, [applied["zernike_nm"].get(k, 0) for k in SOLVE_SHS],
                   width=0.4, label="after estimated command")
        else:
            ax.bar(x + 0.2, z_pred, width=0.4, label="predicted leftover")
        ax.set_xticks(x)
        ax.set_xticklabels(SOLVE_SHS)
        ax.set_ylabel("nm (Noll RMS)")
        ax.axhline(0, color="k", lw=0.5)
        ax.legend()
        ax.set_title("Higher-order SHS terms (tip/tilt not in the solve)")
        fig.tight_layout()
        fig.savefig(out / "shs_before_after.png", dpi=130)
        plt.close(fig)

        fig, ax = plt.subplots(1, 3, figsize=(11, 3.6))
        for axi, (title, v, lim) in zip(
            ax,
            [("IFF flat", flat, 0.08),
             ("delta (Zernike cancel)", delta, None),
             ("IFF + delta (clipped)", cmd_hat, None)],
        ):
            g = cmd_to_grid(v)
            vv = lim or (np.nanmax(np.abs(g)) or 0.1)
            im = axi.imshow(g, cmap="RdBu_r", vmin=-vv, vmax=vv)
            axi.set_title(title)
            axi.set_xticks([])
            axi.set_yticks([])
            plt.colorbar(im, ax=axi, fraction=0.046)
        fig.tight_layout()
        fig.savefig(out / "command_maps.png", dpi=130)
        plt.close(fig)

        summary = {
            "amp_nm_request": a.amp_nm,
            "used_amp_nm": (used_amp * 1e9).tolist(),
            "if_names": IF_NAMES[:n_modes],
            "shs_keys": SHS_KEYS,
            "coupling_nm_per_m": A.tolist(),
            "baseline": base,
            "after_push_pull": after_pp,
            "per_mode": per_mode,
            "modal_cancel_nm": {IF_NAMES[i]: modal_full[i] * 1e9 for i in if_idx},
            "delta_stroke": stroke(delta),
            "cmd_hat_stroke": stroke(cmd_hat),
            "n_clipped": n_clip,
            "predicted_leftover_nm": dict(zip(SOLVE_SHS, z_pred.tolist())),
            "applied": applied,
        }
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        np.save(out / "coupling_nm_per_m.npy", A)
        np.savetxt(out / "delta_cmd.txt", delta)
        np.savetxt(out / "cmd_hat.txt", cmd_hat)
        say(f"saved {out}")
    finally:
        # leave the IFF flat on: do not Reset. Caller should re-start dm_hold.
        try:
            dm.send(np.clip(flat, -max_cmd, max_cmd))
            say("DM left on IFF flat (no Reset); start dm_hold.py to keep it.")
        except Exception as e:
            say(f"could not restore IFF flat: {e}")
        dm._dm = None
        shs.close()
        log.close()


if __name__ == "__main__":
    main()
