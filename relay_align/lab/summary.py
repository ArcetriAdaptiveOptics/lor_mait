# -*- coding: utf-8 -*-
"""End-of-session summary: a small HTML page next to the JSON log."""

from __future__ import annotations

import html
from pathlib import Path

__author__ = "relay_align contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"

KEEP = ("connect", "exposure", "hole_reference", "poke", "focus_scan", "best_focus_no_lens",
        "field_lens_check", "lo_spot", "step_done")


def write_summary(lab) -> Path:
    rows = []
    for ev in lab.events:
        if ev["kind"] not in KEEP:
            continue
        data = {k: v for k, v in ev.items() if k not in ("t", "kind")}
        rows.append(f"<tr><td>{ev['t']}</td><td>{ev['kind']}</td>"
                    f"<td><code>{html.escape(str(data))[:400]}</code></td></tr>")
    last = {}
    for ev in lab.events:
        if ev["kind"] == "measure":
            last.update(ev["values"])
    final = "".join(f"<tr><td>{k}</td><td>{v:.2f}</td></tr>" for k, v in sorted(last.items()))
    page = f"""<!doctype html><meta charset="utf-8"><title>Alignment session {lab.log_dir.name}</title>
<style>body{{font:14px sans-serif;margin:24px;max-width:1000px}}td{{padding:3px 8px;border-bottom:1px solid #ddd}}
code{{font-size:12px}}</style>
<h1>DSM_LAS alignment session {lab.log_dir.name}</h1>
<p>{'SIMULATION' if lab.bench is not None else 'Lab bench'} · full log: session.jsonl</p>
<h2>Last measured values</h2><table>{final}</table>
<h2>Key events</h2><table>{''.join(rows)}</table>"""
    path = lab.log_dir / "summary.html"
    path.write_text(page, encoding="utf-8")
    lab.log("summary", path=str(path))
    return path
