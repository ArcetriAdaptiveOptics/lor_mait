"""Raw SHS frames for the pupil quality (6 Nov 2026): shutter dark + N raw frames with the DM held on the Fizeau flat,
frozen SHS configuration (check first). Then run pupil_quality.py on them.
usage: python pupil_grab.py [N]   -> raw_<HHMMSS>/dark.big, light_XX.big
"""
import datetime as dt
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
import yaml   # noqa: E402
from relay_align.lab import shs_golden as sg   # noqa: E402
from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink   # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
d = OUT / f"raw_{dt.datetime.now():%H%M%S}"; d.mkdir()
s = ShsLink(timeout_s=30); s.connect(); s.use_items(list(PF))
with DialogWatch():
    bad = [b for b in sg.check(s, sg.load()) if not b.startswith("camera SHU")]
    if bad:
        raise SystemExit(f"not golden: {bad}")
    print("camera", s.cam())
    sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.save_field(d / "dark.big", 34); s.grab()
    for i in range(N):
        s.grab_save(d / f"light_{i:02d}.big"); ev = s.evaluate()
        print(i, ev["code"], ev["items"].get("max_gray", 0) / 4095, ev["items"].get("n_spots"))
s.close(); print(d)
