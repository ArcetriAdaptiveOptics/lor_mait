"""SHSWorks link probe (6 Nov 2026): connect, read the camera settings, close. Short timeout."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from relay_align.lab.shs_robust import ShsLink
s = ShsLink(timeout_s=20); s.connect(); print(s.cam()); s.close()
