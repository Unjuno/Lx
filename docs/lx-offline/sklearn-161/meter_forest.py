"""Apply LX's existing fuel semantics in bounded space, without WAT expansion.

Accepts only the exact compact forest command and the archived, WAT-metered
classical reference. Default: verify inputs. --build: new output, no guests.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
CLASSICAL = "6f271516cf21d1d66272a33d55459a90ca5d7e9171998e721731bde907c915eb"
COMPACT = "5f2b988e595418567a77dd3e7db6149ec169ab3c8120a948432155e14196f520"
BUILDER = "4a6c4f7a70fc8ab2cbf3883bf8d51f1fe6432f4f36e390a8a14f3315b7fd6a3b"
SOURCE = "ce30a31df6e9ba66454b9bfec70236cfbf46c9b1534fa775a731d5c892adb48a"
LIB = "be1e350d7529e4245374d384826ca7332f450f0ad37ad6dda320f26d1f4f3d89"
HEADERS = "7459da65fe45a2e8ac36ffda0b91d1ac785051158fe01e2c60171079246bfea1"
CXX = "6b3696e4dcb85e1c949c732a02befa50e3983ecf94ce7e8e58d9d503b954b79d"
READER = "0c8421b6f17eeab30cf9a7ade4e62d1678167da72463741a49043665a23c6886"
IMPORTS = "aeab0938e1dc9e4afaf61c77d908ce565c389e6b38fa74cb9264ca3fdc8ddbd2"
MAGIC = b"\0asm\1\0\0\0"
# Exact bytes of the original WAT footer, checked against CLASSICAL:
# i32 global 4 = 5,000,000; expose it as __l1_remaining; trap at zero,
# otherwise subtract one. The host initializes it with the actual fuel cap.
FUEL = bytes.fromhex("7f0141c096b1020b")
EXPORT = b"\x0e__l1_remaining\x03\x04"
SPEND = bytes.fromhex("10002304450440000b230441016b24040b")
OLD_EXPORTS = b"\x02\x06memory\x02\0\x06_start\0\x2c"


def require(ok, error):
    if not ok:
        raise ValueError(error)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, path.name)
    return raw


def enc(n):
    require(0 <= n < 2**32, "not u32")
    out = bytearray()
    while n >= 128:
        out.append(128 | (n & 127))
        n >>= 7
    out.append(n)
    return bytes(out)


def num(b, pos=0):
    value = 0
    for shift in range(0, 35, 7):
        x = b[pos]
        pos += 1
        value |= (x & 127) << shift
        if x < 128:
            require(value < 2**32, "u32 overflow")
            return value, pos
    raise ValueError("invalid LEB")


def blob(b, pos):
    size, pos = num(b, pos)
    require(pos + size <= len(b), "truncated byte vector")
    return b[pos:pos + size], pos + size


def layout(b):
    require(b.startswith(MAGIC), "bad header")
    sec = {}
    pos = 8
    while pos < len(b):
        tag = b[pos]
        size, pos = num(b, pos + 1)
        require(tag not in sec and pos + size <= len(b), "bad section")
        sec[tag] = (pos, memoryview(b)[pos:pos + size])
        pos += size
    require(list(sec) == [1, 2, 3, 4, 5, 13, 6, 7, 9, 10, 11], "wrong layout")
    require(sec[5][1] == bytes.fromhex("01018005800c"), "wrong memory")
    # Resolve actual type signatures, not module-private numeric type IDs.
    t, a = sec[1][1], sec[2][1]
    count, p = num(t)
    types = []
    for _ in range(count):
        require(t[p] == 0x60, "function types only")
        args, p = blob(t, p + 1)
        out, p = blob(t, p)
        types.append((args.hex(), out.hex()))
    require(p == len(t) and types[10] == ("", ""), "wrong spend signature")
    count, p = num(a)
    imports = []
    for _ in range(count):
        namespace, p = blob(a, p)
        name, p = blob(a, p)
        kind, p = num(a, p)
        index, p = num(a, p)
        imports.append((bytes(namespace).decode(), bytes(name).decode(), kind, types[index]))
    require(count == 42 and len(a) == p and
            digest(json.dumps(sorted(imports), separators=(",", ":")).encode()) == IMPORTS,
            "unexpected imports or signature")
    return sec


def boundaries(exe, module):
    data = subprocess.run([exe, module], check=True, timeout=30, stdout=subprocess.PIPE).stdout
    marks = []
    for row in data.splitlines():
        require(row[:1] in (b"F", b"L") and row[1:].isdigit(), "offset format")
        index = int(row[1:])
        require(not marks or marks[-1][1] < index, "unsorted offsets")
        marks.append((row[:1], index))
    return marks


def walk(b, marks, n, *, audit):
    # The decoder gives the address immediately after local declarations
    # and immediately after each loop's block type, including typed loops.
    sec = layout(b)
    old = n + int(audit)
    start, code = sec[10]
    count, pos = num(code)
    require(count == num(sec[3][1])[0] == old, "function count")
    require(num(sec[6][1])[0] == 4 + int(audit), "global count")
    if audit:
        require(bytes(sec[7][1]) == b"\x03" + OLD_EXPORTS[1:] + EXPORT, "fuel export")
        require(bytes(sec[6][1]).endswith(FUEL) and sec[3][1][-1] == 10, "footer")
    else:
        require(sec[7][1] == OLD_EXPORTS, "wrong exports")
    call = b"\x10" + enc(42 + n)
    output = bytearray(enc(n + 1))
    j = 0
    for _ in range(n):
        size, pos = num(code, pos)
        end = pos + size
        require(end <= len(code), "truncated function")
        # Check the decoder's entry offset against WASI numeric and exception locals.
        cnt, first = num(code, pos)
        for _ in range(cnt):
            _, first = num(code, first)
            require(code[first] in (0x7f, 0x7e, 0x7d, 0x7c, 0x7b, 0x69), "wrong locals")
            first += 1
        require(marks[j] == (b"F", start + first), "wrong entry")
        i = j
        while j < len(marks) and marks[j][1] < start + end:
            require(marks[j][0] == (b"F" if i == j else b"L"), "wrong mark")
            j += 1
        if not audit:
            output.extend(enc(size + len(call) * (j - i)))
        for _, absolute in marks[i:j]:
            if audit:
                require(b[absolute:absolute + len(call)] == call, "missing fuel call")
            else:
                cur = absolute - start
                output.extend(code[pos:cur])
                output.extend(call)
                pos = cur
        if not audit:
            output.extend(code[pos:end])
        pos = end
    if audit:
        require(marks[j:] == [(b"F", start + pos + 2)] and code[pos:] == SPEND,
                "missing or malformed decrement helper")
        return j - n
    require(pos == len(code) and j == len(marks), "missed code")
    output.extend(SPEND)
    raw = bytearray(MAGIC)
    for tag, (_, value) in sec.items():
        if tag in (3, 6, 7):
            count, offset = num(value)
            value = enc(count + 1) + bytes(value[offset:]) + {3: b"\x0a", 6: FUEL, 7: EXPORT}[tag]
        elif tag == 10:
            value = output
        raw.append(tag)
        raw.extend(enc(len(value)))
        raw.extend(value)
    require(len(raw) < 32 * 1024**2, "metered size")
    return raw


def save(path, data):
    with path.open("x") as f:
        print(json.dumps(data, indent=2), file=f)


def main(args):
    ref = args.classical.resolve() / "metered.wasm"
    prev = args.forest.resolve()
    compact = prev / "compact.wasm"
    dest = args.out.resolve()
    marker = HERE / "forest_marks.cpp"
    wabt = args.wabt.resolve().parent
    lib = wabt / "lib/libwabt.a"
    inc = wabt / "include/wabt"
    headers = sorted(p for p in inc.rglob("*") if p.is_file())
    require(len(headers) == 64 and digest(b"".join(
        f.relative_to(inc).as_posix().encode() + b"\0" + sha256(f.read_bytes()).digest()
        for f in headers)) == HEADERS, "WABT headers")
    pinned(marker, SOURCE)
    pinned(lib, LIB)
    if args.reader:
        pinned(args.reader, READER)
    else:
        pinned(args.compiler, CXX)
    baseline = pinned(ref, CLASSICAL)
    src = pinned(compact, COMPACT)
    stamp = json.loads((prev / "link-result.json").read_bytes())
    require(stamp["builder_sha256"] == BUILDER and stamp["compact_sha256"] == COMPACT
            and stamp["shap_kernel"] and stamp["guest_count"] == 0
            and not stamp["hosted"] and stamp["status"] in ("PASS", "FAIL"), "wrong build")
    require(num(layout(baseline)[3][1])[0] == 35809 and num(layout(src)[3][1])[0] == 35099,
            "native code count")
    if args.reader:
        stamp["reader_sha256"] = digest(args.reader.read_bytes())
        require(stamp["reader_sha256"] == READER, "reader changed")
    stamp.update(stage="binary_meter", marker_sha256=SOURCE, meter_sha256=digest(Path(__file__).read_bytes()),
                 reference_sha256=CLASSICAL, libwabt_sha256=LIB, host_cxx_sha256=CXX,
                 wasm_import_signatures_sha256=IMPORTS, prior_status=stamp.pop("status"),
                 prior_elapsed_s=stamp.pop("elapsed_s"), prior_reason=stamp.pop("reason", None))
    if not args.build:
        print(json.dumps(dict(stage="pins_only", compact_sha256=COMPACT, guest_count=0,
                              reader_sha256=stamp.get("reader_sha256"),
                              meter_sha256=stamp["meter_sha256"])))
        return
    dest.mkdir()
    save(dest / "started.json", stamp)
    start = time.monotonic()
    try:
        if args.reader:
            exe = args.reader.resolve()
        else:
            exe = dest / "forest_marks"
            subprocess.run([args.compiler, "-std=c++17", "-O1", "-I", inc.parent, marker,
                            lib, "-o", exe], check=True, timeout=45)
        stamp["reader_sha256"] = digest(exe.read_bytes())
        stamp["reused_reader"] = bool(args.reader)
        stamp["reference_loops"] = walk(baseline, boundaries(exe, ref), 35808, audit=True)
        require(stamp["reference_loops"] == 74023, "classical loop count")
        stamp["reference_functions"] = 35808
        del baseline
        points = boundaries(exe, compact)
        data = walk(src, points, 35099, audit=False)
        metered = dest / "metered.wasm"
        with metered.open("xb") as f:
            f.write(data)
        stamp["functions"] = 35099
        stamp["loops"] = walk(data, boundaries(exe, metered), 35099, audit=True)
        require(len(points) == stamp["functions"] + stamp["loops"] and stamp["loops"] > 500,
                "loop count")
        subprocess.run(["node", "-e", "if(!WebAssembly.validate(require('node:fs').readFileSync(process.argv[1])))process.exit(1)",
                        metered], check=True, timeout=30)
        stamp.update(status="PASS", metered_sha256=digest(data), metered_bytes=len(data), memory=[640,1536])
    except Exception as e:
        stamp.update(status="FAIL", reason=type(e).__name__)
        raise
    finally:
        stamp.update(elapsed_s=round(time.monotonic() - start, 3))
        save(dest / "link-result.json", stamp)
        print(json.dumps(stamp))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("classical", "forest", "wabt", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--compiler", type=Path, default=Path("/usr/bin/g++"))
    parser.add_argument("--reader", type=Path, help="reuse a previously verified reader")
    parser.add_argument("--build", action="store_true")
    main(parser.parse_args())
