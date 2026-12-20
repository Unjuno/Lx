"""Write a bounded cost report with the upstream XlsxWriter workbook API."""
import datetime
import hashlib
import io
import json
import os
import sys
import zipfile

VERSION = "3.3.5"
INPUT_LIMIT = 4096
OUTPUT_LIMIT = 32 * 1024
SHEET_PATH = "xl/worksheets/sheet1.xml"
STRINGS_PATH = "xl/sharedStrings.xml"
HEADERS = ("Item", "Units", "Unit price (cents)", "Line total (cents)")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _nonfinite(_):
    raise ValueError("non-finite JSON value")


def parse_items(raw):
    if not 0 < len(raw) <= INPUT_LIMIT:
        raise ValueError("report input byte limit")
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_nonfinite)
    if type(result) is not dict or set(result) != {"items"}:
        raise ValueError("expected items")
    rows = result["items"]
    if type(rows) is not list or not 1 <= len(rows) <= 48:
        raise ValueError("expected 1–48 report items")
    for row in rows:
        if type(row) is not dict or set(row) != {"item", "units", "unit_price_cents"}:
            raise ValueError("report item keys incorrect")
        item = row["item"]
        if (type(item) is not str or not item.strip() or len(item.encode("utf-8")) > 64
                or any(ord(c) < 32 or ord(c) in (127, 0xfffe, 0xffff) for c in item)):
            raise ValueError("invalid bounded report item name")
        if any(type(row[k]) is not int or not 0 <= row[k] <= 1_000_000
               for k in ("units", "unit_price_cents")):
            raise ValueError("units and prices must be bounded nonnegative integers")
    return rows


def make_xlsx(raw):
    import xlsxwriter

    if xlsxwriter.__version__ != VERSION:
        raise ValueError("incorrect XlsxWriter version")
    rows = parse_items(raw)
    buffer = io.BytesIO()
    with xlsxwriter.Workbook(buffer, {"in_memory": True, "strings_to_formulas": False,
                                      "strings_to_urls": False, "strings_to_numbers": False}) as book:
        book.set_properties({"title": "LX cost report", "created": datetime.datetime(2000, 1, 1)})
        sheet = book.add_worksheet("Report")
        heading = book.add_format({"bold": True})
        sheet.freeze_panes(1, 0)
        sheet.set_column(0, 0, 24)
        sheet.set_column(1, 3, 19)
        sheet.write_row(0, 0, HEADERS, heading)
        total = 0
        for i, row in enumerate(rows, 1):
            excel_row = i + 1
            units, cents = row["units"], row["unit_price_cents"]
            line = units * cents
            sheet.write_string(i, 0, row["item"])
            sheet.write_number(i, 1, units)
            sheet.write_number(i, 2, cents)
            sheet.write_formula(i, 3, f"=B{excel_row}*C{excel_row}", None, line)
            total += line
        sheet.write_string(len(rows) + 1, 0, "Total", heading)
        sheet.write_formula(len(rows) + 1, 3, f"=SUM(D2:D{len(rows)+1})", heading, total)
    payload = buffer.getvalue()
    if not 0 < len(payload) <= OUTPUT_LIMIT:
        raise ValueError("report workbook byte limit")
    return payload


def _summary(source, payload, named):
    return {"schema": "lx.xlsxwriter-cost-report/v1", "version": VERSION,
            "platform": sys.platform, "python": ".".join(map(str, sys.version_info[:3])),
            "input_sha256": hashlib.sha256(source).hexdigest(),
            "xlsx_bytes": len(payload), "xlsx_sha256": hashlib.sha256(payload).hexdigest(),
            "binary_output": named}


def xml_summary(source, payload):
    # Old read-only v43 Project runners have no named binary output. For small
    # examples retain the two complete XML members from the actual ZIP, never
    # a truncation or a replacement workbook.
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        parts = {}
        for key, name in (("sheet_xml", SHEET_PATH), ("strings_xml", STRINGS_PATH)):
            with archive.open(name) as stream:
                item = stream.read(4000)
            if len(item) >= 4000:
                raise ValueError("use named binary output for larger workbooks")
            parts[key] = item.decode("utf-8")
    return _summary(source, payload, False) | parts


def run(bundle="/work/project.zip"):
    with zipfile.ZipFile(bundle) as archive, archive.open("input.json") as input_file:
        source = input_file.read(INPUT_LIMIT + 1)
    payload = make_xlsx(source)
    raw_fds = os.environ.get("L1_OUTPUT_FDS")
    if raw_fds is not None:
        fds = json.loads(raw_fds, object_pairs_hook=_unique)
        if type(fds) is not dict or set(fds) != {"report"} or type(fds["report"]) is not int or not 3 <= fds["report"] <= 64:
            raise ValueError("declare the one named binary output report")
        view = memoryview(payload)
        while view:
            n = os.write(fds["report"], view)
            if not 0 < n <= len(view):
                raise ValueError("short workbook output")
            view = view[n:]
        result = _summary(source, payload, True)
    else:
        result = xml_summary(source, payload)
    record = json.dumps(result, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    if len(record.encode()) + 1 >= 4000:
        raise ValueError("use named binary output for larger workbooks")
    print(record)


if __name__ == "__main__":
    run()
