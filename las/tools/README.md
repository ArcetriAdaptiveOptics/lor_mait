# Bench tools (double-click)

All launchers use the `relay_align_lab` env through `_env.bat` and open our devices by IP only.
Run folders go to `data/YYYYMMDD/YYYYMMDD_HHMMSS_<tag>/`. Windows open at the top left of the work area (the taskbar of this PC is on the left).

| launcher | what it does | code |
|---|---|---|
| `alvium_crosshair.bat` | Alvium G1-2040m (camera 1, 192.168.35.114) live view, full frame fitted to the screen, with the saved crosshairs (`lab/cam1_crosshairs.yaml`): spot offset from the active crosshair (tip-tilt reference), 2x zoom, exposure (**Auto** if the spot is saturated), snapshot | `relay_align/lab/cam_viewer.py` |
| `gc_stage.bat` | GC1350 (192.168.34.111) live view, **pupil** view (beam edge, illumination, hole shadow vs `lab/gc_pupil_ref.yaml`) or **spot** view (focal spot, linear + log); MTS50 stage box: read, Home, move to, +- step, presets *focus 5 mm* / *pupil 45 mm*, Stop | `relay_align/lab/gc_pupil_viewer.py` |
| `shutter.bat` | SH05R/M shutter on the KSC101 (serial 68800503, via the EX6002 USB server): **Open**, **Close**, **Read**. Darks are taken from the viewers (**Dark** button in the shutter box of `alvium_crosshair.bat` and `gc_stage.bat`) | `relay_align/lab/ksc101.py` |
| `bench_power.bat` | Bench mains via the **Meross MSS210** plug (Meross cloud): `status`, `on`, `off` (asks to type SPEGNI BANCO; refuses while a program holds the DM). **Off only at the end of the work: the DM cannot be switched on again remotely.** The MSS425E of the same account is never touched. Credentials in `%USERPROFILE%/.lor_mait/secrets/meross.env` (outside the repository; see the root README, "Credentials") | `relay_align/lab/meross_plug.py` |
| `shs_golden.bat` | SHS frozen configuration (`lab/shs_golden/golden.yaml`): with no argument **apply** it to SHSWorks (import `golden.par`, camera gain 1 via GenICam, exposure, every value read back); `check` compares only; `measure 20 tag` takes a dark with the shutter and 20 gated frames into `data/YYYYMMDD/<stamp>_shs_<tag>/`. Run it at the start of every SHS session (log 20261105, report `shs_repeatability`) | `relay_align/lab/shs_golden.py` |
| `uvc_viewer.bat` | UVC webcam (Sony IMX415, no lens; via the EX6002 port 4 or the PC USB) live view **for diagnostics only**: red channel or luminance, linear / log stretch, saturated pixels in orange, spot centroid and size, reference cross (click or "Set ref = spot") and offset, 4x zoom, exposure in powers of 2 (**Auto**), **Snapshot** (FITS + PNG in `data/YYYYMMDD/<stamp>_uvc_viewer/`). Says which format arrives: through the EX6002 only 640x480 is uncompressed, larger sizes come as JPEG. Runs in the `plico` env (OpenCV) | `relay_align/lab/uvc_viewer.py` |
| `dm_flat.bat` | ALPAO DM97-25 BAX699 (192.168.34.112): pick a command (default: the last one held; or Browse a `.fits` / `.txt`), actuator map and statistics, **Apply and hold**, **Release** | `relay_align/lab/dm_flat_gui.py` |

Notes
- **Stage.** It is opened for each move and released afterwards. Kinesis must be closed while you move it. After a power cycle of the KDC101 the stage is not homed: press **Home** once (it runs to 0 mm, the extra-focal end). The output focus is at x ~ 4.5-5 mm.
- **USB server (EX6002, 192.168.34.115).** The KSC101 (shutter) and the KDC101 (stage) are behind it. The vendor "USB Server" utility connects both at Windows start-up ("Connetti dispositivo automaticamente" on each device, "Esegui all'avvio del PC"). If a tool says "not seen by this PC", open the utility and connect the device. Only one PC can hold a device. Kinesis must be closed.
- **Shutter and darks.** The shutter is closed when not powered. **Dark** (viewers) closes it, drops one frame, averages N frames at the current exposure (the GC auto exposure is paused meanwhile), reopens it and saves `dark_mean.fits` + `dark.json` in `data/YYYYMMDD/<stamp>_cam1_dark/` or `_gc_dark/`. "subtract dark" changes the displayed image only; the analysis and the snapshots stay raw (the snapshot json names the dark).
- **DM.** The DM holds the command only while the window is open; closing it or pressing Release resets the DM to zero.
  - Only one program may hold the DM. If `scripts/dm_hold.py` is running, the window shows it in red and offers to stop it (STOP file).
  - Commands are clipped to `devices.dm.max_cmd` (0.3) from `lab/lab_config.yaml`.
- **GC1350 packets.** On 29 Oct, after the power cycle, every frame arrived incomplete with 9000 B packets and complete with 8228 B packets. The viewer now steps the packet size down by itself after 3 incomplete frames.
- Options are passed through, e.g. `gc_stage.bat --x 45` (move at start), `alvium_crosshair.bat --scale 6`, `dm_flat.bat path\to\flat.fits`.
