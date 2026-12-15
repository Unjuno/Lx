#!/usr/bin/env python3
"""Recover the exact v59 LX Python ZIP from pinned v39, Git deltas, and v56 tail."""
import argparse
import base64
import gzip
import hashlib
import io
import json
import os
import subprocess
from pathlib import Path
import tarfile
from zipfile import ZipFile
import zstandard

SHA39 = "f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720"
PINNED_REF = "b52837ac3af247c7bcf831ee0daf27d84870f345"
MANIFEST_PINS = {
    "v41-delta.json": "cfa29b5aff32f4c0b914564b1032092f069ecb35a898babe2059921a7cc349d7",
    "v43/parts.json": "e7dd75a632e787b6aeb3402fdd8af55e3221ad9dac79cedf2a63302e021ee3f4",
    "v43/source/fixtures/site-wasi/runtime-archive.json": "5272e2f932f13115f64e3d27a76b28f4c9f24860f21a69a65c511b3fd01e6d16",
    "v56/source/fixtures/site-wasi/runtime-archive.json": "4564d0d078787e2a80160853585b7f78c8d6763ada820f70cde593a3c948b038",
    "v59/source/fixtures/site-wasi/runtime-archive.json": "305219367d0571dc66db6aa4c43e0c00d386f051813807bf8275d63701482a9b",
}
SHA59 = "7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3"

def digest(payload):
    return hashlib.sha256(payload).hexdigest()

def require(payload, size, sha, label):
    if len(payload) != size or digest(payload) != sha:
        raise ValueError(f"{label} pin mismatch: bytes={len(payload)} sha256={digest(payload)}")
    return payload

def indexed_parts(read, directory, items, prefix, count):
    if len(items) != count:
        raise ValueError(f"{prefix} expected {count} parts")
    buf = bytearray()
    for i, spec in enumerate(items):
        name=spec["name"]
        if name != f"{prefix}{i:03}":
            raise ValueError(f"unexpected part at {i}: {name}")
        path = directory+"/"+name
        buf.extend(require(read(path), spec["bytes"], spec["sha256"], path))
    return bytes(buf)

def checked_prefix(payload, spec, prefix, label):
    return require(payload,spec[prefix+"_bytes"],spec[prefix+"_sha256"],label)

