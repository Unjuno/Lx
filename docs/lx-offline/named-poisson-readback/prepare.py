"""Fixed local Poisson candidate. Default check is read-only; no guest or network."""
import argparse,gzip,hashlib,io,json,os,pathlib,struct,tarfile,zipfile
P=pathlib.Path
ENTRY="lx_legacy_poisson_fem.py"
ORIGINAL=(P(__file__).resolve().parent.parent/"legacy-poisson-three-level"/"lx_legacy_poisson_fem.py").read_bytes().decode("utf-8")
OLD_TAIL="print(json.dumps({\"schema\":1,\"case\":\"poisson-fem\",\"scikit-fem\":md.version(\"scikit-fem\"),\n                  \"numpy\":np.__version__,\"scipy\":scipy.__version__,\"rows\":rows,\"ratios\":ratios},\n                 sort_keys=True,separators=(\",\",\":\"),allow_nan=False))\n"
NEW_TAIL="raw = (json.dumps({\"schema\":1,\"case\":\"poisson-fem\",\"scikit-fem\":md.version(\"scikit-fem\"),\n                  \"numpy\":np.__version__,\"scipy\":scipy.__version__,\"rows\":rows,\"ratios\":ratios},\n                 sort_keys=True,separators=(\",\",\":\"),allow_nan=False) + \"\\n\").encode(\"utf-8\")\nimport os\nfd = json.loads(os.environ[\"L1_OUTPUT_FDS\"])[\"poisson-metrics\"]\nif os.write(fd, raw) != len(raw):\n    raise OSError(\"poisson-metrics short write\")\n"
GUEST=ORIGINAL[:-len(OLD_TAIL)]+NEW_TAIL
DEF="32f2cb282e8bee724e52d3bb3eac206c9115cb4c4b2e14dbf89ec8febc7ad3a5"
REF="44160a5363f9c13e716a9f821a220abb5061dc98218472eee227519fc9991e89"
WHEEL=(165109,"cc9f2f2ab0f608f228a72f1eb53e0efb93c900991aad0ca355d9355b5034fe5f")
SHIM=(31373,"9c0281520d0e99f027ec7c1c79b4036c0f8168ed9bf98aba19db4737a1333782")
WASM=(44926129,"03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652")
ZIP=(17059767,"b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1")
LO="2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880"
LEAVES=("debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","tsconfig.tsbuildinfo","wasi.js","wasi_defs.js")
def need(ok,label):
    if not ok: raise ValueError(label)
def pin(raw): return (len(raw),hashlib.sha256(raw).hexdigest())
def sha(raw): return pin(raw)[1]
def json_bytes(obj): return json.dumps(obj,separators=(",",":"),sort_keys=True).encode()
def read_exact(p,expected):
    p=P(p)
    need(p.is_file() and p.absolute()==p.resolve() and p.stat().st_size==expected[0],"fixed regular file: "+str(p.name))
    with p.open("rb") as f: raw=f.read(expected[0]+1)
    need(pin(raw)==expected,"size/digest mismatch: "+str(p.name))
    return raw
def expand(p,compressed,raw):
    with gzip.GzipFile(fileobj=io.BytesIO(read_exact(p,compressed))) as f:
        data=f.read(raw[0]+1)
    need(pin(data)==raw,"expanded digest: "+p.name)
    return data
def project(code):
    o=io.BytesIO()
    i=zipfile.ZipInfo(ENTRY)
    i.create_system=3
    i.external_attr=0o100644 << 16
    with zipfile.ZipFile(o,"w") as z: z.writestr(i,code.encode())
    return o.getvalue()
def fix(wheel):
    need(ORIGINAL.endswith(OLD_TAIL) and GUEST==ORIGINAL[:-len(OLD_TAIL)]+NEW_TAIL,"non-sink change")
    need(pin(project(ORIGINAL))==(1898,"dec385423acb219ec4d6b55608ced4a29c39a6fe3d3ab0c509ad8148e0fb23ae"),"old project mismatch")
    compile(GUEST,ENTRY,"exec",dont_inherit=True)
    with zipfile.ZipFile(io.BytesIO(read_exact(wheel,WHEEL))) as z:
        paths=z.namelist()
        need(len(paths)==len(set(paths)),"wheel member duplication")
        d={n:z.read(n) for n in paths if (n.startswith("skfem/") and n.endswith(".py")) or n in ("scikit_fem-11.0.0.dist-info/METADATA","scikit_fem-11.0.0.dist-info/WHEEL")}
        lic="scikit_fem-11.0.0.dist-info/licenses/LICENSE"
        d[lic+".txt"]=z.read(lic)
    need(len(d)==140 and all(0<len(x)<=1048576 for x in d.values()),"wrong pinned selection")
    need(pin(d[lic+".txt"])==(1469,"9cce2a26442705363c052b49394315d36859c77a73362b68f4a54676ee4d326a"),"wheel license mismatch")
    layout=json_bytes({"schema":"lx.directory/v1","files":[{"path":n,"bytes":len(v)} for n,v in sorted(d.items())]})
    dep=b"LXDIR001"+struct.pack(">I",len(layout))+layout+b"".join(v for n,v in sorted(d.items()))
    need(pin(dep)==(622740,DEF),"wrong exact legacy LXDIR")
    result=project(GUEST)
    need(pin(result)==(2079,"ec6f3875f042512ad38f865b0b618401fad82a983aeae24a6b70291535316aee"),"named project mismatch")
    need(pin(GUEST.encode())==(1933,"2d9fb79f6604d57ad80ea9c269213148bb71d20a1900f6e0b5480af903b8474c"),"named source mismatch")
    return result,dep
