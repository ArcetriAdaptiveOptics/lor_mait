"""One-off reorganisation of the repository (28 Oct 2026): logs / reports / references / data.

Moves (root-relative):
- logs/YYYYMMDD/                -> data/YYYYMMDD/
- logs/YYYYMMDD_<tag>/          -> data/YYYYMMDD/YYYYMMDD_<tag>/   (except folders in KEEP: still in use)
- logs/decenter_20261013/       -> data/20261013/decenter_20261013/
- docs/zemax/                   -> references/zemax/
- docs/<untracked files>        -> references/
- docs/pics/*, lab/photos/*     -> data/photos/            (identical duplicates are dropped)
- lab/Photos-1-001 (7)/         -> data/20261022/photos_beam/
- lab/cam2/                     -> data/cam2/   (FARO CAM2 files)
- docs/reports/                 -> reports/archive/
Then rewrites the references in text files (.md .py .yaml .yml .bat .html .txt):
- markdown links / images: target resolved from the file's old folder, mapped, made relative to the new folder;
- root-relative paths in any text ("logs/20261027/x" -> "data/20261027/x", either slash);
- in logs/*.md also the paths relative to logs/ ("20261027/x" -> "data/20261027/x");
- Python path joins: "logs" / "<dir>", "docs" / "zemax", "lab" / "cam2", "lab" / "Photos-1-001 (7)".
JSON files (measurement records) are not rewritten.
Usage: python scripts/reorganise_20261028.py [--apply]   (dry run by default)
"""
import filecmp
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPLY = "--apply" in sys.argv
KEEP = set()                                           # (20261028_141927_dm_hold: its dm_hold ended at ~17:10)
TRACKED_DOCS = {"ZOSPY_KNOWHOW.md"}

REWRITE_ONLY = "--rewrite-only" in sys.argv               # layout taken from the pre-move backup, no moves
LAYOUT = Path(sys.argv[sys.argv.index("--layout") + 1]) if "--layout" in sys.argv else ROOT
M = {}                                                  # old root-relative dir/file -> new
for d in sorted((LAYOUT / "logs").iterdir()):
    if not d.is_dir() or d.name in KEEP:
        continue
    if re.fullmatch(r"\d{8}", d.name):
        M[f"logs/{d.name}"] = f"data/{d.name}"
    elif m := re.search(r"(\d{8})", d.name):
        M[f"logs/{d.name}"] = f"data/{m.group(1)}/{d.name}"
M["docs/zemax"] = "references/zemax"
for f in (LAYOUT / "docs").iterdir():
    if f.is_file() and f.name not in TRACKED_DOCS:
        M[f"docs/{f.name}"] = f"references/{f.name}"
M["docs/pics"] = "data/photos"
M["lab/photos"] = "data/photos"
M["lab/Photos-1-001 (7)"] = "data/20261022/photos_beam"
M["lab/cam2"] = "data/cam2"
M["docs/reports"] = "reports/archive"
KEYS = sorted(M, key=len, reverse=True)


def map_rel(rel):
    """root-relative path (forward slashes) -> new path, or None if not moved"""
    for k in KEYS:
        if rel == k or rel.startswith(k + "/"):
            return M[k] + rel[len(k):]
    return None


def new_location(p):
    n = map_rel(p.relative_to(ROOT).as_posix())
    return ROOT / n if n else p


SEP = r"[/\\]"
PAT = [(re.compile(r"(?<![\w.\-/\\])" + SEP.join(re.escape(p) for p in k.split("/")) + r"(?=[/\\\s`)\]\"',;:*]|$)"), M[k])
       for k in KEYS]
# absolute paths (C:\Users\labot\git\relay_align\docs\zemax\...): keep the separator style that was used
PAT += [(re.compile(r"(relay_align)([/\\])" + SEP.join(re.escape(p) for p in k.split("/")) + r"(?=[/\\\s`)\]\"',;:*]|$)"),
         (lambda v: lambda m: m.group(1) + m.group(2) + v.replace("/", m.group(2)))(M[k])) for k in KEYS]
DAYREL = re.compile(r"(?<![\w.\-/\\])(\d{8}(?:_[\w\-]+)?|decenter_20261013)(?=[/\\])")
LINK = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)(\))")
PYJOIN = [(re.compile(r'"logs"\s*/\s*"(\d{8})"'), r'"data" / "\1"'),
          (re.compile(r'"logs"\s*/\s*"((\d{8})_[^"]+)"'), r'"data" / "\2" / "\1"'),
          (re.compile(r'"docs"\s*/\s*"zemax"'), r'"references" / "zemax"'),
          (re.compile(r'"lab"\s*/\s*"cam2"'), r'"data" / "cam2"'),
          (re.compile(r'"lab"\s*/\s*"Photos-1-001 \(7\)"'), r'"data" / "20261022" / "photos_beam"')]


