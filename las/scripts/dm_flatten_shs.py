# -*- coding: utf-8 -*-
"""Flatten the relay with the ALPAO DM, measuring with the Optocraft SHS.

usage: python scripts/dm_flatten_shs.py [--amp 0.05] [--nframes 2] [--settle 0.2]
                                        [--svd 0.03] [--min-sens 0.2] [--gain 0.5]
                                        [--max-iter 15] [--iff RUN_DIR] [--no-repeat]
                                        [--sim] [--config lab/lab_config.yaml]

Measurement: SHSWorks wave-front field (42) on a fixed pupil mask taken with the DM
at zero, piston/tip/tilt removed (everything else, defocus included, is corrected).
Algorithm: Prima's flattening pipeline (zonal push-pull IFF, truncated-SVD
reconstructor, integrator); actuators the SHS hardly sees are not driven.
Commands are normalised ALPAO units; the reference flat is the zero vector and
AlpaoDM keeps the max_cmd clip of lab_config.yaml.
--iff RUN_DIR re-uses the interaction matrix of a previous run (no push-pull).
--sim: SDK simulated DM + a synthetic SHS, to check the wiring offline.
Writes logs/<date_time>_dm_flatten/ (npy, flat_cmd.txt, summary.json, png).
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

from relay_align.lab.devices import AlpaoDM, ShsWorksSensor

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
# Prima (github.com/ArcetriAdaptiveOptics/prima) cloned next to relay_align. Only the
# numpy-only pipeline module is loaded: the package __init__ imports opticalib/BMC drivers.
PRIMA_PIPELINE = ROOT.parent / "prima" / "prima" / "flattening" / "pipeline.py"
_spec = importlib.util.spec_from_file_location("prima_flattening_pipeline", PRIMA_PIPELINE)
pp = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = pp                       # dataclasses need the module registered
_spec.loader.exec_module(pp)

WF_FIELD = 42                                      # SHSWorks wave-front field, um
DM97_ROWS = (5, 7, 9, 11, 11, 11, 11, 11, 9, 7, 5)  # DM97-25 layout, row by row


# =============================================================== adapters for Prima
class ShapeDM:
    """AlpaoDM with the get_shape/set_shape/bias interface of Prima's pipeline.

    The bias is the factory flat (zero); commands outside +-max_cmd are clipped by
    AlpaoDM.send and get_shape returns what was really sent (no integrator wind-up).
    """

    def __init__(self, dm: AlpaoDM):
        self.dm = dm
        self.n_acts = dm.n_act
        self.max_cmd = dm.cfg["max_cmd"]
        self._cmd = np.zeros(self.n_acts)
        self.settle_s = 0.0

    def bias(self) -> np.ndarray:
        return np.zeros(self.n_acts)

    def get_shape(self) -> np.ndarray:
        return self._cmd.copy()

    def set_shape(self, cmd, differential: bool = False, max_step=None) -> None:
        cmd = np.asarray(cmd, float) + (self.bias() if differential else 0.0)
        cmd = np.clip(cmd, -self.max_cmd, self.max_cmd)
        self.dm.send(cmd)
        self._cmd = cmd
        if self.settle_s:
            time.sleep(self.settle_s)


class ShsWavefront(ShsWorksSensor):
    """SHSWorks wave-front map on a fixed mask, piston/tip/tilt removed, as a vector in nm."""

    def __init__(self, cfg: dict, nframes: int = 2):
        super().__init__(cfg)
        self.nframes = nframes
        self.mask = None                    # True = pixel used
        self.shape = None
        self.last_zernikes = {}
        self.n_missing = self.n_outliers = 0

    CANVAS = 256                                      # lenslets: larger than the SHS sensor

    def _frame_um(self) -> np.ndarray:
        """One grab + evaluation; wave-front map in um (NaN outside the pupil).

        SHSWorks re-detects the pupil on every frame, so the map size changes (e.g. when an
        edge actuator is poked): each map is placed on a fixed lenslet canvas by the mm
        coordinates stored in the .bix file.
        """
        from relay_align.lab.vendor.read_write_big_bix import read_bix
        self.last_zernikes = self.zernikes_nm()       # grab_org + evaluation
        f = Path(self.cfg.get("temp_dir") or ".") / "relay_align_wavefront.bix"
        f.parent.mkdir(parents=True, exist_ok=True)
        self._c.select_field(WF_FIELD)
        self._c.save_file(str(f), "ORG")
        data, x, y, _ = read_bix(str(f))
        pitch = self.cfg["lenslet_pitch_mm"]
        ix = np.rint(np.asarray(x) / pitch).astype(int)
        iy = np.rint(np.asarray(y) / pitch).astype(int)
        if ix.min() < 0 or iy.min() < 0 or ix.max() >= self.CANVAS or iy.max() >= self.CANVAS:
            raise RuntimeError(f"wave-front coordinates outside the canvas: x {x.min()}..{x.max()} mm")
        canvas = np.full((self.CANVAS, self.CANVAS), np.nan)
        canvas[np.ix_(iy, ix)] = np.ma.filled(data.astype(float), np.nan)
        return canvas

    def set_mask(self, n: int = 5, erode: int = 1, mask: np.ndarray | None = None) -> int:
        """Pixels valid in all of n frames, eroded by `erode` lenslets (or a given mask)."""
        if mask is not None:
            valid = np.asarray(mask, bool)
        else:
            valid = np.all([np.isfinite(self._frame_um()) for _ in range(n)], axis=0)
            for _ in range(erode):
                v = valid.copy()
                v[1:, :] &= valid[:-1, :]
                v[:-1, :] &= valid[1:, :]
                v[:, 1:] &= valid[:, :-1]
                v[:, :-1] &= valid[:, 1:]
                valid = v
        self.mask, self.shape = valid, valid.shape
        yy, xx = np.nonzero(valid)
        self.crop = (slice(yy.min() - 2, yy.max() + 3), slice(xx.min() - 2, xx.max() + 3))
        self._ptt = np.column_stack([np.ones(yy.size), xx - xx.mean(), yy - yy.mean()])
        return int(valid.sum())

    def acquire_map(self, nframes: int | None = None, output_type: str = "slopes1d") -> np.ndarray:
        maps = [self._frame_um() for _ in range(nframes or self.nframes)]
        m = np.nanmean(maps, axis=0) if len(maps) > 1 else maps[0]
        v = m[self.mask] * 1e3                        # nm
        bad = ~np.isfinite(v)
        # isolated SHS outliers (wrong spot assignment, up to tens of um): > 8 robust sigma
        dv = np.abs(v - np.nanmedian(v))
        sig = 1.4826 * np.nanmedian(dv)
        out = np.isfinite(v) & (dv > 8 * sig)
        self.n_outliers = int(out.sum())
        bad |= out
        self.n_missing = int(bad.sum())
        if self.n_missing > self.max_missing * v.size:  # low flux: lenslets lost
            raise RuntimeError(f"{self.n_missing}/{v.size} pupil points missing in the SHS map "
                               f"(> {self.max_missing:.0%}): check the SHS flux")
        c, *_ = np.linalg.lstsq(self._ptt[~bad], v[~bad], rcond=None)
        v = v - self._ptt @ c
        v[bad] = 0.0
        if self.on_measure is not None:
            self.on_measure(v)
        return v

    on_measure = None                                 # callback(vector) for the live view
    max_missing = 0.05                                # fraction of mask points allowed missing

    def to_map(self, v: np.ndarray) -> np.ndarray:
        out = np.full(self.shape, np.nan)
        out[self.mask] = v
        return out[self.crop]


class FakeShs(ShsWavefront):
    """Synthetic SHS for --sim: Gaussian influence functions on a 46-lenslet pupil."""

    def __init__(self, cfg: dict, dm: ShapeDM, nframes: int = 1, seed: int = 1):
        super().__init__(cfg, nframes)
        self._dm, rng = dm, np.random.default_rng(seed)
        n = 47
        y, x = (np.mgrid[:n, :n] - (n - 1) / 2) / ((n - 1) / 2)
        r = np.hypot(x, y)
        self._pupil = (r <= 1.0) & (r >= 0.12)
        ax, ay = actuator_xy()
        ax, ay = ax / 4.6, ay / 4.6                  # beam a bit smaller than the 11-act grid
        self._if = np.exp(-((x[..., None] - ax) ** 2 + (y[..., None] - ay) ** 2)
                          / (2 * 0.12 ** 2)) * 3.0   # um per unit command
        self._static = (0.08 * (2 * r ** 2 - 1) + 0.05 * r ** 2 * np.cos(2 * np.arctan2(y, x))
                        + 0.03 * (3 * r ** 3 - 2 * r) * np.cos(np.arctan2(y, x)) + 2.0 * x)
        self._rng = rng

    def open(self) -> str:
        return "synthetic SHS (Gaussian IFs, 80/50/30 nm defocus/astig/coma + tilt)"

    def _frame_um(self) -> np.ndarray:
        w = self._static + self._if @ self._dm.get_shape()
        w = w + self._rng.normal(0, 0.003, w.shape)
        self.last_zernikes = {}
        return np.where(self._pupil, w, np.nan)

    def close(self) -> None:
        pass


# =============================================================== log and live view
class RunLog:
    """Timestamped lines on the console and in <run>/run.log."""

    def __init__(self, path: Path):
        self.path = path

    def __call__(self, msg: str) -> None:
        line = f"{dt.datetime.now():%H:%M:%S}  {msg}"
        print(line, flush=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")


class LiveView:
    """Window refreshed after every SHS measurement: wave-front, DM command, rms history.

    Also written to <run>/live.png (open it in VS Code: it reloads on change).
    """

    def __init__(self, out: Path, show: bool):
        import matplotlib
        if not show:
            matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        self.plt, self.out, self.show = plt, out, show
        if show:
            plt.ion()
        self.fig, ax = plt.subplots(1, 3, figsize=(15, 4.8))
        self.ax_wf, self.ax_cmd, self.ax_h = ax
        self.wfs = self.dm = None
        self.stage, self.hist, self._t = "", [], 0.0
        x, y = actuator_xy()
        self.sc = self.ax_cmd.scatter(x, y, c=np.zeros(x.size), s=230, cmap="RdBu_r",
                                      vmin=-0.05, vmax=0.05, edgecolors="k")
        self.ax_cmd.set_aspect("equal")
        self.fig.colorbar(self.sc, ax=self.ax_cmd, label="normalised command")
        self.im = None

    def attach(self, wfs, dm) -> None:
        self.wfs, self.dm = wfs, dm
        wfs.on_measure = self.update

    def update(self, v: np.ndarray) -> None:
        r = rms(v)
        self.hist.append(r)
        m = self.wfs.to_map(v)
        lim = max(np.nanmax(np.abs(m)), 1.0)
        if self.im is None:
            self.im = self.ax_wf.imshow(m, origin="lower", cmap="RdBu_r", vmin=-lim, vmax=lim)
            self.cb = self.fig.colorbar(self.im, ax=self.ax_wf, label="nm")
            self.fig.tight_layout(w_pad=3)
        else:
            self.im.set_data(m)
            self.im.set_clim(-lim, lim)
        self.ax_wf.set_title(f"{self.stage}\nlast WF: {r:.1f} nm rms (no piston/tip/tilt)")
        cmd = self.dm.get_shape()
        c = max(np.abs(cmd).max(), 0.01)
        self.sc.set_array(cmd)
        self.sc.set_clim(-c, c)
        self.ax_cmd.set_title(f"DM command\nmax|cmd| {np.abs(cmd).max():.4f}, "
                              f"PtV {cmd.max() - cmd.min():.4f}")
        self.ax_h.cla()
        self.ax_h.semilogy(self.hist, ".-")
        self.ax_h.set_xlabel("SHS measurement #")
        self.ax_h.set_ylabel("WF rms [nm]")
        self.ax_h.set_title("every measurement (push-pull, loop, checks)")
        if self.show:
            self.fig.canvas.draw_idle()
            self.plt.pause(0.01)
        if time.perf_counter() - self._t > 3.0:       # png at most every 3 s
            self.fig.savefig(self.out / "live.png", dpi=80)
            self._t = time.perf_counter()

    def close(self) -> None:
        self.fig.savefig(self.out / "live.png", dpi=80)
        self.plt.close(self.fig)


# =============================================================== helpers
def actuator_xy() -> tuple[np.ndarray, np.ndarray]:
    """Actuator centres (pitch units) of the DM97 layout, numbered row by row."""
    xs, ys = [], []
    for row, n in enumerate(DM97_ROWS):
        for k in range(n):
            xs.append(k - (n - 1) / 2)
            ys.append(row - (len(DM97_ROWS) - 1) / 2)
    return np.array(xs), np.array(ys)


def rms(v: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.asarray(v) ** 2)))


def stroke(cmd: np.ndarray, max_cmd: float) -> dict:
    """Command statistics with respect to the factory flat (zero)."""
    return {"max_abs": float(np.abs(cmd).max()), "min": float(cmd.min()), "max": float(cmd.max()),
            "ptv": float(cmd.max() - cmd.min()), "rms": rms(cmd), "mean": float(cmd.mean()),
            "std": float(cmd.std()),
            "n_at_clip": int(np.sum(np.abs(cmd) >= max_cmd - 1e-9)),
            "n_above_80pct_clip": int(np.sum(np.abs(cmd) >= 0.8 * max_cmd))}


def measure(wfs: ShsWavefront, n: int) -> dict:
    """n independent measurements: mean vector, rms/ptv of the mean, noise, Zernikes."""
    vs, zs = [], []
    for _ in range(n):
        vs.append(wfs.acquire_map(nframes=1))
        zs.append(wfs.last_zernikes)
    v = np.mean(vs, axis=0)
    out = {"vec": v, "rms_nm": rms(v), "ptv_nm": float(v.max() - v.min()),
           "rms_each_nm": [rms(x) for x in vs],
           "noise_rms_nm": float(np.mean([rms(x - v) for x in vs]) * np.sqrt(n / max(n - 1, 1)))}
    if zs and zs[0]:
        keys = sorted(zs[0], key=lambda k: int(k[1:]))
        out["zernike_nm"] = {k: float(np.mean([z[k] for z in zs])) for k in keys}
    return out


def plots(out: Path, wfs: ShsWavefront, before: dict, after: dict, cmd: np.ndarray,
          svals: np.ndarray, n_kept: int, sens: np.ndarray, active: np.ndarray,
          history: list) -> None:
    import matplotlib.pyplot as plt                  # backend chosen by LiveView
    fig, ax = plt.subplots(2, 3, figsize=(15, 9))
    lim = np.nanmax(np.abs(before["vec"]))
    for a, d, t in ((ax[0, 0], before, "DM at zero"), (ax[0, 1], after, "DM flattened")):
        im = a.imshow(wfs.to_map(d["vec"]), origin="lower", cmap="RdBu_r", vmin=-lim, vmax=lim)
        a.set_title(f"{t}: {d['rms_nm']:.1f} nm rms, {d['ptv_nm']:.0f} nm PtV\n(piston/tip/tilt removed)")
        fig.colorbar(im, ax=a, label="nm")
    x, y = actuator_xy()
    mc = float(np.abs(cmd).max()) or 1.0
    sc = ax[0, 2].scatter(x, y, c=cmd, s=260, cmap="RdBu_r", vmin=-mc, vmax=mc,
                          edgecolors=np.where(active, "k", "0.7"))
    for i, (a, b) in enumerate(zip(x, y)):
        ax[0, 2].text(a, b, str(i), ha="center", va="center", fontsize=6)
    ax[0, 2].set_aspect("equal")
    ax[0, 2].set_title(f"flat command (DM97 layout assumed), max|cmd| {np.abs(cmd).max():.4f}")
    fig.colorbar(sc, ax=ax[0, 2], label="normalised command")
    ax[1, 0].semilogy(svals / svals[0], ".-")
    ax[1, 0].axvline(n_kept - 0.5, color="r")
    ax[1, 0].set_title(f"singular values (kept {n_kept})")
    sc = ax[1, 1].scatter(x, y, c=sens / np.median(sens[active]), s=260, cmap="viridis",
                          edgecolors=np.where(active, "k", "r"))
    ax[1, 1].set_aspect("equal")
    ax[1, 1].set_title("actuator sensitivity / median (red edge = not driven)")
    fig.colorbar(sc, ax=ax[1, 1])
    ax[1, 2].plot([h["rms_nm"] for h in history], "o-")
    ax[1, 2].set_xlabel("iteration")
    ax[1, 2].set_ylabel("wave-front rms [nm]")
    ax[1, 2].set_title("loop")
    fig.tight_layout()
    fig.savefig(out / "dm_flatten.png", dpi=110)
    plt.close(fig)


# =============================================================== main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "las" / "config" / "lab_config.yaml"))
    ap.add_argument("--amp", type=float, default=0.05, help="push-pull amplitude (normalised)")
    ap.add_argument("--nframes", type=int, default=2, help="SHS frames averaged per measurement")
    ap.add_argument("--settle", type=float, default=0.2, help="seconds after each DM command")
    ap.add_argument("--svd", type=float, default=0.03, help="keep singular values > svd * s_max")
    ap.add_argument("--min-sens", type=float, default=0.2,
                    help="drive only actuators with response > min_sens * median")
    ap.add_argument("--gain", type=float, default=0.5)
    ap.add_argument("--max-iter", type=int, default=15)
    ap.add_argument("--tol", type=float, default=0.02, help="stop when rms changes < tol (relative)")
    ap.add_argument("--n-final", type=int, default=5, help="measurements before/after")
    ap.add_argument("--iff", help="run dir with im.npy of a previous run: skip the push-pull")
    ap.add_argument("--no-repeat", action="store_true", help="skip the reset + re-apply check")
    ap.add_argument("--sim", action="store_true", help="SDK simulated DM and synthetic SHS")
    ap.add_argument("--max-missing", type=float, default=0.05,
                    help="abort if more than this fraction of pupil points is missing (low flux)")
    ap.add_argument("--no-window", action="store_true", help="no live window (live.png is still written)")
    ap.add_argument("--note", default="", help="free text written at the top of run.log")
    a = ap.parse_args()

    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    dcfg = dict(cfg["devices"]["dm"])
    if a.sim:
        dcfg["config_dir"] = str(Path(dcfg["config_dir"]).parent / "config_sim")
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = ROOT / cfg["session"]["log_dir"] / stamp[:8] / f"{stamp}_dm_flatten{'_sim' if a.sim else ''}"
    out.mkdir(parents=True)
    log = {"time": stamp, "args": vars(a), "max_cmd": dcfg["max_cmd"]}
    say = RunLog(out / "run.log")
    say(f"dm_flatten_shs {'SIMULATION' if a.sim else 'HARDWARE'} run {stamp}  {a.note}")
    say("args: " + ", ".join(f"{k}={v}" for k, v in vars(a).items()))
    live = LiveView(out, show=not a.no_window)

    alpao = AlpaoDM(dcfg)
    say("STEP 1  open DM: " + alpao.open() + f"  (commands clipped to +-{dcfg['max_cmd']})")
    dm = ShapeDM(alpao)
    wfs = FakeShs(cfg["devices"]["shs"], dm) if a.sim else ShsWavefront(cfg["devices"]["shs"], a.nframes)
    try:
        say("STEP 2  open SHS: " + wfs.open())
        dm.settle_s = a.settle
        wfs.max_missing = a.max_missing
        dm.set_shape(dm.bias())
        if a.iff:
            say("STEP 3  DM at factory flat (all zero); pupil mask of the interaction matrix "
                f"{a.iff}: {wfs.set_mask(mask=np.load(Path(a.iff) / 'mask.npy'))} wave-front points")
        else:
            say("STEP 3  DM at factory flat (all zero); pupil mask from 5 frames: "
                f"{wfs.set_mask()} wave-front points, grid {wfs.shape}")
        np.save(out / "mask.npy", wfs.mask)
        live.attach(wfs, dm)

        live.stage = "STEP 4  reference: DM at zero"
        before = measure(wfs, a.n_final)
        say(f"STEP 4  DM at zero, {a.n_final} measurements: {before['rms_nm']:.1f} nm rms, "
            f"{before['ptv_nm']:.0f} nm PtV (noise {before['noise_rms_nm']:.1f} nm rms)")
        if "zernike_nm" in before:
            say("        SHSWorks Zernikes [nm, Noll RMS]: "
                + ", ".join(f"{k} {v:.1f}" for k, v in before["zernike_nm"].items()))
        np.save(out / "wf_zero.npy", before["vec"])

        # ---- interaction matrix (Prima push-pull, zonal)
        if a.iff:
            src = Path(a.iff)
            im = np.load(src / "im.npy")
            say(f"STEP 5  interaction matrix re-used from {src}")
        else:
            live.stage = f"STEP 5  push-pull +-{a.amp} on each of {dm.n_acts} actuators"
            say(f"STEP 5  zonal push-pull IFF (Prima acquire_zonal_iff), amplitude +-{a.amp}, "
                f"{a.nframes} SHS frames per measurement, settle {a.settle} s")
            t0 = time.perf_counter()
            iff = pp.acquire_zonal_iff(dm, wfs, amplitude=a.amp)
            im = iff.im
            np.save(out / "iff_plus.npy", iff.plus)
            np.save(out / "iff_minus.npy", iff.minus)
            say(f"        push-pull done in {time.perf_counter() - t0:.0f} s")
        np.save(out / "im.npy", im)

        # ---- reconstructor on the actuators the SHS sees (Prima truncated SVD)
        sens = np.linalg.norm(im, axis=0)
        active = sens > a.min_sens * np.median(sens)
        r_act, svals = pp.process_iff(pp.IffResult(amplitudes=np.full(active.sum(), a.amp),
                                                   plus=None, minus=None, im=im[:, active]),
                                      svd_threshold=a.svd)
        R = np.zeros((dm.n_acts, im.shape[0]))
        R[active] = r_act
        n_kept = int(np.sum(svals > a.svd * svals[0]))
        np.save(out / "reconstructor.npy", R)
        np.save(out / "singular_values.npy", svals)
        npt = np.sqrt(im.shape[0])
        say(f"STEP 6  reconstructor (Prima process_iff, SVD threshold {a.svd}): actuator response "
            f"(WF rms over the pupil per unit command) median {np.median(sens) / npt:.0f} nm, "
            f"min {sens.min() / npt:.0f}, max {sens.max() / npt:.0f}; "
            f"{active.sum()}/{dm.n_acts} actuators driven, {n_kept}/{svals.size} modes kept, "
            f"condition {svals[0] / svals[n_kept - 1]:.1f}")
        say(f"        not driven (response < {a.min_sens} x median): {np.flatnonzero(~active).tolist()}")

        # ---- loop (Prima compute_flat_cmd), stop on convergence
        dm.set_shape(dm.bias())
        say(f"STEP 7  closed loop from zero, gain {a.gain}, at most {a.max_iter} iterations, "
            f"stop when rms changes < {a.tol:.0%} twice")
        history = []
        for it in range(a.max_iter):
            live.stage = f"STEP 7  loop iteration {it}"
            delta, r = pp.compute_flat_cmd(dm, wfs, R, gain=a.gain)
            cmd = dm.get_shape() - dm.bias() + delta
            dm.set_shape(cmd, differential=True)
            history.append({"iter": it, "rms_nm": r, "missing": wfs.n_missing,
                            **stroke(dm.get_shape(), dm.max_cmd)})
            h = history[-1]
            say(f"        iter {it:2d}: WF {r:7.1f} nm rms measured, then max|cmd| {h['max_abs']:.4f}, "
                f"PtV {h['ptv']:.4f}, at clip {h['n_at_clip']}, missing points {wfs.n_missing} "
                f"(of which outliers {wfs.n_outliers})")
            if it >= 2 and abs(history[-2]["rms_nm"] - r) < a.tol * history[-2]["rms_nm"] \
                    and abs(history[-3]["rms_nm"] - history[-2]["rms_nm"]) < a.tol * history[-3]["rms_nm"]:
                break
        flat = dm.get_shape()
        np.savetxt(out / "flat_cmd.txt", flat, fmt="%.6f", header="BAX699 flat, normalised, w.r.t. zero")
        say(f"        flat command saved: {out / 'flat_cmd.txt'}")

        live.stage = "STEP 8  DM flattened: final measurement"
        after = measure(wfs, a.n_final)
        say(f"STEP 8  DM flattened, {a.n_final} measurements: {after['rms_nm']:.1f} nm rms, "
            f"{after['ptv_nm']:.0f} nm PtV (noise {after['noise_rms_nm']:.1f} nm rms)")
        if "zernike_nm" in after:
            say("        SHSWorks Zernikes [nm, Noll RMS]: "
                + ", ".join(f"{k} {v:.1f}" for k, v in after["zernike_nm"].items()))
        np.save(out / "wf_flat.npy", after["vec"])
        log.update({"n_points": int(wfs.mask.sum()), "active": active.tolist(),
                    "n_modes_kept": n_kept, "history": history,
                    "before": {k: v for k, v in before.items() if k != "vec"},
                    "after": {k: v for k, v in after.items() if k != "vec"},
                    "stroke": stroke(flat, dm.max_cmd)})

        # ---- repeatability: back to zero, re-apply the saved flat
        if not a.no_repeat:
            live.stage = "STEP 9  repeatability: back to zero"
            dm.set_shape(dm.bias())
            z = measure(wfs, 2)
            live.stage = "STEP 9  repeatability: flat_cmd.txt re-applied"
            dm.set_shape(np.loadtxt(out / "flat_cmd.txt"))
            rep = measure(wfs, a.n_final)
            log["repeat"] = {"zero_rms_nm": z["rms_nm"], "flat_rms_nm": rep["rms_nm"],
                             "diff_rms_nm": rms(rep["vec"] - after["vec"]),
                             "zernike_nm": rep.get("zernike_nm")}
            say(f"STEP 9  repeatability: zero {z['rms_nm']:.1f} nm -> flat_cmd.txt re-applied "
                f"{rep['rms_nm']:.1f} nm rms; difference to STEP 8 {log['repeat']['diff_rms_nm']:.1f} nm rms")

        plots(out, wfs, before, after, flat, svals, n_kept, sens, active, history)
        s = log["stroke"]
        say(f"RESULT  WF (no piston/tip/tilt): {before['rms_nm']:.1f} -> {after['rms_nm']:.1f} nm rms, "
            f"{before['ptv_nm']:.0f} -> {after['ptv_nm']:.0f} nm PtV")
        say(f"RESULT  stroke w.r.t. factory flat (0): max|cmd| {s['max_abs']:.4f}, range {s['min']:+.4f}.."
            f"{s['max']:+.4f} (PtV {s['ptv']:.4f}), rms {s['rms']:.4f}, mean {s['mean']:+.4f}, "
            f"at clip {s['n_at_clip']}, above 80% of clip {s['n_above_80pct_clip']}")
    except BaseException as e:
        say(f"ABORTED: {type(e).__name__}: {e}")
        raise
    finally:
        (out / "summary.json").write_text(json.dumps(log, indent=1, default=float), encoding="utf-8")
        live.close()
        wfs.close()
        alpao.close()                                 # Reset: the flat is in flat_cmd.txt
        say(f"DM reset and released; results in {out}")


if __name__ == "__main__":
    main()
