"""Pin original builder, stop immediately after its exact compact-only native link."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
PIN="4a6c4f7a70fc8ab2cbf3883bf8d51f1fe6432f4f36e390a8a14f3315b7fd6a3b"
LINE=b'        stamp["compact_sha256"] = digest(compact)\n'
STOP=b'''        stamp.update(compact_bytes=compact.stat().st_size,stage="compact_link_only",status="PASS",
                     metering_count=0,guest_count=0)
        return
'''
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("builder",type=Path)
    parser.add_argument("root",type=Path)
    parser.add_argument("source",type=Path)
    parser.add_argument("extra",type=Path)
    parser.add_argument("wabt",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("support",type=Path)
    parser.add_argument("--compact-link",action="store_true")
    p=parser.parse_args()
    if p.out.exists():
        raise ValueError("output already exists")
    raw=p.builder.read_bytes()
    if sha256(raw).hexdigest()!=PIN or raw.count(LINE)!=1:
        raise ValueError("unexpected upstream builder")
    amended=raw.replace(LINE,LINE+STOP)
    env={"__name__":"__not_main__", "__file__":str(p.builder.resolve())}
    exec(compile(amended,str(p.builder),"exec"),env)
    def refuse_meter(*a,**kw):
        raise AssertionError("meter not authorized")
    env["instrument"]=refuse_meter
    env["main"](argparse.Namespace(root=p.root,source=p.source,forest=p.extra,wabt=p.wabt,
                  out=p.out,support=p.support,build=p.compact_link,shap_kernel=False))
if __name__=="__main__":
    main()
