"""Resource-boundary tests: archive validation, mount semantics and scratch isolation."""
import hashlib
import io
import json
import stat
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import native_bundles as b
import native_engine as engine

class Api:
    Errno=SimpleNamespace(**{name:name for name in ("ENOENT","ENOTDIR","EISDIR","EINVAL",
        "ENOSPC","EEXIST","EPERM","ENOTEMPTY","ENAMETOOLONG")})
    @staticmethod
    def Stat(kind,size=0,mtime_ns=0):return SimpleNamespace(kind=kind,size=size,mtime_ns=mtime_ns)
    @staticmethod
    def Mount(provider,guest,**kwargs):return SimpleNamespace(provider=provider,guest=guest,**kwargs)

def zip_bytes(rows):
    buffer=io.BytesIO()
    with ZipFile(buffer,"w",compression=ZIP_DEFLATED) as z:
        for name,data in rows.items():z.writestr(name,data)
    return buffer.getvalue()

def directory_bytes(rows):
    header=json.dumps({"schema":"lx.directory/v1","files":[{"path":p,"bytes":len(data)} for p,data in rows.items()]},
                      separators=(",",":")).encode("ascii")
    return b.MAGIC+struct.pack(">I",len(header))+header+b"".join(rows.values())

def spec(raw,fmt="zip"):
    sha=hashlib.sha256(raw).hexdigest()
    return {"dataset_id":sha,"sha256":sha,"format":fmt}

