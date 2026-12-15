"""Local differential analysis; never writes to Windows resources."""
from pathlib import Path
from difflib import SequenceMatcher
import hashlib
import json
from inspect_scbin import parse

ROOT = Path(__file__).resolve().parent / "build" / "diff"

def inspect(path):
    data = path.read_bytes()
    strings, commands, offset = parse(data)
    tail = data[offset:]
    # The first uint32 after marker 0x10 is a candidate size, not a proven layout boundary.
    candidate = int.from_bytes(tail[1:5], "little") if len(tail) >= 5 and tail[0] == 16 else None
    return data, tail, dict(size=len(data), sha256=hashlib.sha256(data).hexdigest(),
                            strings=strings, ids=[c for c,_ in commands],
                            command_end=offset, next_header=tail[:24].hex(" "),
                            candidate_section_size=candidate)

def main():
    _, baseline, info = inspect(ROOT / "base.bml")
    results = {"base": info}
    print("BASE:", json.dumps(info))
    for name in ("label", "order", "ids", "group", "tab"):
        path = ROOT / (name + ".bml")
        if not path.exists():
            print(name, "not compiled")
            continue
        try:
            _, tail, info = inspect(path)
        except ValueError as exc:
            print(name, "parse failed:", exc)
            results[name] = {"error": str(exc)}
            continue
        changes = []
        for op,a,b,c,d in SequenceMatcher(None, baseline, tail, autojunk=False).get_opcodes():
            if op != "equal":
                changes.append(dict(op=op, base=[a,b], variant=[c,d],
                                    before=baseline[a:b][:32].hex(" "),
                                    after=tail[c:d][:32].hex(" ")))
        info["tail_change_count"] = len(changes)
        info["tail_changes"] = changes
        results[name] = info
        print(name.upper()+":", json.dumps({**info,"tail_changes":changes[:8]}))
    report = ROOT / "report.json"
    report.write_text(json.dumps(results,indent=2),encoding="utf-8")
    print("Full report:", report)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
