"""Hold the SHS flat of 6 Nov on the DM (scripts/dm_hold.py) until its STOP file is created (log 20261111 §1)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.exit(subprocess.call([sys.executable, str(ROOT / "scripts" / "dm_hold.py"), str(ROOT / "bench" / "flat_shs_20261106.fits"),
                          "--note", "SHS flat held for SHS raw frames / pupil frames"], cwd=str(ROOT)))
