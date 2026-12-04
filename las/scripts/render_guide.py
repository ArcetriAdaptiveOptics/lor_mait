# -*- coding: utf-8 -*-
"""Printable student guide (HTML) generated from the same YAML the program uses.

usage: python scripts/render_guide.py [guide.yaml] [lab_config.yaml] [out.html]
"""

import base64
import html
import math
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]  # repo root (script moved to las/scripts/ on 4 Dec 2026)
GLOSSARY = [
    ("Focus", "the point where the light is squeezed into the smallest dot, like the bright dot a magnifying glass makes in the sun."),
    ("Pupil", "the round patch of light the beam makes on a mirror; the SHS sees it as a disc of light."),
    ("Hole shadow", "the small dark dot in the middle of the pupil, made by the hole of the 45 deg mirror."),
    ("SHS (Shack-Hartmann sensor)", "a camera behind a grid of tiny lenses (lenslets). Each lenslet makes a dot; if the light is not perfect the dots move. The software turns this into numbers (Zernike terms) in nanometres."),
    ("Zernike terms", "names for the typical shapes of error: Z4 defocus (out of focus), Z5/Z6 astigmatism (a point looks like a short line), Z7/Z8 coma (a point gets a comet tail)."),
    ("nm (nanometre)", "one millionth of a millimetre. Our goal is 15 nm: about 1/40 of the wavelength of the red laser."),
    ("STEP", "1/32 of a turn of a tilt knob (one mark of the paper dial). A micrometer DIVISION is 10 um."),
    ("Poke", "a small known turn of one knob, done on purpose, so the program learns how the bench reacts."),
]


def dial_svg(marks: int = 32, r: float = 60) -> str:
    """A printable 32-mark dial to stick on each tilt knob."""
    c = r + 20
    lines = []
    for k in range(marks):
        a = 2 * math.pi * k / marks
        long = k % 4 == 0
        r0 = r - (14 if long else 8)
        x0, y0 = c + r0 * math.sin(a), c - r0 * math.cos(a)
        x1, y1 = c + r * math.sin(a), c - r * math.cos(a)
        lines.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
                     f'stroke="currentColor" stroke-width="{2 if long else 1}"/>')
        if long:
            xt, yt = c + (r + 11) * math.sin(a), c - (r + 11) * math.cos(a) + 4
            lines.append(f'<text x="{xt:.1f}" y="{yt:.1f}" font-size="10" text-anchor="middle" '
                         f'fill="currentColor">{k}</text>')
    return (f'<svg viewBox="0 0 {2 * c} {2 * c}" width="{2 * c}" height="{2 * c}" role="img" '
            f'aria-label="32-mark knob dial"><circle cx="{c}" cy="{c}" r="{r}" fill="none" '
            f'stroke="currentColor"/><circle cx="{c}" cy="{c}" r="4" fill="currentColor"/>'
            + "".join(lines) + "</svg>")


PROC_TEXT = {
    "checklist": "You tick the boxes; nothing is measured.",
    "connect": "The program contacts camera 1, the SHS and the stages.",
    "find_spot": "The program looks for the light spot on camera 1.",
    "camera_setup": "The program sets the exposure; it may ask you to change the ND filter.",
    "hole_reference": "You turn the OAP2 knobs in blocks of 8 steps; the program finds the 4 edges of the hole and computes its centre.",
    "loop": "First a short calibration (poke each knob and back), then: measure, the program tells you which knob to turn and by how much, repeat until every value is green.",
    "focus_scan": "You move the camera slide to the readings asked; the program finds the sharpest point and tells you how to move the fiber.",
    "field_lens_check": "The motorized stages move the SHS; you insert the field lens when asked; the program compares focus, spherical aberration and F-number with the model.",
    "report": "The program saves the log and a summary page.",
}


def esc(x: str) -> str:
    return html.escape(x)


def img(name: str, alt: str) -> str:
    """Screenshot from docs/guide/img embedded in the page (scripts/capture_gui_screens.py)."""
    f = ROOT / "las" / "docs" / "guide" / "img" / name
    if not f.exists():
        return ""
    b = base64.b64encode(f.read_bytes()).decode()
    return f'<img src="data:image/png;base64,{b}" alt="{esc(alt)}">'


WINDOW_LEGEND = [
    ("1", "Left panel", "the step: why we do it, how the hardware must look, what you do, the goal."),
    ("2", "Picture", "what the instruments see: the SHS disc of light with the hole shadow, or a zoom of camera 1 around the spot."),
    ("3", "Yellow box", "what to do NOW. Do exactly this, one knob at a time, then press Measure."),
    ("4", "Ready", "tick it when the hardware is set up as written in the left panel. Measure does nothing without it."),
    ("5", "Measure", "press after every action. The label may change to Done when there is nothing to measure."),
    ("6", "Table", "every measurement with its goal. Green OK = inside the goal; red 'not yet' = keep going."),
    ("7", "Next", "grey until the goal is reached, then it unlocks: press it to go to the next step."),
    ("8", "Back", "goes to the previous step and restarts it; nothing is lost, everything is in the log."),
]


