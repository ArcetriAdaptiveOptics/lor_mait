# Reports

Per-topic reports rebuilt from the session logs (`logs/`) at the end of each working day (rules: `CLAUDE.md`).
Build: `python reports/build_reports.py` (Markdown -> HTML, PDF via Edge, `*_artifact.html` with embedded figures).

| topic | source | PDF | online (claude.ai artifact, private until shared) | status |
|---|---|---|---|---|
| Output F-number: methods, results, model comparison, DM-mask sizing | [output_fnumber.md](output_fnumber/output_fnumber.md) | [PDF](output_fnumber/output_fnumber.pdf) | <https://claude.ai/artifact/SCpz3ap7SJKEH9TdmEsi4z> | 2 Dec 2026 |
| Output F-number on the final layout: one campaign, all methods (part 1: run A, lamp) | [fnumber_final_layout.md](fnumber_final_layout/fnumber_final_layout.md) | [PDF](fnumber_final_layout/fnumber_final_layout.pdf) | <https://claude.ai/artifact/H1eM7pgCSLkWstHGe2ZKHj> | 2 Dec 2026 |
| DM BAX699: calibration, flattening, stability, DM in the relay | [dm_calibration.md](dm_calibration/dm_calibration.md) | [PDF](dm_calibration/dm_calibration.pdf) | <https://claude.ai/artifact/8wyTJ6YDdSFrQWiz1hTNwf> | 11 Nov 2026 |
| LAS bench: layout, FARO metrology, alignment, DM centring | [bench_alignment.md](bench_alignment/bench_alignment.md) | [PDF](bench_alignment/bench_alignment.pdf) | <https://claude.ai/artifact/PPpoQDoZcqGaaExefmVFtC> | 6 Nov 2026 |
| SHS noise and stability: noise per frame, averaging, the same state across sessions, what moves the result (frozen SHSWorks configuration in Appendix A) | [shs_repeatability.md](shs_repeatability/shs_repeatability.md) | [PDF](shs_repeatability/shs_repeatability.pdf) | <https://claude.ai/artifact/B14KP5UCiji89UMUSqsx7r> | 12 Nov 2026 |

Earlier reports (frozen): [archive/](archive/README.md) — summary 20-23 Oct (EN, PDF + Claude Docs), F/# summary 26-27 Oct (IT).

Other documents in this folder (written by the writing session; method in `.claude/skills/relay-align-workflow/`):

| file / folder | what | name |
|---|---|---|
| [claims.md](claims.md) | claims register: every conclusion with ID C-xx, status, evidence, history; state of knowledge; actions A-x. The reports are snapshots, the register says what holds today | – |
| [plans/](plans/) | plan of a bench session, written before it | `YYYYMMDD_<what>.md` |
| [tasks/](tasks/) | briefs for separate sessions | `YYYYMMDD_<topic>.md` |
| [summaries/](summaries/) | phase summaries | `YYYYMMDD.md` |
| `compendium/` (later) | the whole knowledge by subject, with its `PROMPT.md` | – |

Independent reviews of these reports are in [../review/](../review/README.md). In git: the Markdown, `fig/` and
`archive/`; the topic HTML / PDF are rebuilt and not committed.
