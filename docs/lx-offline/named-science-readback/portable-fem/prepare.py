"""Prepare only the pinned old FEM/VTU input and two-output WASI project; no execution."""
import argparse,base64,csv,hashlib,io,json,os,pathlib,stat,zipfile
P=pathlib.Path
ORIGINAL="\"\"\"LX port of engineering-v1's 81-DOF finite-element VTU workflow.\"\"\"\nfrom __future__ import annotations\nfrom base64 import b64encode\nfrom io import StringIO\nimport json\nimport sys\nimport zlib\nif sys.platform == \"wasi\":\n    sys.path[:0] = [\"/work/project.zip\", \"/work/dependencies.zip\"]\nimport meshio\nimport numpy as np\nfrom scipy.sparse.linalg import spsolve\nfrom skfem import MeshTri, Basis, ElementTriP1, asm, condense, LinearForm, Functional\nfrom skfem.models.poisson import laplace\n\ncfg = json.loads(b'{\"refinement\":3,\"amplitude\":2.0}')\nmesh = MeshTri().refined(cfg[\"refinement\"])\nbasis = Basis(mesh, ElementTriP1(), intorder=5)\n\n\n@LinearForm\ndef load(v, w):\n    return cfg[\"amplitude\"] * 2 * np.pi**2 * np.sin(np.pi*w.x[0]) * np.sin(np.pi*w.x[1]) * v\n\n\n@Functional\ndef error(w):\n    return (w.uh - cfg[\"amplitude\"] * np.sin(np.pi*w.x[0]) * np.sin(np.pi*w.x[1]))**2\n\n\nA, f, x, I = condense(asm(laplace, basis), asm(load, basis), D=basis.get_dofs())\nx[I] = spsolve(A, f)\nl2 = float(np.sqrt(error.assemble(basis, uh=basis.interpolate(x))))\npoints = np.column_stack((mesh.p.T, np.zeros(mesh.p.shape[1])))\nbuf = StringIO()\nmeshio.write(buf, meshio.Mesh(points, [(\"triangle\", mesh.t.T)], point_data={\"u\": x}), file_format=\"vtu\")\nvtu = buf.getvalue().encode(\"utf-8\")\nreread = meshio.read(StringIO(vtu.decode(\"utf-8\")), file_format=\"vtu\")\nif not (np.array_equal(reread.points, points) and np.array_equal(reread.cells_dict[\"triangle\"], mesh.t.T)\n        and np.array_equal(reread.point_data[\"u\"], x)):\n    raise ValueError(\"VTU readback mismatch\")\nprint(json.dumps({\"dofs\": int(basis.N), \"triangles\": int(mesh.t.shape[1]), \"l2_error\": l2,\n                  \"vtu_zlib_base64\": b64encode(zlib.compress(vtu, 9)).decode(\"ascii\")},\n                 sort_keys=True, separators=(\",\", \":\"), allow_nan=False))\n"
GUEST="\"\"\"LX port of engineering-v1's 81-DOF finite-element VTU workflow.\"\"\"\nfrom __future__ import annotations\nfrom io import StringIO\nimport json\nimport os\nimport meshio\nimport numpy as np\nfrom scipy.sparse.linalg import spsolve\nfrom skfem import MeshTri, Basis, ElementTriP1, asm, condense, LinearForm, Functional\nfrom skfem.models.poisson import laplace\n\nwith open(\"/work/input-config.bin\", \"rb\") as stream:\n    cfg_bytes = stream.read(128)\nif cfg_bytes != b'{\"refinement\":3,\"amplitude\":2.0}':\n    raise ValueError(\"wrong original config\")\ncfg = json.loads(cfg_bytes)\nmesh = MeshTri().refined(cfg[\"refinement\"])\nbasis = Basis(mesh, ElementTriP1(), intorder=5)\n\n\n@LinearForm\ndef load(v, w):\n    return cfg[\"amplitude\"] * 2 * np.pi**2 * np.sin(np.pi*w.x[0]) * np.sin(np.pi*w.x[1]) * v\n\n\n@Functional\ndef error(w):\n    return (w.uh - cfg[\"amplitude\"] * np.sin(np.pi*w.x[0]) * np.sin(np.pi*w.x[1]))**2\n\n\nA, f, x, I = condense(asm(laplace, basis), asm(load, basis), D=basis.get_dofs())\nx[I] = spsolve(A, f)\nl2 = float(np.sqrt(error.assemble(basis, uh=basis.interpolate(x))))\npoints = np.column_stack((mesh.p.T, np.zeros(mesh.p.shape[1])))\nbuf = StringIO()\nmeshio.write(buf, meshio.Mesh(points, [(\"triangle\", mesh.t.T)], point_data={\"u\": x}), file_format=\"vtu\")\nvtu = buf.getvalue().encode(\"utf-8\")\nreread = meshio.read(StringIO(vtu.decode(\"utf-8\")), file_format=\"vtu\")\nif not (np.array_equal(reread.points, points) and np.array_equal(reread.cells_dict[\"triangle\"], mesh.t.T)\n        and np.array_equal(reread.point_data[\"u\"], x)):\n    raise ValueError(\"VTU readback mismatch\")\nif not l2 < 0.05:\n    raise ValueError(\"original L2 limit\")\nmetrics = json.dumps({\"dofs\": int(basis.N), \"l2_error\": l2, \"triangles\": int(mesh.t.shape[1])},\n                     sort_keys=True, separators=(\",\", \":\"), allow_nan=False).encode(\"utf-8\")\nfds = json.loads(os.environ[\"L1_OUTPUT_FDS\"])\nfor name, data in ((\"mesh\", vtu), (\"metrics\", metrics)):\n    if os.write(fds[name], data) != len(data):\n        raise OSError(\"named output short write\")\n"
DELTA=[["from base64 import b64encode\nfrom io import StringIO\nimport json\nimport sys\nimport zlib\nif sys.platform == \"wasi\":\n    sys.path[:0] = [\"/work/project.zip\", \"/work/dependencies.zip\"]\n","from io import StringIO\nimport json\nimport os\n"],["cfg = json.loads(b'{\"refinement\":3,\"amplitude\":2.0}')\n","with open(\"/work/input-config.bin\", \"rb\") as stream:\n    cfg_bytes = stream.read(128)\nif cfg_bytes != b'{\"refinement\":3,\"amplitude\":2.0}':\n    raise ValueError(\"wrong original config\")\ncfg = json.loads(cfg_bytes)\n"],["print(json.dumps({\"dofs\": int(basis.N), \"triangles\": int(mesh.t.shape[1]), \"l2_error\": l2,\n                  \"vtu_zlib_base64\": b64encode(zlib.compress(vtu, 9)).decode(\"ascii\")},\n                 sort_keys=True, separators=(\",\", \":\"), allow_nan=False))\n","if not l2 < 0.05:\n    raise ValueError(\"original L2 limit\")\nmetrics = json.dumps({\"dofs\": int(basis.N), \"l2_error\": l2, \"triangles\": int(mesh.t.shape[1])},\n                     sort_keys=True, separators=(\",\", \":\"), allow_nan=False).encode(\"utf-8\")\nfds = json.loads(os.environ[\"L1_OUTPUT_FDS\"])\nfor name, data in ((\"mesh\", vtu), (\"metrics\", metrics)):\n    if os.write(fds[name], data) != len(data):\n        raise OSError(\"named output short write\")\n"]]
VTU_BUILDER="\"\"\"Rebuild the VTU-only LX profile from meshio v5.3.5; no downloads.\"\"\"\nfrom hashlib import sha256\nfrom pathlib import Path\nimport sys\nfrom zipfile import ZipFile, ZipInfo\n\nCOMMIT = \"b2ee99842e119901349fdeee06b5bf61e01f450a\"\nPINS = \"\"\"3152e464fdd307cac91bf9668c66f86cb8e02cd40d5b48a8da1a241ae1264e79  LICENSE.txt\nd68728e0ade9cd4fc4427f885cdc6bb2d29325866bc1f095019db16833de374e  src/meshio/__about__.py\n0eabe42f9e0983e53da37c5b5450e25a3c003755f64875886a922f2032a3401d  src/meshio/__init__.py\nb24298bfa94e91a04697c1d9d82a87768f169b656416629c90795e8fa31d1e56  src/meshio/_exceptions.py\nffac963259c84c228f0ff9d59e3b515ae2682e0fe0d73e9847a1d3653999b1ea  src/meshio/_files.py\nba9749b64f9776a421a1c867539f8b765176d4e8a825e34d45d21425066f6460  src/meshio/_helpers.py\n393ec090c2a71f9faa9a6131f93da238d353fd5b3129157fdc0f9a85e1556501  src/meshio/_mesh.py\n99adb3da8e1cd86b32a2c028cd853a2d994c041d812b62c776cdf81e57e92c49  src/meshio/_common.py\nfcea3896a835862036760afe960449f8f55ba79b34ae27c45c9c9e97e09e630b  src/meshio/vtu/__init__.py\na9cdeb417f7cac7a9969351d85bd1a28d545c05b48a9fba5bb4c0cfb3250b574  src/meshio/vtu/_vtu.py\ndf14909dd0f57a0ea4b623bb862d6f30fc644e78751773c098cd5743e9f61691  src/meshio/_vtk_common.py\nb192ae8f76270febfdf505b1444192ab36e92d0cf6e3c622950cc8782596a370  src/meshio/_cxml/__init__.py\n2cac7e5a179b7450738c559b0660cfae799a77b8cf16db3ea4b2cd3f4a8b3986  src/meshio/_cxml/etree.py\"\"\"\n\n\ndef adapt(name, data):\n    text = data.decode(\"utf-8\")\n    if name == \"meshio/__init__.py\":\n        head, sep, tail = text.partition(\"from .__about__ import\")\n        skip = {line.strip().rstrip(\",\") for line in head.splitlines() if line.startswith(\"    \")}\n        skip -= {\"vtu\"}\n        skip.add(\"topological_dimension\")  # no such export from _mesh in __init__\n        text = \"from . import vtu\\n\" + sep + \"\".join(\n            line for line in tail.splitlines(True) if line.strip().strip('\",') not in skip)\n    elif name == \"meshio/_common.py\":\n        text = text.replace(\"from rich.console import Console\\n\", \"\")\n        text = text.replace(\"    Console(stderr=True)\", \"    from rich.console import Console\\n    Console(stderr=True)\")\n    elif name == \"meshio/vtu/_vtu.py\":\n        text = text.replace(\"ET.parse(str(filename), parser)\", \"ET.parse(filename, parser)\")\n        text = text.replace(\"except ET.ParseError:\\n            root\", \"except ET.ParseError:\\n            if hasattr(filename, 'read'):\\n                raise\\n            root\")\n    elif name == \"meshio/_cxml/etree.py\":\n        text = text.replace('        with open(filename, \"w\")', '        from .._files import open_file\\n        with open_file(filename, \"w\")')\n    else:\n        return data\n    if text.encode() == data:\n        raise ValueError(name)\n    return (\"# LX: VTU registration only, defer Rich logging and permit in-memory XML streams.\\n\" + text).encode()\n\n\ndef build(root, dest):\n    files = {}\n    for line in PINS.splitlines():\n        pin, path = line.split()\n        data = (root / path).read_bytes()\n        if sha256(data).hexdigest() != pin:\n            raise ValueError(f\"{path}: expected meshio {COMMIT}\")\n        name = path.removeprefix(\"src/\")\n        files[name] = adapt(name, data)\n    with ZipFile(dest, \"x\") as z:\n        for name, data in sorted(files.items()):\n            info = ZipInfo(name)\n            info.create_system = 3\n            info.external_attr = 0o100644 << 16\n            z.writestr(info, data)\n    print(sha256(dest.read_bytes()).hexdigest(), dest.name)\n\n\nif __name__ == \"__main__\":\n    build(Path(sys.argv[1]), Path(sys.argv[2]))\n"
CONFIG=b'{"refinement":3,"amplitude":2.0}'
FEM=(622740,"32f2cb282e8bee724e52d3bb3eac206c9115cb4c4b2e14dbf89ec8febc7ad3a5")
WHEEL=(166162,"0736c6e34ecc768f62f2cde5d8233a3529512a9399b25c68ea2ca0d5900cdc10")
META="36888c15bc5644c5ff0863f045d26840e1f3b28bc2cc3962ba29bcfa7d49b57c"
MESH=(71156,"642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7")
ENTRY="lx_portable_fem_vtu"
def demand(ok,why):
    if not ok: raise ValueError(why)