def check_record(data, record):
    size=0
    for i, part in enumerate(record, 1):
        stop=size+part["bytes"]
        require(data[size:stop], part["bytes"],part["sha256"],f"part {i}")
        size=stop
    if size != len(data):
        raise ValueError("wrong payload length for parts")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",required=True,type=Path)
    p.add_argument("--v39-gzip",required=True,type=Path)
    p.add_argument("--v56-tail",required=True,type=Path)
    p.add_argument("--archive-manifests",required=True,type=Path)
    p.add_argument("--git-object-cache",type=Path,action="append",default=[])
    p.add_argument("--out",type=Path,help="New directory; omit for hash-only validation")
    a=p.parse_args()
    try:
        env=os.environ|{"GIT_NO_LAZY_FETCH":"1","GIT_OPTIONAL_LOCKS":"0"}
        read_args=["git","-C",str(a.checkout)]
        if subprocess.check_output(read_args+["rev-parse","HEAD"],env=env,text=True).strip()!=PINNED_REF:
            raise ValueError("unexpected source checkout revision")
        def read(path):
            resolved=a.checkout/"recovery"/path
            if resolved.is_file():
                return resolved.read_bytes()
            object_id=subprocess.check_output(read_args+["rev-parse","HEAD:recovery/"+path],env=env,text=True).strip()
            caches=[a.checkout]+a.git_object_cache
            for cache in caches:
                try:
                    data=subprocess.check_output(["git","-C",str(cache),"cat-file","blob",object_id],
                                                 env=env,stderr=subprocess.DEVNULL)
                except subprocess.CalledProcessError:
                    continue
                new_oid=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
                if new_oid!=object_id:
                    raise ValueError("Git object ID mismatch: "+path)
                return data
            raise FileNotFoundError("missing pinned Git blob "+object_id+" recovery/"+path)
        manifests={}
        for name,sha in MANIFEST_PINS.items():
            raw=(a.archive_manifests/name).read_bytes()
            if digest(raw)!=sha:
                raise ValueError("manifest pin mismatch: "+name)
            manifests[name]=json.loads(raw)
        m41=manifests["v41-delta.json"]
        m43=manifests["v43/parts.json"]["python-gzip"]
        a43=manifests["v43/source/fixtures/site-wasi/runtime-archive.json"]["python"]
        a56=manifests["v56/source/fixtures/site-wasi/runtime-archive.json"]["python"]
        a59=manifests["v59/source/fixtures/site-wasi/runtime-archive.json"]["python"]
        if m41["base_sha256"]!=SHA39 or a59["zip_sha256"]!=SHA59:
            raise ValueError("unexpected source or target pin")
        v39=require(a.v39_gzip.read_bytes(),16817348,SHA39,"v39")
        d41=indexed_parts(read,"v41-parts",m41["parts"],"v41.delta.part-",22)
        checked_prefix(d41,m41,"delta","v41 delta")
        with tarfile.open(fileobj=io.BytesIO(d41),mode="r:") as tar:
            f=tar.getmember("archive-suffix.bin")
            if not f.isfile() or f.size>=m41["delta_bytes"]:
                raise ValueError("invalid v41 archive suffix")
            footer=tar.extractfile(f).read()
        v41=bytes.fromhex(m41["header_hex"])+v39[m41["baseline_start"]:m41["baseline_end"]]+footer
        checked_prefix(v41,m41,"final_archive","v41 full gzip")
        v41_raw=require(gzip.decompress(v41),22184073,
                        "2af060854f3ec0207c5ce3ec14aa0a0015851f69425859d0882c194dbb72eb41","v41 ZIP")
        if len(m43["parts"])!=29 or a43["parts"][0]!=a56["parts"][0]:
            raise ValueError("wrong shared archive dictionary/head pin")
        zdict=zstandard.ZstdCompressionDict(v41_raw,dict_type=zstandard.DICT_TYPE_RAWCONTENT)
        streaming=zstandard.ZstdDecompressor(dict_data=zdict,max_window_size=128*1024*1024).decompressobj()
        target=a56["parts"][0]["bytes"]
        prefix=bytearray()
        part_count=0
        for i,spec in enumerate(m43["parts"]):
            expected=f"python-gzip.part-{i:03}"
            if expected!=spec["name"]:
                raise ValueError("unexpected v43 shard name")
            try:
                data=read("v43/parts/"+expected)
            except FileNotFoundError as exc:
                raise FileNotFoundError(f"{exc}; verified prefix {len(prefix)}/{target} bytes; next SHA256 {spec['sha256']}") from exc
            require(data,spec["bytes"],spec["sha256"],expected)
            prefix.extend(streaming.decompress(data)[:target-len(prefix)])
            part_count+=1
            if len(prefix)==target:
                break
        head=require(prefix,target,a56["parts"][0]["sha256"],"verified v43/v56 shared head")
        tail=a.v56_tail.read_bytes()
        for chunk, record,label in zip((head,tail),a56["parts"],("head","v56 tail"),strict=True):
            require(chunk,record["bytes"],record["sha256"],label)
        v56=head+tail
        checked_prefix(v56,a56,"compressed","v56 full gzip")
        checked_prefix(gzip.decompress(v56),a56,"zip","v56 ZIP")
        overlay=a59["suffix_overlay"]
        if overlay["parts"]!=a56["parts"] or overlay["compressed_bytes"]!=len(v56):
            raise ValueError("v59 predecessor mismatch")
        v59=v56[:overlay["keep_bytes"]]+base64.b64decode(overlay["suffix_base64"],validate=True)
        checked_prefix(v59,a59,"compressed","v59 full gzip")
        check_record(v59,a59["parts"])
        raw59=checked_prefix(gzip.decompress(v59),a59,"zip","v59 ZIP")
        with ZipFile(io.BytesIO(raw59)) as z:
            names=z.namelist()
            if len(names)!=5486 or len(set(names))!=len(names):
                raise ValueError("wrong v59 ZIP directory")
            cluster={n:digest(z.read(n)) for n in names if n.startswith("sklearn/cluster/")}
        result={"scope":"exact local recovery of historical v59 LX ZIP; no guest/fit or Site",
                "ref":PINNED_REF,"verified_git_manifest_count":len(manifests),
                "v41_delta_parts":len(m41["parts"]),"v43_delta_parts_used":part_count,
                "v43_full_archive_reconstructed":False,
                "v39_gzip_sha256":digest(v39),"v41_gzip_sha256":digest(v41),
                "shared_head_sha256":digest(head),
                "v56_tail_sha256":digest(tail),"v56_gzip_sha256":digest(v56),
                "v56_zip_sha256":a56["zip_sha256"],"v59_gzip_sha256":digest(v59),
                "v59_zip_sha256":digest(raw59),"v59_gzip_bytes":len(v59),
                "v59_zip_bytes":len(raw59),"resident_ZIP_entries":len(names),
                "sklearn_cluster_members":cluster,"guest_starts":0}
        if a.out is not None:
            a.out.mkdir(mode=0o700,parents=False,exist_ok=False)
            for name,data in (("python-stdlib-v59.zip",raw59),("python-stdlib-v59.zip.gz",v59)):
                with (a.out/name).open("xb") as handle:handle.write(data)
        print(json.dumps(result,sort_keys=True,indent=2))
    except (KeyError,OSError,ValueError,subprocess.CalledProcessError,zstandard.ZstdError) as exc:
        p.exit(1,str(exc)+"\n")

if __name__=="__main__":
    main()
