"""Dummy LOR, REF WFS Alvium: GigE link test, standard vs jumbo packets (from data/20261204/alvium_jumbo/).

usage: python dummy_wfs/scripts/alvium_link_test.py [--frames 60] [--limit-mbps 100] [--no-baseline]

Streams N frames in each condition and reads the Vimba driver statistics:
  A  GVSP packet size 1500 B, throughput limit Off            (skipped with --no-baseline)
  B  packet size from GVSPAdjustPacketSize, limit Off
  C  as B with the throughput limit at --limit-mbps, mode On   (skipped with --limit-mbps 0)
Pass criteria (written before the data, 4 Dec 2026): at least N frames, all complete, 0 packets missed,
0 packets unavailable, frame rate >= 0.95 x the camera maximum at that setting.

Every parameter written is read back. At the end the limit is restored as found and the adjusted packet size is
kept (volatile: back to the default at power-off). Outputs in data/YYYYMMDD/YYYYMMDD_HHMMSS_alvium_link/:
run.log (line by line), result.json. Camera: devices.ref_wfs_cam of dummy_wfs/config/lab_config.yaml.
Reference result (4 Dec 2026, log 20261204 §2): A 46/69 complete; B 61/61, 5.96 frames/s; C 61/61, 4.78 frames/s.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lor_mait.common.vimba_camera import vimba_api  # noqa: E402
from lor_mait.dummy_wfs.alvium import load_config, ref_wfs_camera  # noqa: E402
from lor_mait.paths import run_dir  # noqa: E402

STATS = ["StatFrameDelivered", "StatFrameDropped", "StatFrameUnderrun", "StatFrameShoved", "StatFrameRescued",
         "StatPacketReceived", "StatPacketMissed", "StatPacketErrors", "StatPacketRequested", "StatPacketResent",
         "StatPacketUnavailable"]


class Run:
    def __init__(self, out: Path):
        self.log_path = out / "run.log"

    def log(self, msg: str) -> None:
        line = f"{datetime.now().strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", type=int, default=60)
    ap.add_argument("--limit-mbps", type=float, default=100.0, help="condition C limit; 0 skips condition C")
    ap.add_argument("--no-baseline", action="store_true", help="skip condition A (1500-byte packets)")
    ap.add_argument("--config", default=None)
    a = ap.parse_args()

    cfg = load_config(a.config)
    out = run_dir("alvium_link", cfg)
    r = Run(out)
    _, FrameStatus = vimba_api()
    # open without touching pixel format, exposure or limit: the test uses the camera as found
    cam = ref_wfs_camera(cfg, pixel_format=None, exposure_us=None, link_limit_MBps=None, fps=None)
    r.log(f"script {Path(__file__).resolve().relative_to(ROOT)}; {cam.open()}; out {out.relative_to(ROOT)}")
    c = cam.cam

    def get(name):
        return getattr(c, name).get()

    def put(name, value):
        getattr(c, name).set(value)
        back = get(name)
        r.log(f"set {name} = {value} -> read back {back}")
        if str(back) != str(value):
            raise RuntimeError(f"{name}: wrote {value}, read back {back}")

    def stream(label):
        status, ts = Counter(), []

        def handler(cm, frame):
            ok = frame.get_status() == FrameStatus.Complete
            status["complete" if ok else "incomplete"] += 1
            if ok:
                ts.append(frame.get_timestamp())
            cm.queue_frame(frame)

        t0 = time.perf_counter()
        c.start_streaming(handler, buffer_count=10)
        while sum(status.values()) < a.frames and time.perf_counter() - t0 < 60:
            time.sleep(0.05)
        c.stop_streaming()
        st = {s: get(s) for s in STATS}                # the counters restart at each stream start
        dts = np.diff(np.array(ts, float)) * 1e-9
        res = {"label": label, "packet_size_B": get("GVSPPacketSize"),
               "limit_mode": str(get("DeviceLinkThroughputLimitMode")), "limit_Bps": get("DeviceLinkThroughputLimit"),
               "fps_max_camera": get("AcquisitionFrameRate"), "frames": dict(status),
               "fps_camera_clock": float(1 / np.median(dts)) if dts.size else float("nan"), "stats": st}
        n, ok = sum(status.values()), status.get("complete", 0)
        res["verdict"] = "PASS" if (n >= a.frames and ok == n and st["StatPacketMissed"] == 0
                                    and st["StatPacketUnavailable"] == 0
                                    and res["fps_camera_clock"] >= 0.95 * res["fps_max_camera"]) else "FAIL"
        r.log(f"[{label}] {res['packet_size_B']} B, limit {res['limit_mode']}: {ok}/{n} complete, "
              f"{res['fps_camera_clock']:.3f} frames/s (max {res['fps_max_camera']:.3f}), missed "
              f"{st['StatPacketMissed']}, unavailable {st['StatPacketUnavailable']} -> {res['verdict']}")
        return res

    found = {"GVSPPacketSize": get("GVSPPacketSize"), "DeviceLinkThroughputLimit": get("DeviceLinkThroughputLimit"),
             "DeviceLinkThroughputLimitMode": str(get("DeviceLinkThroughputLimitMode")),
             "PixelFormat": cam.pixel_format(), "ExposureTime": cam.get_exposure_us(), "PayloadSize": get("PayloadSize")}
    r.log(f"found {found}")
    result = {"camera_cfg": cfg["devices"]["ref_wfs_cam"], "found": found, "frames": a.frames, "runs": {}}
    try:
        put("DeviceLinkThroughputLimitMode", "Off")
        if not a.no_baseline:
            put("GVSPPacketSize", 1500)
            result["runs"]["A"] = stream("A 1500 B, no limit")
            result["runs"]["A"]["verdict"] = "reference"
        cam.setup_link()                               # GVSPAdjustPacketSize (limit stays Off: not configured)
        r.log(f"GVSPAdjustPacketSize -> {get('GVSPPacketSize')} B")
        result["runs"]["B"] = stream("B jumbo, no limit")
        if a.limit_mbps > 0:
            put("DeviceLinkThroughputLimit", int(a.limit_mbps * 1e6))
            put("DeviceLinkThroughputLimitMode", "On")
            result["runs"]["C"] = stream(f"C jumbo, limit {a.limit_mbps:g} MB/s")
    finally:
        put("DeviceLinkThroughputLimit", found["DeviceLinkThroughputLimit"])
        put("DeviceLinkThroughputLimitMode", found["DeviceLinkThroughputLimitMode"])
        result["left"] = {"GVSPPacketSize": get("GVSPPacketSize"),
                          "DeviceLinkThroughputLimitMode": str(get("DeviceLinkThroughputLimitMode"))}
        cam.close()
        (out / "result.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        r.log(f"left {result['left']} (volatile); result.json written")


if __name__ == "__main__":
    main()
