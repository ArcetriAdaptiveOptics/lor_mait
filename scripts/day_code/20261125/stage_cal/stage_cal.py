"""[25 Nov 2026: unchanged copy of data/20261110/stage_cal/stage_cal.py (log 20261125 §4).] Calibration of the MTS50 stage travel (GC1350 stage) with the attocube IDS3010 laser interferometer
(10 Nov 2026, log 20261110 §1).

The IDS3010 (192.168.34.116, JSON-RPC on port 9090) channel 1 (= axis 0 in the API) reads the displacement of the GC
stage in pm; the user homed the stage and zeroed the interferometer before this run, low-pass filter 2.5 Hz.
At each stage target: move, wait SETTLE_S, read the stage encoder, read the interferometer N_READ times (and its
signal contrast). Every line is written to the .out file as it happens; the points go to a CSV.

usage:
  python stage_cal.py noise [SECONDS]          interferometer at rest (stage not moved)
  python stage_cal.py test                     0 -> 0.05 -> 1.05 -> 0.05 mm: sign and scale check
  python stage_cal.py scan [STEP_MM]           0.05 ... 49.95 mm forward, then back (default step 2 mm)
outputs: stage_cal_<mode>_<HHMMSS>.out / .csv next to this script.
"""
import csv
import datetime as dt
import json
import socket
import sys
import time
from pathlib import Path

import numpy as np
import yaml

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.mts50 import MTS50  # noqa: E402

IDS_HOST = "192.168.34.116"
AXIS = 0                    # channel 1 on the front panel / web page
SETTLE_S = 2.0              # after the move: filter 2.5 Hz -> time constant ~0.06 s, plus stage settling
N_READ, DT_READ = 10, 0.2   # interferometer samples per point
MODE = sys.argv[1] if len(sys.argv) > 1 else "test"
STAMP = dt.datetime.now().strftime("%H%M%S")
LOG = OUT / f"stage_cal_{MODE}_{STAMP}.out"
CSV = OUT / f"stage_cal_{MODE}_{STAMP}.csv"


def p(*a):
    s = f"{dt.datetime.now():%H:%M:%S}  " + " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a") as fh:
        fh.write(s + "\n")


