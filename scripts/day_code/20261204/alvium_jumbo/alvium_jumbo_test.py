"""Alvium G1-2040m: GigE streaming with standard vs jumbo packets (4 Dec 2026).

Question: does the Alvium on its own NIC ("Ethernet 3", Realtek PCIe GbE, 192.168.35.111, jumbo frame
9014 bytes enabled in the driver today) deliver complete frames at full frame rate with jumbo packets?

Conditions (N_FRAMES frames each, free run, camera settings otherwise untouched):
  A  GVSP packet size 1500 B, throughput limit Off      (state found this morning)
  B  GVSP packet size from GVSPAdjustPacketSize, limit Off
  C  as B, DeviceLinkThroughputLimit 100 MB/s, mode On   (setting prescribed in CLAUDE.md for scripts)

Success criteria, written before the data:
  - B: all frames Complete, packets missed = 0, packets unavailable = 0, frame rate >= 0.95 x camera max.
  - C: all frames Complete, packets missed = 0, frame rate >= 0.95 x camera max at the limited rate.
  - A is a reference only (no criterion).

Every parameter written is read back. At the end the camera is left with the adjusted packet size and the
throughput limit restored to what was found (volatile settings: nothing is saved to a user set).
Outputs next to this script: alvium_jumbo_<stamp>.json (all numbers), run_<stamp>.log (line by line),
alvium_jumbo_<stamp>_B.fits (one complete frame of condition B, exposure and packet size in the header).
"""
import json
import socket
import struct
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
from astropy.io import fits
from vimba import FrameStatus, Vimba

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]

CAM_ID = "DEV_000A471E5F3E"
CAM_IP = "192.168.35.114"          # CLAUDE.md rule 10: our devices by explicit ID / IP
N_FRAMES = 60
TIMEOUT_S = 60
LIMIT_C = 100_000_000              # bytes/s
STATS = ["StatFrameDelivered", "StatFrameDropped", "StatFrameUnderrun", "StatFrameShoved",
         "StatFrameRescued", "StatPacketReceived", "StatPacketMissed", "StatPacketErrors",
         "StatPacketRequested", "StatPacketResent", "StatPacketUnavailable"]
INFO = ["DeviceModelName", "DeviceSerialNumber", "DeviceFirmwareVersion", "Width", "Height",
        "PixelFormat", "ExposureTime", "AcquisitionFrameRateEnable", "AcquisitionFrameRate",
        "PayloadSize", "TriggerMode", "DeviceLinkSpeed"]

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG = OUT / f"run_{stamp}.log"


def log(msg):
    line = f"{datetime.now().strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def get(cam, name):
    return cam.get_feature_by_name(name).get()


def put(cam, name, value):
    cam.get_feature_by_name(name).set(value)
    back = get(cam, name)
    log(f"set {name} = {value} -> read back {back}")
    if str(back) != str(value) and back != value:
        raise RuntimeError(f"{name}: wrote {value}, read back {back}")
    return back


def ip_str(v):
    return socket.inet_ntoa(struct.pack(">I", v))


def stream(cam, label, keep_frame=False):
    status = Counter()
    ts = []
    kept = {}

    def handler(c, frame):
        st = frame.get_status()
        status["Complete" if st == FrameStatus.Complete else f"not_complete_{int(st)}"] += 1
        if st == FrameStatus.Complete:
            ts.append(frame.get_timestamp())
            if keep_frame and "img" not in kept:
                kept["img"] = frame.as_numpy_ndarray()[..., 0].copy()
        c.queue_frame(frame)

    stats_before = {s: get(cam, s) for s in STATS}
    t0 = time.perf_counter()
    cam.start_streaming(handler, buffer_count=10)
    while sum(status.values()) < N_FRAMES and time.perf_counter() - t0 < TIMEOUT_S:
        time.sleep(0.05)
    wall = time.perf_counter() - t0
    cam.stop_streaming()
    stats_after = {s: get(cam, s) for s in STATS}

    n = sum(status.values())
    n_ok = status.get("Complete", 0)
    # camera timestamps are in ns; frame rate from consecutive complete frames
    dts = np.diff(np.array(ts, dtype=np.float64)) * 1e-9
    fps_cam = float(1.0 / np.median(dts)) if dts.size else float("nan")
    res = {
        "label": label,
        "packet_size_B": get(cam, "GVSPPacketSize"),
        "throughput_limit_mode": str(get(cam, "DeviceLinkThroughputLimitMode")),
        "throughput_limit_Bps": get(cam, "DeviceLinkThroughputLimit"),
        "frames_received": n,
        "frames_complete": n_ok,
        "frame_status": dict(status),
        "wall_time_s": wall,
        "fps_camera_timestamps_median": fps_cam,
        "frame_interval_s_min_max": [float(dts.min()), float(dts.max())] if dts.size else None,
        "stats_before_start": stats_before,
        "stats_after_stop": stats_after,
    }
    log(f"[{label}] packet {res['packet_size_B']} B, limit {res['throughput_limit_mode']} "
        f"{res['throughput_limit_Bps']}: {n_ok}/{n} complete, {fps_cam:.3f} fps (camera clock), "
        f"wall {wall:.1f} s")
    log(f"[{label}] stats after stop: {stats_after}")
    return res, kept.get("img")


