"""Frozen SHS configuration ("golden"): load it at the start of a session, verify it, measure with quality gating.

Files (lab/shs_golden/, versioned in git):
    golden.yaml   the master: frozen .par parameters, read-only factory values to verify, camera settings, gates
    golden.par    generated from golden.yaml (`write-par`), imported into SHSWorks with MID 06; its sha256 goes into
                  every result
Why each value: log 20261105 and reports/shs_repeatability/shs_repeatability.md. Rules: no Auto / Dynamic
parameter, every write read back, the camera gain through GenICam (the SHSWorks GAI token is not applied).

Command line (from the repo root, relay_align_lab env, SHSWorks running with TCP/IP on, Messages off):
    python -m relay_align.lab.shs_golden write-par        regenerate golden.par from golden.yaml
    python -m relay_align.lab.shs_golden check            compare SHSWorks + camera with golden.yaml (no write)
    python -m relay_align.lab.shs_golden apply            import golden.par, set the camera, verify
    python -m relay_align.lab.shs_golden tune             exposure so that the max grey of spots is ~78 % FS (logged)
    python -m relay_align.lab.shs_golden measure N [tag]  dark (shutter) + N gated frames -> run folder in data/
    --source HeNe|SLS201|diode                            per-source exposure and spot-count gate (golden.yaml `sources`)
Workflow: apply [--source S], tune, measure N tag [--source S]; measure accepts a tuned exposure (the spot level is
gated frame by frame instead).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import yaml

from relay_align.lab.shs_robust import PF, DialogWatch, ShsLink, noll_nm

ROOT = Path(__file__).resolve().parents[2]
GDIR = ROOT / "lab" / "shs_golden"
GOLDEN = GDIR / "golden.yaml"
PAR = GDIR / "golden.par"


def load(path: Path = GOLDEN, source: str | None = None) -> dict:
    """golden.yaml as a dict; with `source` the per-source overrides (exposure, spot-count gate) are applied and
    g['source'] is set (A-29)."""
    g = yaml.safe_load(Path(path).read_text())
    g["source"] = source
    if source:
        src = g.get("sources", {})
        if source not in src:
            raise KeyError(f"source {source!r} not in golden.yaml sources {sorted(src)}")
        o = src[source]
        if "exposure_us" in o:
            g["camera"]["exposure_us"] = o["exposure_us"]
        for k in ("n_spots", "n_spots_tol", "max_gray_frac", "zfit_diam_mm", "rec_rms_err_max_um"):
            if k in o:
                g["gates"][k] = o[k]
    return g


def _fmt(v) -> str:
    return f"{v:.14f}" if isinstance(v, float) else str(v)


def write_par(g: dict | None = None, path: Path = PAR) -> str:
    """golden.par: partial SHSWorks parameter file (manual 3.4.1: only the listed parameters are set)."""
    g = g or load()
    lines = [f"SHSWorks Version {g['shsworks_version_par']}", "English numeric format", "SHS_PAR start", ""]
    lines += [f"[{k}]{_fmt(v)}" for k, v in g["par"].items()]
    lines += ["SHS_PAR end", ""]
    txt = "\r\n".join(lines)
    Path(path).write_bytes(txt.encode("cp1252"))
    return sha256(path)


def sha256(path: Path = PAR) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _same(a, b, rtol=1e-6) -> bool:
    if isinstance(b, (int, float)) and isinstance(a, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=rtol, abs_tol=1e-9)
    return str(a) == str(b)


def check(s: ShsLink, g: dict) -> list[str]:
    """Differences between SHSWorks / camera and golden.yaml; empty list = OK."""
    bad = []
    ver = s.version()
    if not ver.startswith(g["shsworks_version"]):
        bad.append(f"SHSWorks version {ver}, golden {g['shsworks_version']}")
    st = s.state()
    if st != "Ready":
        bad.append(f"SHSWorks state {st!r} (must be Ready: close live / workspace mode)")
    for sect in ("par", "factory"):
        for k, v in g[sect].items():
            got = s.par(k)
            if not _same(got, v):
                bad.append(f"{sect} {k}: SHSWorks {got}, golden {v}")
    c, cam = s.cam(), g["camera"]
    gain = float(s.genicam("Gain"))
    if not _same(gain, cam["gain"], 1e-3):
        bad.append(f"camera gain (GenICam) {gain}, golden {cam['gain']}")
    for tok, key in (("AVE", "ave"), ("ASH", "ash"), ("TRI", "tri")):
        if not _same(c[tok], cam[key]):
            bad.append(f"camera {tok} {c[tok]}, golden {cam[key]}")
    if not _same(c["SHU"], cam["exposure_us"], 0.02):
        bad.append(f"camera SHU {c['SHU']} us, golden {cam['exposure_us']} (allowed after a documented re-tune)")
    if not s.get_shs_freerun_state():
        bad.append("'Keep SHS in freerun' is off (thermal equilibrium of the camera)")
    return bad


def apply(s: ShsLink, g: dict, exposure_us: float | None = None) -> list[str]:
    """Import golden.par, set the camera, return the remaining differences (must be empty)."""
    h = write_par(g)
    s.import_par(str(PAR))
    for k, v in g["par"].items():                           # MID 06 + read back each value
        if not _same(s.par(k), v):
            s.set_par_checked(k, v)
    cam = g["camera"]
    s.set_cam("ASH", cam["ash"]); s.set_cam("AVE", cam["ave"])
    s.set_cam("GAI", cam["gain"]); s.set_cam("SHU", exposure_us or cam["exposure_us"])
    s.grab()                                                # camera settings take effect at the next grab
    bad = [b for b in check(s, g) if not (exposure_us and b.startswith("camera SHU"))]
    print(f"golden.par sha256 {h[:16]}... imported; differences left: {len(bad)}")
    return bad


def tune(s: ShsLink, g: dict, target_frac: float = 0.78, n: int = 4, iters: int = 4) -> float:
    """Session-start exposure tune: median 'max grey of spots' of n frames brought to target_frac of full scale by
    scaling the exposure (the source flux drifts by 10-15 % over hours, log 20261105 §12; the result depends on
    threshold / spot signal, so the spot level must be the same in every session). Returns the exposure [us]."""
    s.use_items(list(PF))
    shu = float(s.cam()["SHU"]); prev = None                  # (exposure, level) of the previous step
    for _ in range(iters):
        s.grab()
        mg = []
        for _ in range(n):
            s.grab(); ev = s.evaluate()
            if ev["code"] == 1:
                mg.append(ev["items"]["max_gray"])
        frac = float(np.median(mg)) / g["full_scale"] if mg else float("nan")
        print(f"tune: SHU {shu:.0f} us -> median max grey {frac:.3f} FS (target {target_frac})")
        if mg and abs(frac - target_frac) < 0.03:
            return shu
        # 18 Nov 2026 (log 20261118 §2, §8): the level read is dark-subtracted, so saturated spots read below full
        # scale when the dark is large, and a failed evaluation can mean too bright or too dark. In both doubtful cases
        # the raw frame decides: raw maximum >= 0.97 of full scale = saturated.
        # stalled: the exposure went up by r but the level by less than half of that (saturation or dark)
        stalled = bool(mg and prev is not None and shu > 1.05 * prev[0]
                       and frac / prev[1] - 1 < 0.5 * (shu / prev[0] - 1))
        if not mg or stalled:
            sat = _raw_saturated(s, g)
            print(f"tune: {'no valid evaluation' if not mg else 'level not following the exposure'}; raw frame "
                  f"{'saturated' if sat else 'not saturated'}")
            prev = (shu, frac) if mg else None
            shu *= 0.5 if sat else (2.0 if not mg else target_frac / frac)
        elif frac >= 0.97:
            prev = (shu, frac); shu *= 0.7
        else:
            prev = (shu, frac); shu *= target_frac / frac
        s.set_cam("SHU", round(shu))
    print(f"tune: NOT CONVERGED after {iters} steps, exposure left at {shu:.0f} us: check the frames before measuring")
    return shu


def _raw_saturated(s: ShsLink, g: dict) -> bool:
    """True if the raw (not dark-subtracted) SHS frame reaches 0.97 of full scale."""
    import tempfile
    from relay_align.lab.shs_robust import read_frame
    p = Path(tempfile.gettempdir()) / "shs_tune_raw.big"
    s.grab_save(p)
    return float(read_frame(p).max()) >= 0.97 * g["full_scale"]


def gate(ev: dict, g: dict) -> list[str]:
    """Reasons to reject one evaluation (empty = valid)."""
    q, it, why = g["gates"], ev.get("items", {}), []
    if ev["code"] != 1:
        return [f"code {ev['code']}: {ev['msg'][:60]}"]
    if it.get("n_spots") is None or abs(it["n_spots"] - q["n_spots"]) > q.get("n_spots_tol", 0):
        why.append(f"n_spots {it.get('n_spots')} (golden {q['n_spots']})")
    if it.get("zfit_diam_mm") is None or abs(it["zfit_diam_mm"] - q["zfit_diam_mm"]) > 1e-3:
        why.append(f"Zernike fit diameter {it.get('zfit_diam_mm')} (golden {q['zfit_diam_mm']})")
    lo, hi = q["max_gray_frac"]
    mg = it.get("max_gray", float("nan")) / g["full_scale"]
    if not lo <= mg <= hi:
        why.append(f"max grey {mg:.2f} FS outside {lo}-{hi}")
    if it.get("rec_rms_err", 0) > q["rec_rms_err_max_um"]:
        why.append(f"rec. RMS error {it['rec_rms_err']} um")
    return why


def take_dark(s: ShsLink, shutter_serial: str, settle_s: float = 0.5) -> None:
    """Dark into field 34 (shutter closed), same camera settings; SHSWorks subtracts it if nRECRefType has bit 8."""
    from relay_align.lab.ksc101 import KSC101
    sh = KSC101(shutter_serial); sh.open(); was = sh.is_open()
    try:
        with sh.closed(settle_s):
            s.grab()                                        # drop one
            s.grab(field=34)
    finally:
        if was and not sh.is_open():
            sh.shutter_open()
        sh.close()


def measure(n: int, tag: str = "golden", save_raw: bool = True, source: str | None = None) -> Path:
    cfg = yaml.safe_load((ROOT / "lab" / "lab_config.yaml").read_text())
    g = load(source=source)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / cfg["session"]["log_dir"] / stamp[:8] / f"{stamp}_shs_{tag}"
    out.mkdir(parents=True, exist_ok=True)
    s = ShsLink(timeout_s=120); s.connect(); s.use_items(list(PF))
    rows, log = [], []
    def p(*a):
        t = " ".join(str(x) for x in a); print(t, flush=True); log.append(t)
    with DialogWatch() as dw:
        bad = [b for b in check(s, g) if not b.startswith("camera SHU")]   # a tuned exposure is allowed (logged)
        if bad:
            raise RuntimeError("SHSWorks / camera differ from golden.yaml (run 'apply'):\n  " + "\n  ".join(bad))
        h = sha256()
        p(f"golden ok, source {source}, par sha256 {h}, camera {s.cam()}")
        take_dark(s, cfg["devices"]["shutter"]["serial"])
        if save_raw:
            s.save_field(out / "dark.big", 34)
        s.grab()
        for i in range(n):
            f = out / f"frame_{i:03d}.big"
            if save_raw:
                s.grab_save(f)
            else:
                s.grab()
            ev = s.evaluate()
            why = gate(ev, g)
            z = noll_nm(ev["zern_um"]) if ev["code"] == 1 else {}
            rows.append({"i": i, "t": ev["t"], "code": ev["code"], "valid": not why, "why": why, "items": ev["items"],
                         "zern_um": ev["zern_um"], "noll_nm": z, "TEM": s.temperature(),
                         "file": f.name if save_raw else None})
            p(f"{i:3d} {'ok ' if not why else 'REJ'} " + " ".join(f"{k} {v:7.1f}" for k, v in z.items())
              + ("" if not why else "  <- " + "; ".join(why)))
        dialogs = dw.closed
    s.close()
    ok = [r for r in rows if r["valid"]]
    summ = {"n": n, "valid": len(ok), "par_sha256": h, "golden": str(GOLDEN), "source": source, "gates": g["gates"],
            "dialogs": dialogs}
    if ok:
        Z = {k: np.array([r["noll_nm"][k] for r in ok]) for k in ok[0]["noll_nm"]}
        summ.update(mean={k: float(v.mean()) for k, v in Z.items()},
                    sd={k: float(v.std(ddof=1)) if len(v) > 1 else None for k, v in Z.items()},
                    sem={k: float(v.std(ddof=1) / len(v) ** 0.5) if len(v) > 1 else None for k, v in Z.items()})
        p("valid", len(ok), "/", n, "| mean", {k: round(v, 1) for k, v in summ["mean"].items()})
        p("sd", {k: round(v, 1) for k, v in summ["sd"].items() if v is not None})
    (out / "result.json").write_text(json.dumps({"summary": summ, "rows": rows}, indent=1, default=str))
    (out / "run.log").write_text("\n".join(log) + "\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Frozen SHS configuration")
    ap.add_argument("cmd", choices=["write-par", "check", "apply", "tune", "measure"])
    ap.add_argument("n", nargs="?", type=int, default=10)
    ap.add_argument("tag", nargs="?", default="golden")
    ap.add_argument("--exposure-us", type=float, help="apply: documented exposure re-tune (logged)")
    ap.add_argument("--source", help="per-source overrides of golden.yaml (HeNe, SLS201, diode): exposure, spot gate")
    a = ap.parse_args()
    if a.cmd == "write-par":
        print(PAR, write_par()); return
    if a.cmd == "measure":
        print("->", measure(a.n, a.tag, source=a.source)); return
    g = load(source=a.source)
    s = ShsLink(timeout_s=120); s.connect()
    with DialogWatch():
        if a.cmd == "tune":
            shu = tune(s, g)
            bad = [b for b in check(s, g) if not b.startswith("camera SHU")]
            print(f"exposure set to {shu:.0f} us (golden {g['camera']['exposure_us']:.0f}); note it in the day log")
        else:
            bad = check(s, g) if a.cmd == "check" else apply(s, g, a.exposure_us or (g["camera"]["exposure_us"] if a.source else None))
    s.close()
    print("OK: SHSWorks matches golden.yaml" if not bad else "DIFFERENCES:\n  " + "\n  ".join(bad))
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
