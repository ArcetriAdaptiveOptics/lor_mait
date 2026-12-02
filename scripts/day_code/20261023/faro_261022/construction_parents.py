"""List what each constructed feature (intersections, offsets, angle, length) is built from, from the CAM2
ConstructionRelationship objects (firstEntity / secondEntity)."""
import sys
import zlib
from pathlib import Path

import olefile

import nrbf

src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "DMS board 261022.fcdx"
ole = olefile.OleFileIO(str(src))
root, objs = nrbf.parse(zlib.decompressobj(-15).decompress(ole.openstream(["ManagedExternalData", "Contents"]).read()[5:]))


def R(v):
    return R(objs.get(v["__ref__"])) if isinstance(v, dict) and "__ref__" in v else v


name = {}
for o in objs.values():
    if isinstance(o, dict) and o.get("__class__") == "Faro.Metrology.Entities.Management.Entity":
        name[R(o["id"])] = R(o["name"])
        name[o["__id__"]] = R(o["name"])
for o in objs.values():
    if isinstance(o, dict) and o.get("__class__") == "Faro.Metrology.Entities.Management.ConstructionRelationship":
        rid = R(o["EntityRelationship+relationshipID"])
        if rid.startswith(("UCS", "Coordinate")):
            continue
        a, b = o["EntityRelationship+firstEntity"], o["EntityRelationship+secondEntity"]
        na = name.get(a["__ref__"]) if isinstance(a, dict) and "__ref__" in a else a
        nb = name.get(b["__ref__"]) if isinstance(b, dict) and "__ref__" in b else b
        print(ascii(f"{rid:62s} {na} <- {nb}"))
