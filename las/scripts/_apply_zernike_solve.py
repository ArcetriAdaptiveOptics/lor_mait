# -*- coding: utf-8 -*-
"""Apply the reduced Z4–Z8 Zernike solve (no Z9/Z10) on top of the IFF flat."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
sys.path.insert(0, str(ROOT / "scripts"))
from dm_hold import load_cmd, read_fits
from relay_align.lab.devices import AlpaoDM, ShsWorksSensor
from zernike_shs_crosscheck import (
    SHS_KEYS, WF_CORR, WF_RAW, cmd_to_grid, measure, stroke,
)

RUN = ROOT / "data" / "20261016" / "20261016_173102_zernike_shs_xcheck"


def main():
    cfg = yaml.safe_load(open(ROOT / "las" / "config" / "lab_config.yaml", encoding="utf-8"))
    max_cmd = float(cfg["devices"]["dm"]["max_cmd"])
    _, Z = read_fits(ROOT / "las" / "calibration" / "ZernikeCmd.fits")
    Z = np.asarray(Z, float)
    flat, _ = load_cmd(ROOT / "las" / "calibration" / "flatPosition.fits")
    s = json.loads((RUN / "summary.json").read_text())
    A = np.load(RUN / "coupling_nm_per_m.npy")
    z = s["after_push_pull"]["zernike_nm"]
    shs_k = ["Z4", "Z5", "Z6", "Z7", "Z8"]
    if_i = [3, 4, 5, 6, 7]
    si = [SHS_KEYS.index(k) for k in shs_k]
    A2 = A[np.ix_(si, if_i)]
    zn = np.array([z[k] for k in shs_k])
    modal_m, *_ = np.linalg.lstsq(A2, zn, rcond=None)
    delta = -(Z[if_i].T @ modal_m)
    cmd = np.clip(flat + delta, -max_cmd, max_cmd)
    print("modal nm", dict(zip(["Z4", "Z5", "Z6", "Z7", "Z8"], (modal_m * 1e9).round(2))))
    print("delta", stroke(delta))
    print("cmd", stroke(cmd))
    np.savetxt(RUN / "delta_cmd_z4z8.txt", delta)
    np.savetxt(RUN / "cmd_z4z8.txt", cmd)

    fig, ax = plt.subplots(1, 3, figsize=(11, 3.6))
    for axi, title, v, lim in zip(
        ax,
        ["IFF flat", "delta Z4–Z8", "IFF + delta"],
        [flat, delta, cmd],
        [0.08, 0.04, 0.08],
    ):
        g = cmd_to_grid(v)
        im = axi.imshow(g, cmap="RdBu_r", vmin=-lim, vmax=lim)
        axi.set_title(title)
        axi.set_xticks([])
        axi.set_yticks([])
        plt.colorbar(im, ax=axi, fraction=0.046)
    fig.tight_layout()
    fig.savefig(RUN / "command_maps_z4z8.png", dpi=130)
    plt.close(fig)

    shs = ShsWorksSensor(cfg["devices"]["shs"])
    dm = AlpaoDM(cfg["devices"]["dm"])
    print(shs.open())
    print(dm.open())
    try:
        dm.send(np.clip(flat, -max_cmd, max_cmd))
        time.sleep(1.2)
        before = measure(shs, cfg, 2, RUN, "z4z8_before")
        dm.send(cmd)
        time.sleep(1.2)
        after = measure(shs, cfg, 2, RUN, "z4z8_applied")
        print("before wf43", before["wavefront_corrected"]["RMS"],
              "wf42", before["wavefront"]["RMS"])
        print("after  wf43", after["wavefront_corrected"]["RMS"],
              "wf42", after["wavefront"]["RMS"])
        print("before Z", {k: round(before["zernike_nm"][k], 1) for k in SHS_KEYS})
        print("after  Z", {k: round(after["zernike_nm"][k], 1) for k in SHS_KEYS})
        fig, ax = plt.subplots(figsize=(7, 4))
        x = np.arange(len(shs_k))
        ax.bar(x - 0.2, [before["zernike_nm"][k] for k in shs_k], 0.4, label="IFF flat")
        ax.bar(x + 0.2, [after["zernike_nm"][k] for k in shs_k], 0.4, label="IFF + Z4–Z8")
        ax.set_xticks(x)
        ax.set_xticklabels(shs_k)
        ax.set_ylabel("nm")
        ax.legend()
        ax.axhline(0, color="k", lw=0.5)
        ax.set_title("SHS higher-order terms, field-43-based pointing left out")
        fig.tight_layout()
        fig.savefig(RUN / "shs_z4z8_applied.png", dpi=130)
        plt.close(fig)
        (RUN / "z4z8_apply.json").write_text(json.dumps({
            "modal_nm": dict(zip(["Z4", "Z5", "Z6", "Z7", "Z8"], (modal_m * 1e9).tolist())),
            "delta": stroke(delta), "cmd": stroke(cmd),
            "before": before, "after": after,
        }, indent=2), encoding="utf-8")
        # leave the reduced command on the mirror
        print("DM left on IFF+Z4–Z8 command (no Reset)")
    finally:
        dm._dm = None
        shs.close()


if __name__ == "__main__":
    main()
