# Review of 30 Oct 2026: scope all reports + claims at commit a4d2135

Reviewer: independent session (REVIEW), repository at commit **a4d2135** (working copy not used for report text: `git show a4d2135:reports/...`). Uncommitted files read: none for report body; stored `data/` and `bench/` used for recomputation (read-only). Outputs only under `review/checks/`.

Checked: `reports/claims.md`; `reports/output_fnumber/output_fnumber.md`; `reports/dm_calibration/dm_calibration.md`; `reports/bench_alignment/bench_alignment.md`; external review answers in `review/commento_report_output_fnumber.md`; decisive scripts/JSON under `data/20261027/fresnel/`, `data/20261028/mask/`, `data/20261028/otf/`, `data/20261029/aberr/`, `data/20261029/shs_mask/`, `bench/flat_*.json`; own recomputation in `review/checks/check_a4d2135.py` → `check_a4d2135_results.json`.

Not checked: full re-fit of Fresnel/Debye from FITS frames (only stored `fresnel_fit_*.json`); OpticStudio re-runs; any instrument; working-tree report edits after a4d2135 (writing session in progress).

## Summary

- Findings: **8** (critical 0, major 3, minor 4, note 1)
- Most important:
  1. `dm_calibration` and `bench_alignment` still state mount stress as traced/proven while C-25 is HYPOTHESIS (A-15 incomplete).
  2. Claims C-06 gives design-mask size as `20.6 x 19.7` without V×H labels — opposite order to the report convention.
  3. Actions A-5 / A-12 (and part of A-15 for `output_fnumber`) are already done in the F/# report at this commit but remain open in the register.

## Findings

### R-20261030-01 [major] Reports still assert mount stress as proven (vs C-25 HYPOTHESIS)

- Target: C-25 / `reports/dm_calibration/dm_calibration.md` §1 / `reports/bench_alignment/bench_alignment.md` §1, §8.3 / A-15
- Finding: At a4d2135 the register correctly keeps C-25 as **HYPOTHESIS** (two changes not separated; second loosening on the new SHSWorks mask left Z6 ~unchanged). The two reports still say the aberration “was traced to **mount stress**” (`dm_calibration` summary; `bench_alignment` summary and §8.3 conclusion). C-16’s Alvium correction was applied in `dm_calibration` / `bench_alignment` §8.1, but A-15’s “traced to” wording was not. `output_fnumber` was revised 30 Oct; these two reports still carry status line “29 Oct”.
- Evidence: `git grep "traced to" a4d2135 -- reports/`; C-25 history explicitly notes the overclaim; monitor `data/20261029/aberr/monitor_174524/zernikes.csv` Z6 from −111 to −95/−123 nm.
- Status of the check: **reproduced** (wording vs register)
- Suggested action: Rewrite §1 / §8.3 (and the stroke-gain wording that assumes C-25) to match C-25/C-26 HYPOTHESIS; mark A-15 progress; dated line at top of both reports.

### R-20261030-02 [major] Claims C-06 mask dimensions unlabeled / swapped vs V×H

- Target: C-06 / `reports/output_fnumber/output_fnumber.md` conventions / A-15 (dimension convention)
- Finding: C-06 states “design mask **(20.6 x 19.7 mm)**” with no axis labels. The F/# report (after the external review) adopts **V × H** = **19.7 × 20.6**. The claim order is the old major×minor (H×V). With a mechanic in the loop this is the same class of risk the external review flagged.
- Evidence: `git show a4d2135:reports/claims.md` C-06 vs report header “V x H” and §4.5.
- Status of the check: **reproduced**
- Suggested action: Rewrite C-06 (and any other unlabeled sizes) as `19.7 x 20.6 mm (V x H)`; history line citing this finding.

### R-20261030-03 [major] Register actions lag fixes already in `output_fnumber` at a4d2135

