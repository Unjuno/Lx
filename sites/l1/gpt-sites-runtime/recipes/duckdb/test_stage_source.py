import gzip, hashlib, io, json, os, tarfile, tempfile, unittest
from pathlib import Path
import stage_source as s
v=s.v
def sample():
    data={"setup.py":b"synthetic only","CMakeLists.txt":b"synthetic only","pyproject.toml":b"synthetic only",
          "sources.list":b"duckdb_build/./core.cpp\nduckdb_build/jemalloc/j.c\n",
          "includes.list":b"duckdb_build/include\nduckdb_build/jemalloc/include\n",
          "duckdb_build/core.cpp":b"x","duckdb_build/include/core.h":b"h",
          "duckdb_build/jemalloc/j.c":b"j","duckdb_python.cpp":b"binding",
          "src/module.cpp":b"module","src/include/w.h":b"header","tests/unselected.py":b"not selected"}
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w") as t:
        for p,b in data.items():
            m=tarfile.TarInfo("sample/"+p);m.size=len(b);t.addfile(m,io.BytesIO(b))
    raw=buf.getvalue();payload=gzip.compress(raw,mtime=0)
    row=lambda p:{"path":p,"bytes":len(data[p]),"sha256":v.sha(data[p]),"gitBlob":v.git_blob(data[p])}
    source={"schema":"lx.duckdb130.source-preflight/v1","archive":{"name":"fixture","size":len(payload),
      "sha256":v.sha(payload),"sha512":hashlib.sha512(payload).hexdigest(),"tarBytes":len(raw),"tarSHA256":v.sha(raw),
      "root":"sample","regularFiles":len(data),"regularBytes":sum(map(len,data.values())),"reportedDirectories":0},
      "anchors":[row("duckdb_python.cpp")]}
    stage={"schema":"lx.duckdb130.source-stage/v1","target":"wasm32-wasip1",
      "controls":[row(p) for p in ("setup.py","CMakeLists.txt","pyproject.toml","sources.list","includes.list")],
      "sourceListCount":2,"excludedJemallocCount":1,"includeListCount":2,"extensions":["synthetic"]}
    return payload,source,stage
class StageTests(unittest.TestCase):
    def test_selection_and_modes(self):
        b,l,c=sample()
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp).resolve()/"stage";r=s.stage_bytes(b,l,c,out)
            self.assertTrue(r["GO"]);self.assertFalse(r["native"])
            self.assertEqual(r["roles"]["listedNativeSources"],["duckdb_build/core.cpp"])
            self.assertEqual(r["roles"]["pythonBindingSources"],["duckdb_python.cpp","src/module.cpp"])
            self.assertFalse((out/"duckdb_build/jemalloc").exists())
            self.assertFalse((out/"tests").exists())
            self.assertEqual((out/"duckdb_build/core.cpp").stat().st_mode & 0o777,0o600)
            self.assertEqual(out.stat().st_mode & 0o777,0o700)
    def test_control_pin_failure_prewrite(self):
        b,l,c=sample();c["controls"][0]["sha256"]="0"*64
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp).resolve()/"stage"
            with self.assertRaises(ValueError):s.stage_bytes(b,l,c,out)
            self.assertFalse(out.exists())
    def test_existing_output(self):
        b,l,c=sample()
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp).resolve()
            with self.assertRaises(ValueError):s.stage_bytes(b,l,c,out)
    def test_roster_missing(self):
        b,l,c=sample();c["excludedJemallocCount"]=0
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp).resolve()/"stage"
            with self.assertRaises(ValueError):s.stage_bytes(b,l,c,out)
            self.assertFalse(out.exists())
    def test_unsafe_paths(self):
        for p in ("a/../b","/etc/passwd","a//b","a\\b"):
            with self.assertRaises(ValueError):s.logical(p)
if __name__=="__main__":unittest.main()
