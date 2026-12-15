"""Insert an independent second tab into the known standalone ribbon sample.
Uses the separately compiled one-group variant as a donor for the OneButton
layout template. The two-tab compiler output is used only as a test oracle.
Never touches Windows system resources.
"""
from pathlib import Path
import hashlib
import struct
import sys

BASE = 'daed30f362bae2be0e1f0b263958d455fb85dba770f2fadcc9a91133e463eae1'
GROUP = '54713d54836611e87b6c69929efd5e030ecec65dd2981e23b0112d82a60e0f3f'

def insert_tab(base, donor):
    if hashlib.sha256(base).hexdigest() != BASE or hashlib.sha256(donor).hexdigest() != GROUP:
        raise ValueError('Unsupported input: exact baseline and donor required')
    def u16(n): return struct.pack('<H', n)
    def u32(n): return struct.pack('<I', n)
    def command(cid, label): return struct.pack('<IBBI',cid,1,1,label)
    def symbol(cid, typ, name):
        s=name.encode('utf-16le')
        return struct.pack('<IBHBH',cid,0,typ,16,len(s))+s
    # Reconstruct the command and symbol sections.
    header=bytearray(base[:104]); struct.pack_into('<I',header,50,9)
    header.extend(b''.join(command(cid,60000+cid-1) for cid in (7,8,9)))
    header.extend(command(61000,60009))
    symbols=bytearray(base[114:469]); extra=b''.join((symbol(9,15,'cmdExtra'),symbol(8,7,'cmdExtraGroup'),symbol(7,26,'cmdExtraTab')))
    symbols[197:197]=extra
    struct.pack_into('<I',symbols,1,len(symbols)); struct.pack_into('<I',symbols,5,16)
    header.extend(symbols)
    layout=len(header); old_layout=469; old_table=1300
    # Build the second tab's group list using the OneButton group template.
    group=bytearray(donor[0x551:0x592]); group[12]=8; group[-1]=9
    extra_list=u16(7+len(group))+bytes.fromhex('18013e0100')+group
    extra_tab=bytes.fromhex('16001a001012000201010004073e')+u32(0)
    body=bytearray(base[old_layout:old_table]); body[43:43]=extra_tab
    body[810+18:810+18]=extra_list
    def moved(p): return p+(layout-old_layout)+(18 if p>=old_layout+43 else 0)+(len(extra_list) if p>=old_layout+810 else 0)
    table=moved(old_table)
    struct.pack_into('<I',body,3,table)
    struct.pack_into('<H',body,12,0x29e+18)
    struct.pack_into('<H',body,23,2)
    struct.pack_into('<I',body,39,moved(0x47e))
    new_list=layout+810+18
    struct.pack_into('<I',body,57,new_list)
    struct.pack_into("<I",body,0x2a5+18,0x9a+len(extra_list))
    for p in (0x4d,0x52,0x57):
        target=struct.unpack_from('<I',base,old_layout+p+1)[0]
        struct.pack_into('<I',body,p+18+1,moved(target))
    rows=[(cid,secondary,moved(p)) for cid,secondary,p in struct.iter_unpack('<HII',base[old_table+4:])]
    rows.extend([(7,0,layout+43),(8,0,new_list+7),(9,0,new_list+7+44)])
    rows.sort()
    header.extend(body); header.extend(u32(4+10*len(rows)))
    for row in rows: header.extend(struct.pack('<HII',*row))
    struct.pack_into('<I',header,14,len(header))
    return bytes(header)

def main():
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'build'/'diff'
    actual=insert_tab((root/'base.bml').read_bytes(),(root/'group.bml').read_bytes())
    expected=(root/'tab.bml').read_bytes()
    if actual!=expected:
        first=next((i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b),min(len(actual),len(expected)))
        raise ValueError(f'Compiler reference mismatch at {first:#x}; no output written')
    path=root/'inserted_tab.bml'; path.write_bytes(actual)
    print('PASS: independent second-tab insertion matches compiler reference exactly')
    print('Size:',len(actual),'SHA256:',hashlib.sha256(actual).hexdigest())
    print('Output:',path)
if __name__=='__main__': main()
