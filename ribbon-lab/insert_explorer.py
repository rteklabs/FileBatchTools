"""Offline Explorer ribbon candidate for the exact researched build.
No Windows files, registry, Explorer process or installed resources are changed.
Candidate is NOT runtime validated; do not install it.
"""
import hashlib
import json
import struct
from pathlib import Path

EXPLORER = '00074509b646a96372b0d58a51b98d237e2702d4b83f3db22b1ea9e27e81fca0'
DONOR = '59e7881ee9f2f748d06a7b3c518a6da9ca333821ec2aabd0996d42e3067668da'
WIDTH = {1:4,2:4,3:6,4:6,5:6,6:6,7:4,8:4,9:4}
LABELS = ['FileBatch Tools','Batch Tools','Batch Rename','Convert Image','Quick JPEG']
NAMES = ['cmdFBToolsTab','cmdFBToolsGroup','cmdFBToolsRename','cmdFBToolsConvert','cmdFBToolsJpeg']

def require(ok, msg):
    if not ok: raise ValueError(msg)

def u16(d,p): return struct.unpack_from('<H',d,p)[0]
def u32(d,p): return struct.unpack_from('<I',d,p)[0]

def sections(d):
    require(u32(d,14)==len(d),'Bad total size')
    p=25
    for _ in range(d[24]):
        require(d[p]==1,'String marker'); p+=3+u16(d,p+1)
    count_at=p+1; require(d[p]==15,'Command marker'); count=u32(d,count_at); p+=5
    ids=set(); resources=set()
    for _ in range(count):
        cid,n=struct.unpack_from('<IB',d,p); ids.add(cid); p+=5
        for _ in range(n):
            k=d[p]; resources.add(u32(d,p+1)); p+=1+WIDTH[k]
    end=p; require(d[p]==16,'Symbol marker'); layout=p+u32(d,p+1)
    symbols=u32(d,p+5); p+=9
    for _ in range(symbols):
        cid,sec,typ,marker,n=struct.unpack_from('<IBHBH',d,p)
        require(marker==16 and n%2==0,'Symbol entry'); ids.add(cid); p+=10+n
    require(p==layout and d[layout:layout+3]==b'\x0d\x03\x00','Layout marker')
    table=u32(d,layout+3); require(table+u32(d,table)==len(d),'Table extent')
    rows=list(struct.iter_unpack('<HII',d[table+4:]))
    return count_at,count,end,layout,table,rows,ids,resources

