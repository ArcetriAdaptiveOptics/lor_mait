"""Group membership (ParentChildRelationship) of every feature in a CAM2 file."""
import sys, zlib
import olefile
import nrbf
ole = olefile.OleFileIO(sys.argv[1])
root, objs = nrbf.parse(zlib.decompressobj(-15).decompress(ole.openstream(["ManagedExternalData", "Contents"]).read()[5:]))
R = lambda v: R(objs.get(v["__ref__"])) if isinstance(v, dict) and "__ref__" in v else v
name = {R(o["id"]): R(o["name"]) for o in objs.values() if isinstance(o, dict) and o.get("__class__") == "Faro.Metrology.Entities.Management.Entity"}
for o in objs.values():
    if isinstance(o, dict) and o.get("__class__") == "Faro.Metrology.Entities.Management.ParentChildRelationship":
        rid = R(o["EntityRelationship+relationshipID"]); child, parent = rid.split(" Parent: ")
        print(ascii(f"{name.get(parent, parent):10s} <- {name.get(child, child)}"))
