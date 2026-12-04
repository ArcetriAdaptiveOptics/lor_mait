"""Moved to las/scripts/morning_report.py on 4 Dec 2026 (relay_align -> lor_mait). This forwarder keeps
`python scripts/morning_report.py ...`, `python -m scripts.morning_report` and `import scripts.morning_report` working."""
import importlib.util
import runpy
import sys
from pathlib import Path

_TARGET = Path(__file__).resolve().parents[1] / "las/scripts/morning_report.py"
if __name__ == "__main__":
    sys.argv[0] = str(_TARGET)
    runpy.run_path(str(_TARGET), run_name="__main__")
else:
    _spec = importlib.util.spec_from_file_location(__name__, _TARGET)
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[__name__] = _mod
    _spec.loader.exec_module(_mod)
