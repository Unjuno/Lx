"""Prepare and independently verify a pinned SciPy 1.18.1 tf2ss test sidecar."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo

COMMIT = "e4e854eaa8f18d807cd3496028e257e36caa93cc"
LIMIT = 256*1024
STDOUT_LIMIT = 2048
PROFILE_SHA = "fd0ce24143f86bac3dc04bfa1a66b4e160e727ede36ff31a6a67cf9c9aa92267"
LOCK = {
    "LICENSE.txt": (1531,"1032aece8a8109d67f238de6865d8b08e750a8c0"),
    "scipy/signal/_arraytools.py": (8294,"87ce75d8d892a64021da7abc5d149556c22cf983"),
    "scipy/signal/_filter_design.py": (204945,"88710c15393ef7b1409862b6a0fc0d57e42afeff"),
    "scipy/signal/_lti_conversion.py": (19651,"22074ba4b47a822f00301a2114aaec3a94bce7b8"),
    "scipy/signal/_polyutils.py": (8310,"28bad89ab4e406d46d736a6f727528e40683fc30"),
}
FILTER = "scipy/signal/_filter_design.py"
LICENSE = "LX-notices/SciPy-tf2ss-LICENSE.txt"
FFT_TOP = b"from scipy import special, optimize, fft as sp_fft\n"
NO_FFT_TOP = b"from scipy import special, optimize\n"
FFT_BRANCH = b'            if (xp.isdtype(b.dtype, "real floating") and\n'
FFT_DEFERRED = b"            from scipy import fft as sp_fft\n\n" + FFT_BRANCH
DELTA = len(NO_FFT_TOP) + len(FFT_DEFERRED) - len(FFT_TOP) - len(FFT_BRANCH)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def replace_once(data, old, new):
    require(data.count(old)==1, "fixed FFT import relocation anchor mismatch")
    return data.replace(old,new,1)


def defer_fft(raw):
    return replace_once(replace_once(raw,FFT_TOP,NO_FFT_TOP),FFT_BRANCH,FFT_DEFERRED)


def restore_fft(patched):
    return replace_once(replace_once(patched,FFT_DEFERRED,FFT_BRANCH),NO_FFT_TOP,FFT_TOP)


def pin(name, raw):
    size, blob=LOCK[name]
    require(len(raw)==size and sha1(f"blob {size}\0".encode()+raw).hexdigest()==blob,
            "changed upstream source: "+name)


def read_file(p, cap):
    require(p.is_file() and not p.is_symlink(), "not an admitted regular file: "+p.name)
    with p.open("rb") as f:
        raw=f.read(cap+1)
    require(0 < len(raw) <= cap, "invalid admitted file size: "+p.name)
    return raw


def archive_name(name):
    return LICENSE if name=="LICENSE.txt" else name


def inspect(raw):
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT, "sidecar outside fixed size cap")
    try:
        with ZipFile(BytesIO(raw)) as z:
            names=[archive_name(n) for n in LOCK]
            require(sorted(z.namelist())==sorted(names), "unexpected sidecar member inventory")
            for name,(size,_) in LOCK.items():
                member=z.getinfo(archive_name(name))
                require(member.compress_type==ZIP_STORED
                        and member.file_size==size+(DELTA if name==FILTER else 0),
                        "unexpected sidecar member size or codec")
                content=z.read(member)
                original=restore_fft(content) if name==FILTER else content
                pin(name,original)
                if name==FILTER:
                    require(defer_fft(original)==content, "unexpected numerical-source edit")
    except (BadZipFile,RuntimeError) as exc:
        raise ValueError("invalid sidecar ZIP") from exc
    require(len(raw)==243459 and sha256(raw).hexdigest()==PROFILE_SHA,
            "the sidecar transport bytes are not canonical")
    return {"scope":"source-only-sidecar","scipy":"1.18.1","upstream_commit":COMMIT,
            "source_and_license_members":len(LOCK),"bytes":len(raw),
            "sha256":sha256(raw).hexdigest(),"native_modules_supplied":0}


def build(root):
    root=root.resolve()
    out=BytesIO()
    with ZipFile(out,"w") as output:
        for name,(size,_) in sorted(LOCK.items(),key=lambda p:archive_name(p[0])):
            path=root/name
            require(path.resolve().is_relative_to(root), "source outside fixed checkout")
            content=read_file(path,size)
            pin(name,content)
            if name==FILTER:
                content=defer_fft(content)
            if name.endswith(".py"):
                compile(content,name,"exec")
            i=ZipInfo(archive_name(name))
            i.create_system=3
            i.external_attr=0o100444<<16
            output.writestr(i,content,compress_type=ZIP_STORED)
    raw=out.getvalue()
    inspect(raw)
    return raw


def unique(pairs):
    obj={}
    for k,v in pairs:
        require(k not in obj,"duplicate observation key")
        obj[k]=v
    return obj


def nonfinite(_):
    raise ValueError("nonfinite observation")


def verify(raw):
    require(type(raw) is bytes and 0 < len(raw) <= STDOUT_LIMIT and raw.endswith(b"\n"),
            "invalid stdout size")
    try:
        data=json.loads(raw.decode("ascii"),object_pairs_hook=unique,parse_float=Decimal,
                        parse_constant=nonfinite)
    except (UnicodeError,RecursionError) as exc:
        raise ValueError("invalid bounded observation") from exc
    require(type(data) is dict and data.keys()=={
        "schema","platform","scipy","numpy","scope","signal_windows_preserved","baseline_tf2ss_missing",
        "origin","origin_path","normalize_calls","rows"
    } and (data["schema"],data["platform"],data["scipy"],data["numpy"],data["scope"])==(
        "lx.control-tf2ss-sidecar/v1","wasi","1.18.1","2.5.4","v59-sidecar-export"
    ) and data["signal_windows_preserved"] is True and data["baseline_tf2ss_missing"] is True
        and data["origin"]=="scipy.signal._lti_conversion"
        and data["origin_path"]=="/work/project.zip/scipy/signal/_lti_conversion.py"
        and type(data["normalize_calls"]) is int and data["normalize_calls"]==2,
        "not the scoped upstream v59 observation")
    rows=data["rows"]
    require(type(rows) is dict and rows.keys()=={"original","changed"},"wrong coefficient fixtures")
    expected={"original":(-1,1,1,0),"changed":(-2,1,Fraction(-2,3),0)}
    metrics={}
    for name, reference in expected.items():
        sample=rows[name]
        require(type(sample) is list and len(sample)==4,"wrong state-space matrix shape")
        require(all(type(v) in (int,Decimal) and Decimal(v).is_finite()
                    and abs(v)<=10 and abs(Decimal(v).as_tuple().exponent)<=100 for v in sample),
                "invalid numerical value")
        error=max(abs(Fraction(observed)-want) for observed,want in zip(sample,reference,strict=True))
        require(error <= Fraction(1,10**12),"tf2ss numerical mismatch: "+name)
        with localcontext() as c:
            c.prec=40
            metrics[name]=str(Decimal(error.numerator)/error.denominator)
    return {"scope":"public-v59-plus-authentic-tf2ss-sidecar","tf2ss_samples_verified":True,
            "max_abs_errors":metrics,"stdout_sha256":sha256(raw).hexdigest(),
            "fitpack_dierckx_tested":False,"control_case_passed":False,
            "sites_calls":0,"legacy_scientific_cases_added":0}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    prepare=sub.add_parser("build")
    prepare.add_argument("upstream",type=Path)
    prepare.add_argument("out",type=Path)
    sub.add_parser("inspect").add_argument("profile",type=Path)
    sub.add_parser("verify")
    a=parser.parse_args()
    try:
        if a.cmd=="build":
            raw=build(a.upstream)
            with a.out.open("xb") as f:
                f.write(raw)
            report=inspect(raw)
        elif a.cmd=="inspect":
            report=inspect(read_file(a.profile,LIMIT))
        else:
            report=verify(sys.stdin.buffer.read(STDOUT_LIMIT+1))
    except (ValueError,OSError) as exc:
        parser.exit(1,"tf2ss sidecar rejected: "+str(exc)+"\n")
    print(json.dumps(report,sort_keys=True,separators=(",",":")))