- Target: A-5, A-12, A-15 / C-07 history / `output_fnumber` header (30 Oct revision)
- Finding: At this commit `output_fnumber` already: (i) corrects standoff prediction to **1.086 / 1.170** and attributes 1.076/1.163 to an inline slip, not `mask_size.py` (A-5); (ii) compares OTF envelope to **F_V = 14.86** (A-12); (iii) prefers the membrane calibration and answers the external review point-by-point. Actions A-5 and A-12 are still listed open; C-07 history still says “Deciding: re-check `mask_size.py` (A-5)”. Own check: `mask_size.json` L = 1.928 mm, t+d = 3.598 mm; at t+d = 3.4 mm axis ratio 1.086 and mask/membrane 1.170 via `22.5 / sqrt(V (H−L))` — matches the corrected report (`review/checks/check_a4d2135.py`).
- Evidence: report header dated 30 Oct; claims Actions list; check script standoff block.
- Status of the check: **reproduced**
- Suggested action: Mark A-5 and A-12 DONE with date and R- id; update C-07 history; keep A-15 open until R-20261030-01 is fixed in the other two reports.

### R-20261030-04 [minor] Stroke gain uses surface = WF/2 without cos(15°)

- Target: C-26 / `dm_calibration` §6.6 / `stroke_gain_45deg.json`
- Finding: Note in the JSON says “DM surface = WF / 2 (reflection, ~normal incidence)”. On the DM the AOI is 15°, so OPD ≈ 2 h cos θ and h ≈ WF / (2 cos 15°) ≈ 1.035 × (WF/2). Own recompute of Z5–Z11 RMS matches the file (102.4 / 33.2 nm → 51.2 / 16.6 nm surface with /2). The −2/3 fraction is unchanged; absolute nm are ~3–4 % low if quoted as surface stroke.
- Evidence: `review/checks/check_a4d2135_results.json` stroke_gain; geometry of the relay.
- Status of the check: **reproduced** (arithmetic); cos factor **suspicious** as omitted systematic
- Suggested action: Label the /2 as approximate at 15°, or use / (2 cos 15°); keep C-26 HYPOTHESIS.

### R-20261030-05 [minor] “Membrane calibration more reliable” vs absolute Fresnel residual

- Target: C-09 / `output_fnumber` §6.3 / ext. review §2
- Finding: Stored residuals: LED ring 0.42 µm RMS, membrane (halogen) **1.64 µm**, design mask **3.98 µm** (`fresnel_fit_*.json`). Preferring membrane over the design-mask fit for a *round* new mask is fair (c = 0.979 vs 0.950; round stop). It is not “the best Fresnel fit on the bench” — the ring is cleaner. The membrane K also mixes a different source (halogen) than the ring (LED).
- Evidence: `data/20261027/fresnel/fresnel_fit_fn_scan_*.json` `rms_resid_um`
- Status of the check: **reproduced**
- Suggested action: One sentence in §6.3 that reliability here means round-pupil c, not lowest residual; ring remains a third K if needed after A-2.

### R-20261030-06 [minor] Ring “~22.7 mm → +5.2 %” is scale-choice dependent

- Target: C-03 / `output_fnumber` §5 / ext. review §3
- Finding: With model F 14.78 scaled by 23/22.7, own gap is **+5.64 %**, not +5.2 %. The review’s 1.017 factor (→ +5.2 %) is a specific choice among the 1.2–2.2 % beam undersize. Qualitative conclusion (ring and membrane gaps can meet near ~5 %) holds; the “5.2 %” figure should not be over-precise.
- Evidence: check script; report beam 22.72 × 21.73 vs 23.00 × 22.22
- Status of the check: **suspicious** (number), conclusion direction OK
- Suggested action: Quote a range (~5.2–5.7 %) or wait for the caliper (A-2).

### R-20261030-07 [minor] `bench/flat_shs_20261029.json` has a UTF-8 BOM

- Target: C-19 provenance / `bench/flat_shs_20261029.json`
- Finding: File begins with bytes EF BB BF. `json.load` without `utf-8-sig` fails. Content and pairing with `.fits` are fine (BOM-aware load works). `flat_gc_20261029.json` has no BOM.
- Evidence: `open(...,'rb').read(3)`; check script crash before utf-8-sig
- Status of the check: **reproduced**
- Suggested action: Rewrite the JSON as UTF-8 without BOM (WRITING/BENCH hygiene).

### R-20261030-08 [note] Fresnel method still unvalidated on a known F/#; stored F values OK

