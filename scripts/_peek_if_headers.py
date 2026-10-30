# -*- coding: utf-8 -*-
"""Print FITS headers of the BAX699 IF / IM folders (no full cubes)."""
from pathlib import Path

def header(path: Path) -> dict:
    raw = path.read_bytes()
    cards, pos = [], 0
    while not any(c.rstrip() == "END" for c in cards):
        block = raw[pos:pos + 2880].decode("ascii", "replace")
        cards += [block[i:i + 80] for i in range(0, 2880, 80)]
        pos += 2880
    return {c[:8].strip(): c[10:].split("/")[0].strip().strip("'").strip()
            for c in cards if c[8:10] == "= "}

roots = [
    Path(r"C:\Users\labot\Downloads\BAX699_IM_20261015_134515-20261016T153621Z-1-001\20261015_134515"),
    Path(r"C:\Users\labot\Downloads\BAX699_IF_20261015_134515-20261016T153534Z-1-001\20261015_134515"),
]
for root in roots:
    print("===", root.parent.name)
    for name in ("IMCube.fits", "cmd_matrix.fits", "amplitude.fits", "modes_list.fits",
                 "index_list.fits", "mode_00000.fits", "template.fits"):
        p = root / name
        if not p.exists():
            continue
        h = header(p)
        nax = int(float(h.get("NAXIS", "0")))
        shape = [h.get(f"NAXIS{i}") for i in range(1, nax + 1)]
        print(f"  {name:22s} BITPIX={h.get('BITPIX'):>4s} shape={shape} bytes={p.stat().st_size}")