def assets(src,shim_path):
    root=src/"fixtures/site-wasi"
    wasm=expand(root/"python315-metered.wasm.gz",(12120017,"e8e3fab422755004d4a48581a0098e03686de5aeeb2a697d40f04ce53c9d9770"),WASM)
    std=expand(root/"research-integrated.zip.gz",(16817348,"f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720"),ZIP)
    loader_path=root/"site-wasi-runtime.mjs"
    loader=read_exact(loader_path,(loader_path.stat().st_size,LO))
    spec=read_exact(root/"runtime-archive.json",(170520,"305219367d0571dc66db6aa4c43e0c00d386f051813807bf8275d63701482a9b"))
    with gzip.GzipFile(fileobj=io.BytesIO(read_exact(shim_path,SHIM))) as f:
        shim_raw=f.read(135169)
    need(len(shim_raw)==135168,"shim expanded size")
    with tarfile.open(fileobj=io.BytesIO(shim_raw),mode="r:") as t:
        members=t.getmembers()
        need(len(members)==26 and len({m.name for m in members})==26,"shim inventory")
        all_names={m.name:m for m in members}
        out={}
        for n in LEAVES:
            m=all_names["package/dist/"+n]
            need(m.isfile() and 0<m.size<=70100,"shim leaf shape")
            out[n]=t.extractfile(m).read(m.size+1)
    aggregate=json.dumps([[n,sha(out[n])] for n in LEAVES],separators=(",",":")).encode()
    need(sum(map(len,out.values()))==70086 and sha(aggregate)=="699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9","old loader shim aggregate")
    return wasm,std,loader,spec,out
def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=P)
    p.add_argument("wheel",type=P)
    p.add_argument("official_shim",type=P)
    p.add_argument("--stage",type=P,help="private absent absolute directory; omit for check")
    a=p.parse_args()
    src=a.source
    need(src.is_dir() and src.absolute()==src.resolve(),"physical source root")
    project_bytes,dep=fix(a.wheel)
    wasm,std,loader,spec,shim=assets(src,a.official_shim)
    manifest={"schema":"lx.local.poisson_metrics_candidate/v1","project":{"bytes":len(project_bytes),"sha256":sha(project_bytes),"entry":"lx_legacy_poisson_fem"},"guest_source":{"bytes":len(GUEST.encode()),"sha256":sha(GUEST.encode())},"directory":{"bytes":len(dep),"sha256":sha(dep),"leaves":140},"runtime":{"wasm":list(WASM),"zip":list(ZIP),"loader_sha256":LO,"shim_package":list(SHIM)},"target_name":"poisson-metrics","target_cap":1800,"external_inputs":0,"old_reference_only":{"bytes":660,"sha256":REF},"guests_started":0,"production":False}
    if a.stage:
        dst=a.stage
        need(dst.is_absolute() and dst==dst.resolve() and dst.parent==dst.parent.resolve() and not os.path.lexists(dst),"new private canonical stage")
        os.umask(0o077)
        dst.mkdir(mode=0o700)
        (dst/"shim").mkdir(mode=0o700)
        (dst/"shim/dist").mkdir(mode=0o700)
        files={"project.zip":project_bytes,"directory.lxd":dep,"python315-metered.wasm":wasm,"python315.zip":std,"site-wasi-runtime.mjs":loader,"runtime-archive.json":spec,"shim/package.json":b'{"type":"module"}\n'}
        files.update({"shim/dist/"+n:v for n,v in shim.items()})
        for n,data in files.items():
            with (dst/n).open("xb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        with (dst/"candidate.json").open("xb") as f:
            f.write(json_bytes(manifest)+b"\n")
            f.flush()
            os.fsync(f.fileno())
    print(json_bytes(manifest).decode())
if __name__=="__main__": main()
