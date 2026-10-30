# -*- coding: utf-8 -*-
"""Guided procedure engine.

Each step type is a generator that yields `Prompt`s: the GUI shows the prompt,
the student acts and presses the button, the generator measures and yields the
next prompt. The last prompt of a step has `done=True` (goal reached), which
unlocks the Next button. Hardware or simulator: same code (see devices.py).
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator

import numpy as np

from relay_align.lab import analysis as an
from relay_align.sensitivity import solve

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"


@dataclass
class Prompt:
    text: str                                   # what to do now (simple HTML)
    button: str = "Measure"                     # label of the action button
    done: bool = False                          # goal reached: Next unlocks
    table: list = field(default_factory=list)   # rows (name, value, goal, ok)
    image: np.ndarray | None = None
    image_kind: str = ""                        # "camera" | "shs"
    sim: Callable[[], None] | None = None       # what "Do it for me" does in simulation
    warning: str = ""
    marker: tuple | None = None                 # camera target: (x_um, y_um, label, tol_um)


# ====================================================================== lab
class Lab:
    """Instruments + model + memory of the session (references, calibrations, log)."""

    def __init__(self, cfg: dict, root: Path, lm, devices: dict, bench=None):
        self.cfg, self.root, self.lm, self.dev, self.bench = cfg, root, lm, devices, bench
        self.hole_ref = None                   # hole centre on camera 1 (um)
        self.refs: dict = {}                   # lo_spot, lo_focus
        self.calib: dict = {}                  # knob -> {target: change per step}
        self.events: list = []
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_dir = root / cfg["session"]["log_dir"] / stamp[:8] / stamp
        self.log_dir.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- log
    def log(self, kind: str, **data) -> None:
        ev = {"t": dt.datetime.now().isoformat(timespec="seconds"), "kind": kind, **data}
        self.events.append(ev)
        with open(self.log_dir / "session.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, default=float) + "\n")

    # ---------------------------------------------------------------- sensors
    def cam1(self, auto: bool = True):
        cam, c = self.dev["cam1"], self.cfg["devices"]["cam1"]
        for _ in range(6 if auto else 1):
            img = cam.grab()
            s = an.spot_stats(img, c["pixel_um"], c["magnification"], c["full_scale"])
            if not auto or (s.saturated == 0 and s.peak_fraction > 0.15):
                break
            exp = cam.get_exposure_us()
            new = exp * (0.6 / max(s.peak_fraction, 1e-3)) if s.saturated == 0 else exp * 0.3
            new = float(np.clip(new, c["exposure_min_us"], c["exposure_max_us"]))
            if abs(new - exp) < 1e-6:
                break
            cam.set_exposure_us(new)
        return s, img

    def shs(self, with_map: bool = True):
        z = self.dev["shs"].zernikes_nm()
        m = self.dev["shs"].intensity_map() if with_map else None
        p = an.pupil_stats(m) if m is not None else None
        return z, p, m

    def values(self, targets: list[str], spot_ref=None) -> tuple[dict, np.ndarray | None, str]:
        """Lab observables (relative to their references) and the image to show."""
        out, img, kind = {}, None, ""
        if any(t.startswith("cam1.") for t in targets):
            s, img = self.cam1()
            kind = "camera"
            ref = spot_ref if spot_ref is not None else (self.hole_ref if self.hole_ref is not None
                                                        else np.zeros(2))
            out["cam1.spot_x_um"] = s.x_um - ref[0]
            out["cam1.spot_y_um"] = s.y_um - ref[1]
        if any(t.startswith("shs.") for t in targets):
            z, p, m = self.shs()
            out.update({f"shs.{k}": v for k, v in z.items()})
            out["shs.hole_dx_pct"], out["shs.hole_dy_pct"] = p.hole_dx_pct, p.hole_dy_pct
            if img is None:
                img, kind = m, "shs"
        return out, img, kind

    def knob_text(self, knob: str, steps: int) -> str:
        k = self.lm.knobs[knob]
        n = abs(int(steps))
        if k["unit"] == "division":
            way = "UP (reading increases)" if steps > 0 else "DOWN (reading decreases)"
            return f"<b>{k['label']}</b>: {n} division{'s' if n != 1 else ''} {way}"
        way = "CLOCKWISE" if steps > 0 else "COUNTER-CLOCKWISE"
        turns = f" (= {n / 32:.2f} turn)" if n >= 8 else ""
        return f"<b>{k['label']}</b>: {n} step{'s' if n != 1 else ''} {way}{turns}"

    def turn_sim(self, moves: dict[str, int]) -> Callable[[], None] | None:
        if self.bench is None:
            return None
        return lambda: [self.bench.turn(k, v) for k, v in moves.items()]


def _table(lab: Lab, vals: dict, targets: list[str], tol: dict, relative: bool = False) -> list:
    rows = []
    for t in targets:
        v = vals.get(t, np.nan)
        name = lab.lm.obs.get(t, {}).get("label", t)
        if relative and t.startswith("cam1.spot_"):
            name = f"REF spot vs LO spot, {t[10].upper()} [um]"
        rows.append((name, v, f"< {tol[t]:g}", bool(abs(v) < tol[t])))
    return rows


# ================================================================ step types
def step_checklist(lab: Lab, spec: dict) -> Iterator[Prompt]:
    yield Prompt("Check every item on the left. When everything is true, tick "
                 "<b>Ready</b> and press <b>Done</b>.", button="Done")
    lab.log("checklist", step=spec["id"])
    yield Prompt("Thank you. You can go to the next step.", done=True)


def step_connect(lab: Lab, spec: dict) -> Iterator[Prompt]:
    yield Prompt("Press <b>Measure</b> to contact camera 1, the SHS and the stages.")
    while True:
        rows, ok = [], True
        for name, dev in lab.dev.items():
            try:
                info = dev.open()
                rows.append((name, info, "answers", True))
            except Exception as e:                     # show the reason to the student
                rows.append((name, f"{type(e).__name__}: {e}", "answers", False))
                ok = False
        lab.log("connect", rows=[(r[0], r[1], r[3]) for r in rows])
        if ok:
            yield Prompt("All instruments answer.", done=True, table=rows)
            return
        yield Prompt("Something does not answer (red row). Check cable and power, close "
                     "other programs using it, then press <b>Measure</b> again.", table=rows)


def step_find_spot(lab: Lab, spec: dict) -> Iterator[Prompt]:
    yield Prompt("Press <b>Measure</b> to look for the spot on camera 1.")
    while True:
        s, img = lab.cam1()
        rows = [("spot found", s.found, "yes", s.found)]
        if s.found:
            lab.log("spot_found", x=s.x_um, y=s.y_um)
            yield Prompt("Spot found.", done=True, table=rows, image=img, image_kind="camera")
            return
        yield Prompt("No spot. Is the LO fiber lit? Is the ND filter too dark? Is the "
                     "pellicle in place? Fix it and press <b>Measure</b>.",
                     table=rows, image=img, image_kind="camera")


def step_camera_setup(lab: Lab, spec: dict) -> Iterator[Prompt]:
    c = lab.cfg["devices"]["cam1"]
    cam = lab.dev["cam1"]
    yield Prompt("Press <b>Measure</b>: the program sets the exposure time.")
    while True:
        s, img = lab.cam1(auto=True)
        exp = cam.get_exposure_us()
        ok = s.found and s.saturated == 0 and spec["peak_min"] <= s.peak_fraction <= spec["peak_max"]
        rows = [("peak (fraction of full scale)", s.peak_fraction,
                 f"{spec['peak_min']}-{spec['peak_max']}", ok),
                ("saturated pixels", s.saturated, "0", s.saturated == 0),
                ("exposure [us]", exp, "", True)]
        if ok:
            lab.log("exposure", exposure_us=exp, peak=s.peak_fraction)
            yield Prompt("Brightness is good.", done=True, table=rows, image=img, image_kind="camera")
            return
        if exp <= c["exposure_min_us"] * 1.01:
            sim = (lambda: setattr(lab.bench, "nd", lab.bench.nd * 0.1)) if lab.bench else None
            yield Prompt("Too much light even with the shortest exposure. Turn the ND filter at "
                         "the laser launcher <b>one notch darker</b>, then press <b>Measure</b>.",
                         table=rows, image=img, image_kind="camera", sim=sim)
        elif exp >= c["exposure_max_us"] * 0.99:
            sim = (lambda: setattr(lab.bench, "nd", lab.bench.nd * 3)) if lab.bench else None
            yield Prompt("Too little light. Turn the ND filter <b>one notch brighter</b>, then "
                         "press <b>Measure</b>.", table=rows, image=img, image_kind="camera", sim=sim)
        else:
            yield Prompt("Adjusting... press <b>Measure</b> again.", table=rows, image=img,
                         image_kind="camera")


def step_hole_reference(lab: Lab, spec: dict) -> Iterator[Prompt]:
    chunk = 8                                   # steps per Measure: the program counts them
    yield Prompt("Press <b>Measure</b> to record the light on the SHS with the focus inside the hole.")
    _, p0, _ = lab.shs()
    i0 = p0.total
    edges = []
    for knob in spec["knobs"]:
        label = lab.lm.knobs[knob]["label"]
        counts = {}
        for sign, word in ((1, "CLOCKWISE"), (-1, "COUNTER-CLOCKWISE")):
            seen_light = sign > 0                 # going back, first cross the hole again
            n = 0
            msg = (f"Turn <b>{label}</b> exactly {chunk} steps {word}, then press <b>Measure</b>. "
                   "Repeat until the program says the edge is found.")
            while True:
                yield Prompt(msg, sim=lab.turn_sim({knob: chunk * sign}))
                n += 1
                _, p, _ = lab.shs()
                s, img = lab.cam1()
                frac = p.total / i0 if i0 else 0.0
                seen_light = seen_light or frac > 0.8
                rows = [("SHS light", frac, "< 0.5", frac < 0.5)]
                if seen_light and frac < 0.5 and s.found:
                    edges.append((s.x_um, s.y_um))
                    counts[sign] = n
                    lab.log("hole_edge", knob=knob, sign=sign, x=s.x_um, y=s.y_um, chunks=n)
                    break
                msg = (f"Light at {frac:.0%}. Again: <b>{label}</b> {chunk} steps {word}, "
                       "then <b>Measure</b>.")
                if n > 60:
                    yield Prompt("The edge was not found after many turns: call your supervisor.",
                                 warning="edge not found", table=rows)
                    return
        back = int(round(counts[-1] * chunk / 2))         # from the second edge to the middle
        yield Prompt("Edges found. Go back to the middle: " + lab.knob_text(knob, back)
                     + ", then press <b>Measure</b>.", sim=lab.turn_sim({knob: back}), button="Done")
    xc, yc, r = an.circle_centre(np.array(edges))
    lab.hole_ref = np.array([xc, yc])
    lab.log("hole_reference", x=xc, y=yc, radius=r)
    warn = "" if 1500 < r < 3500 else (f"Hole radius from the edges is {r:.0f} um, expected about "
                                       "2500 um: ask your supervisor to check.")
    yield Prompt(f"Hole centre stored ({xc:.0f}, {yc:.0f}) um on camera 1.", done=True, warning=warn,
                 table=[("hole radius [um]", r, "~2500", not warn)])


def _calibrate(lab: Lab, knobs, targets, spot_ref, cached: bool):
    """Poke each knob +n and back; returns the measured response (rows=targets)."""
    J = np.zeros((len(targets), len(knobs)))
    for j, kn in enumerate(knobs):
        if cached and kn in lab.calib and all(t in lab.calib[kn] for t in targets):
            J[:, j] = [lab.calib[kn][t] for t in targets]
            continue
        n = lab.lm.poke_size(kn, targets)
        y0, *_ = lab.values(targets, spot_ref)
        yield Prompt("Calibration: " + lab.knob_text(kn, n) + ", then press <b>Measure</b>.",
                     sim=lab.turn_sim({kn: n}))
        y1, img, kind = lab.values(targets, spot_ref)
        yield Prompt("Now turn it back: " + lab.knob_text(kn, -n) + ", then press <b>Measure</b>.",
                     sim=lab.turn_sim({kn: -n}), image=img, image_kind=kind)
        y2, *_ = lab.values(targets, spot_ref)
        col = np.array([(y1[t] - 0.5 * (y0[t] + y2[t])) / n for t in targets])
        J[:, j] = col
        lab.calib.setdefault(kn, {}).update(dict(zip(targets, col)))
        pred = lab.lm.predicted(targets, [kn])[:, 0]
        ratio = np.linalg.norm(col) / max(np.linalg.norm(pred), 1e-12)
        lab.log("poke", knob=kn, steps=n, response=dict(zip(targets, col)), model_ratio=ratio)
        if not 0.3 < ratio < 3.0:
            yield Prompt(f"The bench reacted {ratio:.1f}x the expected amount to "
                         f"{lab.lm.knobs[kn]['label']}. Did you turn the right knob by the right "
                         "amount? If yes, press <b>Measure</b> to continue; tell your supervisor.",
                         warning="unexpected response")
    return J


def _strong_modes(J: np.ndarray, scale: np.ndarray, rel: float = 1e-3) -> int:
    """Number of singular modes above `rel` of the strongest (rows scaled by their goal)."""
    sv = np.linalg.svd(J / scale[:, None], compute_uv=False)
    return max(1, int(np.sum(sv > rel * sv[0])))


def step_loop(lab: Lab, spec: dict) -> Iterator[Prompt]:
    knobs, targets = spec["knobs"], spec["targets"]
    spot_ref = None
    if spec.get("reference_from") == "lo_spot":
        yield Prompt("Light <b>only the LO fiber</b> and press <b>Measure</b> to store the LO spot.")
        s, _ = lab.cam1()
        lab.refs["lo_spot"] = spot_ref = np.array([s.x_um, s.y_um])
        lab.log("lo_spot", x=s.x_um, y=s.y_um)
        sim = (lambda: setattr(lab.bench, "lit", "REF")) if lab.bench else None
        yield Prompt("Now light <b>only the REF fiber</b> (block or unplug LO) and press "
                     "<b>Measure</b>.", sim=sim)
    tol = {t: (lab.cfg["relative_tolerance_um"] if spot_ref is not None and t.startswith("cam1.")
               else lab.lm.tolerance(t)) for t in targets}
    if spot_ref is not None:
        marker = (spot_ref[0], spot_ref[1], "LO spot", tol["cam1.spot_x_um"])
    elif lab.hole_ref is not None:
        marker = (lab.hole_ref[0], lab.hole_ref[1], "hole centre", lab.lm.tolerance("cam1.spot_x_um"))
    else:
        marker = None
    vals, img, kind = lab.values(targets, spot_ref)
    if all(abs(vals[t]) < tol[t] for t in targets):
        yield Prompt("Already inside the goal: nothing to do.", done=True,
                     table=_table(lab, vals, targets, tol, spot_ref is not None),
                     image=img, image_kind=kind, marker=marker)
        return
    J = yield from _calibrate(lab, knobs, targets, spot_ref, spec.get("reuse_calibration", False))
    tol_v = np.array([tol[t] for t in targets])            # weigh each target by its goal
    gain, gmax = lab.cfg["loop"]["gain"], lab.cfg["loop"]["gain"]
    prev_y = prev_x = prev_cost = None
    limit = np.array([lab.lm.max_steps(k) for k in knobs])
    for it in range(30):
        vals, img, kind = lab.values(targets, spot_ref)
        y = np.array([vals[t] for t in targets])
        rows = _table(lab, vals, targets, tol, spot_ref is not None)
        lab.log("measure", step=spec["id"], values=vals)
        if all(r[3] for r in rows):
            yield Prompt("Goal reached!", done=True, table=rows, image=img, image_kind=kind,
                         marker=marker)
            return
        cost = float(np.sum((y / tol_v) ** 2))
        if prev_x is not None and np.any(prev_x):
            # Broyden: correct the matrix with the response actually observed
            dy = y - prev_y
            J = J + np.outer(dy - J @ prev_x, prev_x) / float(prev_x @ prev_x)
            gain = max(0.2, gain * 0.5) if cost > prev_cost else min(gmax, gain * 1.3)
        r = np.where(np.abs(y) >= tol_v, y, 0.0)
        dx = gain * solve(J, r, np.ones(len(knobs)), tol_v, n_modes=_strong_modes(J, tol_v))
        dx = dx / max(1.0, float(np.max(np.abs(dx) / limit)))   # shrink, never bend, the move
        steps = np.round(dx).astype(int)
        if not np.any(steps):
            worst = int(np.argmax(np.abs(r) / tol_v))
            j = int(np.argmax(np.abs(J[worst])))
            steps[j] = int(-np.sign(J[worst, j] * r[worst])) or 1
        prev_y, prev_x, prev_cost = y, steps.astype(float), cost
        moves = {k: int(v) for k, v in zip(knobs, steps) if v}
        lab.log("suggest", step=spec["id"], moves=moves, gain=gain)
        text = "Turn, one knob at a time:<br>" + "<br>".join(
            lab.knob_text(k, v) for k, v in sorted(moves.items(), key=lambda kv: -abs(kv[1])))
        text += "<br>Then press <b>Measure</b>."
        yield Prompt(text, table=rows, image=img, image_kind=kind, sim=lab.turn_sim(moves),
                     marker=marker)
    yield Prompt("Too many iterations without reaching the goal: call your supervisor.",
                 warning="not converged")


def step_focus_scan(lab: Lab, spec: dict) -> Iterator[Prompt]:
    cs = lab.cfg["devices"]["cam1_slide"]
    ref_mm = (lab.refs["lo_focus"] if spec.get("reference_from") == "lo_focus"
              else cs["hole_plane_reading_mm"])
    tol_um = lab.cfg["focus_tolerance_um"]
    knob, sign_known, sign, last = spec["knob"], False, 1, None
    offsets = np.arange(-spec["scan_um"] / 2, spec["scan_um"] / 2 + 1, spec["scan_step_um"])
    for it in range(8):
        pos, fw = [], []
        for off in offsets:
            reading = ref_mm + off * 1e-3
            sim = (lambda r=reading: setattr(lab.bench, "slide_mm", r)) if lab.bench else None
            yield Prompt(f"Set the camera 1 slide to <b>{reading:.3f} mm</b>, then press "
                         "<b>Measure</b>.", sim=sim)
            s, img = lab.cam1()
            pos.append(reading)
            fw.append(s.fwhm_um)
        best, fmin = an.best_focus(np.array(pos), np.array(fw))
        delta_um = (best - ref_mm) * 1e3
        lab.log("focus_scan", knob=knob, best_mm=best, fwhm_min=fmin, delta_um=delta_um)
        rows = [("sharpest point - reference [um]", delta_um, f"< {tol_um:g}", abs(delta_um) < tol_um),
                ("smallest spot FWHM [um]", fmin, "", True)]
        if abs(delta_um) < tol_um:
            if spec["knob"].startswith("fiber_LO"):
                lab.refs["lo_focus"] = best
            sim = (lambda: setattr(lab.bench, "slide_mm", ref_mm)) if lab.bench else None
            yield Prompt(f"Focus is right. Put the slide back to <b>{ref_mm:.3f} mm</b>.",
                         done=True, table=rows, sim=sim)
            return
        if last is not None and not sign_known:
            sign_known = True
            if abs(delta_um) > abs(last):
                sign = -sign                          # the first move went the wrong way
        last = delta_um
        div = int(np.clip(np.round(-sign * delta_um / 10.0), -50, 50)) or 1
        yield Prompt(lab.knob_text(knob, div) + ". Then press <b>Measure</b> and repeat the scan.",
                     table=rows, sim=lab.turn_sim({knob: div}))
    yield Prompt("Focus not found after 8 scans: call your supervisor.", warning="not converged")


def step_field_lens_check(lab: Lab, spec: dict) -> Iterator[Prompt]:
    st = lab.dev["stages"]
    k = lab.cfg["final"]["z4_nm_per_mm"]
    f_lens, pitch = (lab.cfg["devices"]["shs"][x] for x in ("relay_lens_f_mm", "lenslet_pitch_mm"))
    yield Prompt("Field lens OUT. Press <b>Measure</b>: the SHS finds the best focus by itself.")
    p = st.position_mm()
    z, *_ = lab.shs(with_map=False)
    st.move_to_mm(p + 1.0)
    z1, *_ = lab.shs(with_map=False)
    slope = z1["Z4"] - z["Z4"]                       # nm per mm, sign included
    p = p + 1.0
    for _ in range(4):
        p = p - z1["Z4"] / slope
        st.move_to_mm(p)
        z1, pup, m = lab.shs()
        if abs(z1["Z4"]) < 10:
            break
    p0, d0 = p, pup.diameter_lenslets
    lab.log("best_focus_no_lens", stage_mm=p0, z=z1, fnum=f_lens / (d0 * pitch))
    limit = lab.cfg["devices"]["stages"]["travel_mm"] * 2
    if p0 + spec["shift_mm"] > limit:
        yield Prompt(f"The best focus is at {p0:.1f} mm: the stages cannot go {spec['shift_mm']} mm "
                     f"further (limit {limit:.0f} mm). Ask your supervisor to move the stage base "
                     "towards the sphere, then restart this step.", warning="stage range")
        return
    sim = (lambda: setattr(lab.bench, "field_lens", True)) if lab.bench else None
    yield Prompt(f"Best focus without lens at stage {p0:.3f} mm (F/{f_lens / (d0 * pitch):.2f}). "
                 "Now put the <b>field lens</b> in its mount and press <b>Done</b>.",
                 button="Done", sim=sim, image=m, image_kind="shs")
    st.move_to_mm(p0 + spec["shift_mm"])
    while True:
        z, pup, m = lab.shs()
        fnum = f_lens / (pup.diameter_lenslets * pitch)
        e = spec["expect"]
        rows = [("Z4 focus [nm]", z["Z4"], f"{e['Z4_nm']}", e["Z4_nm"][0] <= z["Z4"] <= e["Z4_nm"][1]),
                ("Z11 spherical [nm]", z["Z11"], f"{e['Z11_nm']}", e["Z11_nm"][0] <= z["Z11"] <= e["Z11_nm"][1]),
                ("F-number", fnum, f"{e['fnum']}", e["fnum"][0] <= fnum <= e["fnum"][1]),
                ("focus position error [mm]", z["Z4"] / k, "", True)]
        lab.log("field_lens_check", z=z, fnum=fnum)
        if all(r[3] for r in rows):
            yield Prompt("Relay and field lens behave as the model predicts.", done=True,
                         table=rows, image=m, image_kind="shs")
            return
        yield Prompt("Not as expected. Check that the field lens sits on its reference pins and "
                     "is not tilted, then press <b>Measure</b>. If it repeats, call your supervisor.",
                     table=rows, image=m, image_kind="shs")


def step_report(lab: Lab, spec: dict) -> Iterator[Prompt]:
    yield Prompt("Press <b>Measure</b> to save the log and the summary.")
    from relay_align.lab.summary import write_summary
    path = write_summary(lab)
    yield Prompt(f"Saved in <b>{path.parent}</b>. You can switch the laser OFF.", done=True)


STEP_TYPES = {"checklist": step_checklist, "connect": step_connect, "find_spot": step_find_spot,
              "camera_setup": step_camera_setup, "hole_reference": step_hole_reference,
              "loop": step_loop, "focus_scan": step_focus_scan,
              "field_lens_check": step_field_lens_check, "report": step_report}


def run_step(lab: Lab, spec: dict) -> Iterator[Prompt]:
    return STEP_TYPES[spec["procedure"]["type"]](lab, {**spec["procedure"], "id": spec["id"]})
