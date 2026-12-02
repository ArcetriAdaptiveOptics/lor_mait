"""Extract the SQLite databases from a FARO CAM2 .fcdx file (OLE2 container) and print their tables.
usage: python extract_fcdx.py FILE.fcdx OUT_DIR"""
import sqlite3
import sys
from pathlib import Path
import olefile
src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
ole = olefile.OleFileIO(str(src))
for e in ole.listdir(streams=True, storages=False):
    if e[-1].endswith(".db"):
        p = out / e[-1]; p.write_bytes(ole.openstream(e).read())
        con = sqlite3.connect(p)
        tabs = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        print(f"== {e[-1]}")
        for tb in tabs:
            n = con.execute(f'select count(*) from "{tb}"').fetchone()[0]
            cols = [c[1] for c in con.execute(f'pragma table_info("{tb}")')]
            print(ascii(f"   {tb} ({n} rows): {cols[:14]}"))
