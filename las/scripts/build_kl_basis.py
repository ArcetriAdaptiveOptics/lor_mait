# -*- coding: utf-8 -*-
"""Build a Kolmogorov KL mode-to-command matrix for ALPAO BAX699.

The 2026-10-15 influence functions were acquired on a Hadamard modal
base (opticalib IFFUNC.modal_base = hadamard). This script:

1. reads IMCube.fits (wavefront per Hadamard mode, already divided by
   the push-pull amplitude) and cmd_matrix.fits (actuator command of
   each Hadamard mode);
2. builds the pupil mask (True = invalid, the opticalib convention);
3. asks opticalib.dmutils.make_modal_base(..., basis="kl") for the
   least-squares Hadamard coefficients of each KL mode;
4. maps those coefficients back to actuator commands with cmd_matrix.

Each saved row is the 97-actuator command that reproduces one KL mode
of RMS 1, in the same wavefront unit as IMCube.fits. KL indices are
0-based: mode 0 is the first Kolmogorov mode (tip/tilt family), built
by opticalib from Noll Zernike 2 .. n+1.

usage:
  python scripts/build_kl_basis.py [--modes 96]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import types
from pathlib import Path

# opticalib imports the whole device stack. Stub the vendor SDKs that are
# not needed to generate a KL basis.
def _stub_vendor_sdks() -> None:
    def _pkg(name: str) -> types.ModuleType:
        mod = sys.modules.get(name)
        if mod is None:
            mod = types.ModuleType(name)
            sys.modules[name] = mod
        mod.__path__ = []  # type: ignore[attr-defined]
        mod.__package__ = name
        return mod

    rbf = types.ModuleType("rbfgpu")

    class _RBFInterpolator:
        def __init__(self, *args, **kwargs):
            pass

    rbf.RBFInterpolator = _RBFInterpolator
    sys.modules["rbfgpu"] = rbf

    vmb = types.ModuleType("vmbpy")
    for _name in ("VmbFeatureError", "VmbCameraError", "VmbTimeout"):
        setattr(vmb, _name, type(_name, (Exception,), {}))
    vmb.VmbSystem = type("VmbSystem", (), {"get_instance": staticmethod(lambda: None)})
    vmb.Camera = object
    vmb.Stream = object
    vmb.Frame = object
    vmb.AllocationMode = types.SimpleNamespace(
        AnnounceFrame=0, AllocAndAnnounceFrame=1
    )
    sys.modules["vmbpy"] = vmb

    pip = _pkg("pipython")
    pip.GCSDevice = object
    pip.GCSError = type("GCSError", (Exception,), {})
    _pkg("pipython.pidevice")
    _pkg("pipython.pidevice.interfaces")
    sock = _pkg("pipython.pidevice.interfaces.pisocket")
    sock.PISocket = object


_stub_vendor_sdks()

# Keep opticalib from creating a data tree against some other experiment.
os.environ["AOCONF"] = str(
    Path(r"C:\Users\labot\git\opticalib\opticalib\core\_configurations\configuration.yaml")
)

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits
from scipy.linalg import hadamard

from opticalib.dmutils import make_modal_base

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
IM_DIR = Path(
    r"C:\Users\labot\Downloads\BAX699_IM_20261015_134515-20261016T153621Z-1-001"
    r"\20261015_134515"
)
IF_DIR = Path(
    r"C:\Users\labot\Downloads\BAX699_IF_20261015_134515-20261016T153534Z-1-001"
    r"\20261015_134515"
)
OUT_DIR = ROOT / "las" / "calibration" / "KL_20261015"
# Drop singular values below this fraction of the largest one.
SV_RCOND = 1e-3
DM97_ROWS = (5, 7, 9, 11, 11, 11, 11, 11, 9, 7, 5)


def _load(path: Path) -> tuple[fits.Header, np.ndarray]:
    with fits.open(path) as hdul:
        data = np.array(hdul[0].data)
        hdr = hdul[0].header.copy()
    return hdr, data


def _pupil_mask(cube: np.ndarray) -> np.ndarray:
    """Boolean mask, True where the pixel is outside the pupil."""
    finite = np.isfinite(cube).all(axis=-1)
    spread = np.nanstd(np.where(np.isfinite(cube), cube, np.nan), axis=-1)
    valid = finite & np.isfinite(spread) & (spread > 0)
    return ~valid


def _hadamard_reference(n_acts: int) -> np.ndarray:
    """opticalib IFFCapturePreparation._create_hadamard_mat, (n_acts, n_acts)."""
    numb = math.ceil(math.log(n_acts, 2))
    full = hadamard(2**numb)
    return full[1 : n_acts + 1, 1 : n_acts + 1].astype(np.float64)


def _command_image(cmd: np.ndarray) -> np.ndarray:
    img = np.full((len(DM97_ROWS), max(DM97_ROWS)), np.nan)
    k = 0
    for r, n in enumerate(DM97_ROWS):
        pad = (max(DM97_ROWS) - n) // 2
        img[r, pad : pad + n] = cmd[k : k + n]
        k += n
    return img


def _reconstruct(W: np.ndarray, valid: np.ndarray, alpha: np.ndarray, shape) -> np.ndarray:
    frame = np.full(shape, np.nan, dtype=np.float64)
    frame[valid] = W.T @ alpha
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modes", type=int, default=96, help="number of KL modes")
    args = parser.parse_args()
    n_kl = args.modes

    print("loading IM cube and command matrix", flush=True)
    im_hdr, cube = _load(IM_DIR / "IMCube.fits")
    _, cmd = _load(IM_DIR / "cmd_matrix.fits")
    _, modes_list = _load(IM_DIR / "modes_list.fits")
    _, amplitude = _load(IM_DIR / "amplitude.fits")
    cmd = np.array(cmd, dtype=np.float64)
    modes_list = np.array(modes_list).astype(int).ravel()
    amplitude = np.array(amplitude, dtype=np.float64).ravel()

    if cube.ndim != 3 or cube.shape[-1] != cmd.shape[0]:
        raise SystemExit(f"unexpected shapes cube {cube.shape} cmd {cmd.shape}")

    # opticalib stores the modal base as (n_acts, n_modes), one command per column.
    href = _hadamard_reference(cmd.shape[0])
    diff_direct = float(np.max(np.abs(cmd - href)))
    diff_transposed = float(np.max(np.abs(cmd.T - href)))
    if diff_transposed < diff_direct:
        print(f"cmd_matrix matches the Hadamard base transposed (max abs {diff_transposed:.3g}); transposing")
        cmd = cmd.T
        diff_direct = diff_transposed
    else:
        print(f"cmd_matrix vs opticalib Hadamard base, max abs {diff_direct:.3g}")
    if cmd.shape[0] != cmd.shape[1]:
        raise SystemExit(f"cmd_matrix is not square: {cmd.shape}")
    n_acts, n_modes = cmd.shape
    if n_modes != cube.shape[-1]:
        raise SystemExit("cmd_matrix columns do not match IMCube modes")

    # Spot-check that the cube stacks the per-mode maps in the IF folder.
    _, mode0 = _load(IF_DIR / "mode_00000.fits")
    if mode0.shape != cube.shape[:2] or not np.allclose(
        np.nan_to_num(mode0), np.nan_to_num(cube[:, :, 0]), equal_nan=True
    ):
        # NaNs may differ in the fill; compare finite pixels only.
        both = np.isfinite(mode0) & np.isfinite(cube[:, :, 0])
        if not np.allclose(mode0[both], cube[:, :, 0][both]):
            raise SystemExit("IMCube[:,:,0] does not match mode_00000.fits")
    print(f"cube {cube.shape} {cube.dtype}  modes_list {modes_list[:3]}..{modes_list[-1]}  "
          f"amplitude {amplitude.min():.4g}..{amplitude.max():.4g}", flush=True)

    mask = _pupil_mask(cube)
    valid = ~mask
    n_pix = int(valid.sum())
    print(f"pupil pixels {n_pix} / {mask.size}  (mask True = invalid)", flush=True)
    if n_pix < n_modes:
        raise SystemExit("pupil has fewer pixels than modes")

    # W[k] is the pupil sampled wavefront of Hadamard mode k (per unit command).
    W = np.stack([np.nan_to_num(cube[:, :, k], nan=0.0)[valid] for k in range(n_modes)], axis=0)
    W = W.astype(np.float64, copy=False)
    s = np.linalg.svd(W, compute_uv=False)
    n_keep = int(np.sum(s > SV_RCOND * s[0]))
    print(f"interaction singular values: max {s[0]:.6g}  min {s[-1]:.6g}  "
          f"cond {s[0]/s[-1]:.6g}  kept {n_keep}/{n_modes} at rcond {SV_RCOND}", flush=True)

    rec = np.linalg.pinv(W, rcond=SV_RCOND)  # (n_pix, n_modes)
    print(f"calling opticalib.make_modal_base({n_kl}, basis='kl')", flush=True)
    m2c_h = np.asarray(make_modal_base(n_kl, mask, rm=rec, basis="kl"), dtype=np.float64)
    if m2c_h.shape != (n_modes, n_kl):
        raise SystemExit(f"unexpected make_modal_base shape {m2c_h.shape}, expected {(n_modes, n_kl)}")

    # Actuator command of KL mode j is the mix of Hadamard commands.
    m2c_acts = cmd @ m2c_h  # (n_acts, n_kl)
    # Same layout as bench/ZernikeCmd.fits: one command vector per row.
    kl_cmd = m2c_acts.T.copy()

    shape = cube.shape[:2]
    rms = np.empty(n_kl)
    for j in range(n_kl):
        produced = W.T @ m2c_h[:, j]
        rms[j] = float(np.sqrt(np.mean(produced**2)))

    sample = cube[valid, n_modes // 2]
    print(f"IM sample (mode {n_modes // 2}) rms {np.sqrt(np.mean(sample**2)):.6g}  "
          f"ptv {np.ptp(sample):.6g}", flush=True)
    print(f"KL command absmax {np.max(np.abs(kl_cmd)):.6g}  "
          f"rms {np.sqrt(np.mean(kl_cmd**2)):.6g}", flush=True)
    print(f"produced wavefront RMS per KL mode: "
          f"min {rms.min():.6g}  median {np.median(rms):.6g}  max {rms.max():.6g}", flush=True)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    hdr = fits.Header()
    hdr["DMNAME"] = "BAX699"
    hdr["CALDATA"] = "20261015_134515"
    hdr["BASIS"] = "KL"
    hdr["NMODES"] = n_kl
    hdr["NACTS"] = n_acts
    hdr["SVRCOND"] = SV_RCOND
    hdr["NSVKEEP"] = n_keep
    hdr["BUNIT"] = "ALPAO command per 1 RMS of IMCube wavefront"
    hdr["LAYOUT"] = "row j is the actuator command of KL mode j (0-based)"
    hdr["SRCIM"] = str(IM_DIR / "IMCube.fits")
    hdr["SRCCMD"] = str(IM_DIR / "cmd_matrix.fits")
    hdr["COMMENT"] = "make_modal_base basis=kl, then cmd_matrix @ coefficients"
    fits.PrimaryHDU(kl_cmd.astype(np.float64), header=hdr).writeto(
        OUT_DIR / "KLCmd.fits", overwrite=True
    )
    # IMCube samples are ~1e-6, i.e. metres, same convention as ZernikeCmd.fits.
    # Divide by 1e6 to command 1 µm RMS instead of 1 m RMS.
    hdr_um = hdr.copy()
    hdr_um["BUNIT"] = "ALPAO command per 1 um RMS (IMCube treated as metres)"
    fits.PrimaryHDU((kl_cmd / 1e6).astype(np.float64), header=hdr_um).writeto(
        OUT_DIR / "KLCmd_1um.fits", overwrite=True
    )
    fits.PrimaryHDU(mask.astype(np.uint8)).writeto(OUT_DIR / "kl_mask.fits", overwrite=True)
    fits.PrimaryHDU(s.astype(np.float64)).writeto(OUT_DIR / "im_singular_values.fits", overwrite=True)

    meta = {
        "dm": "BAX699",
        "calibration": "20261015_134515",
        "im_cube": str(IM_DIR / "IMCube.fits"),
        "if_folder": str(IF_DIR),
        "cube_shape": list(cube.shape),
        "im_header": {k: im_hdr[k] for k in im_hdr if k not in ("COMMENT", "HISTORY")},
        "modes_list": modes_list.tolist(),
        "amplitude": amplitude.tolist(),
        "hadamard_max_abs_diff": diff_direct,
        "pupil_pixels": n_pix,
        "frame_shape": list(shape),
        "n_kl": n_kl,
        "kl_index": "0-based; opticalib builds them from Noll Zernike 2..n_kl+1 and the Kolmogorov covariance",
        "sv_rcond": SV_RCOND,
        "n_sv_kept": n_keep,
        "singular_value_max": float(s[0]),
        "singular_value_min": float(s[-1]),
        "condition_number": float(s[0] / s[-1]),
        "command_absmax_per_metre": float(np.max(np.abs(kl_cmd))),
        "command_rms_per_metre": float(np.sqrt(np.mean(kl_cmd**2))),
        "command_absmax_per_mode_per_metre": np.max(np.abs(kl_cmd), axis=1).tolist(),
        "produced_rms": rms.tolist(),
        "um_file": "KLCmd_1um.fits = KLCmd.fits / 1e6, command for 1 micrometre RMS",
        "produced_rms_min": float(rms.min()),
        "produced_rms_median": float(np.median(rms)),
        "produced_rms_max": float(rms.max()),
        "command_layout": "KLCmd[j] is the 97-vector for KL mode j, same row layout as bench/ZernikeCmd.fits",
        "wavefront_unit": "whatever IMCube.fits stores; commands are per RMS = 1 in that unit",
        "formula": "alpha = pinv(W) @ kl_surface; actuator_cmd = cmd_matrix @ alpha",
    }
    # astropy headers are not JSON-safe (cards, bools). Keep a short subset.
    safe_hdr = {}
    for key in im_hdr:
        if key in ("COMMENT", "HISTORY", ""):
            continue
        val = im_hdr[key]
        if isinstance(val, (str, int, float, bool)):
            safe_hdr[key] = val
        else:
            safe_hdr[key] = str(val)
    meta["im_header"] = safe_hdr
    (OUT_DIR / "kl_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    n_show = min(16, n_kl)
    ncols = 4
    nrows = int(math.ceil(n_show / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(12, 3 * nrows), constrained_layout=True)
    axes = np.atleast_1d(axes).ravel()
    finite_rms = []
    for j in range(n_show):
        frame = _reconstruct(W, valid, m2c_h[:, j], shape)
        vmax = np.nanpercentile(np.abs(frame), 99)
        im = axes[j].imshow(frame, cmap="RdBu_r", vmin=-vmax, vmax=vmax, origin="lower")
        axes[j].set_title(f"KL {j}  cmd rms {np.sqrt(np.mean(kl_cmd[j]**2)):.3g}")
        axes[j].set_xticks([])
        axes[j].set_yticks([])
        fig.colorbar(im, ax=axes[j], fraction=0.046)
        finite_rms.append(rms[j])
    for ax in axes[n_show:]:
        ax.axis("off")
    fig.suptitle("BAX699 KL modes reproduced by the DM (IMCube wavefront unit, RMS target 1)")
    fig.savefig(OUT_DIR / "kl_modes_preview.png", dpi=120)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    axes[0].semilogy(np.arange(1, n_modes + 1), s / s[0], "o-")
    axes[0].axhline(SV_RCOND, color="r", ls="--", label=f"rcond {SV_RCOND}")
    axes[0].set_xlabel("singular value index")
    axes[0].set_ylabel("s / s0")
    axes[0].set_title("Hadamard interaction matrix")
    axes[0].legend()
    axes[1].semilogy(np.arange(n_kl), np.sqrt(np.mean(kl_cmd**2, axis=1)), "o-")
    axes[1].set_xlabel("KL mode (0-based)")
    axes[1].set_ylabel("actuator-command RMS")
    axes[1].set_title("command per unit wavefront RMS")
    fig.savefig(OUT_DIR / "kl_conditioning.png", dpi=120)
    plt.close(fig)

    n_cmd = min(6, n_kl)
    fig, axes = plt.subplots(1, n_cmd, figsize=(2.4 * n_cmd, 3.2), constrained_layout=True)
    axes = np.atleast_1d(axes)
    for j in range(n_cmd):
        img = _command_image(kl_cmd[j])
        vmax = np.nanmax(np.abs(img))
        im = axes[j].imshow(img, cmap="RdBu_r", vmin=-vmax, vmax=vmax, origin="upper")
        axes[j].set_title(f"KL {j}")
        axes[j].set_xticks([])
        axes[j].set_yticks([])
        fig.colorbar(im, ax=axes[j], fraction=0.046)
    fig.suptitle("Actuator command for KL RMS = 1 (IMCube unit)")
    fig.savefig(OUT_DIR / "kl_commands_preview.png", dpi=120)
    plt.close(fig)

    print(f"wrote {OUT_DIR / 'KLCmd.fits'} shape {kl_cmd.shape}", flush=True)


if __name__ == "__main__":
    main()
