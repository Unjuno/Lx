#!/usr/bin/env python3
"""Pure-only diagnosis of the exact published V6 public selftest. No build."""
import ast, errno, hashlib, json, os, platform, re, stat, sys, types
from pathlib import Path

REPO=Path(__file__).resolve().parents[3]
PUBLIC_PINS={
  ".github/workflows/lx-duckdb130-whole-public-archive.yml": [
    1524,
    "99953461fcfabc4403d9c3914f53dad2c3849cc7b70651f0f49a828f39c46056",
    "d78f3005c9bb4b8aade58b1e348d16ea8e74835d"
  ],
  "docs/lx-offline/duckdb130-whole-public-archive/README.md": [
    10941,
    "7eefa06c8b73bcfb6929e53301b416c528a987c2d2f7cf70f44803827554024a",
    "8bc82e3aa4413725f85590121d5df95473d6a99f"
  ],
  "docs/lx-offline/duckdb130-whole-public-archive/link_root.c": [
    655,
    "ad5c49bbbb95a6c6799fe7c459c8f3a49144574be0925737c2b0ec04449cfd89",
    "502791fa8688ed5834c69af6ff6ad95cc6b098b0"
  ],
  "docs/lx-offline/duckdb130-whole-public-archive/repro.py": [
    72370,
    "d4e29fc7c72abb986980d7d18a6964f95970a11865dddc38a545d40e44a82b5c",
    "ecff01a2c1a7aabfe631f3066cd30e66d97d4f44"
  ],
  "docs/lx-offline/duckdb130-whole-public-archive/monitor-v5.py": [
    72561,
    "8e6a05bed95bf7794663f74c0bcc0ebc2f7902001e7fdbb1bb67b2425ec76ad3",
    "1a7670714f225012a354732921e0fff455878a30"
  ],
  "docs/lx-offline/duckdb130-whole-public-archive/owned-inventory-v5.py": [
    23769,
    "4471a608402677cdb01e119292cfd56d6e8271b752a8640f67dce98c2c599cd7",
    "365b287fa517e829107497eb1cb6681e59b2304d"
  ]
}
WRAPPER="docs/lx-offline/duckdb130-whole-public-archive/repro.py"
DESCRIPTOR="docs/lx-offline/duckdb130-whole-public-archive/owned-inventory-v5.py"
MONITOR="docs/lx-offline/duckdb130-whole-public-archive/monitor-v5.py"
ROLES={WRAPPER:"wrapper",DESCRIPTOR:"descriptor",MONITOR:"monitor"}
# Exact pinned public selftest source ranges; finer origin is a public line integer.
PHASES={
 "wrapper":((935,939,"wrapper-locks-monitor"),(940,961,"wrapper-roster-role"),
 (962,970,"wrapper-archive-parser"),(971,982,"wrapper-wasm-parser"),
 (983,1004,"wrapper-cc1"),(1005,1024,"wrapper-strict-link"),
 (1025,1032,"wrapper-descriptor-tests"),(1033,1064,"wrapper-close-callback"),
 (1065,1084,"wrapper-global-aggregate"),(1085,1099,"wrapper-reservation-dep"),
 (1100,1112,"wrapper-native-profile"),(1113,1124,"wrapper-stderr-pattern"),
 (1125,1155,"wrapper-release-diagnostic"),(1156,1164,"wrapper-fixed-reducer"),
 (1165,1207,"wrapper-supervisor"),(1208,1212,"wrapper-result")),
 "descriptor":((253,274,"descriptor-setup"),(275,294,"descriptor-rename-alias"),
 (295,312,"descriptor-first-out-list"),(313,329,"descriptor-category-union"),
 (330,346,"descriptor-second-out-list"),(347,358,"descriptor-final-deadline"),
 (359,368,"descriptor-unknown-disappearance"),(369,373,"descriptor-fixed-change"),
 (374,382,"descriptor-ghost-size"),(383,394,"descriptor-repeat-instability"),
 (395,398,"descriptor-root-replacement"),(399,402,"descriptor-symlink"),
 (403,406,"descriptor-directory"),(407,410,"descriptor-directory-identity"),
 (411,412,"descriptor-short-deadline"),(413,415,"descriptor-file-cap"),
 (416,428,"descriptor-global-immutable")),
 "monitor":((1299,1357,"monitor-prior-source-tests"),(1358,1384,"monitor-exit-identity-diagnostics"),
 (1385,1392,"monitor-result"))}
DIAG_CODES=frozenset(("source-pin","source-shape","test-selection","trace-bound","result-shape"))
class DiagnosticHold(Exception):pass
def need(ok,code):
    if not ok:raise DiagnosticHold(code if code in DIAG_CODES else "source-shape")
