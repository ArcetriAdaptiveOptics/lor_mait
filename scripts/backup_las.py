"""Backup of the reports and of their evidence to the MORFEO shared Drive (LAS folder).

What is copied is decided by reports/las_manifest.yaml (in git, kept by the writing session): fixed items (reports,
logs, Zemax models, references) and, per claim / report section, the day scripts with the inputs they read and the
outputs they write. The copy keeps the repo-relative paths, so every `data/...` citation of a report resolves inside
the backup and the day scripts can be re-run from it.

Rules
- Sources are never modified. Inside the destination only files listed in the previous MANIFEST.csv are touched:
  a file that drops out of the manifest is moved to _superseded/YYYYMMDD/<path>, never deleted.
- Lint: every data/... or logs/... path cited in reports/**/*.md (archive excluded) must exist and be covered by the
  manifest, or be listed under `not_copied` with a reason. The backup does not run while the lint fails.
- .npy files larger than --npy-limit-mb need `allow_large: true` on their entry (intermediate cubes stay in the lab).
- The destination is backup.las_dir in las/config/lab_config.yaml (Italian or English name of the shared-drives
  folder, whichever exists on this PC); the script stops if its drive is not mounted.

Usage (from the repository root):
    python scripts/backup_las.py --dry-run     # lint + list of what would be copied, total size
    python scripts/backup_las.py               # copy, write MANIFEST.csv and README.md in the destination
    python scripts/backup_las.py --lint        # lint only
"""
import argparse
import csv
import datetime as dt
import fnmatch
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "reports" / "las_manifest.yaml"
EXCLUDE = ["*/__pycache__/*", "*.pyc", "*_artifact.html", "*/STOP", "*.lock"]
LOGFIG = re.compile(r"!\[[^\]]*\]\(\.\./(data/[^)\s]+\.(?:png|jpe?g|gif|svg))\)", re.I)
CITE = re.compile(r"\b((?:data|logs)/[^\s`)\]|,;'\"<>]+)")


def rel(p):
    return p.relative_to(ROOT).as_posix()


def expand(pattern):
    """manifest path / folder / glob -> sorted repo-relative files"""
    pattern = pattern.rstrip("/")
    if any(c in pattern for c in "*?["):
        hits = [p for p in ROOT.glob(pattern)]
    else:
        hits = [ROOT / pattern] if (ROOT / pattern).exists() else []
    files = []
    for h in hits:
        files += [f for f in h.rglob("*") if f.is_file()] if h.is_dir() else [h]
    out = []
    for f in files:
        r = rel(f)
        if not any(fnmatch.fnmatch(r, x) for x in EXCLUDE):
            out.append(r)
    return sorted(set(out))


def load_manifest():
    m = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    groups = []
    for g in m.get("fixed", []):
        groups.append({"claim": None, "report": g.get("report", "-"), **g})
    for g in m.get("entries", []):
        groups.append(g)
    if m.get("log_figures", True):
        figs = sorted({f for md in (ROOT / "logs").glob("*.md")
                       for f in LOGFIG.findall(md.read_text(encoding="utf-8")) if (ROOT / f).is_file()})
        groups.append({"claim": None, "report": "logs", "why": "figures embedded in the day logs", "paths": figs})
    return m, groups


def collect(groups, npy_limit_mb):
    """-> {relpath: [group labels]}, errors"""
    files, errors = {}, []
    for g in groups:
        label = g.get("claim") or g.get("report") or g.get("why", "?")
        for p in g.get("paths", []):
            hit = expand(p)
            if not hit:
                errors.append(f"manifest path not found: {p}  ({label})")
            for f in hit:
                size = (ROOT / f).stat().st_size / 2**20
                if f.endswith(".npy") and size > npy_limit_mb and not g.get("allow_large"):
                    errors.append(f"large .npy without allow_large: {f} ({size:.0f} MB, {label})")
                    continue
                files.setdefault(f, [])
                if label not in files[f]:
                    files[f].append(label)
    return files, errors


