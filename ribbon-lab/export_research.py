"""Opt-in local research snapshot; never modifies or distributes system files."""
from pathlib import Path
import os
import json
import hashlib
from inspect_scbin import resource
from inspect_references import references

def main():
    root = Path(__file__).resolve().parent / "build" / "research"
    root.mkdir(parents=True, exist_ok=True)
    data = resource(Path(os.environ["WINDIR"]) / "SystemResources" / "ExplorerFrame.dll.mun")
    layout, table, rows, ids = references(data)
    records = []
    for cid, secondary, offset in rows:
        prefix = data[offset:offset+4].hex()
        length = int.from_bytes(data[offset+5:offset+7], "little")
        records.append(dict(id=cid, secondary=secondary, offset=offset,
                            prefix=prefix, candidate_length=length,
                            preview=data[offset:min(offset+32,table)].hex()))
    report = dict(sha256=hashlib.sha256(data).hexdigest(), size=len(data),
                  layout=layout, table=table, records=records,
                  missing=sorted(ids-{r[0] for r in rows}))
    (root/"ExplorerRibbon.bml").write_bytes(data)
    (root/"inventory.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Local research files:",root)
    print("Records:",len(rows),"Missing IDs:",report["missing"])
    print("Keep extracted Microsoft resources out of public Git history.")

if __name__=="__main__":
    main()
