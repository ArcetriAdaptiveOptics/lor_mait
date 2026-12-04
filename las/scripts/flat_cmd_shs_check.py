# -*- coding: utf-8 -*-
"""Apply a 97-command flat file, one SHS grab, log all paths and values."""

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

from dm_hold import load_cmd
from relay_align.lab.devices import AlpaoDM, ShsWorksSensor

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command_file", help="97-value .txt or .fits command for BAX699")
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--setup", default="20261019_las")
    ap.add_argument("--hold", action="store_true")
    ap.add_argument("--ref-field43-nm", type=float, default=None,
                    help="16 Oct (or other) field 43 RMS reference [nm]")
    ap.add_argument("--ref-label", default="reference field 43")
    ap.add_argument("--run-tag", default="flat_shs_check",
                    help="suffix for logs/<stamp>_<run-tag>/")
    ap.add_argument("--append-session", type=Path, default=None,
                    help="append markdown section to this session log")
    ap.add_argument("--title", default="Flat command + SHS check")
    a = ap.parse_args()

    cmd_path = Path(a.command_file)
    if not cmd_path.is_file():
        raise SystemExit(f"no such command file: {cmd_path}")

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / "data" / stamp[:8] / f"{stamp}_{a.run_tag}"
    out.mkdir(parents=True)
    logf = open(out / "run.log", "w", encoding="utf-8")

    def say(msg: str) -> None:
        line = f"{dt.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    cmd, hdr = load_cmd(cmd_path)
    cmd = np.asarray(cmd, float).ravel()
    if cmd.size != 97:
        raise SystemExit(f"{cmd_path} has {cmd.size} values, expected 97")

    dest_name = cmd_path.name
    shutil.copy2(cmd_path, out / dest_name)
    np.savetxt(out / "cmd_sent.txt", cmd, fmt="%.8f",
               header=f"copy of {cmd_path} sent to BAX699")

    say(f"Step 1: load command on BAX699")
    say(f"  command_file: {cmd_path.resolve()}")
    if hdr:
        say("  header: " + ", ".join(f"{k}={v}" for k, v in hdr.items()
                                    if k not in ("SIMPLE", "BITPIX", "NAXIS", "NAXIS1", "EXTEND")))
    stats = {
        "absmax": float(np.max(np.abs(cmd))),
        "rms": float(np.sqrt((cmd ** 2).mean())),
        "mean": float(cmd.mean()),
        "ptv": float(np.ptp(cmd)),
        "min": float(cmd.min()),
        "max": float(cmd.max()),
    }
    say(f"  n={cmd.size} min={stats['min']:+.4f} max={stats['max']:+.4f} "
        f"ptv={stats['ptv']:.4f} rms={stats['rms']:.4f} mean={stats['mean']:+.4f}")

    dm = AlpaoDM(cfg["devices"]["dm"])
    say("  open: " + dm.open())
    dm.send(cmd)
    say("  Send(command) applied")
    time.sleep(2.0)

    say("Step 2: SHS grab")
    say(f"  lab_config: {Path(a.config).resolve()}")
    say(f"  shs_setup: {a.setup}")
    shs = ShsWorksSensor(cfg["devices"]["shs"])
    say("  open: " + shs.open())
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
        say("  saved: shs_intensity.npy")
    except Exception as exc:
        say(f"  shs_intensity.npy skipped: {exc}")

    f43_um = float(st43.get("RMS", float("nan")))
    f43_nm = f43_um * 1000
    f42_um = float(st42.get("RMS", float("nan")))
    f43_pv_um = st43.get("PtV")
    f43_pv_nm = None if f43_pv_um is None else float(f43_pv_um) * 1000

    result = {
        "time": stamp,
        "command_file": str(cmd_path.resolve()),
        "command_copy_in_run_dir": dest_name,
        "shs_setup": a.setup,
        "lab_config": str(Path(a.config).resolve()),
        "run_dir": str(out.resolve()),
        "dm": {"serial": cfg["devices"]["dm"]["serial"], "ip": cfg["devices"]["dm"]["ip"],
               "command_stats": stats},
        "shs": {
            "grab_s": grab_dt,
            "zernikes_nm": z,
            "field42_org": st42,
            "field43_org": st43,
            "field43_rms_nm": f43_nm,
            "field43_pv_nm": f43_pv_nm,
            "field42_rms_um": f42_um,
        },
        "reference_field43_nm": a.ref_field43_nm,
        "delta_field43_nm": None if a.ref_field43_nm is None else f43_nm - a.ref_field43_nm,
    }
    (out / "measurement.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    say("  saved: measurement.json")

    say("Step 3: measured values")
    say(f"  field 43 RMS = {f43_nm:.4f} nm")
    if f43_pv_nm is not None:
        say(f"  field 43 PV  = {f43_pv_nm:.4f} nm")
    say(f"  field 42 RMS = {f42_um} um")
    say("  Zernikes_nm: " + ", ".join(f"{k}={v:.4f}" for k, v in sorted(z.items())))
    if a.ref_field43_nm is not None:
        say(f"  {a.ref_label}: {a.ref_field43_nm:.4f} nm")
        say(f"  delta field 43: {f43_nm - a.ref_field43_nm:+.4f} nm")

    shs.close()
    dm.close()
    logf.close()

    rel_cmd = cmd_path.resolve()
    try:
        rel_cmd = cmd_path.resolve().relative_to(ROOT)
    except ValueError:
        pass
    md_lines = [
        "",
        f"## {a.title} ({stamp})",
        "",
        f"- **Command file:** `{rel_cmd}`",
        f"- **Run directory:** `logs/{out.name}/`",
        f"- **Files written:** `run.log`, `measurement.json`, `cmd_sent.txt`, `{dest_name}` (copy), `shs_intensity.npy`",
        f"- **lab_config.yaml:** `lab/lab_config.yaml`",
        f"- **SHS setup:** `{a.setup}`",
        f"- **DM:** {cfg['devices']['dm']['serial']} @ `{cfg['devices']['dm']['ip']}`",
        "",
        "### Command statistics (normalised)",
        "",
        f"| min | max | PtV | rms | mean | absmax |",
        f"|---:|---:|---:|---:|---:|---:|",
        f"| {stats['min']:+.4f} | {stats['max']:+.4f} | {stats['ptv']:.4f} | "
        f"{stats['rms']:.4f} | {stats['mean']:+.4f} | {stats['absmax']:.4f} |",
        "",
        "### SHS measurement",
        "",
        f"| Quantity | Value |",
        f"|---|---:|",
        f"| field 43 RMS [nm] | **{f43_nm:.4f}** |",
    ]
    if f43_pv_nm is not None:
        md_lines.append(f"| field 43 PV [nm] | {f43_pv_nm:.4f} |")
    md_lines += [
        f"| field 42 RMS [µm] | {f42_um} |",
    ]
    if a.ref_field43_nm is not None:
        md_lines += [
            f"| {a.ref_label} [nm] | {a.ref_field43_nm:.4f} |",
            f"| Delta field 43 [nm] | {f43_nm - a.ref_field43_nm:+.4f} |",
        ]
    md_lines += [
        "",
        "### Zernikes (Noll RMS, nm)",
        "",
        "| term | nm |",
        "|---|---:|",
    ]
    for k, v in sorted(z.items()):
        md_lines.append(f"| {k} | {v:.4f} |")

    session = a.append_session or (ROOT / "logs" / f"{stamp[:8]}_flat_cmd_shs_check.md")
    if a.append_session and session.is_file():
        session.write_text(session.read_text(encoding="utf-8") + "\n".join(md_lines) + "\n",
                           encoding="utf-8")
    else:
        session.write_text("\n".join([f"# {a.title}", ""] + md_lines[1:]) + "\n", encoding="utf-8")

    print(f"SESSION_LOG {session}")
    print(f"RUN_DIR {out}")

    if a.hold:
        env = dict(__import__("os").environ)
        env["PYTHONPATH"] = str(ROOT) + __import__("os").pathsep + env.get("PYTHONPATH", "")
        subprocess.Popen(
            [sys.executable, "-u", str(ROOT / "scripts" / "dm_hold.py"), str(cmd_path.resolve()),
             "--note", f"after {stamp} {a.run_tag}"],
            cwd=str(ROOT),
            env=env,
        )
        hold_glob = sorted((ROOT / "data").glob(f"*/*_dm_hold"), key=lambda p: p.stat().st_mtime)
        if hold_glob:
            print(f"dm_hold log folder: logs/{hold_glob[-1].name}/")


if __name__ == "__main__":
    main()
