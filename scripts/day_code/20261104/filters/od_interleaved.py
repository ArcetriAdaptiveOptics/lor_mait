"""FW102C ODs at 632.8 nm with the Alvium, robust to the HeNe flux fluctuations (4.6 % rms in 40 s, stability_pos2.out).

Adjacent positions are compared in interleaved blocks A B A B ... A (NREP B blocks, NB frames per block), each at its
own exposure (from od.json, peak ~0.5): ratio_i = rate(B_i) / mean(rate(A_i), rate(A_i+1)). dOD = -log10(mean ratio),
error = std of the ratios / sqrt(NREP) propagated to dex. OD_k = sum of the dOD from position 1 (empty).
Linearity check, same scheme: position 4 at E and E/4 interleaved (ratio of rates must be 1).
rate = (frame - dark at that exposure) summed in R = 150 px around the fixed centroid, minus the annulus median,
divided by the exposure. Darks: 5 frames per exposure, shutter closed, at the start.
Outputs: od_interleaved.json, od_interleaved.out. Wheel and shutter restored."""
import json, sys, time
from pathlib import Path
import numpy as np, yaml
OUT = Path(__file__).resolve().parent; ROOT = OUT.parents[2]; sys.path.insert(0, str(ROOT))
from relay_align.lab.devices import VimbaCamera
from relay_align.lab.fw102c import FW102C
from relay_align.lab.ksc101 import KSC101
NB, NREP, R = 4, 4, 150
cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
od0 = json.loads((OUT / "od.json").read_text())["positions"]
EXP = {int(k): v["exposure_us"] for k, v in od0.items()}
cx, cy = np.mean([v["centroid_px"] for v in od0.values()], axis=0)
log = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)
wc = cfg["devices"]["filter_wheel"]
wheel, sh, cam = FW102C(wc["ftdi_serial"]), KSC101(cfg["devices"]["shutter"]["serial"]), VimbaCamera(cfg["devices"]["cam1"])
wheel.open(); sh.open(); cam.open(); pos0, sh0 = wheel.position(), sh.is_open()
yy, xx = np.ogrid[:4512, :4512]; rr = np.hypot(yy - cy, xx - cx); DISK, ANN = rr < R, (rr >= R) & (rr < 1.4 * R)
darks = {}
def grab_mean(e, n):
    cam.set_exposure_us(e); cam.grab()
    return np.mean([cam.grab() for _ in range(n)], 0)
def block(pos, e):
    if wheel.position() != pos:
        wheel.move(pos); time.sleep(0.3)
    d = grab_mean(e, NB) - darks[e]
    return (d[DISK].sum() - np.median(d[ANN]) * DISK.sum()) / e
def interleave(a, b):
    """a, b = (pos, exposure). Returns ratios rate(b)/rate(a) from A B A ... A."""
    A = [block(*a)]; B = []
    for _ in range(NREP):
        B.append(block(*b)); A.append(block(*a))
    A, B = np.array(A), np.array(B)
    return B / (0.5 * (A[:-1] + A[1:])), A, B
res = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "nb": NB, "nrep": NREP, "R_px": R, "centroid": [cx, cy], "exposure_us": EXP}
try:
    sh.shutter_close(0.5)
    for e in sorted(set(EXP.values()) | {EXP[4] / 4}):
        darks[e] = grab_mean(e, 5)
    sh.shutter_open(0.5)
    p(f"darks at {len(darks)} exposures; centroid ({cx:.0f}, {cy:.0f}); NB {NB}, NREP {NREP}")
    q, A, B = interleave((4, EXP[4]), (4, EXP[4] / 4))
    res["linearity_pos4"] = {"ratios": q.tolist(), "mean": float(q.mean()), "sem": float(q.std(ddof=1) / np.sqrt(len(q)))}
    p(f"linearity pos 4 (E/4 vs E): ratio {q.mean():.4f} +- {q.std(ddof=1) / np.sqrt(len(q)):.4f}  (each: {np.round(q, 3).tolist()})")
    od, var, steps = {1: 0.0}, {1: 0.0}, {}
    for k in range(2, 7):
        q, A, B = interleave((k - 1, EXP[k - 1]), (k, EXP[k]))
        m, s = q.mean(), q.std(ddof=1) / np.sqrt(len(q))
        dod, ddod = -np.log10(m), s / m / np.log(10)
        od[k] = od[k - 1] + dod; var[k] = var[k - 1] + ddod ** 2
        steps[k] = {"ratios": q.tolist(), "dOD": dod, "err": ddod, "A_rates": A.tolist(), "B_rates": B.tolist()}
        p(f"{k - 1} -> {k}: ratio {m:.5g} +- {s:.2g}  dOD {dod:.3f} +- {ddod:.3f}   OD{k} = {od[k]:.3f} +- {np.sqrt(var[k]):.3f}"
          f"   (A scatter {A.std(ddof=1) / A.mean() * 100:.1f} %)")
    res["steps"] = steps; res["od"] = od; res["od_err"] = {k: float(np.sqrt(v)) for k, v in var.items()}
finally:
    wheel.move(pos0); sh.shutter_open(0.3) if sh0 else sh.shutter_close(0.3)
    p(f"restored wheel {wheel.position()}, shutter {'open' if sh.is_open() else 'closed'}")
    cam.close(); wheel.close(); sh.close()
    (OUT / "od_interleaved.json").write_text(json.dumps(res, indent=1, default=float))
    (OUT / "od_interleaved.out").write_text("\n".join(log) + "\n")
