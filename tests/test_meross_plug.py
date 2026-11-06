"""Guards of the bench power plug (no cloud, no hardware): 'off' is refused without the exact confirmation and while
a program may hold the DM; the cloud call is never reached in those cases."""
import sys

import pytest

from relay_align.lab import meross_plug as mp


def _run_main(monkeypatch, argv, holders=()):
    called = []
    monkeypatch.setattr(sys, "argv", ["meross_plug", *argv])
    monkeypatch.setattr(mp, "dm_holders", lambda: list(holders))

    async def fake_run(cmd):                   # stands in for the cloud: records that it was reached
        called.append(cmd)
        return 0
    monkeypatch.setattr(mp, "_run", fake_run)
    with pytest.raises(SystemExit) as e:
        mp.main()
    return e.value.code, called


def test_off_needs_confirmation(monkeypatch):
    code, called = _run_main(monkeypatch, ["off"])
    assert "refused" in str(code) and not called


def test_off_wrong_confirmation(monkeypatch):
    code, called = _run_main(monkeypatch, ["off", "--confirm", "spegni"])
    assert "refused" in str(code) and not called


def test_off_refused_while_dm_held(monkeypatch):
    code, called = _run_main(monkeypatch, ["off", "--confirm", mp.CONFIRM], holders=["python scripts/dm_hold.py x"])
    assert "hold the DM" in str(code) and not called


def test_status_reaches_cloud(monkeypatch):
    code, called = _run_main(monkeypatch, ["status"])
    assert code == 0 and called == ["status"]


def test_mss425e_is_forbidden():
    class D:
        def __init__(self, name, type_):
            self.name, self.type = name, type_
    assert mp._forbidden(D("MSS425E", "mss425e"))
    assert mp._forbidden(D("plug 425", "mss210"))
    assert not mp._forbidden(D("MSS210", "mss210"))
