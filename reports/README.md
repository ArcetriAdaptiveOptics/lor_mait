# Reports

Per-topic reports rebuilt from the session logs (`logs/`) at the end of each working day (rules: `CLAUDE.md`).
Build: `python reports/build_reports.py` (Markdown -> HTML, PDF via Edge, `*_artifact.html` with embedded figures).

Logs, reports and claims are common to the two benches (LAS and Dummy LOR); every topic and every new claim names
its bench. Reports written before 4 Dec 2026 use the relay_align paths: `bench/` is now `las/calibration/`,
`lab/` is `las/config/`, `out/` is `las/sim/`, `tools/` is `las/tools/`, `scripts/<LAS script>` is `las/scripts/`,
`relay_align/lab/` is `lor_mait/las/` (map in the root `README.md`).

| topic | bench | source | PDF | online (claude.ai artifact, private until shared) | status |
|---|---|---|---|---|---|
| Output F-number: methods, results, model comparison, DM-mask sizing | LAS | [output_fnumber.md](output_fnumber/output_fnumber.md) | [PDF](output_fnumber/output_fnumber.pdf) | <https://claude.ai/artifact/SCpz3ap7SJKEH9TdmEsi4z> | 2 Dec 2026 |
| Output F-number on the final layout: one campaign, all methods (part 1: run A, lamp) | LAS | [fnumber_final_layout.md](fnumber_final_layout/fnumber_final_layout.md) | [PDF](fnumber_final_layout/fnumber_final_layout.pdf) | <https://claude.ai/artifact/H1eM7pgCSLkWstHGe2ZKHj> | 2 Dec 2026 |
| DM BAX699: calibration, flattening, stability, DM in the relay | LAS | [dm_calibration.md](dm_calibration/dm_calibration.md) | [PDF](dm_calibration/dm_calibration.pdf) | <https://claude.ai/artifact/8wyTJ6YDdSFrQWiz1hTNwf> | 11 Nov 2026 |
| LAS bench: layout, FARO metrology, alignment, DM centring | LAS | [bench_alignment.md](bench_alignment/bench_alignment.md) | [PDF](bench_alignment/bench_alignment.pdf) | <https://claude.ai/artifact/PPpoQDoZcqGaaExefmVFtC> | 6 Nov 2026 |
| SHS noise and stability: noise per frame, averaging, the same state across sessions, what moves the result (frozen SHSWorks configuration in Appendix A) | LAS | [shs_repeatability.md](shs_repeatability/shs_repeatability.md) | [PDF](shs_repeatability/shs_repeatability.pdf) | <https://claude.ai/artifact/B14KP5UCiji89UMUSqsx7r> | 12 Nov 2026 |
| Dummy LOR REF WFS: drivers, calibrations and alignment (lenslet pitch, FCO and PSM calibrations, FCO axis, pupil centring), 4-10 Dec | Dummy LOR | [dummy_refwfs.md](dummy_refwfs/dummy_refwfs.md) | [PDF](dummy_refwfs/dummy_refwfs.pdf) | <https://claude.ai/artifact/CADJjjEWCPevRm3CWDbAf8> | new 10 Dec 2026 |

Earlier reports (frozen): [archive/](archive/README.md) — summary 20-23 Oct (EN, PDF + Claude Docs), F/# summary 26-27 Oct (IT).

Other documents in this folder (written by the writing session; method in `.claude/skills/lor-mait-workflow/`):

| file / folder | what | name |
|---|---|---|
| [claims.md](claims.md) | claims register: every conclusion with ID C-xx, status, evidence, history; state of knowledge; actions A-x. The reports are snapshots, the register says what holds today | – |
| [plans/](plans/) | plan of a bench session, written before it | `YYYYMMDD_<what>.md` |
| [tasks/](tasks/) | briefs for separate sessions | `YYYYMMDD_<topic>.md` |
| [summaries/](summaries/) | phase summaries | `YYYYMMDD.md` |
| `compendium/` (later) | the whole knowledge by subject, with its `PROMPT.md` | – |

Independent reviews of these reports are in [../review/](../review/README.md). In git: the Markdown, `fig/` and
`archive/`; the topic HTML / PDF are rebuilt and not committed.
