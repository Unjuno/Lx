import copy
import gzip
import importlib.util
import io
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest import mock
from types import SimpleNamespace

spec=importlib.util.spec_from_file_location("lz4_profile",Path(__file__).with_name("stage-lz4-wasip1-profile.py"))
profile=importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)
OLD=b'        || target.starts_with("wasm32-wasi")\n'
NEW=b'        || (target.starts_with("wasm32-wasi") && target != "wasm32-wasip1")\n'
ROOT="lz4-sys-1.11.1+lz4-1.10.0"

def archived(rows,extra=None):
    raw=io.BytesIO()
    with tarfile.open(fileobj=raw,mode="w") as tf:
        root=tarfile.TarInfo(ROOT);root.type=tarfile.DIRTYPE;root.mode=0o755
        tf.addfile(root)
        for name,body,mode in rows:
            t=tarfile.TarInfo(ROOT+"/"+name);t.size=len(body);t.mode=mode
            tf.addfile(t,io.BytesIO(body))
        if extra is not None:
            tf.addfile(extra)
    return gzip.compress(raw.getvalue(),mtime=0)

def fixture():
    old=b"prefix\n"+OLD+b"suffix\n";new=b"prefix\n"+NEW+b"suffix\n"
    rows=[("build.rs",old,0o644),("LICENSE",b"synthetic notice\n",0o644),
          ("Cargo.toml",b"[package]\n",0o644),("src/lib.rs",b"// synthetic\n",0o755)]
    ar=archived(rows)
    files=[]
    for n,b,mode in sorted(rows):
        files.append([n,profile.pin(b),profile.pin(new if n=="build.rs" else b),
                      0o700 if mode&0o111 else 0o600])
    m={"schema":"lx.polars130.lz4-wasip1-source-profile.v1","target":"wasm32-wasip1",
       "package":{"name":"lz4-sys","version":"1.11.1+lz4-1.10.0","archive":{"size":len(ar),
                  "sha256":profile.pin(ar)[1],"tarRoot":ROOT},
                  "license":{"path":"LICENSE","pin":profile.pin(b"synthetic notice\n")}},
       "files":files,"dirs":["src"],"edit":{"path":"build.rs","oldPin":profile.pin(old),
       "newPin":profile.pin(new),"oldOffset":[7,7+len(OLD)],"newOffset":[7,7+len(NEW)],
       "old":OLD.decode(),"new":NEW.decode()},
       "expected":{"files":4,"dirs":1,"oldBytes":sum(x[1][0] for x in files),
                   "newBytes":sum(x[2][0] for x in files)}}
    return rows,ar,m

def repin(m,ar):
    m=copy.deepcopy(m);m["package"]["archive"].update(size=len(ar),sha256=profile.pin(ar)[1]);return m

