"""Read-only SCBin tab/group inventory. Does not rewrite resources."""
from pathlib import Path
import struct
import sys
from inspect_references import references

def hierarchy(data):
    layout, table, rows, ids = references(data)
    by_offset = {offset: cid for cid, secondary, offset in rows if secondary == 0}
    def u16(p):
        return struct.unpack_from("<H", data, p)[0]
    result = []
    for cid, secondary, offset in rows:
        if data[offset:offset+4] != bytes.fromhex("16001a00"):
            continue
        end = offset + u16(offset+5)
        if end > table or data[end-5] != 0x3e:
            raise ValueError(f"Invalid tab reference {cid}")
        target = struct.unpack_from("<I", data, end-4)[0]
        if not layout <= target <= table-7:
            raise ValueError(f"Invalid target {cid}")
        stop = target + u16(target)
        if not target+7 <= stop <= table or data[target+2:target+5] != bytes.fromhex("18013e"):
            raise ValueError(f"Invalid group list {cid}")
        count = u16(target+5)
        q = target+7
        groups = []
        for _ in range(count):
            if q+7 > stop or data[q:q+5] != bytes.fromhex("1600070010"):
                raise ValueError(f"Invalid group node {cid} at {q:#x}")
            length = u16(q+5)
            if length < 7 or q+length > stop:
                raise ValueError(f"Invalid group length {cid}")
            groups.append((by_offset.get(q), q, length))
            q += length
        if q != stop:
            raise ValueError(f"Group list extent mismatch {cid}")
        result.append((cid, target, groups))
    return result

def main():
    root = Path(__file__).resolve().parent
    paths = [Path(a) for a in sys.argv[1:]] or sorted((root/"build"/"diff").glob("*.bml")) + [root/"build"/"research"/"ExplorerRibbon.bml"]
    for path in paths:
        result = hierarchy(path.read_bytes())
        print(f"{path.name}: {len(result)} tab-related nodes; {sum(len(g) for _,_,g in result)} group references")
        for cid,target,groups in result:
            print(f"  {cid}: {target:#x} -> {[g[0] for g in groups]}")
if __name__ == "__main__":
    main()
