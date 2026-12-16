"""Add untouched QuTiP mesolve to the verified offline LX sesolve runtime."""
from copy import copy
from hashlib import sha1,sha256
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

WASM="4e94f643108ba34ce178f537d92e162ce48127c73aeeed778060d236cffd33d8"
ZIP="93becd92517c11ed97008928a6914ed9d8a3b963bd211e82923edc7e9d524590"
PRIOR="3aca5270d14898976768c606cbfeccc8f1a9f9bd8ed413069ae5178d508bf27e"
DRIVEN="5396e5b7f15139972131a2c37ce39448fb59c8f85e46786e75b7cc44c815e163"
MESOLVE="ad24b095e6f7139b026a4d7c7df8bb42d7dc5a14"
SESOLVE="50e9f1f39ca49e7ec499d996234a95a8a5072c87"
SUPER="706c2826b72aaf7a837d9359cd8abe8075471d04"
SOURCE="qutip/solver/mesolve.py"
INIT="qutip/solver/__init__.py"
INSERT=b"from .mesolve import *\n"
NEAR=b"from .sesolve import *\n"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def blob(data):
    return sha1(f"blob {len(data)}\0".encode()+data).hexdigest()


def derive(base,source,driven,out):
    native=base/"python315-metered.wasm"
    package=base/"python315.zip"
    require(sha(native)==WASM and sha(package)==ZIP,"verified native runtime changed")
    require(sha(base/"guest-terminal.json")==PRIOR and sha(driven)==DRIVEN,"reference receipts changed")
    for f,status in ((base/"guest-terminal.json","public_qobj_and_legacy_sesolve_pass"),
                     (driven,"time_dependent_public_qutip_pass")):
        old=json.loads(f.read_bytes())
        require(old["status"]==status and old["stop_observed"] and old["guest_calls"]==1,
                "earlier computation not reconciled")
    upstream=source.read_bytes()
    require(len(upstream)==10659 and blob(upstream)==MESOLVE,"unmodified upstream mesolve differs")
    out.mkdir(mode=0o700)
    shutil.copyfile(native,out/"python315-metered.wasm")
    require(sha(out/"python315-metered.wasm")==WASM,"native copy differs")
    with ZipFile(package) as old:
        init=old.read(INIT)
        require(init.count(NEAR)==1 and INSERT not in init and SOURCE not in old.namelist(),
                "unexpected module boundary")
        require(blob(old.read("qutip/solver/sesolve.py"))==SESOLVE
                and blob(old.read("qutip/core/superoperator.py"))==SUPER,
                "previous verified source changed")
        change=init.replace(NEAR,NEAR+INSERT)
        with ZipFile(out/"python315.zip","x") as z:
            for item in old.infolist():
                z.writestr(copy(item),change if item.filename==INIT else old.read(item.filename))
            added=ZipInfo(SOURCE, (1980,1,1,0,0,0))
            added.create_system=3
            added.external_attr=0o100444 << 16
            z.writestr(added,upstream,compress_type=ZIP_DEFLATED)
        with ZipFile(out/"python315.zip") as z:
            require(z.namelist()==old.namelist()+[SOURCE],"unexpected archive members")
            require([n for n in old.namelist() if old.read(n)!=z.read(n)]==[INIT],
                    "nonadditive archive modification")
            require(blob(z.read(SOURCE))==MESOLVE,"mesolve source changed")
    record={"status":"mesolve_archive_prepared","source_git_blob":MESOLVE,
            "unchanged_sesolve_git_blob":SESOLVE,"unchanged_superoperator_git_blob":SUPER,
            "wasm_sha256":WASM,"previous_zip_sha256":ZIP,"zip_sha256":sha(out/"python315.zip"),
            "previous_legacy_terminal":PRIOR,"previous_driven_terminal":DRIVEN,
            "added_member":SOURCE,"changed_member":INIT,"built_or_linked":False,
            "memory_max_mib":96,"imports":42,"fuel_cap":650000000,"guest_executed":False}
    with (out/"mesolve-overlay-preflight.json").open("x") as f:
        json.dump(record,f,sort_keys=True,indent=2);f.write("\n")
    print(json.dumps(record,sort_keys=True))


if __name__=="__main__":
    _,base,source,driven,out=sys.argv
    derive(*(Path(n).resolve() for n in (base,source,driven,out)))
