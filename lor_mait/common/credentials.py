"""Logins and passwords of the services the benches use (Meross cloud, ...): never in the repository.

The repository is public (github.com/ArcetriAdaptiveOptics/lor_mait), so credentials live only on the lab PC, in a
folder of the user profile (4 Dec 2026, user request):

    %USERPROFILE%\\.lor_mait\\secrets\\          (the user environment variable LOR_MAIT_SECRETS points here)
        README.txt                             what goes where
        meross.env                             MEROSS_EMAIL=... / MEROSS_PASSWORD=...
        _template.env                          copy it to <service>.env for a new service

Each `*.env` file holds lines `NAME=value` (blank lines and lines starting with # ignored, no quotes needed; a
value may contain "=" and spaces). Files whose name starts with "_" are templates and are not read.

`get(name)` looks, in this order, at: the process environment (a variable set with `setx NAME value` or in the
shell wins, as before), then the `*.env` files of the secrets folder. Values are never printed or logged.

usage: python -m lor_mait.common.credentials           (lists which names are set, never the values)
"""
from __future__ import annotations

import os
from pathlib import Path

ENV_VAR = "LOR_MAIT_SECRETS"


def secrets_dir() -> Path:
    """The secrets folder: $LOR_MAIT_SECRETS, else %USERPROFILE%/.lor_mait/secrets."""
    env = os.environ.get(ENV_VAR)
    return Path(env) if env else Path.home() / ".lor_mait" / "secrets"


def _parse(text: str) -> dict[str, str]:
    out = {}
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or "=" not in ln:
            continue
        k, _, v = ln.partition("=")
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":   # tolerate NAME="value"
            v = v[1:-1]
        if k:
            out[k] = v
    return out


def load(folder: Path | None = None) -> dict[str, str]:
    """All NAME=value pairs of the *.env files of the secrets folder (templates `_*.env` skipped)."""
    folder = secrets_dir() if folder is None else Path(folder)
    out: dict[str, str] = {}
    if folder.is_dir():
        for f in sorted(folder.glob("*.env")):
            if not f.name.startswith("_"):
                out.update(_parse(f.read_text(encoding="utf-8-sig", errors="replace")))
    return out


def get(name: str, default: str | None = None, folder: Path | None = None) -> str | None:
    """The value of `name`: process environment first, then the secrets files; empty values count as unset."""
    v = os.environ.get(name)
    if v:
        return v
    v = load(folder).get(name)
    return v if v else default


def main() -> None:
    d = secrets_dir()
    print(f"secrets folder: {d} ({'found' if d.is_dir() else 'MISSING'}; {ENV_VAR}="
          f"{'set' if os.environ.get(ENV_VAR) else 'not set, default used'})")
    vals = load(d)
    for k in sorted(vals):
        src = "environment" if os.environ.get(k) else "file"
        print(f"  {k}: {'set' if get(k) else 'EMPTY'} ({src})")


if __name__ == "__main__":
    main()
