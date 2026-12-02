"""Creation time of every measured feature (CAM2 .NET ticks -> local time) and the device positions of the readings."""
import datetime as dt
import sys
import zlib
from pathlib import Path

import olefile

import nrbf

src = Path(sys.argv[1])
ole = olefile.OleFileIO(str(src))
root, objs = nrbf.parse(zlib.decompressobj(-15).decompress(ole.openstream(["ManagedExternalData", "Contents"]).read()[5:]))


def R(v):
    return R(objs.get(v["__ref__"])) if isinstance(v, dict) and "__ref__" in v else v


def ticks(t):
    """.NET DateTime.ToBinary(): low 62 bits = ticks (100 ns since 0001-01-01), top 2 bits = kind."""
    t &= (1 << 62) - 1
    return dt.datetime(1, 1, 1) + dt.timedelta(microseconds=t / 10)


rows = []
for o in objs.values():
    if isinstance(o, dict) and o.get("__class__") == "Faro.Metrology.Entities.Management.Entity":
        n = R(o["name"])
        if n.endswith(("_World", "_Coordinate System 1")) or n in ("World", "CAD Assembly"):
            continue
        rows.append((ticks(R(o["creationTimeStamp"])), n, R(o["factoryInternalName"])))
for t, n, f in sorted(rows):
    print(ascii(f"{t:%Y-%m-%d %H:%M:%S}  {n:30s} {f}"))
pos = sorted({R(v) for o in objs.values() if isinstance(o, dict) for k, v in o.items()
              if isinstance(R(v), str) and R(v).startswith("Device Position")})
print("device positions mentioned:", pos)
