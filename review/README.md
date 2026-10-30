# Independent review: instructions for the reviewer

The reviewer is a Claude session **separate from the bench and writing sessions** (role REVIEW, `CLAUDE.md`). It
starts from a clean context, so it does not share their assumptions. It checks that what the reports and
`reports/claims.md` say is true, reproducible and not overstated. It does not develop code, does not open any
instrument and is never in the lab.

Output of each round: `review/review_YYYYMMDD_<scope>.md`, with the reviewer's scripts and their outputs in
`review/checks/`. The writing session answers every finding in that file, fixes the reports and updates
`reports/claims.md`. The next round checks the answers.

`review/commento_report_output_fnumber.md` (external review of `reports/output_fnumber/output_fnumber.md`,
28 Oct status, Italian) is kept as is; its points are cited in the claims history.

## How to start a round

Open a new session in `C:\Users\labot\git\relay_align` and paste:

```text
You are the independent reviewer (REVIEW session) of the relay_align project, the LAS test-source bench
of the MORFEO LOR WFS. Read, in this order: CLAUDE.md, review/README.md (follow the "Reviewer rules"
and the "Checklist"), reports/claims.md, then the reports in scope, then the log sections and the
analysis scripts that the claims and reports cite. Scope of this round: <all claims | C-xx..C-yy |
reports/<topic>/<topic>.md>.

Your job is to find what is wrong, unproven or overstated, not to agree. Re-run the analysis scripts on
the stored data in data/ (read-only: write any output only under review/checks/) and recompute the
decisive numbers yourself, with your own code where it matters. Do not open any instrument (DM, cameras,
SHS/SHSWorks, stage) and do not start OpticStudio unless I say so.

Write your findings in review/review_<today YYYYMMDD>_<scope>.md in the format of review/README.md, and
your check scripts and outputs under review/checks/. Do not modify anything else: no code, reports,
claims, logs, data or bench files. Do not commit. Give me a short summary in <language>: the number of
findings per severity and the three most important.
```

## Reviewer rules

1. Write only in `review/` (the review file and `review/checks/`). Everything else is read-only.
2. Nothing in the lab: no instrument, no bench tool, no script that opens a device. Analysis scripts that open
   hardware are not re-run; their stored outputs are checked instead.
3. Every finding checkable: file and line or section, data path, command, number obtained against the number
   claimed.
4. Separate what was verified from what is suspected: "reproduced", "not reproduced (got X instead of Y)",
   "cannot check (reason)", "suspicious (reason)".
5. Independence: for the decisive claims (★ in the checklist) recompute with your own code, not by re-running the
   author's script only.
6. Sources are the repository (`reports/`, `logs/`, `data/`, `bench/`, scripts) and `references/`. Conversations are
   not a source.
7. Own computations of the reviewer are labelled as such; model values only from OpticStudio outputs already in
   `data/` (or a run the user authorised).

## Checklist for this bench

**A. Logs and data.** Do the run folders and files cited exist (`data/YYYYMMDD/...`)? Was the DM holding the
command the log says at that time (hold run logs; scripts reset the DM to zero on exit; two holders on 29 Oct)?
Are invalid periods (DM at zero, new SHSWorks software mask, saturated cameras, reduced flux) excluded? Data in
`data/` that no log mentions?

**B. Claims.** Does the evidence exist and produce the number? Is the status right and not too strong (MEASURED
only with script and valid data; own models at most PARTIAL; OpticStudio-only = HYPOTHESIS (model))? Do HYPOTHESIS
claims name a deciding test?

**C. F/# methods.** ★
- Cone scan: encoder scale (34304 counts/mm), valid positions, straight-line fit, F = 1 / (2 |k|) for the radius.
- Fresnel/Debye fit (`data/20261027/fresnel/fresnel_fit.py`): Fresnel number N = R_g / (2 F lambda), fit window
  (0.7-1.35 x R50), pupil amplitude model, assumed spectra, blur; dependence on window and pupil shape; quoted
  uncertainties purely statistical?; any validation on a known F/#?
