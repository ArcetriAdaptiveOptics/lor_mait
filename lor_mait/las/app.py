# -*- coding: utf-8 -*-
"""Guided alignment window (guietta / PyQt5).

usage: python -m lor_mait.las.app [--simulate] [--config lab/lab_config.yaml]
                                     [--guide guide/dsm_las_student_guide.yaml]

Left: what to do and why. Right: what the instruments see. The Next button
unlocks only when the goal of the step is reached.
"""

from __future__ import annotations

import argparse
import html
import traceback

import numpy as np

from lor_mait.las.procedure import Prompt, run_step
from lor_mait.las.session import ROOT, build
from lor_mait.paths import las_config, LAS

__author__ = "lor_mait contributors"
__version__ = "0.1.0"
__date__ = "2026-10-11"

CSS = """<style>
body{font-family:Arial,Segoe UI,sans-serif;font-size:11pt;color:#1d2127}
h2{font-size:15pt;margin:0 0 6px 0} h3{font-size:11pt;margin:12px 0 4px 0;color:#2a5a9a}
.why{background:#eef4fb;padding:8px;border-radius:4px} li{margin:2px 0}
.goal{background:#eaf6ee;padding:6px;border-radius:4px}</style>"""


def step_html(spec: dict, i: int, n: int) -> str:
    li = lambda xs: "<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in xs) + "</ul>"
    return (f"{CSS}<h2>Step {i + 1} of {n} &mdash; {html.escape(spec['title'])}</h2>"
            f"<div class='why'><b>Why:</b> {html.escape(spec['why'])}</div>"
            f"<h3>1. Set up the hardware</h3>{li(spec['hardware'])}"
            f"<h3>2. What you do</h3>{li(spec['actions'])}"
            f"<div class='goal'><b>Goal:</b> {html.escape(spec['goal'])}</div>")


def table_html(rows) -> str:
    if not rows:
        return ""
    def fmt(v):
        return f"{v:.2f}" if isinstance(v, (float, np.floating)) else html.escape(str(v))
    body = "".join(
        f"<tr><td>{html.escape(str(n))}</td><td align='right'>{fmt(v)}</td><td>{html.escape(str(g))}</td>"
        f"<td style='color:{'#0a8a3a' if ok else '#c0392b'}'><b>{'OK' if ok else 'not yet'}</b></td></tr>"
        for n, v, g, ok in rows)
    return (f"{CSS}<table cellspacing=0 cellpadding=4 width='100%'>"
            "<tr><th align='left'>measurement</th><th>value</th><th>goal</th><th></th></tr>"
            f"{body}</table>")


