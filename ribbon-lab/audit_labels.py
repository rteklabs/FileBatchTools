"""Read-only audit of candidate label IDs against physical PE string resources."""
import json
import os
from pathlib import Path
import pefile

def audit(path, ids):
    pe = pefile.PE(str(path))
    found = []
    try:
        for kind in getattr(getattr(pe, "DIRECTORY_ENTRY_RESOURCE", None), "entries", []):
            if kind.id != 6:
                continue
            for block in kind.directory.entries:
                if block.id is None:
                    continue
                wanted = [i for i in ids if i // 16 + 1 == block.id]
                if not wanted:
                    continue
                for lang in block.directory.entries:
                    info = lang.data.struct
                    raw = pe.get_data(info.OffsetToData, info.Size)
                    pos = 0
                    for slot in range(16):
                        if pos + 2 > len(raw):
                            raise ValueError("Truncated string block")
                        n = int.from_bytes(raw[pos:pos+2], "little")
                        pos += 2
                        if pos + n*2 > len(raw):
                            raise ValueError("Truncated string value")
                        rid = (block.id-1)*16+slot
                        if rid in wanted:
                            found.append(dict(id=rid, language=lang.id, occupied=bool(n)))
                        pos += n*2
        return found
    finally:
        pe.close()

def main():
    root = Path(__file__).resolve().parent / "build" / "research"
    report = json.loads((root / "candidate.json").read_text(encoding="utf-8"))
    ids = sorted(map(int, report["labels"]))
    win = Path(os.environ["WINDIR"])
    sys = win / "System32"
    paths = [sys / "ExplorerFrame.dll", win / "SystemResources" / "ExplorerFrame.dll.mun"]
    paths += sorted(sys.glob("*/ExplorerFrame.dll.mui"))
    paths += [win / "explorer.exe", win / "SystemResources" / "explorer.exe.mun"]
    paths += sorted(win.glob("*/explorer.exe.mui"))
    results = []
    for path in paths:
        if path.is_file():
            entries = audit(path, ids)
            results.append(dict(path=str(path), entries=entries))
            print(path, ":", len(entries), "slots;", sum(e["occupied"] for e in entries), "occupied")
    collisions = [dict(path=r["path"], **e) for r in results for e in r["entries"] if e["occupied"]]
    result = dict(ids=ids, scanned=results, collisions=collisions, runtime_validated=False)
    (root / "label_audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Occupied candidate label slots:", len(collisions))
    print("Audit covers listed physical resources only; not runtime resolution.")
    if collisions:
        print(json.dumps(collisions, indent=2))
    return int(bool(collisions))

if __name__ == "__main__":
    raise SystemExit(main())