- Target: C-01 / A-6 / A-7
- Finding: Stored Fresnel F values match the reports (LED 15.816≈15.82, membrane 15.859≈15.86, design mask 18.086≈18.09). SHS F = 50/(0.075 D_lenslets) reproduces 17.45 / 17.46. Mask table V×H for K already including c reproduces 20.2×22.8 and 20.8×23.4. Expected F for 20.2×22.8: 16.89 (design-mask K) / 17.38 (membrane K). These do **not** replace A-7 (known F#) or a full systematic window/pupil study (A-6). Register statuses PARTIAL/OPEN/HYPOTHESIS on C-01/C-09/C-11 are appropriate.
- Evidence: `review/checks/check_a4d2135.py`
- Status of the check: **reproduced** (stored numbers); method validation **cannot check** without new bench data
- Suggested action: Keep A-1, A-6, A-7 priority; no status inflation.

## Claims checked

| Claim | Result | Note |
|---|---|---|
| C-01 | OK as PARTIAL | Stored Fresnel F OK; no known-F# test; ± in tables statistical; §3.4 budget is estimate |
| C-02 | OK as MEASURED (gap) | 7.04 / 4.96 / 7.37 % reproduced; systematics shared with C-01 |
| C-03 | OK as OPEN | ~4 % unexplained; ring 5.2 % story → R-06 |
| C-04 | OK as MEASURED | SHS scale caveats; F=50/D arithmetic OK |
| C-05 | OK as PARTIAL | OTF envelope 15.3–16.0 and PSF 16.54 / χ²≈433 reproduced from `otf_spot_141943`; A-12 text fixed in report |
| C-06 | **wording issue** | Physics MEASURED; dimension order → R-02 |
| C-07 | OK as HYPOTHESIS | Geometry numbers OK after 30 Oct fix; A-5 should close → R-03 |
| C-08 | OK as REFUTED | c_mask 0.950, c_memb 0.979 from stored F / F_50 |
| C-09 | OK as OPEN | Cut used design-mask cal; report now prefers membrane — claim body could say so; A-1 decides |
| C-10 | OK as PARTIAL | SHS 17.45 / 17.46, axis ratio 1.006 reproduced |
| C-11 | OK as HYPOTHESIS | Pending cone scan |
| C-12 | OK as UNVERIFIED | User estimate only |
| C-13–C-14 | not re-derived | Early KL / stability; out of today’s recomputation depth |
| C-15–C-20 | mostly OK | 18:48 SR/Z from `measure_184814/result.json` match; stroke KL reproduced; C-16 OPEN consistent; C-25/26 overclaim in *reports* not in register → R-01 |
| C-21 | OK as MEASURED | Tape/FARO citations not re-measured |
| C-22 | OK as PARTIAL | Hole offsets +0.59/+0.28 % and +1.14/+0.49 % reproduced |
| C-23 | OK as HYPOTHESIS (model) | Not re-run OpticStudio |
| C-24 | OK as PARTIAL | Monitors exist; separation caveat correct |
| C-25 | OK as HYPOTHESIS | Reports disagree → R-01 |
| C-26 | OK as HYPOTHESIS | Arithmetic OK; cos(15°) → R-04 |
| C-27–C-30 | OK | Artefacts / DM-zero; hold logs present; not re-opened hardware |

## Checklist (abbrev.)

| Item | Result |
|---|---|
| A. Cited data paths | Present for decisive 27–29 Oct products used above |
| B. Claim statuses | Generally right; C-06 labels and A-5/A-12 lag → R-02, R-03 |
| C. F/# methods ★ | Cone F=1/(2\|k\|) and Fresnel N in script docstring consistent; stored F OK; encoder 34304 in `fn_scan.py` / lab config; no independent FITS re-fit |
| D. Mask sizing ★ | `mask_size.py` / JSON match report tables; standoff prediction 1.086/1.170 OK |
| E. DM stroke / flats | KL stroke vs membrane flat reproduced; flats + provenance JSON OK (BOM on SHS flat) |
| F. SR model | Used as ranking in reports; own model — statuses PARTIAL where appropriate |
| G. SHS conventions | Not deep-checked beyond F and hole centring |
| H. Own vs OpticStudio | Gaps labelled; own estimates in stroke/mask |
| I. Reports vs claims | **Conflict on C-25 wording**; F/# report ahead of the other two and of some actions |
| J. Code | Fresnel window/pupil dependence untested (known); mask_size does not compute the 1.076 prediction (inline error) — confirmed |

## Check artifacts

- `review/checks/check_a4d2135.py`
- `review/checks/check_a4d2135_results.json`
- `review/checks/check_a4d2135_stdout.txt`
