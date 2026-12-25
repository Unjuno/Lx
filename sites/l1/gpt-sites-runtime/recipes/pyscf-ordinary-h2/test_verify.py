import contextlib
import gzip
import io
import os
import stat
import zipfile
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

import verify


def u(n):
    b = bytearray()
    while n >= 128:
        b.append(128 | (n & 127))
        n >>= 7
    b.append(n)
    return bytes(b)


def name(s):
    b = s.encode()
    return u(len(b)) + b


def section(kind, content):
    return bytes([kind]) + u(len(content)) + content


def custom(n, content):
    return section(0, name(n) + content)


def linking(rows):
    v = u(len(rows)) + b"".join(rows)
    return custom("linking", b"\2\10" + u(len(v)) + v)


def func_symbol(n, index, flags=4):
    return b"\0" + u(flags) + u(index) + (name(n) if not flags & 16 or flags & 64 else b"")


def data_symbol(n, segment, offset, size):
    return b"\1\2" + name(n) + u(segment) + u(offset) + u(size)


def object_one():
    types = section(1, b"\1\x60\1\x7f\1\x7f")
    function = section(3, b"\1\0")
    body = b"\0\x20\0\x0b"
    code = section(10, b"\1" + u(len(body)) + body)
    return b"\0asm\1\0\0\0" + types + function + code + linking([func_symbol("foo", 0)])


def object_registry():
    types = section(1, b"\1\x60\0\1\x7f")
    imports = section(2, b"\1" + name("env") + name("PyInit_test") + b"\0\0")
    function = section(3, b"\1\0")
    body = b"\0\x41\0\x0b"
    code = section(10, b"\1" + u(len(body)) + body)
    payload = b"\1\0\x41\0\x0b\x10" + b"\0"*16
    data = section(11, payload)
    symbols = linking([func_symbol("main",1), func_symbol("PyInit_test",0,16),
                       data_symbol("table",0,0,16), data_symbol("module_name",0,0,1)])
    # Actual DATA section ordinal 4, first value at relative byte 6, then type-2 pointer.
    relocs = custom("reloc.DATA", b"\4\2\5\6\3\0\2\12\1")
    return b"\0asm\1\0\0\0" + types + imports + function + code + data + symbols + relocs


