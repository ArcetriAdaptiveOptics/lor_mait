"""Minimal MS-NRBF (.NET BinaryFormatter) reader, enough for the FARO CAM2 document of a .fcdx.

parse(data) -> (root, objects): objects maps object id -> decoded value; class instances are dicts with
"__class__" plus their members; MemberReference values are {"__ref__": id} (use resolve() to follow them).
"""
from __future__ import annotations

import struct

PRIM = {1: "?", 2: "B", 3: "c", 5: "decimal", 6: "d", 7: "h", 8: "i", 9: "q", 10: "b", 11: "f",
        12: "timespan", 13: "datetime", 14: "H", 15: "I", 16: "Q", 17: "null", 18: "string"}
SIZES = {"?": 1, "B": 1, "h": 2, "i": 4, "q": 8, "b": 1, "f": 4, "d": 8, "H": 2, "I": 4, "Q": 8}


class Reader:
    def __init__(self, data: bytes):
        self.d, self.p = data, 0
        self.objects: dict[int, object] = {}
        self.classes: dict[int, tuple] = {}     # object id -> (name, members, types, extra)
        self.libraries: dict[int, str] = {}

    def u8(self): v = self.d[self.p]; self.p += 1; return v
    def i32(self): v = struct.unpack_from("<i", self.d, self.p)[0]; self.p += 4; return v

    def lps(self):  # length-prefixed string (7-bit encoded length)
        n, shift = 0, 0
        while True:
            b = self.u8(); n |= (b & 0x7F) << shift; shift += 7
            if not b & 0x80:
                break
        s = self.d[self.p:self.p + n].decode("utf-8", errors="replace"); self.p += n
        return s

    def prim(self, code):
        t = PRIM[code]
        if t in SIZES:
            v = struct.unpack_from("<" + t, self.d, self.p)[0]; self.p += SIZES[t]; return v
        if t == "c":
            b = self.d[self.p]; n = 1 if b < 0x80 else 2 if b < 0xE0 else 3 if b < 0xF0 else 4
            v = self.d[self.p:self.p + n].decode("utf-8", errors="replace"); self.p += n; return v
        if t in ("timespan", "datetime"):
            v = struct.unpack_from("<q", self.d, self.p)[0]; self.p += 8; return v
        if t in ("decimal", "string"):
            return self.lps()
        raise ValueError(f"primitive {code}")

    # --------------------------------------------------------------- class info
    def class_info(self):
        oid = self.i32(); name = self.lps(); n = self.i32()
        return oid, name, [self.lps() for _ in range(n)]

    def member_types(self, n):
        btypes = [self.u8() for _ in range(n)]
        extra = []
        for bt in btypes:
            if bt in (0, 7):            # Primitive, PrimitiveArray
                extra.append(self.u8())
            elif bt == 3:               # SystemClass
                extra.append(self.lps())
            elif bt == 4:               # Class
                extra.append((self.lps(), self.i32()))
            else:
                extra.append(None)
        return btypes, extra

    def read_members(self, oid, name, members, btypes, extra):
        obj = {"__class__": name, "__id__": oid}
        self.objects[oid] = obj
        for m, bt, ex in zip(members, btypes, extra):
            if bt == 0:
                obj[m] = self.prim(ex)
            else:
                obj[m] = self.record()
        return obj

    # --------------------------------------------------------------- records
    def record(self):
        rt = self.u8()
        if rt == 0:                      # SerializedStreamHeader
            self.p += 16; return {"__header__": True}
        if rt == 12:                     # BinaryLibrary
            lid = self.i32(); self.libraries[lid] = self.lps(); return self.record()
        if rt in (5, 4):                 # ClassWithMembersAndTypes / SystemClassWithMembersAndTypes
            oid, name, members = self.class_info()
            btypes, extra = self.member_types(len(members))
            if rt == 5:
                self.i32()               # library id
            self.classes[oid] = (name, members, btypes, extra)
            return self.read_members(oid, name, members, btypes, extra)
        if rt in (3, 2):                 # ClassWithMembers / SystemClassWithMembers (no types: not expected here)
            oid, name, members = self.class_info()
            if rt == 3:
                self.i32()
            raise ValueError(f"class without member types at {self.p}: {name}")
        if rt == 1:                      # ClassWithId
            oid = self.i32(); mid = self.i32()
            name, members, btypes, extra = self.classes[mid]
            self.classes[oid] = self.classes[mid]
            return self.read_members(oid, name, members, btypes, extra)
        if rt == 6:                      # BinaryObjectString
            oid = self.i32(); s = self.lps(); self.objects[oid] = s; return s
        if rt == 8:                      # MemberPrimitiveTyped
            return self.prim(self.u8())
        if rt == 9:                      # MemberReference
            return {"__ref__": self.i32()}
        if rt == 10:                     # ObjectNull
            return None
        if rt == 13:                     # ObjectNullMultiple256
            return {"__nulls__": self.u8()}
        if rt == 14:                     # ObjectNullMultiple
            return {"__nulls__": self.i32()}
        if rt == 15:                     # ArraySinglePrimitive
            oid = self.i32(); n = self.i32(); code = self.u8()
            t = PRIM[code]
            if t in SIZES:
                arr = list(struct.unpack_from("<%d%s" % (n, t), self.d, self.p)); self.p += n * SIZES[t]
            else:
                arr = [self.prim(code) for _ in range(n)]
            self.objects[oid] = arr; return arr
        if rt in (16, 17):               # ArraySingleObject / ArraySingleString
            oid = self.i32(); n = self.i32()
            arr = self._array_items(n); self.objects[oid] = arr; return arr
        if rt == 7:                      # BinaryArray
            oid = self.i32(); atype = self.u8(); rank = self.i32()
            lengths = [self.i32() for _ in range(rank)]
            if atype in (3, 4, 5):
                [self.i32() for _ in range(rank)]          # lower bounds
            bt = self.u8()
            ex = self.u8() if bt in (0, 7) else self.lps() if bt == 3 else (self.lps(), self.i32()) if bt == 4 else None
            n = 1
            for L in lengths:
                n *= L
            if bt == 0:
                arr = [self.prim(ex) for _ in range(n)]
            else:
                arr = self._array_items(n)
            self.objects[oid] = arr; return arr
        if rt == 11:                     # MessageEnd
            return {"__end__": True}
        raise ValueError(f"record type {rt} at offset {self.p - 1}")

    def _array_items(self, n):
        out = []
        while len(out) < n:
            v = self.record()
            if isinstance(v, dict) and "__nulls__" in v:
                out.extend([None] * v["__nulls__"])
            else:
                out.append(v)
        return out


def parse(data: bytes):
    r = Reader(data)
    root = None
    while r.p < len(r.d):
        v = r.record()
        if isinstance(v, dict) and v.get("__end__"):
            break
        if root is None and isinstance(v, dict) and "__class__" in v:
            root = v
    return root, r.objects


def resolve(v, objects, depth=0, seen=None):
    """Follow __ref__ links (bounded depth) and return a plain structure."""
    seen = seen or set()
    if isinstance(v, dict) and "__ref__" in v:
        oid = v["__ref__"]
        if oid in seen or depth > 40:
            return {"__ref__": oid}
        return resolve(objects.get(oid), objects, depth + 1, seen | {oid})
    if isinstance(v, dict):
        return {k: resolve(x, objects, depth + 1, seen) for k, x in v.items()}
    if isinstance(v, list):
        return [resolve(x, objects, depth + 1, seen) for x in v]
    return v