def ids(method, *params):
    """One JSON-RPC call to the IDS3010 (read-only methods only in this script); timeout 3 s."""
    # the IDS answers a POST with the bare JSON body (no HTTP status line), so a raw socket is used
    body = json.dumps({"jsonrpc": "2.0", "method": f"com.attocube.ids.{method}", "params": list(params), "id": 1}).encode()
    req = (f"POST /api/json HTTP/1.1\r\nHost: {IDS_HOST}\r\nContent-Type: application/json\r\n"
           f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode() + body
    with socket.create_connection((IDS_HOST, 9090), timeout=3) as s:
        s.sendall(req); buf = b""
        while True:                       # the server keeps the socket open: stop when the JSON object is complete
            chunk = s.recv(4096)
            if not chunk:
                break
            buf += chunk
            txt = buf.decode(errors="replace")
            if "{" in txt:
                try:
                    res = json.loads(txt[txt.index("{"):]); break
                except json.JSONDecodeError:
                    continue
    txt = buf.decode(); res = json.loads(txt[txt.index("{"):])
    if "error" in res:
        raise RuntimeError(f"IDS {method}: {res['error']}")
    return res["result"]


def ids_read(n=N_READ):
    """n displacement samples [um] of channel 1, plus the contrast reply (permille) once."""
    v = []
    for _ in range(n):
        err, pm = ids("displacement.getAxisDisplacement", AXIS)
        if err != 0:
            raise RuntimeError(f"IDS displacement error code {err}")
        v.append(pm * 1e-6); time.sleep(DT_READ)
    return np.array(v), ids("adjustment.getContrastInPermille", AXIS)


def ids_zero():
    """Clear the error flag and zero channel 1 (the same as the web page "reset position"), then wait 0.5 s."""
    ids("system.resetError", False); ids("system.resetAxis", AXIS); time.sleep(0.5)


p("mode", MODE, "| IDS mode:", ids("system.getCurrentMode"), "| contrast ch1:", ids("adjustment.getContrastInPermille", AXIS))
rows = []
if MODE == "noise":
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    t0 = time.time()
    while time.time() - t0 < secs:
        v, c = ids_read(5)
        for x in v:
            rows.append({"t_s": round(time.time() - t0, 2), "ids_um": x})
        p(f"t {time.time() - t0:5.1f} s  ids {v.mean():+.4f} um  (std of 5: {v.std() * 1e3:.1f} nm)  contrast {c}")
    a = np.array([r["ids_um"] for r in rows])
    p(f"noise: N {a.size}, std {a.std() * 1e3:.1f} nm, drift first->last {(a[-5:].mean() - a[:5].mean()) * 1e3:+.1f} nm")
else:
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
    st = MTS50(cfg["devices"]["fn_stage"]["serial"]); p("stage:", st.open())
    try:
        p("stage status", st.status(), "position", f"{st.position_mm():.4f} mm")
        if MODE == "steps":               # step by step, zero before each step: a signal loss costs one retry only
            step = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
            x0 = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0
            x1 = float(sys.argv[4]) if len(sys.argv) > 4 else 49.95
            ncyc = int(sys.argv[5]) if len(sys.argv) > 5 else 1
            fwd = list(np.round(np.arange(x0, x1 + 1e-9, step), 4))
            if fwd[-1] < x1:
                fwd.append(x1)
            path = [fwd[0]]
            for _ in range(ncyc):
                path += fwd[1:] + fwd[::-1][1:]
            p("path [mm]:", [float(x) for x in path])
            st.move_to_mm(path[0], timeout_s=40)
            for i in range(1, len(path)):
                a, b = float(path[i - 1]), float(path[i])
                for attempt in range(1, 5):
                    if attempt > 1:
                        st.move_to_mm(a, timeout_s=40)
                    time.sleep(SETTLE_S); ids_zero()
                    ea = st.position_mm()
                    try:
                        z, _ = ids_read(5)
                        st.move_to_mm(b, timeout_s=40); time.sleep(SETTLE_S)
                        eb = st.position_mm(); v, c = ids_read()
                    except RuntimeError as e:
                        p(f"step {a:.3f}->{b:.3f}: attempt {attempt} lost the signal ({e}), retry"); continue
                    d_ids = v.mean() - z.mean(); d_enc = (eb - ea) * 1e3
                    rows.append({"i": i, "from_mm": a, "to_mm": b, "dir": "+" if b > a else "-", "enc_from_mm": ea,
                                 "enc_to_mm": eb, "d_enc_um": d_enc, "d_ids_um": d_ids, "zero_std_nm": z.std() * 1e3,
                                 "ids_std_nm": v.std() * 1e3, "attempt": attempt, "contrast": json.dumps(c),
                                 "t": dt.datetime.now().strftime("%H:%M:%S")})
                    p(f"{i:2d} {a:7.3f} -> {b:7.3f}  encoder step {d_enc:+10.3f} um  IDS step {d_ids:+10.3f} um  "
                      f"ratio {d_ids / d_enc:.5f}  diff {d_ids - d_enc:+7.3f} um  (std {v.std() * 1e3:.0f} nm, attempt {attempt}) {c}")
                    break
                else:
                    p(f"step {a:.3f}->{b:.3f}: 4 attempts lost the signal, step skipped"); st.move_to_mm(b, timeout_s=40)
            targets = []
        elif MODE == "contrast":            # signal contrast only, along the travel (alignment check)
            for x in [0.05, 0.5, 1, 2, 5, 10, 20, 30, 40, 49.95, 25, 0.05]:
                st.move_to_mm(float(x), timeout_s=40); time.sleep(1.0)
                cs = []
                for _ in range(5):
                    cs.append(ids("adjustment.getContrastInPermille", AXIS)); time.sleep(0.3)
                c = np.array([q[1] for q in cs]); b = np.array([q[2] for q in cs])
                rows.append({"stage_mm": st.position_mm(), "contrast_permille": c.mean(), "baseline": b.mean(),
                             "codes": json.dumps(sorted({q[0] for q in cs}))})
                p(f"stage {st.position_mm():7.3f} mm  contrast {c.mean():6.1f} permille (min {c.min()}, max {c.max()})  "
                  f"second value {b.mean():6.1f}  error codes {sorted({q[0] for q in cs})}")
            targets = []
        elif MODE == "test":
            targets = [0.05, 1.05, 0.05]
        else:
            step = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
            x0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05      # range where the signal holds (10 Nov: 30-50)
            x1 = float(sys.argv[4]) if len(sys.argv) > 4 else 49.95
            ncyc = int(sys.argv[5]) if len(sys.argv) > 5 else 1
            fwd = list(np.round(np.arange(x0, x1 + 1e-9, step), 4))
            if fwd[-1] < x1:
                fwd.append(x1)
            targets = [fwd[0]]
            for _ in range(ncyc):
                targets += fwd[1:] + fwd[::-1][1:]
        p("targets [mm]:", targets)
        prev = st.position_mm()
        for i, x in enumerate(targets):
            t = time.time(); xe = st.move_to_mm(float(x), timeout_s=30)
            time.sleep(SETTLE_S)
            xe = st.position_mm(); v, c = ids_read()
            r = {"i": i, "target_mm": x, "dir": "+" if x >= prev else "-", "stage_mm": xe, "ids_um": v.mean(),
                 "ids_std_nm": v.std() * 1e3, "contrast": json.dumps(c), "t": dt.datetime.now().strftime("%H:%M:%S")}
            rows.append(r); prev = x
            p(f"{i:2d} target {x:7.3f} dir {r['dir']}  encoder {xe:8.4f} mm  IDS {v.mean():+12.4f} um "
              f"(std {v.std() * 1e3:5.1f} nm)  IDS-encoder {v.mean() - xe * 1e3:+9.3f} um  contrast {c}  ({time.time() - t:.1f} s)")
    finally:
        st.close(); p("stage released")
with open(CSV, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
p("saved", CSV.name, "| done")