def sha(b): return hashlib.sha256(b).hexdigest()
def pin(b): return (len(b),sha(b))
def gitblob(b): return hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()
def read(p,expect):
    demand(p.is_file() and p.absolute()==p.resolve() and p.stat().st_size==expect[0],"wrong held file: "+p.name)
    with p.open("rb") as f: raw=f.read(expect[0]+1)
    demand(pin(raw)==expect,"file digest differs: "+p.name)
    return raw
def zip_of(items,mode):
    o=io.BytesIO()
    with zipfile.ZipFile(o,"w") as z:
        for name,b in sorted(items):
            i=zipfile.ZipInfo(name)
            i.create_system=3
            i.external_attr=mode<<16
            z.writestr(i,b)
    return o.getvalue()
def raw_project():
    demand(gitblob(ORIGINAL.encode())=="d6d98048ea5af1e3ae491d91b7e81523168401ec","original port source")
    old=GUEST
    for a,b in reversed(DELTA):
        demand(old.count(b)==1,"non-project delta")
        old=old.replace(b,a)
    demand(old==ORIGINAL,"non-I/O source change")
    compile(GUEST,ENTRY+".py","exec",dont_inherit=True)
    return zip_of([(ENTRY+".py",GUEST.encode())],0o100644)
def vtu_package(wheel):
    normalized={}
    demand(gitblob(VTU_BUILDER.encode())=="2cdf99f2d6eb024c08e4a4b8d64c73d80d00277f","published VTU packer")
    only={"__name__":"pinned_local_meshio_build_lib"}
    exec(compile(VTU_BUILDER,"<pinned reviewed VTU-only builder>","exec"),only)
    with zipfile.ZipFile(io.BytesIO(read(wheel,WHEEL))) as z:
        items=z.infolist()
        names={i.filename:i for i in items}
        demand(len(items)==len(names) and len(items)<=500,"duplicate or unbounded wheel")
        info="meshio-5.3.5.dist-info"
        demand(sha(z.read(info+"/METADATA"))==META,"official METADATA mismatch")
        records=list(csv.reader(z.read(info+"/RECORD").decode().splitlines(),strict=True))
        demand(all(len(r)==3 for r in records) and len(records)==len({r[0] for r in records}),"duplicate or invalid RECORD")
        lookup={n:(hexid,int(size)) for n,hexid,size in records if hexid and size}
        for line in only["PINS"].splitlines():
            expected,upstream=line.split()
            name=upstream.removeprefix("src/")
            if upstream=="LICENSE.txt":
                options=[n for n in (info+"/LICENSE.txt",info+"/licenses/LICENSE.txt") if n in names]
                demand(len(options)==1,"official MIT file missing or repeated")
                n=options[0]
            else:
                n=name
            member=names[n]
            mode=stat.S_IFMT(member.external_attr>>16)
            demand(mode in (0,stat.S_IFREG) and not member.flag_bits&1 and 0<member.file_size<=128*1024,"invalid pinned source member")
            source=z.read(member)
            actual=base64.urlsafe_b64encode(hashlib.sha256(source).digest()).decode().rstrip("=")
            demand(lookup[n]==("sha256="+actual,len(source)) and sha(source)==expected,"wheel, tag or RECORD mismatch: "+n)
            normalized[name]=only["adapt"](name,source)
    demand(len(normalized)==13,"known VTU-only member count")
    archive=zip_of(normalized.items(),0o100644)
    demand(pin(archive)==MESH,"prior VTU profile bytes changed")
    return archive