class ProfileTests(unittest.TestCase):
    def test_repository_recipe_pin_and_rosters(self):
        r, n, d, a, h = verify.load_recipe()
        self.assertEqual(r["id"], "pyscf-ordinary-h2")
        self.assertEqual((len(n["materials"]), len(n["jobs"]), len(d["materials"]), len(h)),
                         (65, 32, 76, 264))
        self.assertEqual(set(a), {j["id"] for j in n["jobs"]})
        self.assertTrue(all("-c" in j["argv"] and "-DWITH_F12" not in j["argv"] for j in n["jobs"]))
        self.assertEqual(sum(1 for v in d["materials"] if v["path"].startswith("usr/")), 72)
        self.assertEqual(sum(1 for v in d["materials"] if v["path"].startswith("notices/")), 4)
        self.assertEqual(sum(v["bytes"] for v in d["materials"] if v["path"].startswith("usr/")), 2764848)
        self.assertEqual(sum(v["bytes"] for v in d["materials"] if v["path"].startswith("notices/")), 56587)

    def test_manifest_tamper_is_hold(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for fn in ("recipe.json", "native.json", "data.json", "abi.json", "cp-headers.json"):
                (root/fn).write_bytes((verify.HERE/fn).read_bytes())
            (root/"native.json").write_bytes(b"{}")
            with self.assertRaises(verify.Hold):
                verify.load_recipe(root)

    def test_actual_symbol_and_code_frame(self):
        s = {"codeCount":1,"indirectCount":0,"requiredD":{"foo":[[127],[127]]},"callableU":{}}
        self.assertEqual(verify.verify_role(object_one(), "synthetic", s)["code"],1)
        s["requiredD"]["foo"] = [[127],[124]]
        with self.assertRaises(verify.Hold):
            verify.verify_role(object_one(), "synthetic", s)

    def test_not_an_executable_or_unlinked_wasm(self):
        with self.assertRaises(verify.Hold):
            verify.decode_wasm(b"\0asm\1\0\0\0")
        with self.assertRaises(verify.Hold):
            verify.decode_wasm(object_one()[:-1])

    def test_typed_registry_pair_and_sentinel(self):
        s = {"codeCount":1,"indirectCount":0,"requiredD":{},
             "requiredU":{"PyInit_test":[[],[127]]},
             "registryTable":{"symbol":"table","entries":1,"bytes":16,"newOwner":"PyInit_test"}}
        self.assertEqual(verify.verify_role(object_registry(), "synthetic-registry", s)["code"],1)
        s["registryTable"]["newOwner"]="not_the_observed_initializer"
        with self.assertRaises(verify.Hold):
            verify.verify_role(object_registry(), "synthetic-registry", s)

    def test_private_relative_input_gate(self):
        for bad in ("../escape","/absolute","a/../escape","a//b","a\\b"):
            with self.assertRaises(verify.Hold):
                verify.safe_relative(bad)
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            with self.assertRaises(verify.Hold):
                verify.regular_bytes(p,"missing",1)

    def test_selected_official_tar_member_and_pin(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            b=b"genuine synthetic source"
            t=io.BytesIO()
            with tarfile.open(fileobj=t,mode="w") as z:
                info=tarfile.TarInfo("fixed/a.c")
                info.size=len(b)
                z.addfile(info,io.BytesIO(b))
                symlink=tarfile.TarInfo("fixed/not-selected")
                symlink.type=tarfile.SYMTYPE
                symlink.linkname="/unused"
                z.addfile(symlink)
            raw=t.getvalue()
            packed=gzip.compress(raw,mtime=0)
            p=root/"source.tar.gz"
            p.write_bytes(packed)
            spec={"id":"synthetic","root":"fixed","archive":verify.identity(packed),
                  "expanded":verify.identity(raw)}
            row={**verify.identity(b),"gitBlob":verify.git_blob(b)}
            self.assertEqual(verify.collect_archive(p,spec,{"a.c":row}),{"a.c":b})
            with self.assertRaises(verify.Hold):
                verify.collect_archive(p,spec,{"not-selected":row})

    def test_stage_failure_does_not_create_output(self):
        _,n,d,_,_=verify.load_recipe()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            target=root/"new"
            stderr=io.StringIO()
            with contextlib.redirect_stderr(stderr):
                rc=verify.main(["stage","--pyscf-archive",str(root/"missing"),
                      "--libcint-archive",str(root/"missing2"),"--private-inputs",str(root),
                      "--output",str(target)])
            self.assertEqual(rc,2)
            self.assertFalse(target.exists())
            self.assertEqual(json.loads(stderr.getvalue())["status"],"HOLD")

    def test_dependency_membership_is_pinned(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            stage, cp, sdk = (root/x for x in ("stage","cp","sdk"))
            for p in (stage,cp,sdk):
                p.mkdir()
            src=stage/"a.c"; src.write_text("source")
            h=cp/"h.h"; h.write_text("header")
            other=cp/"other.h"; other.write_text("outside exact pin roster")
            dep=root/"a.d"; obj=root/"a.o"
            dep.write_text(str(obj)+": "+str(src)+" "+str(h)+"\n")
            job={"id":"synthetic","depCount":2}
            verify.verify_dep(dep,job,src,stage,cp,sdk,{src},{h},obj)
            dep.write_text(str(obj)+": "+str(src)+" "+str(other)+"\n")
            with self.assertRaises(verify.Hold):
                verify.verify_dep(dep,job,src,stage,cp,sdk,{src},{h},obj)

    def test_output_exclusive_and_no_shell_expansion(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            out=root/"stage"
            verify.write_new_tree(out,{"x/a":b"1"})
            self.assertEqual((out/"x/a").read_bytes(),b"1")
            with self.assertRaises(verify.Hold):
                verify.write_new_tree(out,{"x/a":b"2"})
        self.assertEqual(verify.expand_argv(["${SDK}/bin/clang","-I${PYSCF}/src"],
                    {"SDK":"/test-sdk","PYSCF":"/test-src"}),
                    ["/test-sdk/bin/clang","-I/test-src/src"])
        with self.assertRaises(verify.Hold):
            verify.expand_argv(["${UNKNOWN}"],{})


    @staticmethod
    def data_fixture():
        names = [verify._RUNTIME_PREFIX + f"pyscf/f{i}.py" for i in range(59)]
        names += [verify._RUNTIME_PREFIX + f"ase/f{i}.py" for i in range(13)]
        names += sorted(verify._SELECTED_NOTICES)
        bodies = {n: ("synthetic data " + n).encode() for n in names}
        rows = [{"group": "data", "path": n, **verify.identity(b),
                 "gitBlob": verify.git_blob(b)} for n, b in bodies.items()]
        return {"materials": rows}, bodies

    def test_selected_data_both_directory_layouts(self):
        data, bodies = self.data_fixture()
        with tempfile.TemporaryDirectory() as td:
            for layout in ("stage", "overlay"):
                root = Path(td) / layout
                root.mkdir()
                for row, name in verify.selected_data_roles(data, layout):
                    p = root / name
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(bodies[row["path"]])
                (root / "unselected").write_bytes(b"must not be included")
                result = verify.verify_data(root, data, layout)
                self.assertEqual(result["status"], "SELECTED_DATA_GO")
                self.assertEqual((result["roles"], result["runtimeFiles"], result["selectedNotices"]),
                                 (76, 72, 4))
                self.assertEqual(result["totalBytes"], sum(map(len, bodies.values())))
                self.assertEqual(result["distributionReview"], "NOT_ESTABLISHED")
                self.assertFalse(result["sourceExecuted"])

    def test_selected_data_zip_and_tamper(self):
        data, bodies = self.data_fixture()
        with tempfile.TemporaryDirectory() as td:
            for bad in (False, True):
                archive = Path(td) / ("bad.zip" if bad else "good.zip")
                with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
                    for i, (row, path) in enumerate(verify.selected_data_roles(data, "overlay-zip")):
                        body = bodies[row["path"]]
                        info = zipfile.ZipInfo(path)
                        info.create_system = 3
                        info.external_attr = (stat.S_IFREG | 0o600) << 16
                        if i == 0 and bad:
                            body = bytes([body[0] ^ 1]) + body[1:]
                        z.writestr(info, body)
                    z.writestr("unselected-metadata.json", b"not read by validator")
                if bad:
                    with self.assertRaises(verify.Hold):
                        verify.verify_data(archive, data, "overlay-zip")
                else:
                    self.assertEqual(verify.verify_data(archive, data, "overlay-zip")["roles"], 76)

    def test_selected_data_symlink_and_duplicate_hold(self):
        data, bodies = self.data_fixture()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "overlay"
            root.mkdir()
            rows = verify.selected_data_roles(data, "overlay")
            for row, name in rows:
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(bodies[row["path"]])
            path = root / rows[0][1]
            outside = Path(td) / "outside"
            outside.write_bytes(path.read_bytes())
            path.unlink()
            path.symlink_to(outside)
            with self.assertRaises((verify.Hold, OSError)):
                verify.verify_data(root, data, "overlay")
            duplicate = {"materials": data["materials"][:-1] + [data["materials"][0]]}
            with self.assertRaises(verify.Hold):
                verify.verify_data(root, duplicate, "overlay")

    def test_selected_data_zip_nonregular_hold(self):
        data, bodies = self.data_fixture()
        with tempfile.TemporaryDirectory() as td:
            archive = Path(td) / "linked.zip"
            with zipfile.ZipFile(archive, "w") as z:
                for i, (row, path) in enumerate(verify.selected_data_roles(data, "overlay-zip")):
                    info = zipfile.ZipInfo(path)
                    info.create_system = 3
                    info.external_attr = ((stat.S_IFLNK if i == 0 else stat.S_IFREG) | 0o600) << 16
                    z.writestr(info, bodies[row["path"]])
            with self.assertRaises(verify.Hold):
                verify.verify_data(archive, data, "overlay-zip")


if __name__ == "__main__":
    unittest.main()
