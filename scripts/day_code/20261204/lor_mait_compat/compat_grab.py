"""Dummy LOR, REF WFS Alvium: one grab through the old import path and one through the new one (4 Dec 2026).

Checks that the move relay_align -> lor_mait keeps the camera code working on the hardware:
  1. relay_align.lab.devices.VimbaCamera (old path, forces Mono12 like before) -> one complete frame;
  2. lor_mait.dummy_wfs.alvium.ref_wfs_camera() (new path, Mono8 from dummy_wfs/config/lab_config.yaml).
The pixel format is restored to Mono8 at the end (the old class leaves Mono12). Output: compat_grab.json here.
Pass: both grabs return a 4512 x 4512 frame, old path dtype range <= 4095 (Mono12), new path <= 255 (Mono8),
the old and new module objects are the same, pixel format read back Mono8 at the end.
"""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import relay_align.lab.devices as old_devices  # noqa: E402
import lor_mait.las.devices as new_devices  # noqa: E402
from lor_mait.dummy_wfs.alvium import load_config, ref_wfs_camera  # noqa: E402

res = {"same_module": old_devices is new_devices}
cfg = load_config()["devices"]["ref_wfs_cam"]

import yaml  # noqa: E402
cam1 = yaml.safe_load(open(ROOT / "las" / "config" / "lab_config.yaml", encoding="utf-8"))["devices"]["cam1"]
res["old_cfg"] = cam1                              # the LAS camera-1 entry, as the guided procedure reads it
cam = old_devices.VimbaCamera(dict(cam1))
res["old_open"] = cam.open()
img = cam.grab()
res["old"] = {"shape": list(img.shape), "max": float(img.max()), "median": float(np.median(img)),
              "pixel_format": cam.pixel_format()}
cam.close()

cam = ref_wfs_camera()
res["new_open"] = cam.open()
img = cam.grab()
res["new"] = {"shape": list(img.shape), "max": float(img.max()), "median": float(np.median(img)),
              "pixel_format": cam.pixel_format(), "packet_size": cam.packet_size(),
              "exposure_us": cam.get_exposure_us()}
cam.close()

res["verdict"] = "PASS" if (res["same_module"] and res["old"]["shape"] == [4512, 4512] == res["new"]["shape"]
                            and res["old"]["pixel_format"] == "Mono12" and res["old"]["max"] <= 4095
                            and res["new"]["pixel_format"] == "Mono8" and res["new"]["max"] <= 255) else "FAIL"
(OUT / "compat_grab.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
print(json.dumps(res, indent=2))