def citations():
    """-> {cited path: [report files]} from reports/**/*.md, archive excluded"""
    cites = {}
    for md in sorted((ROOT / "reports").rglob("*.md")):
        if "archive" in md.relative_to(ROOT / "reports").parts:
            continue
        for m in CITE.finditer(md.read_text(encoding="utf-8")):
            c = m.group(1).rstrip(".:")
            if "YYYY" in c:          # placeholder in a template sentence
                continue
            cites.setdefault(c, []).append(rel(md))
    return cites


def lint(files, manifest):
    ignored = {n["path"].rstrip("/"): n.get("why", "") for n in manifest.get("not_copied", [])}
    problems = []
    for c, where in citations().items():
        key = c.rstrip("/")
        if key in ignored or any(fnmatch.fnmatch(key, k) for k in ignored):
            continue
        if any(ch in key for ch in "*?["):
            if not list(ROOT.glob(key)):
                problems.append(f"cited glob matches nothing: {c}  ({', '.join(sorted(set(where)))})")
            elif not any(fnmatch.fnmatch(f, key) or fnmatch.fnmatch(f, key + "/*") for f in files):
                problems.append(f"cited but not in manifest: {c}  ({', '.join(sorted(set(where)))})")
            continue
        if not (ROOT / key).exists():
            problems.append(f"cited path does not exist: {c}  ({', '.join(sorted(set(where)))})")
        elif key not in files and not any(f.startswith(key + "/") for f in files):
            problems.append(f"cited but not in manifest: {c}  ({', '.join(sorted(set(where)))})")
    return problems


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def same(src, dst):
    if not dst.exists():
        return False
    a, b = src.stat(), dst.stat()
    if a.st_size != b.st_size:
        return False
    return abs(a.st_mtime - b.st_mtime) < 2 or sha256(src) == sha256(dst)


def git_head():
    try:
        return subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%h %cd", "--date=short"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def write_readme(dest, manifest, groups, files, total_mb, stamp):
    L = [f"# lor_mait: reports and evidence (backup of {stamp})", "",
         "MAIT of the MORFEO LOR WFS module, INAF-Arcetri: LAS bench (LOR AO Simulator: DM BAX699, SHS, GC1350, MTS50,",
         "OpticStudio) and Dummy LOR bench (REF WFS / LO WFS mock-up). Until 4 Dec 2026 the repository was `relay_align`.",
         "This folder is written by `scripts/backup_las.py` from the git repository `lor_mait`; do not edit it here,",
         "changes are lost at the next backup. Code: git commit " + git_head() + "; a snapshot is in `code/`.", "",
         "## Start here", "",
         "- Reports (read these first): " + ", ".join(
             f"`{f}`" for f in sorted(files) if re.fullmatch(r"reports/[^/]+/[^/]+\.pdf", f)),
         "- `reports/claims.md`: every conclusion C-xx with status and evidence, \"State of knowledge\" at the top.",
         "- `logs/YYYYMMDD_session.md`: day logs; reports cite them as `logs/YYYYMMDD_session.md §n`.",
         "- `data/YYYYMMDD/<topic>/`: the evidence. Same paths as cited in the reports; day scripts sit next to their",
         "  inputs and outputs and can be re-run from a copy of this tree (they need the code of `code/`).",
         "- `MANIFEST.csv`: every file, size, sha256 and the claim / report section it supports.",
         "- `_superseded/`: files that were here earlier and are no longer evidence of a current report.", "",
         "## Evidence by claim / report section", "",
         "| claim | report | what | paths |", "|---|---|---|---|"]
    for g in groups:
        if g.get("claim") is None:
            continue
        L.append(f"| {g['claim']} | {g.get('report', '')} | {g.get('why', '')} | "
                 + "<br>".join(f"`{p}`" for p in g.get("paths", [])) + " |")
    if manifest.get("not_copied"):
        L += ["", "## Cited but not copied", "", "| path | why |", "|---|---|"]
        L += [f"| `{n['path']}` | {n.get('why', '')} |" for n in manifest["not_copied"]]
    L += ["", f"{len(files)} files, {total_mb:.0f} MB."]
    (dest / "README.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def code_snapshot(dest, stamp):
    """git archive of the tracked code (HEAD) -> code/lor_mait_code_<hash>.zip; old snapshots superseded"""
    h = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                       capture_output=True, text=True, check=True).stdout.strip()
    (dest / "code").mkdir(parents=True, exist_ok=True)
    target = dest / "code" / f"lor_mait_code_{h}.zip"
    for old in [*(dest / "code").glob("lor_mait_code_*.zip"), *(dest / "code").glob("relay_align_code_*.zip")]:
        if old != target:
            sup = dest / "_superseded" / stamp[:8] / "code" / old.name
            sup.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(old), str(sup))
    if not target.exists():
        subprocess.run(["git", "-C", str(ROOT), "archive", "--format=zip", "-o", str(target), "HEAD",
                        "lor_mait", "relay_align", "las", "dummy_wfs", "scripts", "tests", "pyproject.toml", "README.md"],
                       check=True)
    return target


