"""Bounded single-sheet BIFF2 data input for the xlrd 2.0.1 bytes-only port."""
import hashlib
import io
import json
import math
import os
import struct

INPUT_PATH = "/work/input-sheet.bin"
OUTPUT_NAME = "sheet-json"
INPUT_MAX = 4096
OUTPUT_MAX = 16384
BOF, DIM, CODEPAGE, EOF = 9, 0, 0x42, 10
CELL_OPS = {2, 3, 4}


def _admission(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= INPUT_MAX:
        raise ValueError("BIFF2 input length")
    p, dims, seen, codepage = 0, None, set(), False
    while p + 4 <= len(raw):
        op, n = struct.unpack_from("<HH", raw, p)
        end = p + 4 + n
        if end > len(raw):
            raise ValueError("truncated BIFF2 record")
        data = raw[p + 4:end]
        if p == 0:
            if op != BOF or data != b"\x00\x00\x10\x00":
                raise ValueError("not the supported BIFF2 worksheet")
        elif dims is None:
            if op != DIM or len(data) != 8:
                raise ValueError("missing BIFF2 dimensions")
            r0, rows, c0, cols = struct.unpack("<HHHH", data)
            if r0 != 0 or c0 != 0 or not (1 <= rows <= 16 and 1 <= cols <= 8):
                raise ValueError("BIFF2 dimensions out of bounds")
            dims = rows, cols
        elif op == CODEPAGE:
            if codepage or seen or data != struct.pack("<H", 1252):
                raise ValueError("unsupported BIFF2 codepage record")
            codepage = True
        elif op in CELL_OPS:
            if len(data) < 7 or data[4:7] != b"\0\0\0":
                raise ValueError("unsupported BIFF2 cell attributes")
            r, c = struct.unpack_from("<HH", data)
            if r >= rows or c >= cols or (r,c) in seen:
                raise ValueError("duplicate or out-of-range BIFF2 cell")
            seen.add((r,c))
            if op == 2 and len(data) != 9:
                raise ValueError("invalid BIFF2 integer")
            if op == 3:
                if len(data) != 15:
                    raise ValueError("invalid BIFF2 number")
                x, = struct.unpack_from("<d",data,7)
                if not math.isfinite(x) or abs(x) > 1e12:
                    raise ValueError("BIFF2 number out of bounds")
            if op == 4:
                if len(data) < 8 or len(data) != 8 + data[7] or not 1 <= data[7] <= 32:
                    raise ValueError("invalid BIFF2 label length")
                if not data[8:].decode("cp1252","strict").isprintable():
                    raise ValueError("unsupported BIFF2 label character")
        elif op == EOF and not data and end == len(raw) and seen:
            return dims, seen
        else:
            raise ValueError("unsupported BIFF2 record or trailing data")
        p = end
    raise ValueError("missing BIFF2 EOF")


def convert(raw):
    (rows, cols), expected_positions = _admission(raw)
    import xlrd
    if xlrd.__version__ != "2.0.1":
        raise ValueError("xlrd version mismatch")
    book = xlrd.open_workbook(file_contents=raw, use_mmap=False, encoding_override="cp1252",
                              logfile=io.StringIO())
    try:
        if book.biff_version != 20 or book.nsheets != 1:
            raise ValueError("xlrd worksheet profile mismatch")
        sheet = book.sheet_by_index(0)
        if sheet.nrows > rows or sheet.ncols > cols:
            raise ValueError("xlrd dimensions mismatch")
        cells = []
        for r in range(sheet.nrows):
            for c in range(sheet.ncols):
                kind, value = sheet.cell_type(r,c), sheet.cell_value(r,c)
                if kind == xlrd.XL_CELL_EMPTY:
                    continue
                if kind == xlrd.XL_CELL_TEXT and type(value) is str:
                    cells.append([r,c,"text",value])
                elif kind == xlrd.XL_CELL_NUMBER and type(value) in (int,float) and math.isfinite(value):
                    cells.append([r,c,"number",value])
                else:
                    raise ValueError("xlrd cell type mismatch")
        if {(c[0],c[1]) for c in cells} != expected_positions:
            raise ValueError("xlrd cell positions mismatch")
    finally:
        book.release_resources()
    item={"schema":"lx.xlrd.sheet/v1","encoding":"windows-1252","xlrd":xlrd.__version__,
          "input_sha256":hashlib.sha256(raw).hexdigest(),"rows":rows,"columns":cols,"cells":cells}
    result=(json.dumps(item,sort_keys=True,ensure_ascii=False,allow_nan=False,
                       separators=(",",":"))+"\n").encode("utf-8")
    if len(result) > OUTPUT_MAX:
        raise ValueError("sheet-json output length")
    return result


def _object(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:
            raise ValueError("duplicate named file descriptor")
        obj[k]=v
    return obj


def emit(raw, descriptor_json):
    fds=json.loads(descriptor_json,object_pairs_hook=_object)
    if not isinstance(fds,dict) or set(fds)!={OUTPUT_NAME}:
        raise ValueError("missing fixed sheet-json output descriptor")
    fd=fds[OUTPUT_NAME]
    if type(fd) is not int or not 3 <= fd <= 2147483647:
        raise ValueError("invalid fixed sheet-json output descriptor")
    result=convert(raw)
    remaining=memoryview(result)
    while remaining:
        n=os.write(fd,remaining)
        if not 0<n<=len(remaining):
            raise OSError("short sheet-json write")
        remaining=remaining[n:]
    return len(result)


def main():
    with open(INPUT_PATH,"rb") as f:
        raw=f.read(INPUT_MAX+1)
    emit(raw,os.environ.get("L1_OUTPUT_FDS",""))


if __name__=="__main__":
    main()
