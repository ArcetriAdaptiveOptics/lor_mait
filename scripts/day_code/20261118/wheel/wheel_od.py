# -*- coding: utf-8 -*-
"""Filter wheel OD check on the GC1350 (18 Nov 2026, log 20261118 §12).

GC1350 at a fixed stage position far from focus (default 30 mm: wide beam, no hot spot), HeNe. Order of wheel
positions 1, 2, 3, 4, 5, 6, 1 (the repeated 1 measures the source drift). Per position: exposure for a 0.4-0.8 peak,
N frames, shutter dark at the same exposure, flux = sum of (mean - dark) over the pixels above 2 % of the peak,
divided by the exposure (counts per us). OD_k = -log10(flux_k / flux_1), flux_1 = mean of the two position-1 readings
(linear drift between them is interpolated in time). Compared with lab_config.yaml devices.filter_wheel.od
(OD at 632.8 nm, +-0.1, log 20261104 §3).
usage: python wheel_od.py [STAGE_MM=30] [N=3]  -> wheel_od.out / .json / .png next to this script
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402

OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.fw102c import FW102C  # noqa: E402
from relay_align.lab.ksc101 import KSC101, default_serial as shutter_serial  # noqa: E402
from relay_align.lab.mts50 import MTS50, default_serial  # noqa: E402

IP = "192.168.34.111"
XS = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0; N = int(sys.argv[2]) if len(sys.argv) > 2 else 3
ORDER = [1, 2, 3, 4, 5, 6, 1]
cfg = yaml.safe_load((ROOT / "lab/lab_config.yaml").read_text()); W = cfg["devices"]["filter_wheel"]; OD = W["od"]


def main():
    from vimba import FrameStatus, Vimba
    stage = MTS50(default_serial()); stage.open()
    if not stage.is_homed():
        stage.home()
    stage.move_to_mm(XS); xr = stage.position_mm(); stage.close()
    sh = KSC101(shutter_serial()); sh.open()
    if not sh.is_open():
        sh.shutter_open(); time.sleep(0.5)
    fw = FW102C(W["ftdi_serial"], W["positions"]); fw.open(); rows = []
    try:
        with Vimba.get_instance() as vmb:
            cam = vmb.get_camera_by_id(IP)
            with cam:
                if hasattr(cam, "GVSPAdjustPacketSize"):
                    cam.GVSPAdjustPacketSize.run()
                    while not cam.GVSPAdjustPacketSize.is_done():
                        time.sleep(0.05)
                cam.set_pixel_format(next(f for f in cam.get_pixel_formats() if str(f) == "Mono12")); full = 4095.0
                for n in ("ExposureAuto", "GainAuto"):
                    if hasattr(cam, n):
                        getattr(cam, n).set("Off")
                ex = cam.ExposureTimeAbs; lo, hi = ex.get_range(); ex.set(float(min(max(ex.get(), lo), 2e5)))

                def grab():
                    for _ in range(6):
                        fr = cam.get_frame(timeout_ms=int(ex.get() / 1000) + 5000)
                        if fr.get_status() == FrameStatus.Complete:
                            return np.squeeze(fr.as_numpy_ndarray()).astype(float)
                    raise RuntimeError("no complete frame in 6 tries")

                for k in ORDER:
                    fw.move(k); time.sleep(1.0); grab()
                    for _ in range(25):
                        img = grab(); pk = np.percentile(img, 99.99) / full; e = ex.get()
                        if img.max() >= full and e > lo * 1.001:
                            ex.set(float(max(lo, e * 0.3))); continue
                        if 0.4 <= pk <= 0.8 or (pk < 0.4 and e >= hi * 0.999) or img.max() >= full:
                            break
                        ex.set(float(np.clip(e * 0.6 / max(pk, 1e-3), lo, min(hi, 5e6))))
                    img = np.mean([grab() for _ in range(N)], axis=0); e = ex.get()
                    sh.shutter_close(0.5); grab(); dark = np.mean([grab() for _ in range(N)], axis=0); sh.shutter_open(0.5)
                    d = img - dark; pkd = d.max(); fl = d[d > 0.02 * pkd].sum() / e
                    rows.append({"wheel": k, "t": time.time(), "exposure_us": e, "peak_FS": float(img.max() / full), "flux_per_us": float(fl)})
                    print(f"{dt.datetime.now():%H:%M:%S} wheel {k}: exposure {e:.0f} us, peak {img.max() / full:.2f} FS, flux {fl:.4g} counts/us", flush=True)
    finally:
        fw.move(1); fw.close(); sh.close()
    t1 = np.array([r["t"] for r in rows if r["wheel"] == 1]); f1 = np.array([r["flux_per_us"] for r in rows if r["wheel"] == 1])
    L = [f"GC1350 at stage {xr:.2f} mm, HeNe, {N} frames per position; position-1 flux change start -> end {100 * (f1[-1] / f1[0] - 1):+.1f} %"]
    res = []
    for r in rows:
        if r["wheel"] == 1:
            continue
        ref = np.interp(r["t"], t1, f1); od = -np.log10(r["flux_per_us"] / ref)
        res.append((r["wheel"], od, OD.get(r["wheel"]))); L.append(f"wheel {r['wheel']}: OD measured {od:.2f}, config {OD.get(r['wheel'])}, difference {od - OD.get(r['wheel']):+.2f}")
    print("\n".join(L)); (OUT / "wheel_od.out").write_text("\n".join(L) + "\n", encoding="utf-8")
    json.dump({"stage_mm": xr, "rows": rows, "od": res}, open(OUT / "wheel_od.json", "w"), indent=1)
    fig, ax = plt.subplots(figsize=(6.5, 4.5)); k = [x[0] for x in res]
    ax.plot(k, [x[2] for x in res], "s", ms=10, mfc="none", color="#1f6fb5", label="lab_config.yaml (4 Nov 2026, +-0.1)")
    ax.plot(k, [x[1] for x in res], "o", color="#d62728", label="measured 18 Nov 2026 on the GC1350, HeNe")
    for kk, m, c in res:
        ax.annotate(f"{m - c:+.2f}", (kk, m), textcoords="offset points", xytext=(8, -4), fontsize=8)
    ax.set_xlabel("filter wheel position"); ax.set_ylabel("optical density at 632.8 nm"); ax.grid(alpha=.3); ax.legend(fontsize=8)
    ax.set_title(f"Filter wheel FW102C: optical density, 18 Nov 2026, HeNe, GC1350 at stage {xr:.0f} mm\n(labels = measured - config)", fontsize=9)
    fig.tight_layout(); fig.savefig(OUT / "wheel_od.png", dpi=100)


if __name__ == "__main__":
    main()
