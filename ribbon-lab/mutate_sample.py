"""Controlled standalone sample mutation; never touches Explorer resources."""
from pathlib import Path
import struct
import hashlib
from inspect_references import references

def swap_buttons(data):
    layout, table, rows, ids = references(data)
    if ids != {2,3,4,5,6,61000}:
        raise ValueError("Only the original standalone sample is supported")
    out = bytearray(data)
    def symbol(cid,name):
        s=name.encode("utf-16le")
        return struct.pack("<IBHBH",cid,0,15,16,len(s))+s
    a,b=symbol(5,"cmdConvert"),symbol(4,"cmdRename")
    pair=a+b
    if data[:layout].count(pair)!=1:
        raise ValueError("Unexpected symbol ordering")
    p=data.index(pair,0,layout)
    out[p:p+len(pair)]=b+a
    offsets={cid:o for cid,secondary,o in rows if secondary==0}
    x,y=offsets[4],offsets[5]
    n=struct.unpack_from("<H",data,x+5)[0]
    if n!=26 or y!=x+n or struct.unpack_from("<H",data,y+5)[0]!=n:
        raise ValueError("Unexpected button layout")
    out[x:y+n]=data[y:y+n]+data[x:y]
    for i,(cid,secondary,o) in enumerate(rows):
        if secondary==0 and cid in (4,5):
            struct.pack_into("<I",out,table+4+i*10+6,y if cid==4 else x)
    references(bytes(out))
    return bytes(out)

def main():
    root=Path(__file__).resolve().parent/"build"/"diff"
    data=(root/"base.bml").read_bytes()
    expected=(root/"order.bml").read_bytes()
    actual=swap_buttons(data)
    if actual!=expected:
        raise ValueError("Mutation differs from compiler reference; no output written")
    target=root/"reordered.bml"
    target.write_bytes(actual)
    print("PASS: independently mutated binary exactly matches compiler reference")
    print("SHA256:",hashlib.sha256(actual).hexdigest())
    print("Output:",target)
if __name__=="__main__":
    main()