class GuideApp:
    def __init__(self, simulate: bool, config, guide):
        from guietta import Ax, Gui, M, _, ___, III, Exceptions
        from PyQt5.QtGui import QFont
        from PyQt5.QtWidgets import QApplication, QCheckBox, QLabel, QTextBrowser
        self.Ax = Ax
        self.lab, self.steps = build(config, guide, simulate)
        self.i, self.gen, self.prompt = 0, None, None
        self.info = QTextBrowser()
        self.info.setMinimumWidth(520)
        self.table = QTextBrowser()
        self.table.setMaximumHeight(190)
        self.now = QLabel()
        self.now.setWordWrap(True)
        self.now.setStyleSheet("font-size:13pt;padding:8px;background:#fff7e0;border:1px solid #e0c060")
        self.ready = QCheckBox("Ready: the hardware is set up as described")
        title = "DSM_LAS alignment guide" + ("  [SIMULATION]" if simulate else "")
        self.gui = Gui(
            [self.info, M("plot"), ___],
            [III, III, III],
            [self.now, ___, ___],
            [self.ready, ["Measure"], ["Do it for me (simulation)"]],
            [self.table, ___, ___],
            [["< Back"], _, ["Next >"]],
            exceptions=Exceptions.OFF)
        QApplication.instance().setFont(QFont("Arial", 10))
        self.gui.window().setWindowTitle(title)
        self.gui.window().resize(1500, 950)
        w = self.gui.widgets                    # connect Qt signals directly (guietta 0.2.x)
        w["Measure"].clicked.connect(lambda *_: self.on_measure(None))
        w["Next"].clicked.connect(lambda *_: self.on_next(None))
        w["Back"].clicked.connect(lambda *_: self.on_back(None))
        w["Doitformesimulation"].clicked.connect(lambda *_: self.on_sim(None))
        self.gui.widgets["Doitformesimulation"].setVisible(simulate)
        self.start_step()

    # ------------------------------------------------------------- flow
    def start_step(self):
        spec = self.steps[self.i]
        self.info.setHtml(step_html(spec, self.i, len(self.steps)))
        self.ready.setChecked(False)
        self.gen = run_step(self.lab, spec)
        self.lab.log("step_start", step=spec["id"])
        self.advance(first=True)

    def advance(self, first=False):
        try:
            p = next(self.gen) if not first else next(self.gen)
        except StopIteration:
            p = Prompt("This step stopped without reaching its goal. Press Back and Next to "
                       "restart it, or call your supervisor.", warning="stopped")
        except Exception as e:                       # instrument errors: show, do not crash
            self.lab.log("error", step=self.steps[self.i]["id"], error=traceback.format_exc())
            p = Prompt(f"Error: {html.escape(str(e))}. Check the instrument and press "
                       "<b>Back</b> then <b>Next</b> to restart the step.", warning="error")
        self.render(p)

    def render(self, p: Prompt):
        self.prompt = p
        text = p.text + (f"<br><span style='color:#c0392b'><b>{html.escape(p.warning)}</b></span>"
                         if p.warning and not p.done else "")
        if p.done:
            text = "&#10004; " + text + " Press <b>Next</b>."
            self.lab.log("step_done", step=self.steps[self.i]["id"])
        self.now.setText(text)
        self.table.setHtml(table_html(p.table))
        w = self.gui.widgets
        w["Measure"].setText(p.button)
        w["Measure"].setEnabled(not p.done)
        w["Next"].setEnabled(p.done and self.i < len(self.steps) - 1)
        w["Back"].setEnabled(self.i > 0)
        w["Doitformesimulation"].setEnabled(p.sim is not None and not p.done)
        if p.image is not None:
            self.draw(p.image, p.image_kind, p.marker)

    def draw(self, img, kind, marker=None):
        with self.Ax(self.gui.plot) as ax:
            ax.clear()
            if kind == "camera":
                self._draw_camera(ax, np.asarray(img, float), marker)
            else:
                ax.imshow(np.asarray(img, float), cmap="viridis", origin="lower")
                ax.set_title("SHS light on the lenslets")
            if kind != "camera":
                ax.set_xticks([])
                ax.set_yticks([])

    def _draw_camera(self, ax, im, marker=None):
        """Zoom on the spot (a focused spot is ~2 pixels on the full sensor)."""
        from matplotlib.patches import Circle
        from lor_mait.common.analysis import spot_stats
        c = self.lab.cfg["devices"]["cam1"]
        pix = c["pixel_um"] / c["magnification"]
        s = spot_stats(im, c["pixel_um"], c["magnification"], c["full_scale"])
        cy, cx = np.unravel_index(np.argmax(im), im.shape)
        h = 50
        y0, x0 = max(cy - h, 0), max(cx - h, 0)
        crop = im[y0:cy + h, x0:cx + h]
        ext = [x0 * pix, (x0 + crop.shape[1]) * pix, y0 * pix, (y0 + crop.shape[0]) * pix]
        ax.imshow(crop, cmap="gray", origin="lower", extent=ext, interpolation="nearest",
                  vmin=np.percentile(crop, 5), vmax=crop.max())
        if s.found:
            ax.plot(s.x_um, s.y_um, "x", color="#2ecc71", ms=14, mew=2, label="spot")
        if marker is None and self.lab.hole_ref is not None:
            tol = self.lab.cfg["observables"]["cam1.spot_x_um"]["tol"]
            marker = (*self.lab.hole_ref, "hole centre", tol)
        title = "camera 1 [um]: green x = spot"
        if marker is not None:
            mx, my, label, tol = marker
            col = "#1f77b4" if label == "LO spot" else "r"
            ax.plot(mx, my, "+", color=col, ms=18, mew=2, label=label)
            ax.add_patch(Circle((mx, my), tol, fill=False, color=col, ls="--"))
            ext = [min(ext[0], mx - 1.5 * tol), max(ext[1], mx + 1.5 * tol),
                   min(ext[2], my - 1.5 * tol), max(ext[3], my + 1.5 * tol)]
            title += f", {'blue' if label == 'LO spot' else 'red'} + = {label}"
        ax.set_xlim(ext[0], ext[1])
        ax.set_ylim(ext[2], ext[3])
        ax.legend(loc="upper right", fontsize=8)
        ax.set_title(title)

    # ------------------------------------------------------------- buttons
    def on_measure(self, gui, *_):
        if not self.ready.isChecked():
            self.now.setText("First tick <b>Ready</b>: is the hardware set up as described on the left?")
            return
        self.advance()

    def on_sim(self, gui, *_):
        if self.prompt and self.prompt.sim:
            self.prompt.sim()
            self.ready.setChecked(True)
            self.advance()

    def on_next(self, gui, *_):
        if self.i < len(self.steps) - 1:
            self.i += 1
            self.start_step()

    def on_back(self, gui, *_):
        if self.i > 0:
            self.i -= 1
            self.start_step()

    def run(self):
        self.gui.run()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--simulate", action="store_true", help="training mode, no hardware")
    ap.add_argument("--config", default=str(las_config()))
    ap.add_argument("--guide", default=str(LAS / "guide" / "dsm_las_student_guide.yaml"))
    a = ap.parse_args()
    GuideApp(a.simulate, a.config, a.guide).run()


if __name__ == "__main__":
    main()
