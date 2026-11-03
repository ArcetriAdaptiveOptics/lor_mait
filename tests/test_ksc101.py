# -*- coding: utf-8 -*-
"""KSC101 shutter driver (APT messages, fake transport) and dark acquisition (fake shutter and frames): no hardware."""

import json
import struct
from collections import namedtuple

import numpy as np
import pytest

from relay_align.lab import darks
from relay_align.lab.ksc101 import KSC101

Short = namedtuple("Short", "messageID param1 param2 source dest")


class FakeKinesis:
    """Minimal BasicKinesisDevice: records sent messages, emulates the KSC101 solenoid state."""

    def __init__(self, mode=1, state=1, stuck=False):
        self.mode, self.state, self.stuck, self.sent, self.closed = mode, state, stuck, [], False

    def get_device_info(self):
        return namedtuple("Info", "model_no fw_ver")("KSC101", "1.0.6")

    def send_comm(self, mid, p1=0, p2=0):
        self.sent.append((mid, p1, p2))
        if mid == 0x04C0:
            self.mode, self.state = p2, 0                  # setting the mode switches the solenoid off (bench, 3 Nov)
        elif mid == 0x04CB and not self.stuck:
            self.state = 1 if p2 == 0x01 else 0

    def query(self, mid, p1=0, p2=0):
        val = {0x04C1: self.mode, 0x04CC: self.state}[mid]
        return Short(mid + 1, p1, val, 0x50, 0x01)

    def close(self):
        self.closed = True


def test_apt_messages():
    f = FakeKinesis(mode=2)
    sh = KSC101("68800503", transport=f)
    sh.open(check=False)
    assert (0x04C0, 0x01, 0x01) in f.sent                 # manual mode set when it was not
    assert sh.shutter_open(settle_s=0) and f.sent[-1] == (0x04CB, 0x01, 0x01)
    assert not sh.shutter_close(settle_s=0) and f.sent[-1] == (0x04CB, 0x01, 0x02)
    # header layout used by pylablib for these short messages: id, param1, param2, dest 0x50, source 0x01
    assert struct.pack("<HBBBB", 0x04CB, 1, 1, 0x50, 0x01).hex() == "cb04010150" + "01"


def test_manual_mode_not_resent():
    f = FakeKinesis(mode=1)
    KSC101("x", transport=f).open(check=False)
    assert not any(m[0] == 0x04C0 for m in f.sent)


def test_shutter_not_following_raises():
    sh = KSC101("x", transport=FakeKinesis(state=1, stuck=True))
    with pytest.raises(RuntimeError, match="did not follow"):
        sh.shutter_close(settle_s=0)


class Frames:
    """Latest-frame slot: value = 100 when the shutter is open, 2 when closed; counter advances on each read."""

    def __init__(self, sh):
        self.sh, self.n = sh, 0

    def get(self):
        self.n += 1
        return np.full((4, 5), 100.0 if self.sh.d.state else 2.0 + (self.n % 2)), self.n


def test_acquire_dark_order_and_restore(tmp_path):
    sh = KSC101("x", transport=FakeKinesis(state=1))
    fr = Frames(sh)
    d = darks.acquire_dark(darks.frame_waiter(fr.get), sh, n=4, settle_s=0, drop=1, exposure=lambda: 1000.0)
    assert sh.is_open()                                    # reopened as found
    assert d["n"] == 4 and np.allclose(d["mean"], 2.5)     # only closed frames averaged (2, 3, 2, 3)
    p = darks.save_dark(tmp_path, d, "cam", "KSC101 x", stage_x_mm=5.0)
    from astropy.io import fits
    h = fits.getheader(p)
    assert h["NFRAMES"] == 4 and h["EXPUS"] == 1000.0 and h["STAGEPOS"] == 5.0
    assert json.loads((tmp_path / "dark.json").read_text())["exposure_us"] == 1000.0
    assert darks.matches(d, 1005.0) and not darks.matches(d, 1100.0)


def test_dark_keeps_closed_if_found_closed():
    sh = KSC101("x", transport=FakeKinesis(state=0))
    darks.acquire_dark(darks.frame_waiter(Frames(sh).get), sh, n=2, settle_s=0)
    assert not sh.is_open()


def test_dark_restores_on_error_and_exposure_change():
    sh = KSC101("x", transport=FakeKinesis(state=1))
    exp = iter([1000.0, 2000.0])
    with pytest.raises(RuntimeError, match="exposure changed"):
        darks.acquire_dark(darks.frame_waiter(Frames(sh).get), sh, n=2, settle_s=0, exposure=lambda: next(exp))
    assert sh.is_open()

    def boom():
        raise TimeoutError("no frame")
    with pytest.raises(TimeoutError):
        darks.acquire_dark(boom, sh, n=2, settle_s=0)
    assert sh.is_open()
