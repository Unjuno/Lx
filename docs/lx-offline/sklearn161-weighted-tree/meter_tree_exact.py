"""Re-pin prior binary-meter code to the exact tree-only compact and accepted control.

Only input/stats/constants change. The fuel opcodes, WASI signature resolver,
code traversal, instrumentation, and output audit are the original method.
"""
import argparse
from pathlib import Path
from hashlib import sha256
import json
ORIGINAL="77b91ff9abfe2daa7ea0ac46e8cd86d854a5ad70c26e1f0406ff7f351415d59d"
RAW="3efe69a0e92caf8c1ee2f1bdfa77780227bae7b405e8dc6de878573740211140"
BASELINE="5d2b525eb6ec60ec7263447df6faa4b29b3d5e954d9b11d55a59bb0bfffa4122"
READER="0c8421b6f17eeab30cf9a7ade4e62d1678167da72463741a49043665a23c6886"
TERMINAL="ea76015b65adbb70fdd2bac107a050969ed03f32131cb4d2dd1d344b9944eb85"
def main():
    ap=argparse.ArgumentParser()
    for k in ("original","classical","forest","wabt","reader","out"):
        ap.add_argument(k,type=Path)
    ap.add_argument("--approved-meter",action="store_true")
    a=ap.parse_args()
    if a.out.exists():
        raise ValueError("one attempt; destination already present")
    if sha256((a.forest/"link-result.json").read_bytes()).hexdigest()!=TERMINAL:
        raise ValueError("wrong compact terminal")
    code=a.original.read_bytes()
    if sha256(code).hexdigest()!=ORIGINAL:
        raise ValueError("wrong prior binary meter source")
    replacements=[
        (b"5f2b988e595418567a77dd3e7db6149ec169ab3c8120a948432155e14196f520",RAW.encode(),1),
        (b"6f271516cf21d1d66272a33d55459a90ca5d7e9171998e721731bde907c915eb",BASELINE.encode(),1),
        (b"35099",b"34978",4),(b"35809",b"35074",1),(b"35808",b"35073",2),(b"74023",b"73634",1),
        (b'and stamp["shap_kernel"] and stamp["guest_count"] == 0',b'and not stamp["shap_kernel"] and stamp["guest_count"] == 0',1),
    ]
    for before,after,count in replacements:
        if code.count(before)!=count:
            raise ValueError("wrong exact meter revision")
        code=code.replace(before,after)
    ns={"__file__":str(a.original.resolve()),"__name__":"__not_main__"}
    exec(compile(code,str(a.original),"exec"),ns)
    ns["main"](argparse.Namespace(classical=a.classical,forest=a.forest,wabt=a.wabt,reader=a.reader,
                                out=a.out,build=a.approved_meter))
if __name__=="__main__":
    main()
