# -*- coding: utf-8 -*-
"""SHS captures + static plots for 2026-10-16 session log."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
OUT = ROOT / "data" / "20261016" / "20261016_iff_flat_session"
sys.path.insert(0, str(ROOT / "scripts"))
from dm_hold import load_cmd

DM97_ROWS = (5, 7, 9, 11, 11, 11, 11, 11, 9, 7, 5)
WF_FIELD = 42


def cmd_to_grid(cmd: np.ndarray) -> np.ndarray:
    g = np.full((11, 11), np.nan)
    k = 0
    for r, n in enumerate(DM97_ROWS):
        c0 = (11 - n) // 2
        for c in range(n):
            g[r, c0 + c] = cmd[k]
            k += 1
    return g


def plot_stroke_compare(out: Path) -> None:
    iff, _ = load_cmd(ROOT / "las" / "calibration" / "flatPosition.fits")
    shs_flat = np.loadtxt(ROOT / "data" / "20261014" / "20261014_191419_dm_flatten" / "flat_cmd.txt")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    x = np.arange(97)
    ax[0].bar(x - 0.2, np.abs(iff), width=0.4, label="|IFF flat|", color="#3498db")
    ax[0].bar(x + 0.2, np.abs(shs_flat), width=0.4, label="|SHS loop flat|", color="#e67e22")
    ax[0].set_xlabel("actuator index")
    ax[0].set_ylabel("|command| (normalised)")
    ax[0].set_title("Two flat commands for the same mirror")
    ax[0].legend(fontsize=8)
    ax[0].set_xlim(-1, 97)
    stats = [
        ("IFF flat (2026-10-15)", iff),
        ("SHS loop flat (2026-10-14 run 5)", shs_flat),
    ]
    rows = []
    for name, v in stats:
        rows.append([name, v.min(), v.max(), np.ptp(v), np.sqrt((v ** 2).mean()),
                     np.sum(np.abs(v) > 0.05)])
    cols = ["label", "min", "max", "PtV", "rms", "n_|>0.05|"]
    ax[1].axis("off")
    tbl = ax[1].table(cellText=[[f"{x:.4f}" if isinstance(x, float) else x for x in row]
                                  for row in rows],
                      colLabels=cols, loc="center", cellLoc="center")
    tbl.scale(1, 1.4)
    ax[1].set_title("Stroke statistics")
    fig.tight_layout()
    fig.savefig(out / "stroke_compare.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 5))
    im = ax.imshow(cmd_to_grid(iff), cmap="RdBu_r", vmin=-0.07, vmax=0.07)
    ax.set_title("IFF flat on DM97 layout")
    plt.colorbar(im, ax=ax, label="normalised command")
    fig.tight_layout()
    fig.savefig(out / "iff_flat_actuator_map.png", dpi=130)
    plt.close(fig)


def plot_sdk_lifecycle(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.axis("off")
    lines = [
        "How the flat command reaches (and leaves) the mirror",
        "",
        "1. python one-liner: dm.send(flat); dm._dm = None",
        "   → SDK object destroyed; mirror may not hold; no guaranteed hold.",
        "",
        "2. AlpaoDM.close()  →  Reset()  →  SDK zero (not IFF flat)",
        "",
        "3. dm_hold.py flatPosition.fits  →  Send(flat) + keep process alive",
        "   → flat stays until Ctrl+C, STOP file, or close() → Reset.",
    ]
    ax.text(0.02, 0.98, "\n".join(lines), va="top", fontsize=10, family="monospace")
    fig.savefig(out / "sdk_session_notes.png", dpi=120, bbox_inches="tight")
    plt.close(fig)


def save_wf_png(shs, out: Path, name: str, cfg: dict) -> dict:
    from relay_align.lab.vendor.read_write_big_bix import read_bix
    shs.zernikes_nm()                               # grab_org + evaluation
    shs._c.select_field(WF_FIELD)
    tmp = Path(cfg["devices"]["shs"].get("temp_dir", "C:/Users/Public/relay_align_tmp"))
    tmp.mkdir(parents=True, exist_ok=True)
    bix = tmp / f"session_{name}.bix"
    shs._c.save_file(str(bix), "ORG")
    data, x, y, _ = read_bix(str(bix))
    wf_um = np.ma.filled(data.astype(float), np.nan)
    zn = shs.zernikes_nm()
    stats = shs._c.get_field_stats(WF_FIELD, "ORG")
    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(wf_um, origin="lower", cmap="RdBu_r",
                   vmin=-np.nanpercentile(np.abs(wf_um), 95),
                   vmax=np.nanpercentile(np.abs(wf_um), 95))
    ax.set_title(f"SHS WF map [{name}]\nRMS={stats.get('RMS', float('nan')):.2f} nm "
                 f"(field stats, um→reported as nm in header)")
    plt.colorbar(im, ax=ax, label="um (ORG map)")
    fig.tight_layout()
    fig.savefig(out / f"shs_wf_{name}.png", dpi=120)
    plt.close(fig)
    m = shs.intensity_map()
    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.imshow(m, origin="lower")
    ax.set_title(f"SHS pupil intensity [{name}]")
    fig.tight_layout()
    fig.savefig(out / f"shs_pupil_{name}.png", dpi=120)
    plt.close(fig)
    return {"zernike_nm": zn, "wf_stats": {k: float(stats[k]) for k in stats}}


def dm_motion_shs(out: Path, cfg: dict) -> None:
    from relay_align.lab.devices import AlpaoDM, ShsWorksSensor

    flat, _ = load_cmd(ROOT / "las" / "calibration" / "flatPosition.fits")
    zero = np.zeros(97)
    poke = flat.copy()
    poke[49] = np.clip(flat[49] + 0.25, -cfg["devices"]["dm"]["max_cmd"],
                       cfg["devices"]["dm"]["max_cmd"])

    shs = ShsWorksSensor(cfg["devices"]["shs"])
    print(shs.open())
    dm = AlpaoDM(cfg["devices"]["dm"])
    print(dm.open())
    results = {}
    try:
        for name, cmd in [("zero", zero), ("iff_flat", flat), ("poke_act50", poke)]:
            print(f"  DM state: {name}")
            dm.send(cmd)
            time.sleep(1.5)
            results[name] = save_wf_png(shs, out, name, cfg)
    finally:
        dm.send(flat)
        time.sleep(0.5)
        dm.close()
        shs.close()
    (out / "shs_motion_check.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    names = list(results)
    zkeys = sorted(results[names[0]]["zernike_nm"], key=lambda k: int(k[1:]))
    fig, ax = plt.subplots(figsize=(8, 4))
    w = 0.25
    for i, name in enumerate(names):
        vals = [results[name]["zernike_nm"].get(k, 0) for k in zkeys]
        ax.bar(np.arange(len(zkeys)) + (i - 1) * w, vals, width=w, label=name)
    ax.set_xticks(range(len(zkeys)))
    ax.set_xticklabels(zkeys)
    ax.set_ylabel("Noll RMS [nm]")
    ax.set_title("SHS Zernikes vs DM command (poke on actuator 50)")
    ax.legend()
    ax.axhline(0, color="k", lw=0.5)
    fig.tight_layout()
    fig.savefig(out / "shs_zernike_motion.png", dpi=130)
    plt.close(fig)


def shs_only_snapshot(out: Path, cfg: dict, tag: str) -> None:
    from relay_align.lab.devices import ShsWorksSensor

    shs = ShsWorksSensor(cfg["devices"]["shs"])
    print(shs.open())
    try:
        snap = save_wf_png(shs, out, tag, cfg)
        (out / f"shs_{tag}.json").write_text(json.dumps(snap, indent=2), encoding="utf-8")
    finally:
        shs.close()


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--plots-only", action="store_true")
    ap.add_argument("--shs-only", action="store_true", help="SHS snapshot, DM unchanged")
    ap.add_argument("--dm-motion", action="store_true", help="needs exclusive DM (stop dm_hold)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load(open(ROOT / "las" / "config" / "lab_config.yaml", encoding="utf-8"))
    plot_stroke_compare(OUT)
    plot_sdk_lifecycle(OUT)
    if a.plots_only:
        return
    if a.shs_only:
        shs_only_snapshot(OUT, cfg, "iff_flat_held")
    if a.dm_motion:
        dm_motion_shs(OUT, cfg)


if __name__ == "__main__":
    main()
