"""Read a trusted compiler output; report its imports, memory, and EH tags."""
from hashlib import sha256
import json
from pathlib import Path
import sys


class Reader:
    def __init__(self, data):
        self.data = data
        self.at = 0

    def take(self, size):
        if size < 0 or self.at + size > len(self.data):
            raise ValueError("truncated section")
        result = self.data[self.at:self.at + size]
        self.at += size
        return result

    def byte(self):
        return self.take(1)[0]

    def u32(self):
        result = 0
        for n in range(5):
            b = self.byte()
            result |= (b & 0x7F) << (7 * n)
            if b < 128:
                if result >= 2**32:
                    raise ValueError("invalid u32")
                return result
        raise ValueError("invalid u32")

    def string(self):
        return self.take(self.u32()).decode("utf-8")

    def done(self):
        return self.at == len(self.data)

    def limits(self):
        flags = self.u32()
        if flags not in (0, 1):
            raise ValueError("only single-threaded wasm32 limits supported")
        low = self.u32()
        high = self.u32() if flags & 1 else None
        if high is not None and high < low:
            raise ValueError("inverted limits")
        return {"min_pages": low, "max_pages": high}


def inspect(path):
    if not 0 < path.stat().st_size <= (1 << 20):
        raise ValueError("out-of-budget WASM length")
    wasm = path.read_bytes()
    r = Reader(wasm)
    if r.take(8) != b"\0asm\1\0\0\0":
        raise ValueError("not WASM core v1")
    imports, memories, tags, sections = [], [], [], {}
    while not r.done():
        section = r.byte()
        raw = r.take(r.u32())
        if section == 0:
            continue
        if section in sections:
            raise ValueError("duplicate section")
        sections[section] = len(raw)
        if section not in (2, 5, 13):
            continue
        s = Reader(raw)
        count = s.u32()
        if section == 2:
            for _ in range(count):
                module, name, kind = s.string(), s.string(), s.byte()
                if kind != 0:
                    raise ValueError(f"unexpected non-function import: {module}.{name} ({kind})")
                imports.append({"module": module, "name": name, "kind": "function", "type_index": s.u32()})
        elif section == 5:
            memories.extend(s.limits() for _ in range(count))
        else:
            tags.extend({"attribute": s.byte(), "type_index": s.u32()} for _ in range(count))
        if not s.done():
            raise ValueError("unread bytes in inspected section")
    return {"abi": "wasm32-wasip1 target; core v1 artifact",
            "sha256": sha256(wasm).hexdigest(), "bytes": len(wasm),
            "imports": imports, "memory": memories, "eh_tags": tags,
            "sections": sections}


def main():
    report = inspect(Path(sys.argv[1]))
    print(json.dumps(report, indent=2, sort_keys=True))
    assert all(entry["module"] == "wasi_snapshot_preview1" for entry in report["imports"]), "non-WASI import"
    assert len(report["memory"]) == 1 and report["memory"][0]["max_pages"] == 256, "16 MiB memory maximum not established"
    assert report["eh_tags"] and all(tag["attribute"] == 0 for tag in report["eh_tags"]), "C++ EH tag missing"


if __name__ == "__main__":
    main()