def judge(res, fps_max, need_unavailable_zero):
    s = res["stats_after_stop"]
    # Correction 12:17: the first run (12:16:20) required exactly N_FRAMES received, but the wait loop stops at
    # the first check after N_FRAMES and usually gets N_FRAMES + 1: B and C were judged FAIL with 61/61 complete.
    # The criterion is unchanged: at least N_FRAMES received, all of them complete.
    ok = (res["frames_received"] >= N_FRAMES and res["frames_complete"] == res["frames_received"]
          and s["StatPacketMissed"] == 0
          and (s["StatPacketUnavailable"] == 0 or not need_unavailable_zero)
          and res["fps_camera_timestamps_median"] >= 0.95 * fps_max)
    return "PASS" if ok else "FAIL"


def main():
    log(f"start, script {Path(__file__).relative_to(ROOT)}")
    result = {"stamp": stamp, "script": str(Path(__file__).relative_to(ROOT)), "n_frames": N_FRAMES,
              "nic": "Ethernet 3, Realtek PCIe GbE, 192.168.35.111, *JumboPacket 9014 (driver), NlMtu 9000"}
    with Vimba.get_instance() as vmb:
        cam = vmb.get_camera_by_id(CAM_ID)
        with cam:
            ip = ip_str(get(cam, "GevCurrentIPAddress"))
            log(f"camera {CAM_ID} on {cam.get_interface_id()}, IP {ip}")
            if ip != CAM_IP:
                raise SystemExit(f"wrong camera IP {ip}, expected {CAM_IP}: stop")
            result["camera"] = {k: (str(get(cam, k)) if k in ("PixelFormat", "TriggerMode") else get(cam, k))
                                for k in INFO}
            result["camera"]["ip"] = ip
            found = {k: get(cam, k) for k in ("GVSPPacketSize", "DeviceLinkThroughputLimit")}
            found["DeviceLinkThroughputLimitMode"] = str(get(cam, "DeviceLinkThroughputLimitMode"))
            result["found"] = found
            log(f"found: {found}; camera info {result['camera']}")

            runs = {}
            # A: standard packets
            put(cam, "DeviceLinkThroughputLimitMode", "Off")
            put(cam, "GVSPPacketSize", 1500)
            fps_max_A = get(cam, "AcquisitionFrameRate")
            runs["A"], _ = stream(cam, "A 1500 B, limit Off")
            runs["A"]["fps_max_camera"] = fps_max_A

            # B: jumbo packets negotiated by the camera
            adj = cam.get_feature_by_name("GVSPAdjustPacketSize")
            adj.run()
            t0 = time.time()
            while not adj.is_done() and time.time() - t0 < 10:
                time.sleep(0.05)
            jumbo = get(cam, "GVSPPacketSize")
            log(f"GVSPAdjustPacketSize -> {jumbo} B")
            fps_max_B = get(cam, "AcquisitionFrameRate")
            runs["B"], img = stream(cam, f"B {jumbo} B, limit Off", keep_frame=True)
            runs["B"]["fps_max_camera"] = fps_max_B
            runs["B"]["verdict"] = judge(runs["B"], fps_max_B, need_unavailable_zero=True)

            # C: jumbo + throughput limit 100 MB/s
            put(cam, "DeviceLinkThroughputLimit", LIMIT_C)
            put(cam, "DeviceLinkThroughputLimitMode", "On")
            fps_max_C = get(cam, "AcquisitionFrameRate")
            runs["C"], _ = stream(cam, f"C {jumbo} B, limit On 100 MB/s")
            runs["C"]["fps_max_camera"] = fps_max_C
            runs["C"]["verdict"] = judge(runs["C"], fps_max_C, need_unavailable_zero=True)

            # restore throughput limit as found, keep the jumbo packet size
            put(cam, "DeviceLinkThroughputLimit", found["DeviceLinkThroughputLimit"])
            put(cam, "DeviceLinkThroughputLimitMode", found["DeviceLinkThroughputLimitMode"])
            result["left"] = {"GVSPPacketSize": get(cam, "GVSPPacketSize"),
                              "DeviceLinkThroughputLimit": get(cam, "DeviceLinkThroughputLimit"),
                              "DeviceLinkThroughputLimitMode": str(get(cam, "DeviceLinkThroughputLimitMode"))}
            log(f"left: {result['left']} (volatile, not saved to a user set)")
            result["runs"] = runs

            if img is not None:
                hdr = fits.Header()
                hdr["DATE-OBS"] = datetime.now().isoformat(timespec="seconds")
                hdr["CAMERA"] = (result["camera"]["DeviceModelName"], "Allied Vision")
                hdr["CAMID"] = CAM_ID
                hdr["CAMIP"] = CAM_IP
                hdr["EXPTIME"] = (result["camera"]["ExposureTime"] * 1e-6, "s")
                hdr["PIXFMT"] = result["camera"]["PixelFormat"]
                hdr["GVSPPKT"] = (jumbo, "GVSP packet size, bytes")
                hdr["COMMENT"] = "condition B of alvium_jumbo_test.py, first complete frame"
                fits.writeto(OUT / f"alvium_jumbo_{stamp}_B.fits", img, hdr)
                log(f"frame saved: alvium_jumbo_{stamp}_B.fits {img.shape} {img.dtype}, "
                    f"min {img.min()} max {img.max()}")

    (OUT / f"alvium_jumbo_{stamp}.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    log(f"verdicts: B {runs['B']['verdict']}, C {runs['C']['verdict']}; json alvium_jumbo_{stamp}.json")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # keep the reason in the run log
        log(f"ERROR {type(e).__name__}: {e}")
        sys.exit(1)
