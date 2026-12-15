"""Bounded import-only resources and fresh in-memory scratch for native WASI.

This module never imports submitted code or extracts it onto a host filesystem.
Bundle bytes come only from the caller's content-addressed store.
"""
import hashlib
import io
import json
import re
import stat
import struct
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

BUNDLES_MAX=4
BUNDLE_BYTES_MAX=2*1024*1024
FILES_MAX=256
FILE_BYTES_MAX=1024*1024
NODES_MAX=1024
SCRATCH_MAX=8*1024*1024
SCRATCH_NODES_MAX=256
HEADER_MAX=64*1024
MAGIC=b"LXDIR001"
# Synthetic metadata, not host/creation times. ZIP-compatible even with timezone offsets.
SYNTHETIC_MTIME_NS=946684800000000000  # 2000-01-01T00:00:00Z
HASH=re.compile(r"[0-9a-f]{64}")
PATH=re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")
SUFFIXES=(".py",".txt",".json",".csv",".npy",".npz",".safetensors",
          ".lark",".rst",".md",".toml",".yaml",".yml",".ini",".cfg",
          ".xml",".html",".css",".svg",".png",".jpg",".jpeg",".pyi",
          ".typed",".dat",".tsv",".g4",".nff",".me")
META=re.compile(r"[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)")

def _fail(code):
    raise ValueError(code)

def _path(path):
    return (isinstance(path,str) and len(path)<=240 and PATH.fullmatch(path) is not None
            and len(path.split("/"))<=12 and all(p not in (".","..") for p in path.split("/")))

def _file_path(path):
    if not _path(path) or not (path.endswith(SUFFIXES) or META.fullmatch(path)):
        _fail("invalid_bundle_path")
    # These are never installer trees, including when disguised with a safe suffix.
    if any(p.endswith(".data") for p in path.split("/")):
        _fail("unsupported_bundle_install_layout")

def _pairs(rows):
    obj={}
    for key,value in rows:
        if key in obj:_fail("duplicate_bundle_json_key")
        obj[key]=value
    return obj

def _validate_tree(files):
    if not 1<=len(files)<=FILES_MAX:_fail("bundle_file_count")
    dirs=set()
    for path,data in files.items():
        _file_path(path)
        if not isinstance(data,bytes) or len(data)>FILE_BYTES_MAX:_fail("bundle_file_size")
        parts=path.split("/")
        for i in range(1,len(parts)):
            parent="/".join(parts[:i])
            if parent in files:_fail("bundle_path_collision")
            dirs.add(parent)
    if len(dirs)+len(files)>NODES_MAX:_fail("bundle_node_count")
    if sum(map(len,files.values()))>BUNDLE_BYTES_MAX:_fail("bundle_expanded_limit")
    if not any(p.endswith(".py") for p in files):_fail("bundle_has_no_python")
    return files

def _zip_files(raw):
    try:
        with ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist()
            if not 1<=len(infos)<=NODES_MAX:_fail("bundle_entry_count")
            seen=set();selected=[];total=0;declared_dirs=set()
            for item in infos:
                name=item.orig_filename
                clean=name[:-1] if name.endswith("/") else name
                typ=stat.S_IFMT(item.external_attr>>16)
                if name!=item.filename or not _path(clean) or clean in seen:
                    _fail("invalid_bundle_path")
                seen.add(clean)
                if (typ not in (0,stat.S_IFREG,stat.S_IFDIR) or item.flag_bits&1
                    or item.compress_type not in (ZIP_STORED,ZIP_DEFLATED)
                    or typ!=0 and ((typ==stat.S_IFDIR)!=item.is_dir())):
                    _fail("unsupported_bundle_entry")
                if item.is_dir():
                    if item.file_size:_fail("invalid_bundle_directory")
                    declared_dirs.add(clean)
                    continue
                _file_path(clean)
                if not 0<=item.file_size<=FILE_BYTES_MAX:_fail("bundle_file_size")
                total+=item.file_size
                if total>BUNDLE_BYTES_MAX or len(selected)>=FILES_MAX:
                    _fail("bundle_expanded_limit")
                selected.append(item)
            files={}
            for item in selected:
                with z.open(item) as f:
                    data=f.read(FILE_BYTES_MAX+1)
                if len(data)!=item.file_size:_fail("bundle_file_size")
                files[item.filename]=data
            for directory in declared_dirs:
                if directory in files or any("/".join(directory.split("/")[:i]) in files
                    for i in range(1,len(directory.split("/")))):
                    _fail("bundle_path_collision")
            return _validate_tree(files)
    except (BadZipFile,RuntimeError,NotImplementedError,OverflowError,UnicodeError):
        _fail("invalid_bundle_zip")