- Fixed-level estimators: sign and size of the Fresnel bias; ratios c = F_Fresnel / F_50%.
- SHS: F = 50 mm / D, D from the 50 % edge on the raw frame (not the SHSWorks evaluation area), conjugation of the
  collimator, nominal focal length.
- OTF cut-off: compared with the right F/# (fast axis / sagittal for an elliptical pupil)?

**D. Mask sizing.** ★ Standoff geometry (foreshortening cos 15 deg, L = 2 (t + d) tan 15 deg), the bench scale
K = F x beam size, the calibration chosen (c = 0.950 vs membrane), `data/20261028/mask/mask_size.py` outputs
against the report tables; V x H vs major x minor conventions consistent.

**E. DM stroke and flats.** KL units (um RMS of surface; the 2x factor is an inference), stroke relative to the
membrane flat (`data/20261029/aberr/stroke_kl.py`), WF vs surface (factor 2), max / rms command, clip 0.3; saved
flats in `bench/` match their `.json` provenance.

**F. SR model.** Pixel-integrated Airy at the same sub-pixel position, F/# assumed (16.9 GC, 6.78 Alvium), pixel
pitch (4.65 / 2.74 um), Alvium undersampling, saturation; are SR values used as more than a ranking?

**G. SHS conventions.** SHS x = bench vertical, SHS y = plane of reflection; Noll RMS in nm WF, Zemax sign;
field 42 vs 43 vs own fit; terms removed (PTT, PTT + focus); same SHSWorks software pupil mask when values are
compared; noise level of the session; interferometer `ZernikeCmd` axes swapped / defocus sign opposite.

**H. Own computations vs OpticStudio.** Every model number traceable to an OpticStudio output (ray aiming Real,
file, configuration, stop, wavelength)? Own estimates (e.g. "~2.7 % explained") labelled and not presented as
model values? Paraxial numbers passed off as model?

**I. Reports.** Every number traceable "(log YYYYMMDD §n)"? Superseded values marked? Overclaims? Contradictions
between the three reports or with `reports/claims.md`? Figures legible and showing what the text says?

**J. Code.** Analysis choices that change the numbers (edge level, smoothing, region, centring, fit windows,
normalisation) stated? Obvious bugs? Which claims rest on untested code?

## Format of the review file

```markdown
# Review of <dd Mon YYYY>: scope <...>

Reviewer: independent session (REVIEW), repository at commit <hash> (+ uncommitted files read: <...>).
Checked: <...>. Not checked: <... and why>.

## Summary
- Findings: N (critical a, major b, minor c, note d)
- Most important: ...

## Findings

### R-<YYYYMMDD>-01 [critical|major|minor|note] <short title>
- Target: C-xx / reports/<topic>/<topic>.md §x / logs/YYYYMMDD_session.md §n / <file>:<line>
- Finding: ...
- Evidence: command, data path, number obtained vs claimed (check script: review/checks/<...>)
- Status of the check: reproduced | not reproduced | cannot check | suspicious
- Suggested action: ...

## Claims checked
| Claim | Result | Note |
|---|---|---|
```

**Severity**
- **critical**: a conclusion used for a decision (mask cut, mount change, target F/#) is wrong or unsupported;
- **major**: a wrong number, a status too strong, a missing important caveat or systematic;
- **minor**: imprecision that does not change a conclusion;
- **note**: suggestions (new methods, presentation).

## How the writing session answers

- Under each finding, in the review file: "**Answer** (<date>, <commit or 'uncommitted'>): accepted, fixed in
  <report §> / partly accepted, ... / rejected because ...". Nothing else in the review file is edited.
- Fixes to reports in their own pass, with a dated line at the top of the changed report; rebuild.
- `reports/claims.md`: status change if needed and a history line citing R-<YYYYMMDD>-nn.
- New measurements the review asks for become actions A-x (done by a BENCH session).
