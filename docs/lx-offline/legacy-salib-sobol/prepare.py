from pathlib import Path
from io import BytesIO
from hashlib import sha256
from zipfile import ZipFile, ZipInfo
from struct import pack
import json

SOURCE_WHEEL_SHA="a978b619c5a93eb14dd8c527f12e22d354b02f1f7143aba3cb84c1c7bc1382e5"
EDITS={
 "SALib/util/__init__.py":("8df881d790b31d4997886b103a4c5597eda066ebf73b12c0b16ca6dee54fb5ae",
    b"names = list(pd.unique(groups))",b"names = list(pd.unique(np.asarray(groups, dtype=object)))"),
 "SALib/util/problem.py":("a8e94f26c71f91757f66530333689ef5bbb8238e7c29b041a9a5ca7120313ab7",
    b"from multiprocess import Pool, cpu_count",
    b"def Pool(*args, **kwargs):\n    from multiprocess import Pool as upstream\n    return upstream(*args, **kwargs)\n\ndef cpu_count():\n    from multiprocess import cpu_count as upstream\n    return upstream()\n"),
 "SALib/analyze/sobol.py":("32b5c6b0ce24a887bb1a252e50297bdbc71b3328ca9e3e5a4640320a3d1cf97e",
    b"from multiprocessing import Pool, cpu_count",
    b"def Pool(*args, **kwargs):\n    from multiprocessing import Pool as upstream\n    return upstream(*args, **kwargs)\n\ndef cpu_count():\n    from multiprocessing import cpu_count as upstream\n    return upstream()\n"),
}
ENTRY="lx_legacy_salib_sobol"

def assemble(wheel,source):
    raw=wheel.read_bytes()
    if len(raw)!=778858 or sha256(raw).hexdigest()!=SOURCE_WHEEL_SHA:
        raise ValueError("unexpected original SALib wheel")
    rows={}; e={}; omitted={}
    with ZipFile(BytesIO(raw)) as z:
        if len(z.namelist())!=len(set(z.namelist())): raise ValueError("duplicate members")
        for n in z.namelist():
            if n=="SALib/sample/directions.py":
                old_table=z.read(n)
                omitted[n]={"sha256":sha256(old_table).hexdigest(),"bytes":len(old_table),"reason":"different legacy generator; original sample.sobol uses SciPy qmc"}
                continue
            if not (n.startswith("SALib/") and n.endswith(".py") or n in (
              "salib-1.5.1.dist-info/METADATA","salib-1.5.1.dist-info/WHEEL",
              "salib-1.5.1.dist-info/licenses/AUTHORS.rst","salib-1.5.1.dist-info/licenses/LICENSE.md")):continue
            a=z.read(n)
            if n in EDITS:
                sh,old,new=EDITS[n]
                if sha256(a).hexdigest()!=sh or a.count(old)!=1:
                    raise ValueError("unexpected adaptation base")
                a=a.replace(old,new,1)
                e[n]={"original":sh,"scoped":sha256(a).hexdigest()}
            rows[n]=a
    if set(e)!=set(EDITS):raise ValueError("incomplete edit set")
    ordered=sorted(rows.items())
    if len(ordered)>256 or any(len(v)>1048576 for _,v in ordered):raise ValueError("directory limits")
    h=json.dumps({"schema":"lx.directory/v1","files":[{"path":k,"bytes":len(v)}for k,v in ordered]},
                 sort_keys=True,separators=(",",":")).encode()
    d=b"LXDIR001"+pack(">I",len(h))+h+b"".join(v for _,v in ordered)
    if len(d)>2*1024*1024:raise ValueError("directory byte limit")
    buf=BytesIO()
    with ZipFile(buf,"w") as z:
        i=ZipInfo(ENTRY+".py");i.create_system=3;i.external_attr=0o100644<<16
        z.writestr(i,source)
    p=buf.getvalue()
    return p,d,{"project_id":sha256(p).hexdigest(),"project_bytes":len(p),"entry_module":ENTRY,
               "directory_dependency_id":sha256(d).hexdigest(),"directory_bytes":len(d),
               "directory_files":len(rows),"omitted_out_of_scope":omitted,"compatibility_edits":e,"source_wheel":SOURCE_WHEEL_SHA}

if __name__ == "__main__":
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument("wheel",type=Path)
    ap.add_argument("--write",type=Path,help="new local directory only")
    args=ap.parse_args()
    source=Path(__file__).with_name(ENTRY+".py").read_bytes()
    project,bundle,meta=assemble(args.wheel,source)
    if meta["project_id"]!="156bd14ab23d4fce9e4f1520f325bfa4f6e3dee7745b8287ae87901ac54ff9a6":
        raise ValueError("project mismatch")
    if meta["directory_dependency_id"]!="fb738ab3e46e2af89ab6f9e6135f95b88748ce6c1a88ccf4fe1ce5d1e7c16201":
        raise ValueError("source directory mismatch")
    out=json.dumps(meta,sort_keys=True)
    if args.write:
        args.write.mkdir(mode=0o700)
        (args.write/"project.zip").write_bytes(project)
        (args.write/"source.lxd").write_bytes(bundle)
        (args.write/"manifest.json").write_text(out+"\n",encoding="utf-8")
    print(out)
