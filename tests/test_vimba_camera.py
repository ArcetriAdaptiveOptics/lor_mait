"""VimbaCamera.grab drops incomplete frames (log 20261106 §14); no camera needed (fake frames)."""
import numpy as np
import pytest

from relay_align.lab.devices import VimbaCamera

try:
    from vmbpy import FrameStatus
except ImportError:
    try:
        from vimba import FrameStatus
    except ImportError:
        FrameStatus = None

pytestmark = pytest.mark.skipif(FrameStatus is None, reason="no Vimba Python API installed")


class FakeFrame:
    def __init__(self, status, value):
        self.status, self.value = status, value

    def get_status(self):
        return self.status

    def as_numpy_ndarray(self):
        return np.full((4, 4, 1), self.value, dtype=np.uint16)


class FakeCam:
    def __init__(self, frames):
        self.frames = list(frames)

    def get_frame(self, timeout_ms=0):
        return self.frames.pop(0)


def _cam(frames):
    c = VimbaCamera({"camera_id": "fake"})
    c._cam = FakeCam(frames)
    return c


def test_grab_skips_incomplete():
    c = _cam([FakeFrame(FrameStatus.Incomplete, 9999), FakeFrame(FrameStatus.Complete, 7)])
    img = c.grab()
    assert img.shape == (4, 4) and img.max() == 7


def test_grab_raises_when_none_complete():
    c = _cam([FakeFrame(FrameStatus.Incomplete, 1) for _ in range(3)])
    with pytest.raises(RuntimeError):
        c.grab(tries=3)
