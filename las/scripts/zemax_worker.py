# -*- coding: utf-8 -*-
"""Persistent OpticStudio worker: ONE licence connection for a whole session.

Drop a python file in <jobs>/ ; the worker exec()s it with `oss`, `zp` and a
persistent `ctx` dict in scope, writes stdout/stderr to <name>.out and renames
the job to <name>.done. Create <jobs>/STOP to disconnect and quit.

usage: python scripts/zemax_worker.py <jobs_dir>
"""

import contextlib
import io
import sys
import time
import traceback
from pathlib import Path

import zospy as zp


def main(jobs: Path) -> None:
    jobs.mkdir(parents=True, exist_ok=True)
    zos = zp.ZOS()
    oss = zos.connect("standalone")        # the only licence request
    (jobs / "READY").write_text(time.strftime("%H:%M:%S"))
    ctx: dict = {}
    try:
        while not (jobs / "STOP").exists():
            pending = sorted(p for p in jobs.glob("*.py"))
            if not pending:
                time.sleep(1.0)
                continue
            job = pending[0]
            buf = io.StringIO()
            t0 = time.time()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                try:
                    code = compile(job.read_text(encoding="utf-8"), str(job), "exec")
                    exec(code, {"oss": oss, "zp": zp, "ctx": ctx, "__name__": "__job__"})
                    status = "OK"
                except Exception:
                    traceback.print_exc()
                    status = "ERROR"
            buf.write(f"\n[{status}] {time.time() - t0:.1f} s\n")
            job.with_suffix(".out").write_text(buf.getvalue(), encoding="utf-8")
            job.rename(job.with_suffix(".done"))
    finally:
        zos.disconnect()
        (jobs / "READY").unlink(missing_ok=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
