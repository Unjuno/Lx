"""Append exactly five native registrations; replay captured local CPython argv."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess

MODULES = (
    ("sklearn.utils._cython_blas","_cython_blas"),
    ("sklearn.cluster._k_means_common","_k_means_common"),
    ("sklearn.cluster._k_means_elkan","_k_means_elkan"),
    ("sklearn.cluster._k_means_lloyd","_k_means_lloyd"),
    ("sklearn.cluster._k_means_minibatch","_k_means_minibatch"),
)
OTHER_ARCHIVE_PINS = {
    "_k_means_common":"2aaaea0a00255d9cd3741208c8acea8d51dbed4d987736bb85570ad2b0210158",
    "_k_means_elkan":"9447f86f8ae7a0a2ba1921664efc774fa6f1baa020bbf6376d82a0e37eea9096",
    "_k_means_lloyd":"0f953573646b859f1aabcc13df72589c19d8e59e2a6b04dafe3d3bd4424ac608",
    "_k_means_minibatch":"bbdd6a86829c52ac5c0de564b830a7b020bb6e900b408497a20a2de4df32032e",
}
TAB_SHA="6f174aaa627474c8998ec461cf1b947087770f5f1515fabdbe0f08d8bce2617d"
LOG_SHA="9d85c653117d2b53d94e160d5b37f423a8f4dc67dcb507231eb660bcc91d33ca"
OLD_RAW_SHA="7a4d8c25513085bd2a4c43d6e10d959cd2b1c983f64538454084b3c5713b47c5"
sha=lambda b:hashlib.sha256(b).hexdigest()


def checked_read(p,digest):
    b=p.read_bytes()
    if sha(b)!=digest: raise ValueError("input digest mismatch: "+p.name)
    return b


def command(log,out,compiler):
    lines=[]
    for line in log.splitlines():
        if not line.startswith(str(compiler)+" "): continue
        if not re.search(r"\s-o\s+"+re.escape(out)+r"(?:\s|$)",line): continue
        a=shlex.split(line)
        if any(a[i]=="-o" and a[i+1]==out for i in range(len(a)-1)): lines.append(a)
    if len(lines)!=1: raise ValueError("expected exactly one original command: "+out)
    a=lines[0]
    if a.count("-o")!=1 or any(v in (";","|",">","&&","<") or v.startswith("@") for v in a):
        raise ValueError("unsupported saved compiler argv")
    return a


def main():
    p=argparse.ArgumentParser()
    for x in ("toolchain","kmeans_archives","blas_archive","output"):
        p.add_argument(x,type=Path)
    c=p.parse_args()
    root=c.toolchain.resolve()
    sdk=root/"build/tools/wasi-sdk-34.0-x86_64-linux/bin"
    cross=root/"build/Python-3.15.2/cross-build/wasm32-wasip1"
    prior=root/"build/l1-sklearn-tree-link"
    out=c.output.resolve()
    tab=checked_read(prior/"inittab.c",TAB_SHA).decode()
    log=checked_read(prior/"build.log",LOG_SHA).decode()
    checked_read(root/"build/out/l1-sklearn-tree-command.wasm",OLD_RAW_SHA)
    exact=(r'PyImport_AppendInittab\("([A-Za-z0-9_.]+)", ctx_([0-9]+)\);')
    old=re.findall(exact,tab)
    assert len(old)==133 and [int(i) for n,i in old]==list(range(133))
    assert "scipy.linalg.cython_blas" in dict(old) and "sklearn._cyutility" in dict(old)
    for n,_ in MODULES: assert n not in dict(old)
    decl="".join(f"extern PyObject *PyInit_{leaf}(void);\n" for _,leaf in MODULES)
    handlers=""
    registrations=""
    for i,(name,leaf) in enumerate(MODULES,133):
        handlers+=f'''static PyObject *ctx_{i}(void)
{{
    const char *old = _PyImport_SwapPackageContext("{name}");
    PyObject *m = PyInit_{leaf}();
    _PyImport_SwapPackageContext(old);
    return m;
}}

'''
        registrations+=f'    PyImport_AppendInittab("{name}", ctx_{i});\n'
    marker="static int registered = 0;\n"
    assert tab.count(marker)==1 and tab.endswith("}\n")
    revised=tab.replace(marker,decl+"\n"+handlers+marker)[:-2]+registrations+"}\n"
    found=re.findall(exact,revised)
    assert found[:133]==old and found[133:]==[(name,str(i)) for i,(name,_) in enumerate(MODULES,133)]
    src=out/"inittab-kmeans.c"
    src.write_text(revised)
    obj=out/"inittab-kmeans.o"
    compile=command(log,"Modules/inittab.o",sdk/"clang")
    assert compile.count("../../Modules/inittab.c")==1
    compile[compile.index("../../Modules/inittab.c")]=str(src)
    compile[compile.index("-o")+1]=str(obj)
    subprocess.run(compile,cwd=cross,check=True,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(out)})
    libs=[]
    for _,leaf in MODULES:
        a=c.blas_archive.resolve() if leaf=="_cython_blas" else (c.kmeans_archives/(leaf+".cpython-315-wasm32-wasi.so")).resolve()
        b=a.read_bytes()
        assert b.startswith(b"!<arch>\n") and Path(str(a)+".deps").read_bytes()==b"-lm\n"
        if leaf in OTHER_ARCHIVE_PINS: assert sha(b)==OTHER_ARCHIVE_PINS[leaf]
        libs.append((a,len(b),sha(b)))
    raw=out/"kmeans-linked-raw.wasm"
    link=command(log,"python.wasm",sdk/"clang")
    assert len(link)==431 and "-Wl,--max-memory=100663296" in link and "-lm" in link
    link[link.index("-o")+1]=str(raw)
    assert link.count("Modules/inittab.o")==1
    link[link.index("Modules/inittab.o")]=str(obj)
    anchor=[i for i,v in enumerate(link) if v.endswith("/sklearn_utils_sparsefuncs_fast.a")]
    assert len(anchor)==1
    link[anchor[0]+1:anchor[0]+1]=[str(a) for a,_,_ in libs]
    q=subprocess.run(link,cwd=cross,text=True,capture_output=True,
                     env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TMPDIR":str(out)})
    (out/"link.stderr.txt").write_text(q.stderr)
    q.check_returncode()
    assert not re.search(r"signature mismatch|duplicate symbol",q.stderr,re.I)
    b=raw.read_bytes()
    assert b[:8]==b"\0asm\x01\0\0\0"
    assert all((n.encode()+b"\0") in b for n,i in found)
    print(json.dumps({"scope":"isolated local raw WASI relink; not metered or fitted",
      "baseline_link_log_sha256":LOG_SHA,"baseline_inittab_sha256":TAB_SHA,
      "candidate_inittab_sha256":sha(revised.encode()),"baseline_registrations_preserved":len(old),
      "new_registrations":[n for n,_ in MODULES],"memory_max_bytes":100663296,
      "raw_wasm":{"bytes":len(b),"sha256":sha(b)},"link_exit_code":q.returncode,
      "link_stderr_bytes":len(q.stderr.encode()), "native_archives":[{"file":a.name,"bytes":n,"sha256":h} for a,n,h in libs]},indent=2))


if __name__=="__main__":
    main()
