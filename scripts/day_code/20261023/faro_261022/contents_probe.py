"""Probe ManagedExternalData/Contents and Metadata of the .fcdx: try zlib/deflate at small offsets, dump readable strings."""
import re, sys, zlib
from pathlib import Path
import olefile
ole = olefile.OleFileIO(sys.argv[1]); out = Path(sys.argv[2])
for name in ("Contents", "Metadata"):
    raw = ole.openstream(["ManagedExternalData", name]).read()
    dec = None
    for off in range(0, 16):
        for wbits in (-15, 15, 31):
            try:
                d = zlib.decompressobj(wbits).decompress(raw[off:])
                if len(d) > len(raw):
                    dec = (off, wbits, d); break
            except Exception:
                pass
        if dec: break
    data = dec[2] if dec else raw
    (out / f"{name}.bin").write_bytes(data)
    print(name, "raw", len(raw), "->", ("decompressed off %d wbits %d: %d bytes" % (dec[0], dec[1], len(data))) if dec else "not compressed")
    strs = re.findall(rb"[\x20-\x7e]{6,}", data)
    print("   ascii strings:", len(strs)); print("   ", [s.decode()[:80] for s in strs[:40]])
    u16 = re.findall(rb"(?:[\x20-\x7e]\x00){6,}", data)
    print("   utf16 strings:", len(u16)); print("   ", [s.decode('utf-16-le')[:60] for s in u16[:40]])