SHARED_DRIVE_NAMES = ("Drive condivisi", "Shared drives")     # Google Drive for desktop, Italian / English Windows


def las_dest(configured):
    """The configured destination or, when only the other language name of the shared-drives folder exists on this
    PC, the same path under that name (one lab PC has 'G:/Drive condivisi', another 'G:/Shared drives')."""
    dest = Path(configured)
    for a in SHARED_DRIVE_NAMES:
        for b in SHARED_DRIVE_NAMES:
            if a != b and a in dest.parts and not (Path(dest.anchor) / a).exists():
                alt = Path(*[b if x == a else x for x in dest.parts])
                if (Path(alt.anchor) / b).exists():
                    return alt
    return dest


def main():
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--lint", action="store_true", help="lint only")
    ap.add_argument("--npy-limit-mb", type=float, default=20)
    ap.add_argument("--no-code", action="store_true", help="skip the git archive of the code")
    a = ap.parse_args()

    manifest, groups = load_manifest()
    files, errors = collect(groups, a.npy_limit_mb)
    problems = errors + lint(files, manifest)
    total_mb = sum((ROOT / f).stat().st_size for f in files) / 2**20
    print(f"manifest: {len(groups)} groups, {len(files)} files, {total_mb:.1f} MB")
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    print("lint: ok")
    if a.lint:
        return

    cfg = yaml.safe_load((ROOT / "las" / "config" / "lab_config.yaml").read_text(encoding="utf-8"))
    dest = las_dest(cfg["backup"]["las_dir"])
    print(f"destination: {dest}")
    if not Path(dest.anchor).exists():
        sys.exit(f"destination drive {dest.anchor} not mounted (Google Drive for desktop running?): {dest}")
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")

    todo = [f for f in files if not same(ROOT / f, dest / f)]
    old_csv = dest / "MANIFEST.csv"
    old = []
    if old_csv.exists():
        with open(old_csv, newline="", encoding="utf-8") as fh:
            old = [r["path"] for r in csv.DictReader(fh)]
    gone = [f for f in old if f not in files and (dest / f).exists()]
    print(f"to copy: {len(todo)} files, {sum((ROOT / f).stat().st_size for f in todo) / 2**20:.1f} MB; "
          f"to _superseded: {len(gone)}")
    if a.dry_run:
        for f in todo:
            print("  + " + f)
        for f in gone:
            print("  - " + f)
        return

    dest.mkdir(parents=True, exist_ok=True)
    for f in gone:
        sup = dest / "_superseded" / stamp[:8] / f
        sup.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dest / f), str(sup))
    for i, f in enumerate(todo, 1):
        (dest / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / f, dest / f)
        if i % 50 == 0:
            print(f"  {i}/{len(todo)}")
    with open(old_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["path", "size_bytes", "sha256", "supports"])
        for f in sorted(files):
            w.writerow([f, (ROOT / f).stat().st_size, sha256(ROOT / f), "; ".join(files[f])])
    if not a.no_code:
        print("code snapshot: " + code_snapshot(dest, stamp).name)
    write_readme(dest, manifest, groups, files, total_mb, stamp)
    print(f"done: {dest}")


if __name__ == "__main__":
    main()