def main():
    a=argparse.ArgumentParser()
    a.add_argument("prior_stage",type=P)
    a.add_argument("meshio_wheel",type=P)
    a.add_argument("--stage",type=P)
    o=a.parse_args()
    dep=read(o.prior_stage/"directory.lxd",FEM)
    demand(dep.startswith(b"LXDIR001"),"not prior official-derived dependency")
    project=raw_project()
    mesh=vtu_package(o.meshio_wheel)
    record={
      "schema":"lx.local.portable_fem_vtu_candidate/v1",
      "entry_module":ENTRY,"input":{"name":"config","bytes":len(CONFIG),"sha256":sha(CONFIG)},
      "project":{"bytes":len(project),"sha256":sha(project)},
      "meshio":{"bytes":len(mesh),"sha256":sha(mesh),"wheel_bytes":WHEEL[0],"wheel_sha256":WHEEL[1],"raw_release_leaves":13,"license":"MIT"},
      "skfem":{"bytes":FEM[0],"sha256":FEM[1],"licence":"BSD-3-Clause"},
      "outputs":[{"name":"metrics","max_bytes":4096},{"name":"mesh","max_bytes":262144}],
      "guest_source":{"bytes":len(GUEST.encode()),"sha256":sha(GUEST.encode())},
      "scope":"local only; preserve original source/data; original 2-name result restored; no guest or host package install"}
    if o.stage is not None:
        dest=o.stage
        demand(dest.is_absolute() and dest==dest.resolve() and not os.path.lexists(dest),"new canonical private stage only")
        os.umask(0o077)
        dest.mkdir(mode=0o700)
        for n,b in (("project.zip",project),("dependencies.zip",mesh),("input-config.bin",CONFIG),("candidate.json",json.dumps(record,sort_keys=True,separators=(",",":")).encode()+b"\n")):
            with (dest/n).open("xb") as f:
                f.write(b)
                f.flush()
                os.fsync(f.fileno())
    print(json.dumps(record,sort_keys=True,separators=(",",":")))
if __name__=="__main__": main()