class ProfileTests(unittest.TestCase):
    def test_exact_plan(self):
        _,a,m=fixture();found,dirs=profile.plan(a,m)
        self.assertEqual(found["build.rs"][0],b"prefix\n"+NEW+b"suffix\n")
        self.assertEqual(found["LICENSE"][0],b"synthetic notice\n")
        self.assertEqual(found["src/lib.rs"][1],0o700)
        self.assertEqual(dirs,{"src"})
    def test_inverse(self):
        _,_,m=fixture();old=b"prefix\n"+OLD+b"suffix\n";new=profile.adapt_build_rs(old,m["edit"])
        self.assertEqual(new.replace(NEW,OLD),old)
    def test_archive_tamper(self):
        _,a,m=fixture()
        with self.assertRaises(ValueError):profile.plan(a[:-1]+bytes([a[-1]^1]),m)
    def test_exact_source_pin(self):
        rows,a,m=fixture();rows[0]=(rows[0][0],rows[0][1].replace(b"prefix",b"PREFIX"),0o644)
        a=archived(rows)
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_wrong_mode(self):
        rows,a,m=fixture();rows[0]=(rows[0][0],rows[0][1],0o755)
        a=archived(rows)
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_duplicate(self):
        rows,a,m=fixture();a=archived(rows+[rows[0]])
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_unlisted(self):
        rows,a,m=fixture();a=archived(rows+[("unlisted.txt",b"x",0o644)])
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_missing(self):
        rows,a,m=fixture();a=archived(rows[:-1])
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_outside(self):
        rows,a,m=fixture();t=tarfile.TarInfo(ROOT+"/../outside");t.type=tarfile.DIRTYPE
        a=archived(rows,t)
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_symlink(self):
        rows,a,m=fixture();t=tarfile.TarInfo(ROOT+"/symlink");t.type=tarfile.SYMTYPE;t.linkname="../outside"
        a=archived(rows,t)
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_hardlink(self):
        rows,a,m=fixture();t=tarfile.TarInfo(ROOT+"/link");t.type=tarfile.LNKTYPE;t.linkname=ROOT+"/LICENSE"
        a=archived(rows,t)
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_concat_gzip(self):
        _,a,m=fixture();a+=gzip.compress(b"other")
        with self.assertRaises(ValueError):profile.plan(a,repin(m,a))
    def test_target_scope(self):
        _,a,m=fixture();m["target"]="wasm32-wasip2"
        with self.assertRaises(ValueError):profile.plan(a,m)
    def test_broad_edit(self):
        _,a,m=fixture();m["edit"]["new"]=""
        with self.assertRaises(ValueError):profile.plan(a,m)
    def test_manifest_cap(self):
        _,a,m=fixture();m["expected"]["newBytes"]=profile.MAX_OUTPUT+1
        with self.assertRaises(ValueError):profile.plan(a,m)
    def test_actual_fixed_manifest_pin(self):
        manifest=Path(profile.HERE)/"lz4-wasip1-profile.json"
        self.assertEqual(profile.pin(profile.read_exact(str(manifest),profile.MAX_MANIFEST)),profile.FIXED_MANIFEST)
    def test_fresh_private_output(self):
        _,a,m=fixture();found,dirs=profile.plan(a,m)
        with tempfile.TemporaryDirectory() as tmp:
            out=str(Path(tmp)/"stage")
            r=profile.fresh_stage(out,found,dirs,m)
            self.assertTrue(r["sourcePlanCaptured"])
            self.assertEqual((Path(out)/"crate"/"LICENSE").read_bytes(),b"synthetic notice\n")
            self.assertEqual((Path(out)/"crate"/"build.rs").read_bytes(),b"prefix\n"+NEW+b"suffix\n")
            self.assertEqual(os.stat(out).st_mode&0o777,0o700)
            with self.assertRaises(FileExistsError):profile.fresh_stage(out,found,dirs,m)
    def test_named_crate_replacement_rejected(self):
        _,a,m=fixture();found,dirs=profile.plan(a,m)
        with tempfile.TemporaryDirectory() as tmp:
            out=str(Path(tmp)/"stage")
            real_stat=os.stat
            calls=0
            def swapped(path,*args,**kwargs):
                nonlocal calls
                s=real_stat(path,*args,**kwargs)
                if path=="crate" and kwargs.get("dir_fd") is not None:
                    calls+=1
                    if calls>=4:
                        values={field:getattr(s,field) for field in
                                ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")}
                        values["st_ino"]+=1
                        return SimpleNamespace(**values)
                return s
            with mock.patch.object(profile.os,"stat",side_effect=swapped):
                with self.assertRaisesRegex(ValueError,"named crate identity changed"):
                    profile.fresh_stage(out,found,dirs,m)
            self.assertGreaterEqual(calls,4)
    def test_input_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a";p.write_bytes(b"x")
            q=Path(tmp)/"b";q.symlink_to(p)
            with self.assertRaises(OSError):profile.read_exact(str(q),20)
    def test_fifo_nonblocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"fifo";os.mkfifo(p)
            with self.assertRaises(ValueError):profile.read_exact(str(p),20)

if __name__=="__main__":
    unittest.main()
