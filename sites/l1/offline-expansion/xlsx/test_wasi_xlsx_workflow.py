import base64
import io
from pathlib import Path
import unittest
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from openpyxl import load_workbook

from wasi_xlsx_workflow import run_workflow

HERE = Path(__file__).resolve().parent
LEGACY_DATA = b'{"x":[1,2,3]}'


def legacy_book():
    return base64.b64decode((HERE / "legacy-sheet.xlsx.b64").read_text().strip(), validate=True)


def read_cells(raw):
    wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    try:
        return {sheet.title: list(sheet.values) for sheet in wb}
    finally:
        wb.close()


def mutate(raw, name, edit):
    out = io.BytesIO()
    with ZipFile(io.BytesIO(raw)) as source, ZipFile(out, 'w') as dst:
        for path in source.namelist():
            b = source.read(path)
            dst.writestr(ZipInfo(path), edit(b) if path == name else b,
                         compress_type=ZIP_DEFLATED, compresslevel=9)
    return out.getvalue()


def duplicate_sheet_data():
    return mutate(legacy_book(), 'xl/worksheets/sheet1.xml',
                  lambda b: b.replace(b'</sheetData>', b'</sheetData><sheetData/>'))


class RestoredWorkflow(unittest.TestCase):
    def test_legacy_input_and_typed_results(self):
        before = legacy_book()
        self.assertEqual(read_cells(before), {"Sheet": [("LX", 42)]})
        out = run_workflow(before, LEGACY_DATA)
        self.assertEqual(out, run_workflow(before, LEGACY_DATA))
        self.assertEqual(read_cells(out), {
            "Sheet": [("LX", 42)],
            "Results": [("sum", 6), ("x", "d_sum_squares"), (1, 2), (2, 4), (3, 6)],
        })
        self.assertIs(type(read_cells(out)["Sheet"][0][1]), int)
        self.assertIs(type(read_cells(out)["Results"][0][1]), int)

    def test_compute_not_hardcoded(self):
        out = run_workflow(legacy_book(), b'{"x":[-2,4,-2,0]}')
        self.assertEqual(read_cells(out)["Results"], [
            ("sum", 0), ("x", "d_sum_squares"), (-2, -4), (4, 8), (-2, -4), (0, 0),
        ])

    def test_invalid_data(self):
        for raw in [b'', b'{}', b'{"x":[]}', b'{"x":[true]}', b'{"x":[1.0]}',
                    b'{"x":[1],"x":[2]}', b'{"x":[1],"y":[]}', b'{"x":[NaN]}',
                    b'{"x":[100000001]}', b'{"x":' + str([0]*65).encode() + b'}']:
            with self.subTest(raw=raw[:40]), self.assertRaises(ValueError):
                run_workflow(legacy_book(), raw)

    def test_duplicate_worksheet_data_refused_inside_guard(self):
        raw = duplicate_sheet_data()
        self.assertLess(len(raw), 8192)
        with self.assertRaisesRegex(ValueError, "^exactly one worksheet data block$"):
            run_workflow(raw, LEGACY_DATA)

    def test_unaccepted_workbook(self):
        raw = legacy_book()
        altered = [
            raw[:-20],
            mutate(raw, 'xl/worksheets/sheet1.xml',
                   lambda b: b.replace(b'<v>42</v>', b'<f>1+1</f><v>2</v>')),
            mutate(raw, 'xl/worksheets/sheet1.xml',
                   lambda b: b.replace(b'<v>42</v>', b'<v>1.5</v>')),
            mutate(raw, 'xl/worksheets/sheet1.xml',
                   lambda b: b'<!DOCTYPE bad>' + b),
            mutate(raw, 'xl/_rels/workbook.xml.rels',
                   lambda b: b.replace(b'Target="/xl/worksheets/sheet1.xml"',
                       b'Target="https://example.invalid/book" TargetMode="External"')),
        ]
        for raw in altered:
            self.assertLess(len(raw), 8192)
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                run_workflow(raw, LEGACY_DATA)


if __name__ == "__main__":
    unittest.main()