def transform(src, p_orig, p_new):
    out = src
    if p_new.suffix == ".md":
        def fix_link(m):
            tgt = m.group(2)
            if re.match(r"[a-zA-Z]+:", tgt) or tgt.startswith("#"):
                return m.group(0)
            frag = ""
            if "#" in tgt:
                tgt, frag = tgt.split("#", 1); frag = "#" + frag
            absold = Path(os.path.normpath(p_orig.parent / tgt.replace("%20", " ")))
            try:
                rel = absold.relative_to(ROOT).as_posix()
            except ValueError:
                return m.group(0)
            n = map_rel(rel)
            if not n and p_orig == p_new:
                return m.group(0)
            dest = ROOT / n if n else absold
            return m.group(1) + os.path.relpath(dest, p_new.parent).replace("\\", "/").replace(" ", "%20") + frag + m.group(3)
        out = LINK.sub(fix_link, out)
    parts = re.split(r"(!?\[[^\]]*\]\([^)]*\))", out)           # plain text only (links handled above)
    for i in range(0, len(parts), 2):
        s = parts[i]
        for rx, new in PAT:
            s = rx.sub(new, s)
        if p_orig.parent == ROOT / "logs" and p_orig.suffix == ".md":
            s = DAYREL.sub(lambda m: map_rel(f"logs/{m.group(1)}") or m.group(0), s)
        parts[i] = s
    out = "".join(parts)
    if p_new.suffix == ".py":
        for rx, new in PYJOIN:
            out = rx.sub(new, out)
    return out


def move(src, dst):
    if dst.exists() and src.is_file():
        if filecmp.cmp(src, dst, shallow=False):
            print(f"  duplicate dropped: {src.relative_to(ROOT)}")
            if APPLY:
                try:
                    src.unlink()
                except PermissionError:
                    print(f"  LOCKED, left in place: {src.relative_to(ROOT)}")
            return
        raise SystemExit(f"conflict: {src} vs {dst}")
    if dst.exists() and src.is_dir():
        for c in sorted(src.iterdir()):
            move(c, dst / c.name)
        if APPLY and not any(src.iterdir()):
            src.rmdir()
        return
    if APPLY:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))


TEXT = {".md", ".py", ".yaml", ".yml", ".bat", ".html", ".txt"}
SKIP = {".git", "relay_align.egg-info", ".pytest_cache", "__pycache__"}
files = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix.lower() in TEXT
         and not (set(p.relative_to(ROOT).parts) & SKIP) and p.name != Path(__file__).name]
def old_location(p):
    """rewrite-only: where a file now in the new layout was before (links are relative to that)"""
    r = p.relative_to(ROOT).as_posix()
    for k in KEYS:
        v = M[k]
        if r == v or r.startswith(v + "/"):
            cand = k + r[len(v):]
            if (LAYOUT / cand).exists():
                return ROOT / cand
    return p


plan = []
for p in files:
    src = p.read_text(encoding="utf-8", errors="surrogateescape")
    if REWRITE_ONLY:
        po, pn = old_location(p), p
    else:
        po, pn = p, new_location(p)
    out = transform(src, po, pn)
    if out != src:
        plan.append((p, pn, out, [(a, b) for a, b in zip(src.splitlines(), out.splitlines()) if a != b]))
print("moves:")
for k in sorted(M):
    if (ROOT / k).exists():
        print(f"  {k} -> {M[k]}")
for k in sorted(M, key=lambda k_: (k_.count("/"), k_)):
    if (ROOT / k).exists() and not REWRITE_ONLY:
        move(ROOT / k, ROOT / M[k])
print("rewrites:")
for p, pn, out, ch in plan:
    print(f"  {pn.relative_to(ROOT)}: {len(ch)} lines")
    for a, b in ch[:3]:
        print(f"      - {a.strip()[:140]}\n      + {b.strip()[:140]}")
    if APPLY:
        pn.write_text(out, encoding="utf-8", errors="surrogateescape")
print(f"{'applied' if APPLY else 'dry run'}: {len(M)} moves, {len(plan)} files rewritten")
