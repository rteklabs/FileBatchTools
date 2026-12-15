"""Read-only partial SCBin parser; no resource rewriting or process modification.
Format research: https://gist.github.com/rikka0w0/1643f3726f0bbb0c823f626d277ae2e3
"""
import os
import struct
from pathlib import Path
import hashlib
import pefile

MAGIC = bytes.fromhex("001200000000000100534342696e")
WIDTH = {1:4,2:4,3:6,4:6,5:6,6:6,7:4,8:4,9:4}

def parse(data):
    pos = 0
    def take(n):
        nonlocal pos
        if n < 0 or pos+n > len(data):
            raise ValueError(f"Truncated at {pos:#x}")
        b = data[pos:pos+n]
        pos += n
        return b
    def num(n): return int.from_bytes(take(n), "little")
    if take(14) != MAGIC or num(4) != len(data):
        raise ValueError("Unexpected SCBin header or length")
    if num(1) != 2: raise ValueError("Missing initial section")
    section_size = num(4)
    if num(1) != 1: raise ValueError("Unexpected string marker")
    strings=[]
    for _ in range(num(1)):
        if num(1) != 1: raise ValueError("Unexpected string entry")
        strings.append(take(num(2)).decode("ascii"))
    if num(1) != 15: raise ValueError(f"Command section not found at {pos-1:#x}")
    count=num(4)
    if count > len(data)//5: raise ValueError("Invalid command count")
    commands=[]
    for _ in range(count):
        cid=num(4)
        props=[]
        for _ in range(num(1)):
            kind=num(1)
            if kind not in WIDTH: raise ValueError(f"Unknown property {kind:#x} at {pos-1:#x}")
            payload=take(WIDTH[kind])
            props.append((kind,int.from_bytes(payload[:4],"little")))
        commands.append((cid,props))
    return strings,commands,pos

def resource(path):
    pe=pefile.PE(str(path))
    try:
        for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            if str(t.name)=="UIFILE":
                for n in t.directory.entries:
                    if str(n.name)=="EXPLORER_RIBBON":
                        e=n.directory.entries[0].data.struct
                        return pe.get_data(e.OffsetToData,e.Size)
        raise ValueError("EXPLORER_RIBBON not found")
    finally: pe.close()

def main():
    root=Path(__file__).resolve().parent
    sample=root/"build"/"Sample.bml"
    native=Path(os.environ["WINDIR"])/"SystemResources"/"ExplorerFrame.dll.mun"
    for name,data in [("sample",sample.read_bytes()),("explorer",resource(native))]:
        print(f"=== {name} ===")
        print("SHA256:",hashlib.sha256(data).hexdigest())
        try:
            strings,commands,end=parse(data)
            print("Initial strings:",strings)
            print("Command count:",len(commands),"unique IDs:",len({c for c,_ in commands}))
            print("Command IDs:",", ".join(str(c) for c,_ in commands))
            print("Label resource map:",", ".join(f"{c}:{v}" for c,p in commands for k,v in p if k==1))
            print(f"Next section offset: {end:#x}; bytes: {data[end:end+24].hex(' ')}")
        except ValueError as e:
            print("Partial parser stopped:",e)
            return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())
