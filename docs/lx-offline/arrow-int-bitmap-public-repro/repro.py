#!/usr/bin/env python3
"""Two independent public-only Arrow roles; pinned V6 actor/guard reused unchanged."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import types

REPO = Path(__file__).resolve().parents[3]
BASE = REPO / "docs/lx-offline/arrow-float16-public-repro/repro.py"
BASE_BLOB = "76d558b1f5d85a8abccda009a203c9b10d82d0fb"
ROOT_NAME = "lx-arrow-float16-public-repro-v6"
PARENT_PREFIX = "lx-arrow-int-bitmap-public-repro-v1-"

def component(s):
    return str(len(s)) + s

def arrow_internal_name(name):
    return "_ZN" + component("arrow") + component("internal") + component(name) + "E"

# Public Arrow 20.0.0 tag source spelling, not a prior execution or result.
# The nontrivial class return is lowered through an implicit return pointer.
# wasm32 pointer/bool -> i32; LLVM wasm32 int64_t -> i64.
# This expectation is checked against the actual physical function type;
# the real compiler and exact byte identity remain unmeasured here.
ROLES = {
    "int-util": {
        "path": "cpp/src/arrow/util/int_util.cc",
        "source_blob": "b45f679531940a67e0d0f5a8195bd01acde5c454",
        "symbol": arrow_internal_name("IntegersCanFit") +
                  "RKNS_" + component("Scalar") + "ERKNS_" + component("DataType") + "E",
        "wire": [[0x7f, 0x7f, 0x7f], []],
        "definition": rb"\bStatus\s+IntegersCanFit\s*\(\s*const\s+Scalar\s*&\s*scalar\s*,\s*const\s+DataType\s*&\s*target_type\s*\)\s*\{",
        "other_overload": rb"\bStatus\s+IntegersCanFit\s*\(\s*const\s+ArraySpan\s*&\s*values\s*,\s*const\s+DataType\s*&\s*target_type\s*\)\s*\{",
    },
    "bitmap-builders": {
        "path": "cpp/src/arrow/util/bitmap_builders.cc",
        "source_blob": "000dda718d0da4fc0a30d31f3564f6ca309d6a28",
        "symbol": arrow_internal_name("BitmapAllButOne") +
                  "PNS_" + component("MemoryPool") + "Exxb",
        "wire": [[0x7f, 0x7f, 0x7e, 0x7e, 0x7f], []],
        "definition": rb"\bResult\s*<\s*std::shared_ptr\s*<\s*Buffer\s*>\s*>\s+BitmapAllButOne\s*\(\s*MemoryPool\s*\*\s*pool\s*,\s*int64_t\s+length\s*,\s*int64_t\s+straggler_pos\s*,\s*bool\s+value\s*\)\s*\{",
    },
}

class AdapterHold(Exception):
    """Only a fixed allowlisted adapter reason is emitted."""

REASONS = frozenset(("base-blob","base-regular-file","adapter-cli","role-root",
                     "public-leaf-blob","public-leaf-signature","synthetic-role-test"))

def need(test, code):
    if not test:
        raise AdapterHold(code if code in REASONS else "adapter-cli")

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def load_base():
    # Exact public Git blob; no private code, no generated rewrite of base source.
    need(BASE.is_file() and not BASE.is_symlink() and BASE.stat().st_size <= 128*1024,
         "base-regular-file")
    with BASE.open("rb") as stream:
        data = stream.read(128*1024 + 1)
    need(len(data)<=128*1024 and git_blob(data)==BASE_BLOB, "base-blob")
    mod = types.ModuleType("lx_exact_public_v6")
    mod.__file__ = str(BASE)
    exec(compile(data, str(BASE), "exec"), mod.__dict__)
    return mod

def choose_role(base, role):
    spec = ROLES[role]
    # Only these three declarative globals change. All V6 actor, monitor,
    # acquisition, compiler/depfile validation, proof and isolation code remains exact.
    base.ROLE = spec["path"]
    base.SYMBOL = spec["symbol"]
    base.WIRE = [list(x) for x in spec["wire"]]
    return spec

def source_signature(data, spec):
    return (len(re.findall(spec["definition"], data)) == 1 and
            ("other_overload" not in spec or
             len(re.findall(spec["other_overload"], data)) == 1))

def verify_public_leaf(base, root, spec):
    source, _, _ = base.paths(root)
    data = base.read_small(source, base.MAX_METADATA)
    need(git_blob(data) == spec["source_blob"], "public-leaf-blob")
    need(source_signature(data, spec), "public-leaf-signature")
    # Still inside the prepare process, after both pinned downloads and
    # inherited no-network policy; recheck the unchanged public resource gate.
    base.guard(root, True)
    print(json.dumps({"stage":"public-leaf-definition",
                      "publicRole":spec["path"],
                      "exactPublicTagSourceBlob":True,
                      "uniqueSelectedDefinition":True,
                      "otherOverloadDistinct":("other_overload" in spec),
                      "expectedWireNotYetMeasured":True,
                      "nativeStarts":0}, sort_keys=True))

def validate_root(role, stage, root):
    # Distinct parent for each role, preserving V6's exact controlled basename.
    # No attempt may share a root with the Float16 run or the other role.
    need(root.is_absolute() and root == Path(os.path.normpath(str(root))) and
         root.name == ROOT_NAME and root.parent.name == PARENT_PREFIX+role and
         root.parent.is_dir() and not root.parent.is_symlink() and
         root.parent.resolve(strict=True)==root.parent and not root.is_symlink(),
         "role-root")
    if stage == "prepare":
        need(not root.exists(), "role-root")
    else:
        need(root.is_dir() and root.resolve(strict=True)==root, "role-root")

def type_bytes(base, wire):
    params, results = wire
    return b"\x60" + base.u(len(params)) + bytes(params) + base.u(len(results)) + bytes(results)

def role_fixture(base, wires, symbols, bodies):
    # Fabricated relocatable Wasm. No native source or compiler output.
    u, nm, section = base.u, base.nm, base.section
    need(len(wires)==len(bodies), "synthetic-role-test")
    types = u(len(wires)) + b"".join(type_bytes(base,w) for w in wires)
    decls = u(len(wires)) + b"".join(u(i) for i in range(len(wires)))
    code = u(len(bodies)) + b"".join(u(len(b))+b for b in bodies)
    sym = u(len(symbols)) + b"".join(
        b"\x00"+u(flags)+u(index)+nm(name) for flags,index,name in symbols)
    return (b"\0asm\1\0\0\0" + section(1,types) + section(3,decls) +
            section(10,code) + section(0,nm("linking")+b"\x02\x08"+u(len(sym))+sym))

def role_selftest(base, role):
    spec = choose_role(base, role)
    v = base.public_module(base.PARSER)
    wire = spec["wire"]; n = spec["symbol"]
    body = b"\x00\x0b"  # valid void body with zero local declarations
    bad_wire = [list(wire[0]), list(wire[1])]
    bad_wire[0][0] = 0x7e if bad_wire[0][0] != 0x7e else 0x7f
    def one(flags=0, w=wire, b=body, name=n):
        return role_fixture(base,[w],[(flags,0,name)],[b])
    def duplicate(f1,f2,w2=wire,b2=body):
        return role_fixture(base,[wire,w2],[(f1,0,n),(f2,1,n)],[body,b2])
    positives=[one(), one(4), duplicate(0,2)]
    for b in positives:
        g=base.typed(b,v)
        need(g["wire"]==wire and g["symbol"]==n and g["flags"] in (0,4) and
             g["sameNameDefinedNonlocalCandidates"]==1 and g["bodyBytes"]==len(body),
             "synthetic-role-test")
    negatives=[
        one(1), one(2), one(w=bad_wire), one(w=[list(wire[0]),[0x7f]], b=b"\x00\x41\x00\x0b"),
        one(w=[list(wire[0][1:]),[]]), one(b=b""), one(b=b"\x00\x00"),
        one(name="unrelated"), one()[:-1], duplicate(0,0), duplicate(0,1),
        duplicate(1,0), duplicate(0,0,bad_wire), duplicate(0,0,wire,b""),
    ]
    rejected=0
    for b in negatives:
        try:
            base.typed(b,v)
        except (base.Hold,v.Hold,ValueError,UnicodeError,KeyError):
            rejected+=1
        else:
            raise AdapterHold("synthetic-role-test")
    need(rejected==len(negatives), "synthetic-role-test")
    need(not source_signature(b"not a matching definition",spec),"synthetic-role-test")
    synthetic=Path("/public-fixture")/(PARENT_PREFIX+role)/ROOT_NAME
    src,sdk,compiler=base.paths(synthetic)
    expected_source=synthetic/"src"/base.ROOTS[0]/spec["path"]
    expected_obj=synthetic/"out"/"float16.o"; expected_dep=synthetic/"out"/"float16.d"
    need(src==expected_source,"synthetic-role-test")
    public_driver=base.command(synthetic)
    _,recipe=base.public_inputs()
    expected_driver=[str(compiler),"--driver-mode=g++","--target=wasm32-wasip1",
                     "--sysroot="+str(sdk/"share/wasi-sysroot"),*recipe.FLAGS_BEFORE_INCLUDE,
                     "-I"+str(synthetic/"src"/base.ROOTS[0]/"cpp/src"),"--no-default-config",
                     "-resource-dir",str(sdk/"lib/clang/23"),*recipe.FLAGS_AFTER_RESOURCE,
                     "-o",str(expected_obj),"-c",str(expected_source),"-MD","-MF",
                     str(expected_dep),"-MT",str(expected_obj)]
    need(public_driver==expected_driver,"synthetic-role-test")
    cc=[str(compiler),"-cc1","-triple","wasm32-unknown-wasip1","-emit-obj",
        "-o",str(expected_obj),"-dependency-file",str(expected_dep),
        "-MT",str(expected_obj),str(expected_source)]
    need(base.validate_cc1(synthetic,cc)==cc,"synthetic-role-test")
    other=next(x["path"] for k,x in ROLES.items() if k!=role)
    for bad in (cc[:-1]+[str(synthetic/"src"/base.ROOTS[0]/other)],
                cc[:-1]+["@unexpected",str(expected_source)]):
        try:
            base.validate_cc1(synthetic,bad)
        except base.Hold:
            pass
        else:
            raise AdapterHold("synthetic-role-test")
    print(json.dumps({"stage":"source-only-role-selftest","publicRole":spec["path"],
                      "syntheticPositive":len(positives),"syntheticNegative":rejected,
                      "publicStockDriverRecipeRejoin":True,"syntheticCC1RoleRejection":2,
                      "publicV6Unmodified":True,"actualCompilerStarts":0,
                      "actualNetworkRequests":0,"actualGuestStarts":0},sort_keys=True))

def main():
    base = None
    role = None
    stage = None
    try:
        need(len(sys.argv) in (3,4),"adapter-cli")
        role, stage = sys.argv[1:3]
        need(role in ROLES and stage in ("selftest","prepare","probe","compile","prove"),
             "adapter-cli")
        need((stage=="selftest" and len(sys.argv)==3) or
             (stage!="selftest" and len(sys.argv)==4),"adapter-cli")
        base = load_base()
        if stage=="selftest":
            # Unmodified V6 Float16 synthetic/guard suite, then distinct new role fixtures.
            base.selftest()
            role_selftest(base,role)
            return 0
        root=Path(sys.argv[3])
        validate_root(role,stage,root)
        spec=choose_role(base,role)
        # V6 owns the stage, with its exact marker, direct PIDFD release,
        # resource/exit/telemetry, network/process policy, and output caps.
        # Its internal float16.o/.d names are legacy opaque scratch names only.
        sys.argv=[str(BASE),stage,str(root)]
        print(json.dumps({"stage":"selected-public-role","publicRole":spec["path"],
                          "selectedOperation":stage},sort_keys=True),flush=True)
        base.main()
        if stage=="prepare":
            verify_public_leaf(base,root,spec)
        return 0
    except AdapterHold as e:
        code=e.args[0] if len(e.args)==1 and e.args[0] in REASONS else "adapter-cli"
        print(json.dumps({"status":"HOLD","code":code,
                          "role":role if role in ROLES else None,
                          "stage":stage if stage in ("selftest","prepare","probe","compile","prove") else None},
                         sort_keys=True))
        return 2
    except Exception as e:
        if base is not None:
            code=base.safe_hold_code(e) if isinstance(e,base.Hold) else "unexpected-bounded-stage-failure"
            base.failure_notice(code,e)
        else:
            print(json.dumps({"status":"HOLD","code":"base-blob"},sort_keys=True))
        return 2

if __name__=="__main__":
    sys.exit(main())
