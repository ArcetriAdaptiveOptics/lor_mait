# -*- coding: utf-8 -*-
"""Morning routine: the same DM state read by the SHS at the start of every bench day (review R-20261111-01, P2; A-41).

usage: python scripts/morning_routine.py --source SLS201 [--flat FITS] [--settle-min 20] [--nref 32] [--keep-hold]

What it does (about 30 min):
 1. air temperature / pressure / humidity from the IDS3010 environmental sensor (every frame, if reachable);
 2. shutter KSC101 opened if closed (it is closed after a power cycle);
 3. SHS: frozen configuration checked (applied if it differs), exposure tuned to 0.78 FS (shs_golden), dark;
 4. DM: `scripts/dm_hold.py <flat>` started as a separate process (the DM keeps the command after this script);
 5. SHS frames back to back from the DM command (settling curve) until the linear drift over the last 8 min is
    below --drift-nm in Z4-Z11 (at least --settle-min, at most --max-min minutes); exposure re-tuned; --nref frames:
    the reference reading of the day. Every frame: SHSWorks Zernikes (Noll RMS, nm), spot count, max grey,
    reconstruction error, SHS camera temperature, air temperature, time since the DM command.
 6. the hold is released at the end unless --keep-hold (then the STOP path is printed).
Raw SHS frames (.big, 36 MB each) are kept only for the dark and 6 frames (first, middle of the settling, 4 of the
reference). Output: data/YYYYMMDD/<stamp>_morning/routine.json + run.log; plots: scripts/morning_report.py.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as G  # noqa: E402
from relay_align.lab.ksc101 import KSC101  # noqa: E402
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm  # noqa: E402

FIZEAU_FLAT = ROOT / "data/20261104/20261104_155713_dm_hold/flatPosition.fits"
IDS_HOST = "192.168.34.116"


def ecu(method: str):
    """One read-only JSON-RPC call to the IDS3010 environmental unit; None if it fails (3 s timeout)."""
    body = json.dumps({"jsonrpc": "2.0", "method": f"com.attocube.ecu.{method}", "params": [], "id": 1}).encode()
    req = (f"POST /api/json HTTP/1.1\r\nHost: {IDS_HOST}\r\nContent-Type: application/json\r\n"
           f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode() + body
    try:
        with socket.create_connection((IDS_HOST, 9090), timeout=3) as s:
            s.sendall(req); buf = b""
            while True:
                c = s.recv(4096)
                if not c:
                    return None
                buf += c; t = buf.decode(errors="replace")
                if "{" in t:
                    try:
                        r = json.loads(t[t.index("{"):]); return r["result"][-1]
                    except (json.JSONDecodeError, KeyError):
                        continue
    except OSError:
        return None


def env() -> dict:
    return {"air_C": ecu("getTemperatureInDegrees"), "p_hPa": ecu("getPressureInHPa"), "rh_pct": ecu("getHumidityInPercent")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="source in the fibre (ask the user): SLS201 | HeNe | diode")
    ap.add_argument("--flat", default=str(FIZEAU_FLAT))
    ap.add_argument("--settle-min", type=float, default=20.0, help="minimum settling time")
    ap.add_argument("--max-min", type=float, default=60.0, help="settling ends here even if not settled")
    ap.add_argument("--drift-nm", type=float, default=3.0, help="settled: |linear drift over the last 8 min| below this")
    ap.add_argument("--nref", type=int, default=64)
    ap.add_argument("--keep-hold", action="store_true")
    ap.add_argument("--note", default="")
    ap.add_argument("--start-exposure-us", type=float, default=None,
                    help="SHS exposure set (through shs_golden.apply) before the first tune")
    ap.add_argument("--wheel", type=int, default=None, help="FW102C position to set first (default: leave as it is)")
    ap.add_argument("--source-confirmed", action="store_true",
                    help="the user confirmed the source: a tuned exposure far from the usual one is logged, not fatal")
    a = ap.parse_args()
    if (ROOT / ".claude" / "OFFLINE").exists():
        raise SystemExit("OFFLINE mode: no bench")
    cfg = yaml.safe_load((ROOT / "las" / "config" / "lab_config.yaml").read_text())
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / cfg["session"]["log_dir"] / stamp[:8] / f"{stamp}_morning"
    out.mkdir(parents=True)
    LOG = out / "run.log"

    def p(*x):
        t = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(v) for v in x)
        print(t, flush=True)
        with open(LOG, "a") as fh:
            fh.write(t + "\n")

    p("morning routine", out, "| source", a.source, "| flat", a.flat, "|", a.note)
    meta = {"stamp": stamp, "source": a.source, "flat": a.flat, "settle_min": a.settle_min, "nref": a.nref,
            "note": a.note, "env_start": env()}
    p("environment", meta["env_start"])

    # --- filter wheel
    if a.wheel is not None:
        from relay_align.lab.fw102c import FW102C
        wc = cfg["devices"]["filter_wheel"]; fw = FW102C(wc["ftdi_serial"], wc["positions"]); fw.open()
        meta["wheel"] = fw.move(a.wheel); fw.close(); p("filter wheel ->", meta["wheel"], "OD", wc["od"].get(a.wheel))

    # --- shutter
    sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open()
    meta["shutter_was_open"] = sh.is_open()
    if not sh.is_open():
        sh.shutter_open(); time.sleep(0.5)
    p("shutter open:", sh.is_open(), "(was", meta["shutter_was_open"], ")"); sh.close()

    # --- SHS configuration, exposure, dark
    g = G.load(source=a.source)
    s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF))
    hold = None
    rows = []
    try:
        with DialogWatch() as dw:
            bad = [b for b in G.check(s, g) if not b.startswith("camera SHU")]
            if bad:
                p("golden differs, applying:", bad)
                bad = G.apply(s, g, g["camera"]["exposure_us"])
                if bad:
                    raise RuntimeError(f"golden apply left differences: {bad}")
            if a.start_exposure_us:
                bad = G.apply(s, g, a.start_exposure_us)
                p("starting exposure", a.start_exposure_us, "us set; differences left:", bad)
            meta["par_sha256"] = G.sha256()
            # a freshly started SHSWorks has no dark: with dark subtraction on, evaluate() stops on an error dialog
            # (log 20261109 §2, 20261117 §1): dark at the starting exposure first
            G.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab()
            meta["exposure_us"] = float(G.tune(s, g, iters=8))
            ratio = meta["exposure_us"] / g["camera"]["exposure_us"]
            if not 0.5 < ratio < 2 and a.source_confirmed:
                p(f"tuned exposure x{ratio:.2f} the usual one for {a.source} (source confirmed by the user: going on)")
            elif not 0.5 < ratio < 2:
                raise RuntimeError(f"tuned exposure {meta['exposure_us']:.0f} us is x{ratio:.2f} the usual one for "
                                   f"{a.source}: is that source in? (ask the user)")
            meta["camera"] = s.cam()
            p("SHS golden ok, exposure", meta["exposure_us"], "us, camera", meta["camera"])
            G.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.save_field(out / "dark.big", 34)
            p("dark taken")

            # --- DM command
            hout = open(out / "dm_hold.out", "w")       # a file, not a pipe: the hold may outlive this script
            hold = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "dm_hold.py"), a.flat,
                                     "--note", f"morning routine {stamp}"], cwd=ROOT,
                                    stdout=hout, stderr=subprocess.STDOUT, text=True)
            stop = None
            t_end = time.time() + 60
            while time.time() < t_end:
                time.sleep(1)
                for line in (out / "dm_hold.out").read_text().splitlines():
                    if "command applied and held" in line:
                        stop = Path(line.split("create ")[-1].strip())
                if stop is not None:
                    p("dm_hold | command applied and held, STOP file", stop); break
                if hold.poll() is not None:
                    raise RuntimeError("dm_hold exited before applying the command: see dm_hold.out")
            if stop is None:
                raise RuntimeError("dm_hold did not confirm within 60 s")
            t0 = time.time(); meta["t_cmd"] = dt.datetime.now().isoformat(timespec="seconds"); meta["stop_file"] = str(stop)
            # 17 Nov: the DM command changes the spot concentration (tune done with the DM released saturated the
            # first frames): quick re-tune and dark right after the command (about 1 min of the settling curve)
            meta["exposure_cmd_us"] = float(G.tune(s, g, iters=8))
            G.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab()
            p("exposure re-tuned after the DM command:", round(meta["exposure_cmd_us"]), "us, dark taken")

            # --- frames: settling, then reference
            n_settle_est = None
            i = 0
            keep = set()
            settled = False
            while True:
                el = (time.time() - t0) / 60
                if not settled and el >= a.settle_min:
                    w = [r for r in rows if r["code"] == 1 and r["t_min"] > el - 8]
                    tw = np.array([r["t_min"] for r in w])
                    dr = {z: float(np.polyfit(tw, [r["noll_nm"][z] for r in w], 1)[0] * 8) for z in
                          ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11")} if len(w) > 20 else {}
                    if dr and all(abs(v) < a.drift_nm for v in dr.values()) or el >= a.max_min:
                        settled = True; meta["settled"] = bool(dr and all(abs(v) < a.drift_nm for v in dr.values()))
                        meta["settle_end_min"] = round(el, 2); meta["drift_last8min_nm"] = dr
                        p(f"settling ends at {el:.1f} min, settled {meta['settled']}, drift over the last 8 min (nm):",
                          {k: round(v, 1) for k, v in dr.items()})
                        # re-tune now: the spot level must be the same in every reference (fixed threshold, C-47);
                        # the first tune was done with the DM released, whose focus gives other spot levels
                        meta["exposure_ref_us"] = float(G.tune(s, g, iters=8)); s.grab()
                        p("exposure re-tuned for the reference:", round(meta["exposure_ref_us"]), "us")
                phase = "ref" if settled else "settle"
                n_ref_done = sum(r["phase"] == "ref" for r in rows)
                if phase == "ref" and n_ref_done >= a.nref:
                    break
                if phase == "ref" and n_settle_est is None:
                    n_settle_est = i
                    keep |= {i, i + a.nref // 3, i + 2 * a.nref // 3, i + a.nref - 1}
                save = i == 0 or (phase == "settle" and abs(el - a.settle_min / 2) < 0.04) or i in keep
                f = out / f"frame_{i:03d}.big"
                if save:
                    s.grab_save(f)
                else:
                    s.grab()
                ev = s.evaluate()
                why = G.gate(ev, g)
                z = noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}
                e = env()
                rows.append({"i": i, "phase": phase, "t_min": round((time.time() - t0) / 60, 3), "t": ev["t"],
                             "code": ev["code"], "why": why, "items": ev["items"], "zern_um": ev["zern_um"],
                             "noll_nm": z, "TEM": s.temperature(), **e, "file": f.name if save else None})
                p(f"{i:3d} {phase:6s} {rows[-1]['t_min']:6.2f} min  n_spots {ev['items'].get('n_spots')}  "
                  + " ".join(f"{k} {v:6.1f}" for k, v in z.items() if k in ("Z4", "Z5", "Z6", "Z7", "Z8", "Z11"))
                  + f"  air {e['air_C']}  " + ("" if not why else "<- " + "; ".join(why)))
                i += 1
            meta["dialogs"] = dw.closed
    finally:
        s.close()
        res = {"meta": meta, "gates": g["gates"], "rows": rows}
        (out / "routine.json").write_text(json.dumps(res, indent=1, default=str))
        if hold is not None:
            if a.keep_hold:
                p("DM still held: release with", meta.get("stop_file"))
            else:
                if meta.get("stop_file"):
                    Path(meta["stop_file"]).touch()
                try:
                    hold.wait(timeout=30); p("dm_hold released")
                except subprocess.TimeoutExpired:
                    p("dm_hold did not exit within 30 s: check it")
    p("done ->", out)


if __name__ == "__main__":
    main()