class Bundles(unittest.TestCase):
    def test_pack_files_deterministic_roundtrip(self):
        rows={"pkg/mod.py":b"VALUE=3", "pkg/__init__.py":b"", "pkg/data.json":b"{}"}
        reversed_rows=dict(reversed(list(rows.items())))
        for fmt in ("zip","directory"):
            raw=b.pack_files(rows,fmt)
            self.assertEqual(raw,b.pack_files(reversed_rows,fmt))
            got=b.prepare_bundles([],spec(raw,fmt),lambda _:raw)
            self.assertEqual(got[0]["files"],rows)
        for rows in ({"bad.pth":b"import os"},{"x.py":b"", "x.py/a.py":b""}):
            with self.assertRaises(ValueError):b.pack_files(rows)
        with self.assertRaises(ValueError):b.pack_files({"x.py":b""},"wheel")

    def test_formats_mounts_and_metadata(self):
        first=zip_bytes({"demo/__init__.py":b"VALUE=7","demo/data.json":b"{}"})
        second=directory_bytes({"main.py":b"import demo"})
        pool={spec(first)["dataset_id"]:first,spec(second)["dataset_id"]:second}
        bundles=b.prepare_bundles([spec(first)],spec(second,"directory"),pool.__getitem__)
        manifest=b.bundle_manifest(bundles)
        self.assertEqual([x["mount"] for x in bundles],["/deps/bundle-0","/project"])
        self.assertEqual(manifest["dependencies"][0]["expanded_bytes"],9)
        self.assertNotIn("files",manifest["project"])
        self.assertEqual(bundles[1]["files"],{"main.py":b"import demo"})
        self.assertEqual(b.prepare_bundles([],None,pool.__getitem__),[])

    def test_strict_request_identity_and_combined_caps(self):
        raw=zip_bytes({"mod.py":b"pass"})
        good=spec(raw)
        for changed in (dict(good,sha256="a"*64),dict(good,format="wheel"),dict(good,path="/x")):
            with self.subTest(changed=changed),self.assertRaises(ValueError):
                b.prepare_bundles([changed],None,lambda _:raw)
        with self.assertRaisesRegex(ValueError,"duplicate_native_bundle"):
            b.prepare_bundles([good,good],None,lambda _:raw)
        with self.assertRaisesRegex(ValueError,"bundle_digest_mismatch"):
            b.prepare_bundles([good],None,lambda _:raw+b"x")
        with self.assertRaises(ValueError):b.prepare_bundles([good]*5,None,lambda _:raw)
        raw2=zip_bytes({"other.py":b"pass"})
        with patch.object(b,"FILES_MAX",1),self.assertRaisesRegex(ValueError,"combined_bundle_expanded_limit"):
            pool={good["dataset_id"]:raw,spec(raw2)["dataset_id"]:raw2}
            b.prepare_bundles([good,spec(raw2)],None,pool.__getitem__)

    def test_zip_rejects_install_hooks_links_and_invalid_names(self):
        for name in ("../mod.py","/mod.py","pkg//mod.py","pkg/./mod.py","mod.pth","mod.so",
                     "dist.data/scripts/run.py","pkg/evil\\name.py"):
            raw=zip_bytes({name:b"pass"})
            with self.subTest(name=name),self.assertRaises(ValueError):
                b.prepare_bundles([spec(raw)],None,lambda _:raw)
        output=io.BytesIO()
        with ZipFile(output,"w") as z:
            info=ZipInfo("pkg.py");info.create_system=3
            info.external_attr=(stat.S_IFLNK|0o777)<<16
            z.writestr(info,b"target")
        raw=output.getvalue()
        with self.assertRaisesRegex(ValueError,"unsupported_bundle_entry"):
            b.prepare_bundles([spec(raw)],None,lambda _:raw)

    def test_directory_exact_lengths_keys_and_collisions(self):
        raw=directory_bytes({"mod.py":b"pass"})
        for damaged in (raw+b"extra",raw[:-1],raw[:8]+struct.pack(">I",b.HEADER_MAX+1)+raw[12:]):
            with self.subTest(length=len(damaged)),self.assertRaises(ValueError):
                b.prepare_bundles([],spec(damaged,"directory"),lambda _:damaged)
        header=b'{"schema":"lx.directory/v1","schema":"lx.directory/v1","files":[]}'
        damaged=b.MAGIC+struct.pack(">I",len(header))+header
        with self.assertRaisesRegex(ValueError,"duplicate_bundle_json_key"):
            b.prepare_bundles([],spec(damaged,"directory"),lambda _:damaged)
        for rows in ({"pkg.py":b"pass","pkg.py/sub.py":b"pass"},{"data.json":b"{}"}):
            raw=directory_bytes(rows)
            with self.subTest(rows=rows),self.assertRaises(ValueError):
                b.prepare_bundles([],spec(raw,"directory"),lambda _:raw)

    def test_tree_exact_stat_list_and_read(self):
        tree=b.Tree({"demo/__init__.py":b"pass","demo/nested/data.json":b"{}","main.py":b""},Api)
        self.assertEqual(tree.list("/"),[("demo","dir"),("main.py","file")])
        self.assertEqual(tree.list("/demo"),[("__init__.py","file"),("nested","dir")])
        self.assertEqual(tree.stat("/demo/nested/data.json").size,2)
        self.assertEqual(tree.read("/demo/nested/data.json"),b"{}")
        self.assertEqual(tree.read("/demo"),"EISDIR")
        self.assertEqual(tree.read("/main.py/child"),"ENOTDIR")
        self.assertEqual(tree.list("/missing"),"ENOENT")

    def test_all_virtual_stats_use_fixed_zip_compatible_time(self):
        tree=b.Tree({"mod.py":b"pass"},Api)
        inputs=engine.Inputs({"/dataset.bin":b"x"},Api)
        scratch=b.Scratch(8,Api);scratch.write("/file",b"x")
        for provider,path in ((tree,"/mod.py"),(inputs,"/dataset.bin"),(scratch,"/file")):
            self.assertEqual(provider.stat(path).mtime_ns,b.SYNTHETIC_MTIME_NS)
            self.assertEqual(provider.stat("/").mtime_ns,b.SYNTHETIC_MTIME_NS)
        self.assertEqual(b.SYNTHETIC_MTIME_NS,946684800000000000)

    def test_output_wrapper_keeps_traceback_execution_line_short(self):
        source="from __future__ import annotations\n"+"# source context\n"*700+"raise ValueError('specific cause')"
        wrapped=engine.wrapper(source,[{"name":"out","max_bytes":1}])
        executed=[line for line in wrapped.splitlines() if line.startswith("exec(compile(")]
        self.assertEqual(len(executed),1)
        self.assertLess(len(executed[0]),100)
        namespace={"__name__":"__main__"}
        with self.assertRaisesRegex(ValueError,"specific cause"):
            exec(compile(wrapped,"<test-wrapper>","exec"),namespace)

    def test_scratch_quota_sticky_and_fresh(self):
        scratch=b.Scratch(8,Api)
        self.assertIsNone(scratch.write("/one",b"12345678"))
        self.assertEqual(scratch.write("/two",b"x"),"ENOSPC")
        self.assertEqual(scratch.used,8)
        self.assertTrue(scratch.limit_exceeded)
        self.assertIsNone(scratch.remove("/one"))
        self.assertIsNone(scratch.write("/two",b"x"))
        self.assertTrue(scratch.limit_exceeded)
        self.assertEqual(scratch.peak_bytes,8)
        fresh=b.Scratch(8,Api)
        self.assertEqual(fresh.list("/"),[])
        self.assertEqual(fresh.used,0)
        self.assertFalse(fresh.limit_exceeded)
        for limit in (True,0,-1,b.SCRATCH_MAX+1):
            with self.assertRaises(ValueError):b.Scratch(limit,Api)

    def test_scratch_directories_rename_replace_and_capacity(self):
        scratch=b.Scratch(32,Api)
        self.assertIsNone(scratch.mkdir("/dir"))
        self.assertIsNone(scratch.write("/dir/a",b"hello"))
        self.assertIsNone(scratch.write("/out",b"123"))
        self.assertIsNone(scratch.rename("/dir/a","/out"))
        self.assertEqual(scratch.used,5)
        self.assertEqual(scratch.read("/out"),b"hello")
        self.assertIsNone(scratch.mkdir("/dir/sub"))
        self.assertIsNone(scratch.write("/dir/sub/b",b"x"))
        self.assertIsNone(scratch.rename("/dir","/moved"))
        self.assertEqual(scratch.read("/moved/sub/b"),b"x")
        self.assertEqual(scratch.rmdir("/moved"),"ENOTEMPTY")
        self.assertEqual(scratch.rename("/moved","/moved/sub/inside"),"EINVAL")
        self.assertEqual(scratch.write("/absent/a",b"x"),"ENOENT")
        self.assertEqual(scratch.write("/out/a",b"x"),"ENOTDIR")
        self.assertEqual(scratch.write("/../a",b"x"),"EINVAL")
        self.assertEqual(scratch.remove("/moved"),"EISDIR")
        self.assertEqual(scratch.used,sum(map(len,scratch.files.values())))
        with patch.object(b,"SCRATCH_NODES_MAX",len(scratch.files)+len(scratch.dirs)):
            self.assertEqual(scratch.mkdir("/extra"),"ENOSPC")
        self.assertTrue(scratch.limit_exceeded)

    def test_engine_refused_scratch_discards_output_and_next_is_fresh(self):
        calls=[]
        api=SimpleNamespace(Errno=Api.Errno,Stat=Api.Stat,Mount=Api.Mount)
        def run(argv,**kwargs):
            calls.append(kwargs)
            scratch=next(m.provider for m in kwargs["mounts"] if m.guest=="/scratch")
            self.assertEqual(scratch.list("/"),[])
            if len(calls)==1:
                scratch.write("/too-large",b"x"*9)
            return SimpleNamespace(stdout=engine.FRAME+b'{"out":"eA=="}\n',stderr=b"",
                truncated=(),exit_code=0,trapped=None,files=SimpleNamespace(faults=(),refused=()),fuel_used=1)
        api.run=run
        e=engine.Engine.__new__(engine.Engine);e.build="test"
        with patch.object(engine,"verify_runtime",return_value=(api,None,{})),patch.object(engine,"build_id",return_value="test"):
            first=e.run("lx_emit('out',b'x')",{},[{"name":"out","max_bytes":1}],100,scratch_bytes=8)
            second=e.run("lx_emit('out',b'x')",{},[{"name":"out","max_bytes":1}],100,scratch_bytes=8)
        self.assertEqual(first[2],"scratch_limit")
        self.assertEqual(first[1],{})
        self.assertIsNone(second[2])
        self.assertEqual(second[1],{"out":b"x"})
        self.assertIsNone(calls[0]["host"])
        self.assertEqual(calls[0]["grants"],())
        self.assertFalse(calls[0]["root"])

if __name__=="__main__":unittest.main()
