"""Extract the measured features of a FARO CAM2 .fcdx (CAM2 11.88) into JSON + CSV.

usage: python fcdx_features.py "../../../lab/DMS board 261022.fcdx" OUT_DIR
Steps: OLE2 container -> ManagedExternalData/Contents (raw deflate after a 5-byte header) -> MS-NRBF object graph
(nrbf.py) -> every Faro.Metrology.Entities.Management.Entity: name, factory (feature type), geometry (numbers),
fit statistics, number of probe readings and the raw reading coordinates. Units as stored by CAM2 (mm, radians).
"""
import csv
import json
import math
import sys
import zlib
from pathlib import Path

import olefile

import nrbf

src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
ole = olefile.OleFileIO(str(src))
raw = ole.openstream(["ManagedExternalData", "Contents"]).read()
data = zlib.decompressobj(-15).decompress(raw[5:])
root, objs = nrbf.parse(data)


def R(v, depth=0):
    """Resolve references, drop bookkeeping, keep numbers."""
    if depth > 12:
        return "..."
    if isinstance(v, dict) and "__ref__" in v:
        return R(objs.get(v["__ref__"]), depth + 1)
    if isinstance(v, dict):
        return {k: R(x, depth + 1) for k, x in v.items() if k != "__id__"}
    if isinstance(v, list):
        return [R(x, depth + 1) for x in v]
    return v


def numbers(g, prefix=""):
    """Flatten a geometry into name -> number (Point3D x/y/z, UnitVector3D i/j/k, lengths, angles)."""
    flat = {}
    if isinstance(g, dict):
        cls = g.get("__class__", "")
        if cls.endswith("BaseLength") or cls.endswith("Angle"):
            for k, v in g.items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    flat[prefix.rstrip(".")] = v
                    break
            return flat
        for k, v in g.items():
            if k.startswith("__"):
                continue
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                flat[prefix + k] = v
            elif isinstance(v, (dict, list)):
                flat.update(numbers(v, prefix + k + "."))
    elif isinstance(g, list):
        for i, v in enumerate(g):
            flat.update(numbers(v, prefix + f"{i}."))
    return flat


# readings: EntityReadings objects reference the entity id string
readings_by_entity = {}
for o in objs.values():
    if isinstance(o, dict) and o.get("__class__", "").endswith("Measurement.EntityReadings"):
        r = R(o)
        key = next((v for k, v in r.items() if isinstance(v, str) and k.lower().endswith("id")), None)
        pts = []
        def walk(x):
            if isinstance(x, dict):
                if x.get("__class__", "").endswith("Measurement.Reading"):
                    pts.append(numbers(x))
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(r)
        if key:
            readings_by_entity.setdefault(key, []).extend(pts)

rows, full = [], {}
for o in objs.values():
    if not (isinstance(o, dict) and o.get("__class__") == "Faro.Metrology.Entities.Management.Entity"):
        continue
    e = R(o)
    geo = numbers(e.get("geometry"))
    st = numbers(e.get("stats"))
    gtype = (e.get("geometryType") or "").split(",")[0].replace("Faro.Math.Geometries.", "")
    rd = readings_by_entity.get(e["id"], [])
    full[e["name"]] = {"id": e["id"], "factory": e["factoryInternalName"], "geometry_type": gtype,
                       "geometry": geo, "stats": st, "n_readings": len(rd), "readings": rd,
                       "parent": (e.get("parentEntity") or {}).get("name") if isinstance(e.get("parentEntity"), dict) else None}
    rows.append({"name": e["name"], "type": gtype, "factory": e["factoryInternalName"], "n_readings": len(rd),
                 **{k: v for k, v in geo.items() if not k.startswith("matrix.") or k.split(".")[-1].startswith(("d", "D"))}})
rows.sort(key=lambda r: r["name"])
(out / "features.json").write_text(json.dumps(full, indent=1, default=str))
keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("name", "type", "factory", "n_readings"), k))
with open(out / "features.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
for r in rows:
    vals = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ("name", "type", "factory", "n_readings")}
    print(ascii(f"{r['name']:28s} {r['type']:22s} n={r['n_readings']:3d}  {vals}"))
