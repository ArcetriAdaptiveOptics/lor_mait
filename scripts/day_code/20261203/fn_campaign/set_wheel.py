"""3 Dec 2026, run B: move the FW102C filter wheel to the position given and read it back (exit 1 if wrong).
usage: python set_wheel.py N"""
import sys, time
from pathlib import Path
import yaml
from relay_align.lab.fw102c import FW102C
ROOT = Path(__file__).resolve().parents[3]
w = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text(encoding="utf-8"))["devices"]["filter_wheel"]
n = int(sys.argv[1]); f = FW102C(w["ftdi_serial"], w["positions"]); print(f.open())
try:
    g = f.move(n); time.sleep(0.5); print("wheel at", g)
finally:
    f.close()
sys.exit(0 if g == n else 1)
