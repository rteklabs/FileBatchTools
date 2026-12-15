"""Variable-length ID mutation of the exact known standalone sample only."""
from pathlib import Path
import hashlib
import struct
import sys

BASE_HASH = 'daed30f362bae2be0e1f0b263958d455fb85dba770f2fadcc9a91133e463eae1'

def relocate(data):
    if hashlib.sha256(data).hexdigest() != BASE_HASH:
        raise ValueError('Unsupported sample; exact baseline required')
    # Offsets for this exact baseline, not general SCBin grammar.
    layout, table = 0x1d5, 0x514
    ids = dict(zip(range(2,7),range(30000,30005)))
    rows = list(struct.iter_unpack('<HII',data[table+4:]))
    out = bytearray(data[:table])
    def write(p,fmt,v): struct.pack_into(fmt,out,p,v)
    def add16(p,n): write(p,'<H',struct.unpack_from('<H',data,p)[0]+n)
    for i in range(5):
        write(54+10*i,'<I',30000+i)
    for cid,name in zip(range(2,7),('cmdFileBatchTab','cmdBatchGroup','cmdRename','cmdConvert','cmdJpeg')):
        s=name.encode('utf-16le')
        token=struct.pack('<IBHBH',cid,0,{2:26,3:7}.get(cid,15),16,len(s))+s
        if data[:layout].count(token)!=1: raise ValueError('Symbol mismatch')
        write(data.index(token,0,layout),'<I',ids[cid])
    edits={}
    for cid,secondary,o in rows:
        if cid not in ids or secondary: continue
        n=struct.unpack_from('<H',data,o+5)[0]
        start=data.index(bytes([4,cid]),o+7,o+n)
        edits[start]=bytes([3])+struct.pack('<H',ids[cid])
        add16(o+5,4 if cid==3 else 1)
    def moved(p): return p+sum(q<p for q in edits)
    for p,n in [(0x1e1,1),(0x47a,4),(0x47e,4),(0x49c,3)]: add16(p,n)
    for p in (0x1fb,0x222,0x227,0x22c):
        if data[p]!=0x3e: raise ValueError('Pointer marker mismatch')
        write(p+1,'<I',moved(struct.unpack_from('<I',data,p+1)[0]))
    write(layout+3,'<I',moved(table)); write(14,'<I',len(data)+len(edits))
    for p,b in sorted(edits.items(),reverse=True): out[p:p+2]=b
    out.extend(struct.pack('<I',4+10*len(rows)))
    for cid,secondary,o in rows: out.extend(struct.pack('<HII',ids.get(cid,cid),secondary,moved(o)))
    return bytes(out)

def main():
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'build'/'diff'
    result=relocate((root/'base.bml').read_bytes())
    if result!=(root/'ids.bml').read_bytes(): raise ValueError('Compiler reference mismatch; no output written')
    target=root/'relocated.bml'; target.write_bytes(result)
    print('PASS: variable-length mutation matches compiler reference exactly')
    print('SHA256:',hashlib.sha256(result).hexdigest()); print('Output:',target)
if __name__=='__main__': main()