def build(original,donor,mode0_trial=False):
    require(hashlib.sha256(original).hexdigest()==EXPLORER,'Unsupported Explorer resource hash')
    require(hashlib.sha256(donor).hexdigest()==DONOR,'Unsupported donor hash')
    count_at,count,end,layout,table,rows,ids,res=sections(original)
    new_ids=list(range(30000,30005)); require(not (set(new_ids)&(ids|{r[0] for r in rows})),'Command collision')
    # Resource IDs are placeholders, checked against parsed property values only.
    label_ids=next(list(range(i,i+5)) for i in range(58000,59000,5) if not set(range(i,i+5))&res)
    commands=b''.join(struct.pack('<IBBI',cid,1,1,rid) for cid,rid in zip(new_ids,label_ids))
    # Explorer already owns cmdRename; reject duplicate symbol names, not just IDs.
    existing_names=set(); q=end+9
    for _ in range(u32(original,end+5)):
        _,_,_,_,n=struct.unpack_from('<IBHBH',original,q)
        existing_names.add(original[q+10:q+10+n].decode('utf-16le').casefold()); q+=10+n
    require(not ({n.casefold() for n in NAMES}&existing_names),'Symbol name collision')
    symbols=b''
    for cid,typ,name in reversed(list(zip(new_ids,[26,7,15,15,15],NAMES))):
        s=name.encode('utf-16le'); symbols+=struct.pack('<IBHBH',cid,0,typ,16,len(s))+s
    # Identify original list boundaries; all 0x3e absolute pointers must target a known list.
    root_end=layout+7+u16(original,layout+12)
    require(root_end+u32(original,root_end)==table,'List section extent')
    starts=set(); q=root_end+4
    while q<table:
        n=u16(original,q); require(n>=7 and q+n<=table and original[q+2:q+4]==b'\x18\x01','List boundary'); starts.add(q); q+=n
    require(q==table,'List coverage')
    pointers=[]
    for p in range(layout+7,root_end-4):
        if original[p]==0x3e and u32(original,p+1) in starts: pointers.append((p+1,u32(original,p+1)))
    require(len(pointers)==43 and set(v for _,v in pointers)==starts,'Unexpected pointer coverage')
    # Existing six ordinary tab entries; append immediately before contextual list.
    marker=0x5259; insert=0x52ee
    require(original[marker:marker+5]==b'\x18\x01\x02\x06\x00' and original[insert:insert+5]==b'\x18\x01\x03\x22\x00','Unexpected tab list')
    donor_list=donor[0x47f:0x504]; require(u16(donor_list,0)==len(donor_list),'Donor length')
    # Use the same application-mode property as Explorer's ordinary Home tab.
    tab=bytearray(original[0x52a6:0x52be])
    require(tab==bytes.fromhex('16001a001018000301013d04010101000301103e55640000'),'Unexpected Home tab template')
    struct.pack_into('<H',tab,17,30000)
    if mode0_trial:
        # Controlled trial: keep revision 2 unique symbols, use the simple donor-style tab without a mode property.
        tab=bytearray(bytes.fromhex('16001a00101300020101000330753e00000000'))
    growth=len(commands)+len(symbols); delta=growth+len(tab)
    new_list=table+delta; struct.pack_into('<I',tab,len(tab)-4,new_list)
    head=bytearray(original[:end]); struct.pack_into('<I',head,count_at,count+5); head.extend(commands)
    sym=bytearray(original[end:layout]); struct.pack_into('<I',sym,1,len(sym)+len(symbols)); struct.pack_into('<I',sym,5,u32(sym,5)+5); sym.extend(symbols); head.extend(sym)
    body=bytearray(original[layout:table]); struct.pack_into('<I',body,3,new_list+len(donor_list)); struct.pack_into('<H',body,12,u16(body,12)+len(tab)); struct.pack_into('<H',body,marker-layout+3,7)
    struct.pack_into('<I',body,root_end-layout,u32(original,root_end)+len(donor_list))
    for p,v in pointers: struct.pack_into('<I',body,p-layout,v+delta)
    body[insert-layout:insert-layout]=tab; body.extend(donor_list)
    def moved(p): return p+growth+(len(tab) if p>=insert else 0)
    new_rows=[(cid,sec,moved(p)) for cid,sec,p in rows]
    new_rows.extend([(30000,0,insert+growth),(30001,0,new_list+7),(30002,0,new_list+0x4b3-0x47f),(30003,0,new_list+0x4ce-0x47f),(30004,0,new_list+0x4e9-0x47f)])
    new_rows.sort(); head.extend(body); head.extend(struct.pack('<I',4+10*len(new_rows)))
    for row in new_rows: head.extend(struct.pack('<HII',*row))
    struct.pack_into('<I',head,14,len(head)); result=bytes(head)
    _,nc,_,nl,nt,nr,ni,_=sections(result)
    require(nc==count+5 and len(nr)==len(rows)+5 and set(new_ids)<=ni,'Candidate count mismatch')
    require(nt==new_list+len(donor_list),'Candidate table mismatch')
    # Check every existing reference points to the original node prefix and length.
    for cid,sec,p in rows:
        require((cid,sec,moved(p)) in nr and result[moved(p):moved(p)+7]==original[p:p+7],'Existing node header changed')
    for p,v in pointers: require(u32(result,moved(p))==moved(v),'Pointer relocation mismatch')
    for cid,sec,p in nr: require(nl<=p<nt and result[p:p+2]==b'\x16\x00','Invalid reference target')
    report=dict(original_size=len(original),candidate_size=len(result),commands=nc,references=len(nr),relocated_pointers=len(pointers),ordinary_tabs=7,sha256=hashlib.sha256(result).hexdigest(),labels=dict(zip(label_ids,LABELS)),runtime_validated=False,revision=3 if mode0_trial else 2,symbols=NAMES)
    return result,report

def main():
    root=Path(__file__).resolve().parent/'build'; out=root/'research'
    result,report=build((out/'ExplorerRibbon.bml').read_bytes(),(root/'diff'/'ids.bml').read_bytes())
    (out/'ExplorerCandidate.bml').write_bytes(result)
    (out/'candidate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2)); print('OFFLINE STRUCTURAL TEST ONLY. Do not install candidate.')
if __name__=='__main__': main()