def _directory_files(raw):
    if len(raw)<12 or raw[:8]!=MAGIC:_fail("invalid_directory_bundle")
    n=struct.unpack(">I",raw[8:12])[0]
    if not 1<=n<=HEADER_MAX or 12+n>len(raw):_fail("invalid_directory_header")
    try:header=json.loads(raw[12:12+n].decode("ascii"),object_pairs_hook=_pairs)
    except (UnicodeError,json.JSONDecodeError,RecursionError):_fail("invalid_directory_header")
    if (not isinstance(header,dict) or set(header)!={"schema","files"}
        or header["schema"]!="lx.directory/v1" or not isinstance(header["files"],list)
        or not 1<=len(header["files"])<=FILES_MAX):
        _fail("invalid_directory_header")
    files={};pos=12+n
    for row in header["files"]:
        if not isinstance(row,dict) or set(row)!={"path","bytes"}:
            _fail("invalid_directory_entry")
        path=row["path"];size=row["bytes"]
        _file_path(path)
        if path in files or type(size) is not int or not 0<=size<=FILE_BYTES_MAX or size>len(raw)-pos:
            _fail("invalid_directory_entry")
        files[path]=raw[pos:pos+size];pos+=size
    if pos!=len(raw):_fail("directory_trailing_bytes")
    return _validate_tree(files)

