#!/usr/bin/env python3
"""Read-only, independent replay of the XLSX-to-analysis evidence; starts no guest."""
import base64
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
from xml.dom import minidom
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent

def require(ok, why):
    if not ok:
        raise ValueError(why)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pin(path, identity):
    data = path.read_bytes()
    require(sha(data) == identity, f"pin mismatch: {path.name}")
    return data

def main():
    writer = json.loads(pin(OLD / "wasi-acceptance-final.json",
                            "0835ff78fdd31c4b0826bf0cae6dab24b5f8ed125e14fae9126005d39bd3f029"))
    writer_test = pin(OLD / "verify_prior_wasi.mjs",
                      "3fa29a5446557be9ef322a44baa24465d4dea2921c7af498bd9cb8885528ad1f")
    require(b"assert.deepEqual(output,expected);" in writer_test, "producer did not compare all bytes")
    encoded = pin(OLD / "expected-workbook.xlsx.b64",
                  "ab571fe867bafd66fcda45d0ae01ebfd145209199d107a18481e482e4a643078")
    raw = base64.b64decode(encoded.strip(), validate=True)
    digest = sha(raw)
    require(len(raw) == writer["result_xlsx_bytes"] == 3080
            and digest == writer["result_xlsx_sha256"] == "ad3a9979ca81bff1a8c28a4b8a3a3a5a91a13185dd34a34d15d43911061fd7fc"
            and writer["guest_starts"] == 1 and writer["exit_code"] == 0,
            "wrong original workbook or writer record")
    with ZipFile(io.BytesIO(raw)) as archive:
        require(len(archive.infolist()) == 6 and sum(x.file_size for x in archive.infolist()) <= 8192,
                "not the bounded OOXML shape")
        book = minidom.parseString(archive.read("xl/workbook.xml"))
        names = [s.getAttribute("name") for s in book.getElementsByTagName("sheet")]
        require(names == ["Sheet", "Results"], "unexpected order or sheet names")
        rows = {}
        types = {"string": 0, "integer": 0}
        for idx, name in enumerate(names, 1):
            sheet = minidom.parseString(archive.read(f"xl/worksheets/sheet{idx}.xml"))
            data = []
            for row in sheet.getElementsByTagName("row"):
                out = []
                for cell in row.getElementsByTagName("c"):
                    kind = cell.getAttribute("t")
                    if kind == "inlineStr":
                        out.append(cell.getElementsByTagName("t")[0].firstChild.data)
                        types["string"] += 1
                    elif kind == "n":
                        out.append(int(cell.getElementsByTagName("v")[0].firstChild.data))
                        types["integer"] += 1
                    else:
                        raise ValueError("unverified cell type")
                data.append(out)
            rows[name] = data
    require(rows == {"Sheet":[["LX",42]],"Results":[["sum",6],["x","d_sum_squares"],[1,2],[2,4],[3,6]]}
            and types == {"string":4,"integer":8}, "typed cells changed")
    x,y = zip(*rows["Results"][2:])
    mx,my = Fraction(sum(x),len(x)),Fraction(sum(y),len(y))
    slope = sum((a-mx)*(b-my) for a,b in zip(x,y))/sum((a-mx)**2 for a in x)
    intercept = my-slope*mx
    p = [intercept+slope*a for a in x]
    rss = sum((a-b)**2 for a,b in zip(y,p))
    require((intercept,slope,rss) == (0,2,0), "independent rational fit changed")
    observed = json.loads(pin(HERE / "receipt.json",
                             "58420d8b55398fb481837fe013c9d2e2b077bbcac966b3b9983640b30f105b05"))
    require(observed["verified"] is True and observed["stop_observed"] is True
            and observed["producer"]["fresh_guest_calls"] == 0
            and observed["consumer_guest_calls"] == 1
            and observed["exit_code"] == 0 and observed["stderr_bytes"] == 0
            and observed["handoff"]["sha256"] == digest and observed["handoff"]["bytes"] == len(raw),
            "historical consumer proof does not bind producer bytes")
    source = (HERE / "read_typed_analyze.py").read_bytes()
    require(source.endswith(b"\n") and not source.endswith(b"\n\n")
            and sha(source + b"\n") == observed["consumer"]["source_sha256"],
            "historically executed consumer source could not be recovered")
    outcome = dict(input_bytes=len(raw),input_sha256=digest,format="XLSX/scalar OOXML",dtype="int64",
                   typed_rows=rows,cell_types=types,numpy="2.5.4",
                   analysis=dict(gram=[[len(x),sum(x)],[sum(x),sum(a*a for a in x)]],
                                 rhs=[sum(y),sum(a*b for a,b in zip(x,y))],
                                 determinant=len(x)*sum(a*a for a in x)-sum(x)**2,
                                 intercept=int(intercept),slope=int(slope),residual_sum_squares=int(rss),
                                 predicted_gradient=list(map(int,p)),samples_sum=sum(x)))
    proof = (json.dumps(outcome,sort_keys=True,separators=(",",":")) + "\n").encode()
    require(proof == observed["stdout"].encode() and len(proof) == observed["stdout_bytes"]
            and sha(proof) == observed["stdout_sha256"], "independent result not byte-identical to saved output")
    print(json.dumps({"verified": True, "new_guest_starts":0, "workbook_bytes":len(raw),
                      "workbook_sha256":digest, "saved_stdout_sha256":sha(proof),
                      "typed_counts":types, "independent_fit":[int(intercept),int(slope),int(rss)]},sort_keys=True))

if __name__ == "__main__":
    main()