def stamp(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read_public(rel,pin):
    p=REPO/rel
    need(p.resolve(strict=True)==p and p.is_file() and not p.is_symlink(),"source-pin")
    st=p.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size==pin[0] and 0<st.st_size<=256*1024,"source-pin")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        need(stamp(os.fstat(fd))==stamp(st),"source-pin")
        with os.fdopen(fd,"rb",closefd=False) as f:b=f.read(pin[0]+1)
        need(stamp(os.fstat(fd))==stamp(st)==stamp(p.lstat()) and len(b)==pin[0],"source-pin")
    finally:os.close(fd)
    need(hashlib.sha256(b).hexdigest()==pin[1] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==pin[2],"source-pin")
    return b
def environment_record():
    u=os.uname()
    m=re.match(r"^([0-9]{1,3})\.([0-9]{1,3})(?:\.([0-9]{1,3}))?",u.release)
    k=[int(x) if x is not None else 0 for x in m.groups()] if m else None
    try:o=platform.freedesktop_os_release()
    except Exception:o={}
    family=o.get("ID")
    v=o.get("VERSION_ID","")
    ver=[int(n) for n in v.split(".")] if re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,4}){0,2}",v) else None
    return {"pythonVersion":list(sys.version_info[:3]),"systemCode":"linux" if u.sysname=="Linux" else "other",
      "architectureCode":u.machine if u.machine in ("x86_64","aarch64") else "other",
      "kernelNumericVersion":k,"distributionCode":family if family in ("ubuntu","debian") else "other",
      "distributionNumericVersion":ver}
def phase_for(role,line):
    if role in PHASES and type(line) is int:
        for lo,hi,tag in PHASES[role]:
            if lo<=line<=hi:return tag
    return "unclassified-public-source"
def trace_record(tb,source_paths,limits):
    phase="unclassified-public-source";phase_role=phase_line=leaf_role=leaf_line=None
    n=0
    while tb is not None:
        n+=1
        if n>64:return {"phaseCode":"trace-bound","phaseSource":None,"phasePublicLine":None,"leafSource":None,"leafPublicLine":None}
        fr=tb.tb_frame;role=source_paths.get(fr.f_code.co_filename);line=tb.tb_lineno
        if role in limits and type(line) is int and 1<=line<=limits[role]:
            leaf_role,leaf_line=role,line
            if fr.f_code.co_name=="selftest":
                phase,phase_role,phase_line=phase_for(role,line),role,line
        tb=tb.tb_next
    return {"phaseCode":phase,"phaseSource":phase_role,"phasePublicLine":phase_line,
            "leafSource":leaf_role,"leafPublicLine":leaf_line}
def exception_record(e,wrapper):
    b=wrapper.__dict__ if wrapper is not None else {}
    inv=b.get("INVENTORY_MODULE");mon=b.get("LAST_BASE")
    code=None;kind="other-exception"
    for typ,label,allowed in ((DiagnosticHold,"diagnostic-hold",DIAG_CODES),
            (b.get("Hold"),"wrapper-hold",b.get("CODES",())),
            (getattr(inv,"InventoryHold",None),"inventory-hold",getattr(inv,"CODES",())),
            (getattr(mon,"Hold",None),"monitor-hold",getattr(mon,"SAFE_HOLD_CODES",()))):
        if typ is not None and type(e) is typ:
            kind=label
            if len(e.args)==1 and type(e.args[0]) is str and e.args[0] in allowed:code=e.args[0]
            break
    else:
        classes=((FileNotFoundError,"file-not-found"),(PermissionError,"permission"),
          (NotADirectoryError,"not-a-directory"),(IsADirectoryError,"is-a-directory"),
          (ProcessLookupError,"process-lookup"),(TimeoutError,"timeout"),(OSError,"os-error"),
          (AssertionError,"assertion"),(RuntimeError,"runtime"),(TypeError,"type"),
          (ValueError,"value"),(UnicodeDecodeError,"unicode-decode"),(UnicodeEncodeError,"unicode-encode"),
          (KeyError,"key"),(IndexError,"index"),(AttributeError,"attribute"),
          (ImportError,"import"),(ModuleNotFoundError,"module-not-found"),(NameError,"name"),
          (StopIteration,"stop-iteration"),(MemoryError,"memory"),(SystemExit,"system-exit"))
        kind=next((tag for typ,tag in classes if type(e) is typ),"other-exception")
    eno=getattr(e,"errno",None) if isinstance(e,OSError) else None
    allowed_errno={1,2,5,9,11,12,13,17,20,21,22,23,24,28,30,32,36,39,40,75,95,110,116,122}
    return {"classCode":kind,"fixedHoldCode":code,"errnoCode":eno if type(eno) is int and eno in allowed_errno else None}
