"""Read-only SCBin reference-table inspection. No resource modification."""
from pathlib import Path
import os
import struct
from inspect_scbin import parse, resource

def references(data):
    _, commands, end = parse(data)
    if data[end] != 0x10:
        raise ValueError("Unexpected section marker")
    layout = end + struct.unpack_from("<I", data, end+1)[0]
    if data[layout:layout+3] != b"\x0d\x03\x00":
        raise ValueError("Unexpected layout marker")
    table = struct.unpack_from("<I", data, layout+3)[0]
    if not layout+7 <= table <= len(data)-4:
        raise ValueError("Invalid table pointer")
    size = struct.unpack_from("<I", data, table)[0]
    if size < 4 or (size-4) % 10 or table+size != len(data):
        raise ValueError("Unexpected table extent")
    rows = list(struct.iter_unpack("<HII", data[table+4:]))
    if any(not layout <= offset < table for _,_,offset in rows):
        raise ValueError("Reference outside layout")
    ids = {cid for cid,_ in commands}
    return layout, table, rows, ids

def main():
    root=Path(__file__).resolve().parent
    paths=sorted((root/"build"/"diff").glob("*.bml"))
    items=[(p.name,p.read_bytes()) for p in paths]
    items.append(("Explorer",resource(Path(os.environ["WINDIR"])/"SystemResources"/"ExplorerFrame.dll.mun")))
    failed=False
    for name,data in items:
        print("\n===",name,"===")
        try:
            layout,table,rows,ids=references(data)
            print(f"Layout: {layout:#x}; reference table: {table:#x}; records: {len(rows)}")
            matched={cid for cid,secondary,offset in rows if cid in ids}
            print(f"Command IDs represented: {len(matched)}/{len(ids)}")
            print("Missing IDs:", sorted(ids-matched))
            for cid,secondary,offset in rows:
                if cid in ids and (name!="Explorer" or len(ids)<30):
                    print(f"{cid:5} secondary={secondary} offset={offset:#06x} header={data[offset:offset+12].hex(' ')}")
            if name=="Explorer":
                from collections import Counter
                print("Referenced node prefixes:",Counter(data[o:o+4].hex() for _,_,o in rows))
        except (ValueError,struct.error,IndexError) as exc:
            failed=True
            print("Unsupported structure:",exc)
    return int(failed)

if __name__=="__main__":
    raise SystemExit(main())
