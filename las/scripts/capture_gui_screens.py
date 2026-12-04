# -*- coding: utf-8 -*-
"""Annotated screenshots of the guided program (simulated bench) for the student guide.

usage: python scripts/capture_gui_screens.py [out_dir]     (run inside relay_align_lab)
"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from relay_align.lab.app import GuideApp  # noqa: E402
from relay_align.lab.session import ROOT  # noqa: E402

CALLOUTS = [("info", "1", "Read: why, hardware, what you do, goal"),
            ("plot", "2", "What the instruments see"),
            ("now", "3", "DO THIS NOW"),
            ("ready", "4", "Tick when the hardware is ready"),
            ("Measure", "5", "Press after every action"),
            ("table", "6", "Measurements and goals (OK / not yet)"),
            ("Next", "7", "Unlocks only when the goal is reached"),
            ("Back", "8", "Restart the previous step")]


def rects(app):
    win = app.gui.window()
    w = app.gui.widgets
    items = {"info": app.info, "plot": w["plot"], "now": app.now, "ready": app.ready,
             "Measure": w["Measure"], "table": app.table, "Next": w["Next"], "Back": w["Back"]}
    out = {}
    for k, wid in items.items():
        p = wid.mapTo(win, wid.rect().topLeft())
        out[k] = (p.x(), p.y(), wid.width(), wid.height())
    return out


def grab(app, path):
    from PyQt5.QtWidgets import QApplication
    QApplication.instance().processEvents()
    app.gui.window().grab().save(str(path))
    return rects(app)


def annotate(png, boxes, out, callouts):
    img = plt.imread(png)
    h, w = img.shape[:2]
    fig = plt.figure(figsize=(w / 110, h / 110), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img)
    ax.axis("off")
    for key, num, text in callouts:
        x, y, bw, bh = boxes[key]
        ax.add_patch(plt.Rectangle((x, y), bw, bh, fill=False, ec="#d62728", lw=2.5))
        cx, cy = x + 16, y + 16
        ax.add_patch(plt.Circle((cx, cy), 15, color="#d62728"))
        ax.text(cx, cy + 1, num, color="white", ha="center", va="center", fontsize=13,
                fontweight="bold")
    fig.savefig(out, dpi=110)
    plt.close(fig)


def run_until(app, step_id, predicate, max_presses=400):
    """Advance the simulated session to `step_id` and until predicate(prompt) is true."""
    while app.steps[app.i]["id"] != step_id:
        app.ready.setChecked(True)
        while not app.prompt.done:
            app.on_sim(None) if app.prompt.sim else app.on_measure(None)
        app.on_next(None)
    app.ready.setChecked(True)
    for _ in range(max_presses):
        if predicate(app.prompt):
            return
        if app.prompt.done:
            break
        app.on_sim(None) if app.prompt.sim else app.on_measure(None)
    raise RuntimeError(f"state not reached in {step_id}")


def main(out_dir=ROOT / "las" / "docs" / "guide" / "img"):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    app = GuideApp(True, ROOT / "las/config/lab_config.yaml", ROOT / "las/guide/dsm_las_student_guide.yaml")
    win = app.gui.window()
    win.resize(1500, 950)
    win.show()
    shots = {}
    # 1) a correction during the focus and coma step (SHS map)
    run_until(app, "focus_coma", lambda p: p.text.startswith("Turn, one knob") and p.table)
    shots["loop"] = grab(app, out / "raw_loop.png")
    annotate(out / "raw_loop.png", shots["loop"], out / "screen_loop.png", CALLOUTS)
    # 2) the same step when the goal is reached: Next unlocked
    run_until(app, "focus_coma", lambda p: p.done)
    shots["done"] = grab(app, out / "raw_done.png")
    annotate(out / "raw_done.png", shots["done"], out / "screen_done.png",
             [c for c in CALLOUTS if c[0] in ("now", "table", "Next")])
    # 3) camera 1 during the REF fiber step (spot and hole marker)
    run_until(app, "ref_fiber", lambda p: p.text.startswith("Turn, one knob") and p.table)
    shots["camera"] = grab(app, out / "screen_camera.png")
    for f in out.glob("raw_*.png"):
        f.unlink()
    json.dump(shots, open(out / "widget_boxes.json", "w"), indent=1)
    print("screenshots in", out)


if __name__ == "__main__":
    main(*sys.argv[1:2])