def run_exact():
    phase="source-pin";wrapper=None;source_paths={};limits={}
    old_main=sys.modules.get("__main__");old_argv=sys.argv[:]
    try:
        sources={p:read_public(p,pin) for p,pin in PUBLIC_PINS.items()}
        for p,role in ROLES.items():
            source_paths[str(REPO/p)]=role;limits[role]=len(sources[p].splitlines())
        for role,ranges in PHASES.items():
            need(all(1<=lo<=hi<=limits[role] for lo,hi,_ in ranges),"source-shape")
        phase="source-shape"
        tree=ast.parse(sources[WRAPPER],filename=str(REPO/WRAPPER))
        last=tree.body[-1]
        expected=ast.parse('if __name__=="__main__":\n pass').body[0]
        need(isinstance(last,ast.If) and ast.dump(last.test,include_attributes=False)==ast.dump(expected.test,include_attributes=False)
             and not last.orelse,"source-shape")
        # All pinned production statements and functions remain exact. Omit
        # only the module-entry if so exceptions can escape its generic H.
        tree.body.pop()
        wrapper=types.ModuleType("__main__");wrapper.__file__=str(REPO/WRAPPER)
        sys.modules["__main__"]=wrapper;sys.argv=[str(REPO/WRAPPER),"selftest"]
        phase="wrapper-load"
        exec(compile(tree,str(REPO/WRAPPER),"exec"),wrapper.__dict__)
        need(callable(wrapper.__dict__.get("selftest")),"test-selection")
        phase="wrapper-selftest"
        wrapper.selftest()
        print(json.dumps({"stage":"public-pure-diagnostic-complete","status":"GO","exactV6SixPublicPins":True,
          "exactMainNamespace":True,"actualCompilerStarts":0,"actualDownloads":0,"actualArchiveStarts":0,
          "actualLinks":0,"actualGuestStarts":0,"environment":environment_record()},sort_keys=True),flush=True)
        return 0
    except (Exception,SystemExit) as e:
        trace=trace_record(e.__traceback__,source_paths,limits)
        if trace["phaseCode"]=="unclassified-public-source":trace["phaseCode"]=phase
        print(json.dumps({"stage":"public-pure-diagnostic-HOLD","status":"HOLD","environment":environment_record(),
            **trace,**exception_record(e,wrapper),"actualCompilerStarts":0,"actualDownloads":0,
            "actualArchiveStarts":0,"actualLinks":0,"actualGuestStarts":0},sort_keys=True),flush=True)
        return 2
    finally:
        sys.argv=old_argv
        if old_main is not None:sys.modules["__main__"]=old_main
        else:sys.modules.pop("__main__",None)
def classifier_selftest():
    # Fixed synthetic exception/line witnesses; no arbitrary exception text.
    n=0
    def ok(x):
        nonlocal n
        need(x,"result-shape");n+=1
    for r,l,p in (("descriptor",300,"descriptor-first-out-list"),("descriptor",320,"descriptor-category-union"),
        ("descriptor",340,"descriptor-second-out-list"),("descriptor",355,"descriptor-final-deadline"),
        ("wrapper",1055,"wrapper-close-callback"),("wrapper",1202,"wrapper-supervisor")):
        ok(phase_for(r,l)==p)
    ok(phase_for("unselected",12)=="unclassified-public-source")
    ok(exception_record(FileNotFoundError(2,"private synthetic path"),None)==
      {"classCode":"file-not-found","fixedHoldCode":None,"errnoCode":2})
    ok(exception_record(DiagnosticHold("source-pin"),None)["fixedHoldCode"]=="source-pin")
    ok(exception_record(DiagnosticHold("raw sentinel"),None)["fixedHoldCode"] is None)
    ok(exception_record(ValueError("raw sentinel"),None)["classCode"]=="value")
    fake_code=types.SimpleNamespace(co_filename="/synthetic-only",co_name="selftest")
    fake=types.SimpleNamespace(tb_frame=types.SimpleNamespace(f_code=fake_code),tb_lineno=300,tb_next=None)
    rec=trace_record(fake,{"/synthetic-only":"descriptor"},{"descriptor":428})
    ok(rec["phaseCode"]=="descriptor-first-out-list" and rec["phasePublicLine"]==300 and "synthetic" not in json.dumps(rec))
    ok(trace_record(fake,{},{"descriptor":428})["phasePublicLine"] is None)
    print(json.dumps({"stage":"public-pure-diagnostic-classifier-synthetic","passed":n,"actualActors":0},sort_keys=True))
    return 0
if __name__=="__main__":
    try:
        if sys.argv[1:]==["classifier-selftest"]:rc=classifier_selftest()
        elif len(sys.argv)!=1:rc=2
        else:rc=run_exact()
    except BaseException:
        try:print('{"stage":"public-pure-diagnostic-HOLD","status":"HOLD","phaseCode":"diagnostic-reporting","classCode":"unclassified"}',flush=True)
        finally:os._exit(2)
    sys.exit(rc)
