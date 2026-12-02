"""Dark raw SHS frames (field 33) with the source off, same SHSWorks settings (integration time untouched).
Saves shs_dark_<time>/field33_<k>.npy. Read only."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import yaml

D = Path(__file__).resolve().parent
ROOT = D.parents[1]
sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import ShsWorksSensor               # noqa: E402
from relay_align.lab.vendor.read_write_big_bix import read_bix   # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())["devices"]["shs"]
out = D / f"shs_dark_{dt.datetime.now().strftime('%H%M%S')}"; out.mkdir(exist_ok=True)
tmp = Path(cfg.get("temp_dir", "C:/Users/Public/relay_align_tmp")); tmp.mkdir(parents=True, exist_ok=True)
s = ShsWorksSensor(cfg); s.open()
try:
    for k in range(N):
        try:
            s.zernikes_nm()                                  # grab (the evaluation may fail without light)
        except Exception as e:                               # noqa: BLE001
            print("grab", k, "evaluation:", type(e).__name__, str(e)[:80])
        s._c.select_field(33); s._c.save_file(str(tmp / "raw33.bix"), "ORG")
        raw, *_ = read_bix(str(tmp / "raw33.bix"))
        img = np.ma.filled(raw.astype(float), 0); np.save(out / f"field33_{k}.npy", img.astype(np.float32))
        print(k, "median %.1f p99 %.1f p99.9 %.1f max %.0f" % (np.median(img), *np.percentile(img, [99, 99.9]), img.max()))
finally:
    s.close()
print("saved", out)
