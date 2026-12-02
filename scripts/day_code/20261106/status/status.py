"""Bench status at the start of 6 Nov 2026: shutter, SHSWorks vs golden, one evaluation (spot level, spots)."""
import sys, yaml
from pathlib import Path
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab import shs_golden as sg
from relay_align.lab.shs_robust import ShsLink, PF, DialogWatch, noll_nm
from relay_align.lab.ksc101 import KSC101
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
sh = KSC101(cfg["devices"]["shutter"]["serial"]); sh.open(); print("shutter open:", sh.is_open()); sh.close()
g = sg.load(); s = ShsLink(timeout_s=60); s.connect(); s.use_items(list(PF))
with DialogWatch():
    print("check:", sg.check(s, g)); print("cam:", s.cam())
    sg.take_dark(s, cfg["devices"]["shutter"]["serial"]); s.grab()
    for i in range(4):
        s.grab(); ev = s.evaluate()
        it = ev["items"]
        print(ev["code"], "maxgray %.3f" % (it.get("max_gray", float("nan")) / 4095), "nspots", it.get("n_spots"),
              "nz", len(ev["zern_um"]), {k: round(v, 1) for k, v in noll_nm(ev["zern_um"]).items()} if ev["code"] == 1 else ev["msg"][:80])
s.close()
