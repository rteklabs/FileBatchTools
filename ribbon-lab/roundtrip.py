"""Partial lossless SCBin round-trip; unknown sections retained verbatim."""
from pathlib import Path
import struct
import hashlib
import sys

WIDTH = {1:4,2:4,3:6,4:6,5:6,6:6,7:4,8:4,9:4}

def rebuild(data):
    def u16(p): return struct.unpack_from('<H',data,p)[0]
    def u32(p): return struct.unpack_from('<I',data,p)[0]
    def require(ok):
        if not ok: raise ValueError('Unsupported SCBin structure')
    require(data[:14]==bytes.fromhex('001200000000000100534342696e') and u32(14)==len(data))
    require(data[18]==2 and data[23]==1)
    p=25; strings=[]
    for _ in range(data[24]):
        require(data[p]==1); n=u16(p+1); strings.append(data[p+3:p+3+n].decode('ascii')); p+=3+n
    require(data[p]==15); count=u32(p+1); p+=5; commands=[]
    for _ in range(count):
        cid=u32(p); n=data[p+4]; p+=5; props=[]
        for _ in range(n):
            k=data[p]; width=WIDTH[k]; props.append((k,int.from_bytes(data[p+1:p+1+width],'little'))); p+=1+width
        commands.append((cid,props))
    end=p; require(data[end]==16); layout=end+u32(end+1)
    require(data[layout:layout+3]==b'\x0d\x03\x00'); table=u32(layout+3)
    require(table+u32(table)==len(data)); rows=list(struct.iter_unpack('<HII',data[table+4:]))
    head=bytearray(data[:23]); head.extend((1,len(strings)))
    for s in strings:
        b=s.encode('ascii'); head.extend(struct.pack('<BH',1,len(b))+b)
    head.extend(struct.pack('<BI',15,len(commands)))
    for cid,props in commands:
        head.extend(struct.pack('<IB',cid,len(props)))
        for k,v in props: head.extend(bytes([k])+v.to_bytes(WIDTH[k],'little'))
    require(len(head)==end)
    spans={}
    for cid,secondary,o in rows:
        require(layout<=o<table)
        if data[o:o+4]!=b'\x16\x00\x1a\x00': continue
        e=o+u16(o+5); require(data[e-5]==0x3e); t=u32(e-4); stop=t+u16(t)
        require(layout<=t<stop<=table and data[t+2:t+5]==b'\x18\x01\x3e')
        n=u16(t+5); q=t+7; groups=[]
        for _ in range(n):
            require(data[q:q+5]==b'\x16\x00\x07\x00\x10'); size=u16(q+5); require(size>=7 and q+size<=stop)
            groups.append(data[q:q+5]+struct.pack('<H',size)+data[q+7:q+size]); q+=size
        require(q==stop); body=b'\x18\x01\x3e'+struct.pack('<H',len(groups))+b''.join(groups)
        spans[t]=struct.pack('<H',len(body)+2)+body
    head.extend(data[end:layout]); head.extend(data[layout:layout+3]+struct.pack('<I',table)); p=layout+7
    for t,b in sorted(spans.items()):
        require(p<=t); head.extend(data[p:t]); head.extend(b); p=t+len(b)
    head.extend(data[p:table]); head.extend(struct.pack('<I',4+10*len(rows)))
    for row in rows: head.extend(struct.pack('<HII',*row))
    return bytes(head),len(commands),len(spans),len(rows)

def main():
    root=Path(__file__).resolve().parent
    paths=[Path(a) for a in sys.argv[1:]] or sorted((root/'build'/'diff').glob('*.bml'))+[root/'build'/'research'/'ExplorerRibbon.bml']
    for path in paths:
        data=path.read_bytes(); out,c,g,r=rebuild(data)
        if out!=data: raise ValueError(f'{path.name}: round-trip mismatch')
        print(f'{path.name}: PASS {len(data)} bytes; {c} commands; {g} group lists; {r} references; SHA256 {hashlib.sha256(out).hexdigest()}')
if __name__=='__main__': main()
