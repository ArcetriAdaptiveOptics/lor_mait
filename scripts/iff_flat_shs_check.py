"""Moved to las/scripts/iff_flat_shs_check.py on 4 Dec 2026 (relay_align -> lor_mait). This forwarder keeps
`python scripts/iff_flat_shs_check.py ...`, `python -m scripts.iff_flat_shs_check` and `import scripts.iff_flat_shs_check` working."""
import importlib.util
import runpy
import sys
from pathlib import Path

_TARGET = Path(__file__).resolve().parents[1] / "las/scripts/iff_flat_shs_check.py"
if __name__ == "__main__":
    sys.argv[0] = str(_TARGET)
    runpy.run_path(str(_TARGET), run_name="__main__")
else:
    _spec = importlib.util.spec_from_file_location(__name__, _TARGET)
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[__name__] = _mod
    _spec.loader.exec_module(_mod)
