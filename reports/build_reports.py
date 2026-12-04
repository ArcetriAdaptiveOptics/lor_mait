"""Build the topic reports: reports/<topic>/<topic>.md -> <topic>.html (figures linked), <topic>.pdf (Edge headless)
and <topic>_artifact.html (figures embedded as data URIs, page fragment for claude.ai artifacts).

Markdown subset (as written by the reports): # ## ### headings, paragraphs, - / 1. lists (one nested level),
pipe tables, **bold**, *italic*, `code`, [links](url), ![figures](fig/x.png) on their own line, > quotes.
No external Python packages needed.
Usage (from the repository root): python reports/build_reports.py [topic ...]    (default: every reports/<topic>/<topic>.md)
"""
import base64
import html
import mimetypes
import re
import subprocess
import tempfile
import sys
from pathlib import Path

R = Path(__file__).resolve().parent
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return s


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def md_to_html(md, img):
    """img(src) -> src attribute value. Returns (title, subtitle, body html, toc list)"""
    lines = md.splitlines(); out = []; toc = []; i = 0; title = sub = ""
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1; continue
        if m := re.match(r"^(#{1,4})\s+(.*)", ln):
            lvl, txt = len(m.group(1)), m.group(2).strip()
            if lvl == 1 and not title:
                title = txt
            else:
                sid = slug(txt)
                if lvl == 2:
                    toc.append((sid, txt))
                out.append(f'<h{lvl} id="{sid}">{inline(txt)}</h{lvl}>')
            i += 1; continue
        if m := re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)\s*$", ln):
            cap = m.group(1)
            out.append(f'<figure><img src="{img(m.group(2))}" alt="{html.escape(cap)}" loading="lazy">'
                       f"<figcaption>{inline(cap)}</figcaption></figure>")
            i += 1; continue
        if ln.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            row = lambda s: [c.strip() for c in s.strip().strip("|").split("|")]
            head = row(ln); i += 2; body = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                body.append(row(lines[i])); i += 1
            t = "<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            t += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r_) + "</tr>" for r_ in body) + "</tbody>"
            out.append(f'<div class="tw"><table>{t}</table></div>'); continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", ln):
            def parse_list(i, indent):
                kind = "ol" if re.match(r"^\s*\d+\.", lines[i]) else "ul"; items = []
                while i < len(lines):
                    m_ = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", lines[i])
                    if not m_:
                        if lines[i].strip() and len(lines[i]) - len(lines[i].lstrip()) > indent and items:
                            items[-1][0] += " " + lines[i].strip(); i += 1; continue
                        break
                    ind = len(m_.group(1))
                    if ind < indent:
                        break
                    if ind > indent and items:
                        sub_html, i = parse_list(i, ind); items[-1][1] += sub_html; continue
                    items.append([m_.group(3), ""]); i += 1
                return f"<{kind}>" + "".join(f"<li>{inline(a)}{b}</li>" for a, b in items) + f"</{kind}>", i
            h, i = parse_list(i, len(ln) - len(ln.lstrip())); out.append(h); continue
        if ln.startswith(">"):
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i][1:].strip()); i += 1
            out.append(f"<blockquote>{inline(' '.join(q))}</blockquote>"); continue
        p = [ln.strip()]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|!\[|\s*\||\s*([-*]|\d+\.)\s|>)", lines[i]):
            p.append(lines[i].strip()); i += 1
        txt = " ".join(p)
        if not sub and txt.startswith("*") and txt.endswith("*") and not out:
            sub = txt.strip("*"); continue
        out.append(f"<p>{inline(txt)}</p>")
    return title, sub, "\n".join(out), toc


