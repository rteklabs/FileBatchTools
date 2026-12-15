"""Build local RC string resources for isolated baseline and candidate hosts.
Only labels are copied; original images and other shell-specific resources
are deliberately not included. No system file is modified.
"""
from pathlib import Path
import os
import json
import pefile

def strings(path):
    pe=pefile.PE(str(path))
    try:
        for kind in getattr(getattr(pe,"DIRECTORY_ENTRY_RESOURCE",None),"entries",[]):
            if kind.id!=6: continue
            for block in kind.directory.entries:
                if block.id is None: continue
                langs=block.directory.entries
                if not langs: continue
                lang=next((l for l in langs if l.id==1033),langs[0])
                info=lang.data.struct
                raw=pe.get_data(info.OffsetToData,info.Size)
                p=0
                for slot in range(16):
                    n=int.from_bytes(raw[p:p+2],"little"); p+=2
                    if p+n*2>len(raw): raise ValueError("Truncated string block")
                    value=raw[p:p+n*2].decode("utf-16le",errors="replace"); p+=n*2
                    if value: yield (block.id-1)*16+slot,value
    finally: pe.close()

def quote(s):
    return '"'+s.replace('\\','\\\\').replace('"','""').replace('\r','\\r').replace('\n','\\n').replace('\t','\\t')+'"'

def main():
    root=Path(__file__).resolve().parent/"build"/"research"
    win=Path(os.environ["WINDIR"])
    sources=[win/"System32"/"ExplorerFrame.dll",win/"SystemResources"/"ExplorerFrame.dll.mun",win/"System32"/"en-US"/"ExplorerFrame.dll.mui"]
    labels={}
    for p in sources:
        if p.is_file(): labels.update(strings(p))
    if not labels: raise ValueError("No original label resources found")
    audit=json.loads((root/"label_audit.json").read_text(encoding="utf-8"))
    report=json.loads((root/"candidate.json").read_text(encoding="utf-8"))
    extra={int(k):v for k,v in report["labels"].items()}
    if audit["collisions"] or set(audit["ids"])!=set(extra) or set(extra)&set(labels):
        raise ValueError("Label audit mismatch or collision")
    for name,bml,values in [("BaselineHost","ExplorerRibbon.bml",labels),("CandidateHost","ExplorerCandidate.bml",labels|extra)]:
        rc=['LANGUAGE 9, 1',f'EXPLORER_RIBBON UIFILE "{bml}"','STRINGTABLE','BEGIN']
        rc.extend(f'    {i} {quote(s)}' for i,s in sorted(values.items()))
        rc.append('END')
        (root/(name+".rc")).write_text('\n'.join(rc)+'\n',encoding="utf-16")
        print(name,":",len(values),"strings; local test resource only")
if __name__=="__main__": main()