def pack_files(files,format="zip"):
    """Encode an import tree deterministically. Never runs code or install hooks.

    Raw installer wheels should first pass the existing pinned-wheel preparation
    tool; this helper accepts only reviewed source/resource byte strings.
    """
    if not isinstance(files,dict):_fail("invalid_bundle_files")
    _validate_tree(files)
    if format=="directory":
        rows=[{"path":p,"bytes":len(data)} for p,data in sorted(files.items())]
        header=json.dumps({"schema":"lx.directory/v1","files":rows},
            separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
        if len(header)>HEADER_MAX:_fail("invalid_directory_header")
        raw=MAGIC+struct.pack(">I",len(header))+header+b"".join(files[row["path"]] for row in rows)
    elif format=="zip":
        output=io.BytesIO()
        with ZipFile(output,"w") as z:
            for path,data in sorted(files.items()):
                info=ZipInfo(path,date_time=(1980,1,1,0,0,0))
                info.create_system=3
                info.external_attr=(stat.S_IFREG|0o644)<<16
                z.writestr(info,data,compress_type=ZIP_STORED)
        raw=output.getvalue()
    else:_fail("invalid_bundle_format")
    if len(raw)>BUNDLE_BYTES_MAX:_fail("bundle_bytes_limit")
    return raw

def prepare_bundles(dependencies,project,get_blob):
    """Resolve fixed content IDs to bounded trees. No filesystem or code execution."""
    if not isinstance(dependencies,list) or len(dependencies)+(project is not None)>BUNDLES_MAX:
        _fail("invalid_native_dependencies")
    requests=[("dependency",i,s) for i,s in enumerate(dependencies)]
    if project is not None:requests.append(("project",0,project))
    bundles=[];packed=expanded=count=0;seen=set()
    for kind,index,spec in requests:
        if (not isinstance(spec,dict) or set(spec)!={"dataset_id","sha256","format"}
            or not isinstance(spec["dataset_id"],str) or HASH.fullmatch(spec["dataset_id"]) is None
            or spec["sha256"]!=spec["dataset_id"] or spec["format"] not in ("zip","directory")):
            _fail("invalid_native_bundle")
        if spec["dataset_id"] in seen:_fail("duplicate_native_bundle")
        seen.add(spec["dataset_id"])
        raw=get_blob(spec["dataset_id"])
        if not isinstance(raw,bytes) or not 1<=len(raw)<=BUNDLE_BYTES_MAX:
            _fail("bundle_bytes_limit")
        packed+=len(raw)
        if packed>BUNDLE_BYTES_MAX:_fail("combined_bundle_bytes_limit")
        if hashlib.sha256(raw).hexdigest()!=spec["sha256"]:_fail("bundle_digest_mismatch")
        files=_zip_files(raw) if spec["format"]=="zip" else _directory_files(raw)
        n=sum(map(len,files.values()));expanded+=n;count+=len(files)
        if expanded>BUNDLE_BYTES_MAX or count>FILES_MAX:_fail("combined_bundle_expanded_limit")
        bundles.append({"kind":kind,"mount":"/project" if kind=="project" else "/deps/bundle-"+str(index),
            "dataset_id":spec["dataset_id"],"sha256":spec["sha256"],"format":spec["format"],
            "bytes":len(raw),"expanded_bytes":n,"file_count":len(files),"files":files})
    return bundles

def bundle_manifest(bundles):
    result={}
    for bundle in bundles:
        row={k:bundle[k] for k in ("dataset_id","sha256","format","mount","bytes","expanded_bytes","file_count")}
        if bundle["kind"]=="project":result["project"]=row
        else:result.setdefault("dependencies",[]).append(row)
    return result

class Tree:
    """Read-only tree of byte strings; all paths are provider-relative."""
    def __init__(self,files,api):
        self.api=api
        self.files={"/"+p:data for p,data in files.items()}
        self.dirs={"/"}
        for path in self.files:
            parts=path[1:].split("/")
            self.dirs.update("/"+"/".join(parts[:i]) for i in range(1,len(parts)))
    def _missing(self,path):
        parts=path.strip("/").split("/")
        return self.api.Errno.ENOTDIR if any("/"+"/".join(parts[:i]) in self.files
            for i in range(1,len(parts))) else self.api.Errno.ENOENT
    def stat(self,path):
        if path in self.dirs:return self.api.Stat("dir",mtime_ns=SYNTHETIC_MTIME_NS)
        if path in self.files:return self.api.Stat("file",len(self.files[path]),mtime_ns=SYNTHETIC_MTIME_NS)
        return self._missing(path)
    def list(self,path):
        if path in self.files:return self.api.Errno.ENOTDIR
        if path not in self.dirs:return self._missing(path)
        prefix=path.rstrip("/")+"/"
        rows={}
        for child in self.dirs|self.files.keys():
            if child.startswith(prefix):
                rest=child[len(prefix):]
                if rest and "/" not in rest:rows[rest]="dir" if child in self.dirs else "file"
        return sorted(rows.items())
    def read(self,path):
        if path in self.dirs:return self.api.Errno.EISDIR
        return self.files[path] if path in self.files else self._missing(path)

class Scratch(Tree):
    """Fresh provider storage. Runner staging has a separate memory_bytes cap.

    The quota counts resident file bytes after write-back, not open descriptors'
    staged buffers. A refusal stays sticky even if the guest catches the error.
    """
    def __init__(self,limit,api):
        if type(limit) is not int or not 1<=limit<=SCRATCH_MAX:_fail("invalid_scratch_bytes")
        super().__init__({},api)
        self.limit=limit
        self.limit_exceeded=False
        self.used=0
        self.peak_bytes=0
    def _parent(self,path):
        if not isinstance(path,str) or not path.startswith("/") or not _path(path[1:]):
            return self.api.Errno.EINVAL
        parent=path.rsplit("/",1)[0] or "/"
        if parent in self.files:return self.api.Errno.ENOTDIR
        if parent not in self.dirs:return self._missing(parent)
        return None
    def _quota(self,size=0,node=False):
        if size>self.limit or node and len(self.files)+len(self.dirs)>=SCRATCH_NODES_MAX:
            self.limit_exceeded=True
            return self.api.Errno.ENOSPC
        return None
    def write(self,path,data):
        if path in self.dirs:return self.api.Errno.EISDIR
        error=self._parent(path)
        if error is not None:return error
        if not isinstance(data,bytes):return self.api.Errno.EINVAL
        size=self.used-len(self.files.get(path,b""))+len(data)
        error=self._quota(size,path not in self.files)
        if error is not None:return error
        self.files[path]=data;self.used=size;self.peak_bytes=max(self.peak_bytes,size)
        return None
    def mkdir(self,path):
        if path in self.dirs or path in self.files:return self.api.Errno.EEXIST
        error=self._parent(path)
        if error is not None:return error
        error=self._quota(self.used,True)
        if error is not None:return error
        self.dirs.add(path)
        return None
    def remove(self,path):
        if path in self.dirs:return self.api.Errno.EISDIR
        if path not in self.files:return self._missing(path)
        self.used-=len(self.files.pop(path))
        return None
    def rmdir(self,path):
        if path=="/":return self.api.Errno.EPERM
        if path in self.files:return self.api.Errno.ENOTDIR
        if path not in self.dirs:return self._missing(path)
        prefix=path+"/"
        if any(p.startswith(prefix) for p in self.dirs|self.files.keys()):return self.api.Errno.ENOTEMPTY
        self.dirs.remove(path)
        return None
    def rename(self,src,dst):
        if src=="/" or dst=="/":return self.api.Errno.EPERM
        if src not in self.files and src not in self.dirs:return self._missing(src)
        if src==dst:return None
        error=self._parent(dst)
        if error is not None:return error
        directory=src in self.dirs
        if directory and dst.startswith(src+"/"):return self.api.Errno.EINVAL
        if directory and dst in self.files:return self.api.Errno.ENOTDIR
        if not directory and dst in self.dirs:return self.api.Errno.EISDIR
        if dst in self.dirs and any(p.startswith(dst+"/") for p in self.dirs|self.files.keys()):
            return self.api.Errno.ENOTEMPTY
        moving={p:dst+p[len(src):] for p in self.dirs|self.files.keys() if p==src or p.startswith(src+"/")}
        if any(not _path(p[1:]) for p in moving.values()):return self.api.Errno.ENAMETOOLONG
        # All checks precede the atomic update of this in-memory tree.
        overwritten=len(self.files.get(dst,b""))
        newfiles={p:b for p,b in self.files.items() if p not in moving and p!=dst}
        newfiles.update((moving[p],self.files[p]) for p in moving if p in self.files)
        newdirs={p for p in self.dirs if p not in moving and p!=dst}
        newdirs.update(moving[p] for p in moving if p in self.dirs)
        self.files=newfiles;self.dirs=newdirs;self.used-=overwritten
        return None
