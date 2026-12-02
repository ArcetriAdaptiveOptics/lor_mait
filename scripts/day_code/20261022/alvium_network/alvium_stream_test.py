"""Alvium G1-2040m streaming test: frames delivered / incomplete, GigE packet statistics, per configuration.

usage: python alvium_stream_test.py MODE SECONDS
MODE: full_nolimit | full_limit60 | full_limit30 | roi1024 | single5
Prints one JSON line with the result. Run each mode in its own process (a hang is then a timeout).
"""
import json
import sys
import threading
import time

from vimba import Vimba, FrameStatus

CAM = "192.168.34.114"
mode, secs = sys.argv[1], float(sys.argv[2])
STATS = ("StatFrameDelivered", "StatFrameDropped", "StatFrameRescued", "StatFrameShoved", "StatFrameUnderrun",
         "StatPacketErrors", "StatPacketMissed", "StatPacketReceived", "StatPacketRequested", "StatPacketResent",
         "StatPacketUnavailable", "StatFrameRate")
res = {"mode": mode, "complete": 0, "incomplete": 0, "status": {}, "gaps_s": []}
lock = threading.Lock()
last = [None]


def handler(cam, frame):
    with lock:
        st = str(frame.get_status())
        res["status"][st] = res["status"].get(st, 0) + 1
        if frame.get_status() == FrameStatus.Complete:
            res["complete"] += 1
        else:
            res["incomplete"] += 1
        now = time.time()
        if last[0] is not None:
            res["gaps_s"].append(round(now - last[0], 3))
        last[0] = now
    cam.queue_frame(frame)


with Vimba.get_instance() as v:
    cam = v.get_camera_by_id(CAM)
    with cam:
        cam.OffsetX.set(0); cam.OffsetY.set(0)
        cam.Width.set(cam.WidthMax.get()); cam.Height.set(cam.HeightMax.get())
        cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono8"))
        cam.ExposureTime.set(5000.0)
        cam.DeviceLinkThroughputLimitMode.set("Off")
        if mode.startswith("full_limit"):
            mbps = int(mode.replace("full_limit", ""))
            cam.DeviceLinkThroughputLimitMode.set("On")
            cam.DeviceLinkThroughputLimit.set(mbps * 1_000_000)
        if mode == "roi1024":
            cam.Width.set(1024); cam.Height.set(1024); cam.OffsetX.set(1744); cam.OffsetY.set(1744)
        res["settings"] = {"w": cam.Width.get(), "h": cam.Height.get(), "limit_mode": str(cam.DeviceLinkThroughputLimitMode.get()),
                           "limit": cam.DeviceLinkThroughputLimit.get(), "fps": cam.AcquisitionFrameRate.get(),
                           "packet": cam.GVSPPacketSize.get(), "temp_start": cam.DeviceTemperature.get()}
        t0 = time.time()
        if mode == "single5":
            for _ in range(5):
                try:
                    f = cam.get_frame(timeout_ms=5000)
                    handler_ok = f.get_status() == FrameStatus.Complete
                    res["complete" if handler_ok else "incomplete"] += 1
                except Exception as e:
                    res.setdefault("errors", []).append(repr(e)[:120])
        else:
            cam.start_streaming(handler, buffer_count=10)
            time.sleep(secs)
            cam.stop_streaming()
        res["elapsed_s"] = round(time.time() - t0, 1)
        for s in STATS:
            try:
                res[s] = getattr(cam, s).get()
            except Exception:
                pass
        res["temp_end"] = cam.DeviceTemperature.get()
        # back to a safe state
        cam.DeviceLinkThroughputLimitMode.set("Off")
        cam.OffsetX.set(0); cam.OffsetY.set(0)
        cam.Width.set(cam.WidthMax.get()); cam.Height.set(cam.HeightMax.get())
g = res.pop("gaps_s")
res["max_gap_s"] = max(g) if g else None
res["n_gaps_over_1s"] = sum(x > 1 for x in g)
print(json.dumps(res))