CSS = """
/* Layout: one reading column (~70ch) with a contents strip above; tables/figures may use the full column */
:root {
  --paper: #fbfbf9; --ink: #1d2328; --muted: #5d6870; --rule: #d9dde0; --tint: #eef1f2;
  --hene: #b8321d;            /* 632.8 nm: the bench's alignment line */
  --link: #1f5f8b;
  --f-display: "Spectral", Georgia, "Times New Roman", serif;
  --f-body: "Public Sans", "Segoe UI", system-ui, sans-serif;
  --f-mono: "JetBrains Mono", Consolas, "Courier New", monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --paper: #15191c; --ink: #e3e7e9; --muted: #9aa5ac; --rule: #2f373c; --tint: #1e2428; --hene: #ef7a63; --link: #7fb6dd; color-scheme: dark } }
:root[data-theme="dark"] { --paper: #15191c; --ink: #e3e7e9; --muted: #9aa5ac; --rule: #2f373c; --tint: #1e2428; --hene: #ef7a63; --link: #7fb6dd; color-scheme: dark }
body { background: var(--paper); color: var(--ink); font: 15px/1.6 var(--f-body); }
.wrap { max-width: 50rem; margin: 0 auto; padding-block: 2.5rem 4rem;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
header { border-bottom: 2px solid var(--hene); padding-bottom: 1rem; margin-bottom: 1.5rem; }
.eyebrow { font: 600 0.72rem/1 var(--f-mono); letter-spacing: 0.12em; text-transform: uppercase; color: var(--hene); }
h1 { font: 600 2.1rem/1.15 var(--f-display); margin: 0.5rem 0 0.6rem; text-wrap: balance; }
.sub { color: var(--muted); font-size: 0.88rem; margin: 0; }
.dl { display: inline-block; margin-top: 0.8rem; font: 600 0.8rem var(--f-mono); color: var(--link); }
nav.toc { background: var(--tint); padding: 0.9rem 1.1rem; margin: 0 0 2rem; border-radius: 4px; }
nav.toc ol { margin: 0; padding-left: 0; list-style: none; columns: 2 16rem; column-gap: 2rem; font-size: 0.88rem; }
nav.toc a { color: var(--ink); text-decoration: none; } nav.toc a:hover, nav.toc a:focus-visible { color: var(--link); text-decoration: underline; }
h2 { font: 600 1.45rem/1.25 var(--f-display); margin: 2.4rem 0 0.7rem; padding-top: 0.6rem; border-top: 1px solid var(--rule); text-wrap: balance; }
h3 { font: 600 1.08rem/1.3 var(--f-body); margin: 1.7rem 0 0.5rem; }
h4 { font: 600 0.95rem var(--f-body); margin: 1.2rem 0 0.4rem; color: var(--muted); }
p, li { max-width: 70ch; } ul, ol { padding-left: 1.3rem; } li { margin: 0.2rem 0; }
a { color: var(--link); } a:focus-visible { outline: 2px solid var(--link); outline-offset: 2px; }
strong { font-weight: 650; }
code { font: 0.86em var(--f-mono); background: var(--tint); padding: 0.05em 0.3em; border-radius: 3px; overflow-wrap: anywhere; }
blockquote { margin: 1rem 0; padding: 0.4rem 1rem; border-left: 3px solid var(--hene); color: var(--muted); }
.tw { overflow-x: auto; margin: 1rem 0 1.3rem; }
table { border-collapse: collapse; font-size: 0.85rem; font-variant-numeric: tabular-nums; min-width: 60%; }
th { text-align: left; font-weight: 650; border-bottom: 1.5px solid var(--ink); padding: 0.35rem 0.6rem; vertical-align: bottom; }
td { border-bottom: 1px solid var(--rule); padding: 0.32rem 0.6rem; vertical-align: top; }
figure { margin: 1.4rem 0; } figure img { max-width: 100%; height: auto; display: block; background: #fff; border: 1px solid var(--rule); }
figcaption { font-size: 0.82rem; color: var(--muted); margin-top: 0.4rem; max-width: 70ch; }
footer { margin-top: 3rem; padding-top: 0.8rem; border-top: 1px solid var(--rule); color: var(--muted); font-size: 0.8rem; }
@media print {
  :root { --paper: #fff; --ink: #111; --muted: #444; --rule: #ccc; --tint: #f1f3f4; --hene: #b8321d; --link: #1f5f8b; }
  .wrap { max-width: none; padding: 0; } .dl { display: none; } body { font-size: 10.5pt; }
  h2 { break-after: avoid; } figure, table { break-inside: avoid; } a { color: var(--ink); }
  @page { size: A4; margin: 16mm 15mm; }
}
"""
FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600'
         '&family=Public+Sans:ital,wght@0,400;0,600;0,700;1,400&family=Spectral:wght@500;600&display=swap">')


def page(title, sub, body, toc, pdf_name):
    nav = ('<nav class="toc" aria-label="Contents"><ol>' + "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in toc)
           + "</ol></nav>") if toc else ""
    dl = f'<a class="dl" href="{pdf_name}">PDF version</a>' if pdf_name else ""
    return (f'<title>{html.escape(title)}</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n{FONTS}\n<style>{CSS}</style>\n'
            f'<div class="wrap"><header><div class="eyebrow">LAS test source · MORFEO LOR WFS bench</div><h1>{inline(title)}</h1>'
            f'<p class="sub">{inline(sub)}</p>{dl}</header>{nav}<main>{body}</main>'
            f'<footer>Source: <code>reports/{{topic}}/{{topic}}.md</code> in lor_mait, built from the session logs. '
            f'Numbers are measured or from OpticStudio unless marked as own computation.</footer></div>')


def build(topic):
    d = R / topic; md = (d / f"{topic}.md").read_text(encoding="utf-8")
    title, sub, body, toc = md_to_html(md, lambda s: s)
    frag = page(title, sub, body, toc, f"{topic}.pdf").replace("{topic}", topic)
    full = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n' + frag + "</html>"
    (d / f"{topic}.html").write_text(full, encoding="utf-8")

    def embed(src):
        p = d / src
        mt = mimetypes.guess_type(p.name)[0] or "image/png"
        return f"data:{mt};base64," + base64.b64encode(p.read_bytes()).decode()
    t2, s2, b2, toc2 = md_to_html(md, embed)
    (d / f"{topic}_artifact.html").write_text(page(t2, s2, b2, toc2, f"{topic}.pdf").replace("{topic}", topic), encoding="utf-8")
    pdf = d / f"{topic}.pdf"
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=15000",
                    # own profile: with Edge already open the default profile hands the job over and no PDF is written
                    f"--user-data-dir={Path(tempfile.gettempdir()) / 'lor_mait_edge_pdf'}",
                    f"--print-to-pdf={pdf}", (d / f"{topic}.html").as_uri()], check=True, capture_output=True, timeout=180)
    missing = [s for s in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", md) if not (d / s).exists()]
    print(f"{topic}: html, artifact ({(d / f'{topic}_artifact.html').stat().st_size / 1e6:.1f} MB), pdf "
          f"({pdf.stat().st_size / 1e6:.1f} MB); {len(toc)} sections" + (f"; MISSING figures {missing}" if missing else ""))


topics = sys.argv[1:] or sorted(p.parent.name for p in R.glob("*/*.md") if p.stem == p.parent.name)
for t in topics:
    build(t)
