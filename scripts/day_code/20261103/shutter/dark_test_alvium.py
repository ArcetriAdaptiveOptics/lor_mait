"""End-to-end check of relay_align.lab.darks on the bench (Alvium, KSC101): the same calls as the viewers' Dark button,
with cam.grab() as frame source. Writes a run folder data/20261103/<stamp>_cam1_dark/ and prints the check:
dark mean vs a frame with the shutter open (same exposure); shutter state restored."""
from pathlib import Path
import numpy as np, yaml
from relay_align.lab import darks
from relay_align.lab.devices import VimbaCamera

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
sc = cfg["devices"]["shutter"]
cam = VimbaCamera(cfg["devices"]["cam1"])
try:
    print(cam.open())
    with darks.ShutterSession(sc["serial"]) as sh:
        lit = np.asarray(cam.grab(), float)
        d = darks.acquire_dark(lambda: np.asarray(cam.grab(), np.float32), sh, sc["n_dark"], sc["settle_s"],
                               exposure=cam.get_exposure_us)
        after = sh.is_open()
    out = darks.run_dir(ROOT / cfg["session"]["log_dir"], "cam1_dark")
    p = darks.save_dark(out, d, str(cfg["devices"]["cam1"]["camera_id"]), f"KSC101 {sc['serial']}")
    m = d["mean"]
    print(f"exposure {d['exposure_us']:.0f} us, N {d['n']}; dark mean {m.mean():.3f} ADU, p99.99 {np.percentile(m, 99.99):.1f}, "
          f"max {m.max():.0f} at {np.unravel_index(m.argmax(), m.shape)}")
    print(f"lit frame: mean {lit.mean():.3f}, max {lit.max():.0f};  frame means in the dark: "
          f"{[round(f['mean'], 3) for f in d['frames']]}")
    print("shutter open after the dark:", after, "->", p)
finally:
    cam.close()
