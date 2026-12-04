"""Bench mains power: Meross MSS210 smart plug, through the Meross cloud (meross_iot).

WARNING (user, 6 Nov 2026): once the bench is switched off, the DM BAX699 cannot be switched on again from here
(it needs the user on site). "off" is therefore guarded: it needs the exact confirmation text, refuses while a
program holds the DM (dm_hold or an analysis script) and is never used "to try".

Credentials: never in the repository (it is public). Since 4 Dec 2026: `MEROSS_EMAIL` / `MEROSS_PASSWORD` in
`%USERPROFILE%\\.lor_mait\\secrets\\meross.env` (folder named by the user variable LOR_MAIT_SECRETS; see
`lor_mait.common.credentials`). Still accepted, in this order: `private/meross_login.md` (git-ignored), the
environment variables of the same names, the secrets file, the plico_io_server configuration. Read at run time,
never printed. Plug: `devices.bench_power` in las/config/lab_config.yaml (name as in the Meross app, cloud region).

usage: python -m lor_mait.las.meross_plug list            (all Meross devices of the account, read only)
       python -m lor_mait.las.meross_plug status          (bench plug: online, on / off)
       python -m lor_mait.las.meross_plug on
       python -m lor_mait.las.meross_plug off --confirm "SPEGNI BANCO"
"""
from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import yaml

from lor_mait.paths import ROOT, las_config
CONFIRM = "SPEGNI BANCO"
API = {"eu": "https://iotx-eu.meross.com", "us": "https://iotx-us.meross.com", "ap": "https://iotx-ap.meross.com"}


def plug_cfg() -> dict:
    cfg = yaml.safe_load((las_config()).read_text())
    return cfg["devices"].get("bench_power", {})


PLICO_CONF = (Path(os.environ.get("LOCALAPPDATA", "")) / "INAF Arcetri Adaptive Optics"
              / "inaf.arcetri.ao.plico_io_server" / "plico_io_server.conf")


def _creds() -> tuple[str, str]:
    """private/meross_login.md, else MEROSS_EMAIL / MEROSS_PASSWORD (environment, then the secrets folder), else the
    Meross section of the local plico_io_server configuration (outside this repository). Never printed."""
    login = ROOT / "private" / "meross_login.md"            # git-ignored; lines "username: ..." / "password: ..."
    if login.exists():
        kv = {}
        for ln in login.read_text(encoding="utf-8").splitlines():
            k, _, v = ln.partition(":")
            kv[k.strip().lower()] = v.strip()
        if kv.get("username") and kv.get("password"):
            return kv["username"], kv["password"]
    from lor_mait.common.credentials import get      # environment first, then ~/.lor_mait/secrets/*.env
    e, p = get("MEROSS_EMAIL"), get("MEROSS_PASSWORD")
    if e and p:
        return e, p
    if PLICO_CONF.exists():
        import configparser
        cp = configparser.ConfigParser(); cp.read(PLICO_CONF)
        for s in cp.sections():
            if cp[s].get("model", "").lower() == "meross" and cp[s].get("email") and cp[s].get("password"):
                return cp[s]["email"], cp[s]["password"]
    from lor_mait.common.credentials import secrets_dir
    raise SystemExit("Meross credentials not found: fill MEROSS_EMAIL / MEROSS_PASSWORD in "
                     f"{secrets_dir() / 'meross.env'} (or set the environment variables of the same names)")


def dm_holders() -> list[str]:
    """Python processes that may hold the DM (dm_hold, dm_diff, flatten / analysis scripts)."""
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | "
                              "ForEach-Object { $_.CommandLine }"], capture_output=True, text=True, timeout=20).stdout
    except Exception as e:                                   # cannot check -> treat as busy
        return [f"process check failed: {e!r}"]
    keys = ("dm_hold", "dm_diff", "flatten", "dm_flat", "kl_", "run_alignment")
    return [ln.strip() for ln in out.splitlines() if any(k in ln for k in keys) and "meross_plug" not in ln]


FORBIDDEN_TYPES = ("mss425",)        # the MSS425E of the same account is never touched (CLAUDE.md rule 10, user 6 Nov)


def _forbidden(d) -> bool:
    return str(getattr(d, "type", "")).lower().startswith(FORBIDDEN_TYPES) or "425" in str(getattr(d, "name", ""))


async def _run(cmd: str) -> int:
    from meross_iot.http_api import MerossHttpClient
    from meross_iot.manager import MerossManager
    pc = plug_cfg(); email, pwd = _creds()
    http = await MerossHttpClient.async_from_user_password(api_base_url=API[pc.get("region", "eu")],
                                                          email=email, password=pwd)
    manager = MerossManager(http_client=http)
    try:
        await manager.async_init()
        await manager.async_device_discovery()
        devs = manager.find_devices()
        if cmd == "list":
            for d in devs:
                if _forbidden(d):                       # rule 10: not even a status query to the MSS425E
                    print(f"{d.name!r}  type {d.type}  online {d.online_status.name}  (never touched, rule 10)")
                    continue
                await d.async_update()
                on = d.is_on() if hasattr(d, "is_on") else "?"
                print(f"{d.name!r}  type {d.type}  online {d.online_status.name}  on {on}  uuid {d.uuid}")
            return 0
        name = pc.get("name")
        sel = [d for d in devs if not _forbidden(d) and d.type.lower().startswith("mss210")
               and (d.name == name if name else True)]
        if len(sel) != 1:
            raise SystemExit(f"bench plug not identified: {len(sel)} matches for name {name!r} "
                             f"(devices: {[d.name for d in devs]}); set devices.bench_power.name")
        d = sel[0]; await d.async_update()
        print(f"bench plug {d.name!r} ({d.type}): online {d.online_status.name}, {'ON' if d.is_on() else 'OFF'}")
        if cmd == "on":
            await d.async_turn_on(channel=0); await d.async_update(); print("now", "ON" if d.is_on() else "OFF")
        elif cmd == "off":
            await d.async_turn_off(channel=0); await d.async_update(); print("now", "ON" if d.is_on() else "OFF")
        return 0
    finally:
        manager.close()
        await http.async_logout()


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("list", "status", "on", "off"))
    ap.add_argument("--confirm", default="")
    a = ap.parse_args()
    if a.cmd == "off":
        if a.confirm != CONFIRM:
            raise SystemExit(f'refused: "off" needs --confirm "{CONFIRM}" (the DM cannot be switched on again remotely)')
        busy = dm_holders()
        if busy:
            raise SystemExit("refused: a program may hold the DM; stop it first:\n  " + "\n  ".join(busy))
    if sys.platform == "win32":                       # aiodns / aiohttp need the selector loop on Windows
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:                                              # institute network: CA in the Windows store, not in certifi
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass
    sys.exit(asyncio.run(_run(a.cmd)))


if __name__ == "__main__":
    main()
