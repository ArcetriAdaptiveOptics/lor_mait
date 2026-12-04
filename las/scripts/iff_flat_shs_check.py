# -*- coding: utf-8 -*-
"""Apply bench/flatPosition.fits, one SHS grab, compare to 16 Oct field 43 reference."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml

from dm_hold import read_fits
from relay_align.lab.devices import AlpaoDM, ShsWorksSensor

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
REF_FIELD43_NM = 55.947296368  # data/20261016/20261016_181312_kl_flatten/run.log


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--hold", action="store_true", help="start dm_hold after measurement")
    ap.add_argument("--setup", default="20261019_las",
                    help="SHSWorks setup name (window title suffix); load before grab")
    a = ap.parse_args()

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / "data" / stamp[:8] / f"{stamp}_iff_flat_shs_check"
    out.mkdir(parents=True)
    logf = open(out / "run.log", "w", encoding="utf-8")

    def say(msg: str) -> None:
        line = f"{dt.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    iff_path = ROOT / "las" / "calibration" / "flatPosition.fits"
    _, iff = read_fits(iff_path)
    iff = np.asarray(iff, float).ravel()
    shutil.copy2(iff_path, out / "flatPosition.fits")
    np.savetxt(out / "iff_cmd_sent.txt", iff, fmt="%.8f",
               header="bench/flatPosition.fits sent to BAX699")

    say("Step 1: load flatPosition.fits on BAX699")
    say(f"  source {iff_path}")
    say(f"  n={iff.size} absmax={np.max(np.abs(iff)):.4f} rms={np.sqrt((iff ** 2).mean()):.4f}")

    dm = AlpaoDM(cfg["devices"]["dm"])
    say("  open: " + dm.open())
    dm.send(iff)
    say("  Send(flatPosition.fits) applied")
    time.sleep(2.0)

    say("Step 2: SHS grab (freerun off -> open_cameras -> freerun on)")
    shs = ShsWorksSensor(cfg["devices"]["shs"])
    say("  open: " + shs.open())
    if a.setup:
        say("  load_setup: " + shs._c.load_setup(a.setup))
        time.sleep(1.0)
    shs._c.set_shs_freerun_state(0)
    time.sleep(0.5)
    say("  open_cameras: " + shs._c.open_cameras())
    time.sleep(2)
    say("  freerun on: " + shs._c.set_shs_freerun_state(1))
    time.sleep(2)

    t0 = time.perf_counter()
    z = shs.zernikes_nm()
    grab_dt = time.perf_counter() - t0
    st42 = shs._c.get_field_stats(42, "ORG")
    st43 = shs._c.get_field_stats(43, "ORG")
    try:
        np.save(out / "shs_intensity.npy", shs.intensity_map())
    except Exception as exc:
        say(f"  intensity_map skipped: {exc}")

    f43_nm = float(st43.get("RMS", float("nan"))) * 1000
    f42_um = float(st42.get("RMS", float("nan")))

    result = {
        "time": stamp,
        "note": "BAX699 powered; repeat after earlier off-mirror attempts",
        "shs_setup": a.setup,
        "dm": {
            "serial": cfg["devices"]["dm"]["serial"],
            "ip": cfg["devices"]["dm"]["ip"],
            "command_file": str(iff_path),
            "command_stats": {
                "absmax": float(np.max(np.abs(iff))),
                "rms": float(np.sqrt((iff ** 2).mean())),
                "mean": float(iff.mean()),
                "ptv": float(np.ptp(iff)),
            },
        },
        "shs": {
            "grab_s": grab_dt,
            "zernikes_nm": z,
            "field42_org": st42,
            "field43_org": st43,
            "field43_rms_nm": f43_nm,
            "field42_rms_um": f42_um,
        },
        "reference_20261016_iff_field43_nm": REF_FIELD43_NM,
        "delta_field43_nm": f43_nm - REF_FIELD43_NM,
    }
    (out / "measurement.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    say("Step 3: compare to 16/10 interferometer flat")
    say(f"  field 43 RMS today: {f43_nm:.2f} nm")
    say(f"  field 43 RMS 16/10: {REF_FIELD43_NM:.2f} nm")
    say(f"  delta: {f43_nm - REF_FIELD43_NM:+.2f} nm")
    say(f"  field 42 RMS: {f42_um} um")
    say("  Zernikes nm: " + ", ".join(f"{k} {v:.1f}" for k, v in z.items()))

    shs.close()
    dm.close()
    logf.close()

    session = ROOT / "logs" / f"{stamp[:8]}_iff_flat_shs_recheck.md"
    close = abs(f43_nm - REF_FIELD43_NM) <= 15
    verdict = (
        "field 43 is in the same ballpark as 16 Oct (~56 nm)."
        if close
        else "field 43 is **not** close to the 16 Oct IFF reference."
    )
    session.write_text(
        "\n".join([
            f"# IFF flat + SHS recheck ({stamp})",
            "",
            "BAX699 was **on** for this check (earlier attempts had the mirror powered off).",
            "",
            "## Step 1 — Load interferometer flat",
            f"- Command: `{iff_path}`",
            f"- BAX699 `{cfg['devices']['dm']['ip']}`",
            f"- absmax {result['dm']['command_stats']['absmax']:.4f}, "
            f"rms {result['dm']['command_stats']['rms']:.4f}",
            "",
            "## Step 2 — SHS acquisition",
            f"- Data folder: `logs/{out.name}/`",
            "- Files: `measurement.json`, `iff_cmd_sent.txt`, `shs_intensity.npy`, `run.log`",
            "",
            "## Step 3 — Field 43 vs 2026-10-16",
            "",
            "| | Field 43 RMS [nm] |",
            "|---|---:|",
            f"| 2026-10-16 (kl_flatten, IFF flat) | {REF_FIELD43_NM:.1f} |",
            f"| This run | **{f43_nm:.1f}** |",
            f"| Delta | {f43_nm - REF_FIELD43_NM:+.1f} |",
            "",
            f"- Field 42 RMS: {f42_um} µm",
            "- Zernikes (nm): " + ", ".join(f"{k}={v:.1f}" for k, v in z.items()),
            "",
            f"**Verdict:** {verdict}",
            "",
            "---",
            f"Append further steps below. Raw data: `logs/{out.name}`",
            "",
        ]),
        encoding="utf-8",
    )
    print(f"SESSION_LOG {session}")
    print(f"RUN_DIR {out}")

    if a.hold:
        env = dict(__import__("os").environ)
        env["PYTHONPATH"] = str(ROOT) + __import__("os").pathsep + env.get("PYTHONPATH", "")
        subprocess.Popen(
            [sys.executable, "-u", str(ROOT / "scripts" / "dm_hold.py"), str(iff_path),
             "--note", f"after {stamp} iff flat SHS check"],
            cwd=str(ROOT),
            env=env,
        )
        print("dm_hold started on flatPosition.fits")


if __name__ == "__main__":
    main()
