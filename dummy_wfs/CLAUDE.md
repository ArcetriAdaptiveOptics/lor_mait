# Dummy LOR bench: bench recap

Read this before any Dummy LOR action (since late Nov 2026; user, 4 Dec 2026; keep it current). The common rules are
in the root `CLAUDE.md`, the description of the bench in `dummy_wfs/README.md`.

Layout (user, 4 Dec 2026): Alvium G1-2040m at the focal plane of the reference wavefront sensor (REF WFS), after the
lenslet array; S330 as pupil steering mirror (PSM); L505 as FCO (focus compensator); Allied G-034 camera at the focal
plane of the low-order wavefront sensor (LO WFS). Configuration: `dummy_wfs/config/lab_config.yaml`.

Tools: `dummy_wfs/tools/alvium_viewer.bat` (live view, Mono8, crosshair), `dummy_wfs/tools/alvium_link_test.bat`
(1500-byte vs jumbo packets, run folder in `data/`); in code `lor_mait.dummy_wfs.alvium.ref_wfs_camera()`.


Only what is recorded so far; IPs, drivers and settings of the other devices go here when they are first used.

| device | what / where | how we drive it | settings known to work |
|---|---|---|---|
| **Source** | HeNe on 4 Dec (user) | - | - |
| **Alvium G1-2040m** | focal plane of the REF WFS, after the lenslet array; 192.168.35.114, ID `DEV_000A471E5F3E`, serial 04T38, firmware 11.0.9CF0C21E; lab PC card "Ethernet 3" (Realtek PCIe GbE, 192.168.35.111) with **Jumbo Frame 9014 bytes, MTU 9000** since 4 Dec | Vimba 6.0 / VimbaPython 1.2.1 (conda env `bronte`); select by ID and check the IP; run `GVSPAdjustPacketSize` at every open (the packet size is volatile, 1500 after power-off); keep only `FrameStatus.Complete` frames | 4 Dec, Mono8 4512 x 4512, exposure 4987 us, free run: **9000-byte packets, no throughput limit: 61/61 frames complete, 0 packets lost, 5.96 frames/s; with the 100 MB/s limit: 61/61, 4.78 frames/s; with 1500-byte packets 46/69 complete** (log 20261204 §2, `data/20261204/alvium_jumbo/`). Whether to keep the 100 MB/s limit of the LAS row on this bench is open |
| **S330** | pupil steering mirror (PSM) | not yet driven from this repo | - |
| **L505** | FCO | not yet driven from this repo | - |
| **Allied G-034** | focal plane of the LO WFS; **disconnected on 4 Dec** (HeNe in use) | not yet driven from this repo | - |