def render(guide: dict, cfg: dict) -> str:
    steps = guide["steps"]
    knobs = "".join(f"<tr><td>{esc(k['label'])}</td><td><code>{esc(name)}</code></td>"
                    f"<td>{'1 division = 10 um' if k['unit'] == 'division' else '1 step = 1/32 turn'}</td></tr>"
                    for name, k in cfg["knobs"].items())
    toc = "".join(f'<li><a href="#{s["id"]}">{esc(s["title"])}</a></li>' for s in steps)
    body = []
    for i, s in enumerate(steps, 1):
        li = lambda xs: "".join(f"<li>{esc(x)}</li>" for x in xs)
        body.append(f"""
<section class="step" id="{s['id']}">
  <h2><span class="n">{i}</span>{esc(s['title'])}</h2>
  <p class="why"><b>Why.</b> {esc(s['why'])}</p>
  <div class="cols">
    <div><h3>Set up the hardware</h3><ul>{li(s['hardware'])}</ul></div>
    <div><h3>What you do</h3><ul>{li(s['actions'])}</ul></div>
  </div>
  <p class="proc"><b>What the program does.</b> {esc(PROC_TEXT[s['procedure']['type']])}</p>
  <p class="goal"><b>Goal (unlocks Next).</b> {esc(s['goal'])}</p>
</section>""")
    gloss = "".join(f"<dt>{esc(a)}</dt><dd>{esc(b)}</dd>" for a, b in GLOSSARY)
    return f"""<title>DSM_LAS Alignment Guide</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
/* Layout: one reading column; each step is a printable block with two short lists */
:root {{
  --bg: #fbfaf7; --fg: #1f2328; --muted: #5b6168; --rule: #dedbd2; --accent: #1f6fb2;
  --why: #edf3fa; --goal: #e9f5ec; --goal-fg: #1d6b3a; --proc: #fff6df;
  --body: "Atkinson Hyperlegible", Verdana, Arial, sans-serif; --mono: "IBM Plex Mono", Consolas, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #16181b; --fg: #e8e6e1; --muted: #a2a8ae; --rule: #33373c; --accent: #6aa8e0;
  --why: #1d2733; --goal: #1b2a20; --goal-fg: #8fd3a6; --proc: #2c2718; color-scheme: dark; }} }}
:root[data-theme="dark"] {{ --bg: #16181b; --fg: #e8e6e1; --muted: #a2a8ae; --rule: #33373c; --accent: #6aa8e0;
  --why: #1d2733; --goal: #1b2a20; --goal-fg: #8fd3a6; --proc: #2c2718; color-scheme: dark; }}
body {{ background: var(--bg); color: var(--fg); font: 16px/1.55 var(--body); }}
.page {{ max-width: 860px; margin: 0 auto; padding-inline: 18px; padding-block: 32px 64px; display: grid; gap: 28px; }}
h1 {{ font-size: clamp(26px, 4vw, 34px); margin: 0; text-wrap: balance; }}
h2 {{ font-size: 21px; margin: 0 0 8px; display: flex; gap: 12px; align-items: baseline; text-wrap: balance; }}
h2 .n {{ font: 500 14px var(--mono); color: var(--accent); border: 1px solid var(--accent); border-radius: 50%;
        min-width: 28px; height: 28px; display: inline-grid; place-items: center; }}
h3 {{ font-size: 15px; margin: 0 0 4px; color: var(--accent); }}
p {{ margin: 0; }} ul {{ margin: 0; padding-left: 20px; display: grid; gap: 4px; }}
.lead {{ color: var(--muted); max-width: 68ch; }}
.box {{ border: 1px solid var(--rule); border-radius: 6px; padding: 14px 16px; display: grid; gap: 10px; }}
.step {{ border-top: 1px solid var(--rule); padding-top: 18px; display: grid; gap: 10px; break-inside: avoid; }}
.cols {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }}
.cols > div {{ min-width: 0; }}
.why {{ background: var(--why); padding: 10px 12px; border-radius: 4px; }}
.proc {{ background: var(--proc); padding: 8px 12px; border-radius: 4px; }}
.goal {{ background: var(--goal); color: var(--goal-fg); padding: 8px 12px; border-radius: 4px; }}
.tablewrap {{ overflow-x: auto; }} table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
td, th {{ text-align: left; padding: 5px 10px 5px 0; border-bottom: 1px solid var(--rule); }}
code {{ font: 13px var(--mono); }} dt {{ font-weight: 700; margin-top: 8px; }} dd {{ margin: 0 0 0 0; color: var(--muted); }}
.dials {{ display: flex; flex-wrap: wrap; gap: 12px; color: var(--fg); }}
.start ol {{ margin: 0; padding-left: 22px; display: grid; gap: 6px; }}
figure {{ margin: 0; display: grid; gap: 6px; }}
figure img {{ width: 100%; height: auto; border: 1px solid var(--rule); border-radius: 4px; background: #fff; }}
figcaption {{ font-size: 14px; color: var(--muted); }}
.legend dt {{ display: flex; gap: 8px; align-items: center; }}
.legend dd {{ margin: 0 0 4px 34px; }}
.badge {{ display: inline-grid; place-items: center; min-width: 24px; height: 24px; border-radius: 50%;
          background: #d62728; color: #fff; font: 700 13px var(--mono); }}
</style>
<div class="page">
<header class="box">
  <h1>DSM_LAS relay &mdash; alignment guide</h1>
  <p class="lead">For the student at the bench. The program on the lab PC shows the same steps: it measures, tells you which knob to turn and by how much, and opens the next step only when the goal is reached. Read a step here, then do it with the program.</p>
</header>

<section class="box start">
  <h2>How to start</h2>
  <ol>
    <li>Ask your supervisor: is the bench in the alignment configuration and is SHSWorks running?</li>
    <li>Double-click <code>run_alignment_guide.bat</code> in the <code>relay_align</code> folder. To practise without hardware, double-click <code>run_alignment_guide_SIMULATION.bat</code>.</li>
    <li>In every step: read the left panel, set up the hardware, tick <b>Ready</b>, press <b>Measure</b>, do what the yellow box says, press <b>Measure</b> again. When the box turns to a check mark, press <b>Next</b>.</li>
    <li>Turn knobs <b>one at a time</b>, slowly, without pushing the mount. Count the steps on the paper dial.</li>
    <li>If a message is red, or something is not as described: stop and call your supervisor. Nothing is lost: <b>Back</b> and <b>Next</b> restart a step.</li>
  </ol>
</section>

<section class="box">
  <h2>The program window</h2>
  <figure>{img("screen_loop.png", "Program window during a correction, with numbered parts")}
    <figcaption>A correction during step 11. The numbers are explained below.</figcaption></figure>
  <dl class="legend">{''.join(f"<dt><span class='badge'>{n}</span> {esc(a)}</dt><dd>{esc(b)}</dd>" for n, a, b in WINDOW_LEGEND)}</dl>
  <figure>{img("screen_done.png", "Program window when the goal is reached: Next is unlocked")}
    <figcaption>Goal reached: the yellow box shows a check mark, every row is OK and Next is active.</figcaption></figure>
  <figure>{img("screen_camera.png", "Camera 1 view with the spot and the target cross")}
    <figcaption>Camera 1 view (step 13). Green x = where your spot is now; cross and dashed circle = where it must go (red: hole centre; blue: the LO spot). Bring the x inside the circle.</figcaption></figure>
  <p>In <b>simulation</b> (training) there is one more button, <b>Do it for me</b>: it turns the knobs of the simulated bench for you, so you can watch a whole session first.</p>
</section>

<section class="box">
  <h2>Knobs used by the program</h2>
  <div class="tablewrap"><table><tr><th>Label on the mount</th><th>Name in the program</th><th>Unit</th></tr>{knobs}</table></div>
  <p>Direction rule, always the same: tilt knobs <b>CLOCKWISE</b> = looking at the knob head. Micrometers <b>UP</b> = the reading increases. The calibration at the start of each step learns what these directions do on this bench, so just follow the words.</p>
  <h3>Paper dials (print at 100%, cut, stick one on each tilt knob)</h3>
  <div class="dials">{dial_svg()}{dial_svg()}{dial_svg()}</div>
</section>

<section class="box"><h2>Steps</h2><ol>{toc}</ol></section>
{''.join(body)}

<section class="box">
  <h2>Words you will meet</h2>
  <dl>{gloss}</dl>
</section>

<section class="box">
  <h2>If something goes wrong</h2>
  <ul>
    <li><b>Red row in "Connect":</b> check cable and power of that instrument; close other programs using it (Vimba Viewer, Kinesis); press Measure again.</li>
    <li><b>"Unexpected response" after a poke:</b> you probably turned another knob or the wrong amount. Say which knob you turned to your supervisor.</li>
    <li><b>Values jump around without you touching anything:</b> someone is leaning on the table or the air is moving; wait one minute and measure again.</li>
    <li><b>"Too many iterations":</b> stop. The bench may need a coarse realignment by your supervisor.</li>
  </ul>
</section>
</div>"""


def main(guide=ROOT / "las/guide/dsm_las_student_guide.yaml", cfg=ROOT / "las/config/lab_config.yaml",
         out=ROOT / "las/docs/guide/dsm_las_student_guide.html"):
    g = yaml.safe_load(open(guide, encoding="utf-8"))
    c = yaml.safe_load(open(cfg, encoding="utf-8"))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(g, c), encoding="utf-8")
    print("written", out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
