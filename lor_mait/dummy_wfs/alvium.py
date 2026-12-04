"""Alvium G1-2040m at the REF WFS focal plane of the Dummy LOR bench (after the lenslet array).

    from lor_mait.dummy_wfs.alvium import ref_wfs_camera
    cam = ref_wfs_camera()          # devices.ref_wfs_cam of dummy_wfs/config/lab_config.yaml
    print(cam.open()); img = cam.grab(); cam.close()

The camera object is lor_mait.common.vimba_camera.VimbaCamera: selected by ID with its IP checked, jumbo packets
negotiated at every open, pixel format / exposure / throughput limit from the configuration.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from lor_mait.common.vimba_camera import VimbaCamera
from lor_mait.paths import dummy_config


def load_config(path: str | Path | None = None) -> dict:
    return yaml.safe_load(Path(path or dummy_config()).read_text(encoding="utf-8"))


def ref_wfs_camera(cfg: dict | None = None, **overrides) -> VimbaCamera:
    """The REF WFS camera from the Dummy LOR configuration; keyword overrides replace configuration keys."""
    c = dict((cfg or load_config())["devices"]["ref_wfs_cam"])
    c.update(overrides)
    return VimbaCamera(c)
