"""Check the saved synthetic reference result with only the Python standard library."""
import argparse
import hashlib
import json
import pathlib
import sys


def require(test,why):
    if not test:
        raise ValueError(why)


def unique(items):
    value={}
    for k,v in items:
        require(k not in value,"duplicate JSON key")
        value[k]=v
    return value


def unpack(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)


def check(fixture,record,expected,require_wasi):
    keys={"merged","added","changed","unassigned","explicit_empty"}
    envelope={"schema","platform","version","input_sha256","interpolate"}
    require(type(expected) is dict and set(expected)==keys and type(record) is dict
            and set(record)==keys|envelope,"invalid reference records")
    ref=hashlib.sha256(fixture).hexdigest()
    require((record["schema"],record["version"],record["input_sha256"])==
            ("lx.dotenv-experiment-overlay/v1","1.2.2",ref),"unexpected implementation or input")
    require(record["interpolate"] is False,"interpolation enabled")
    require(not require_wasi or record["platform"]=="wasi","not the saved WASI result")
    require(canonical({k:record[k] for k in keys})==canonical(expected),"unexpected synthetic merge")
    return {"merged":len(record["merged"]),"added":len(record["added"]),"changed":len(record["changed"]),
            "blank_overlay":len(record["explicit_empty"]["overlay"]),
            "unassigned_overlay":len(record["unassigned"]["overlay"]),"input_sha256":ref}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture",type=pathlib.Path)
    p.add_argument("expected",type=pathlib.Path)
    p.add_argument("--require-wasi",action="store_true")
    a=p.parse_args()
    try:
        raw=sys.stdin.buffer.read(4000)
        require(0<len(raw)<4000 and raw.endswith(b"\n"),"invalid stdout")
        print(canonical(check(a.fixture.read_bytes(),unpack(raw),unpack(a.expected.read_bytes()),a.require_wasi)))
    except (OSError,ValueError,TypeError,KeyError) as e:
        print(f"unexpected saved overlay: {e}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(4000)
        require(0<len(raw)<4000 and raw.endswith(b"\n"),"invalid saved stdout")
        print(canonical(check(b'{"base":"MODE=offline\\nRUN_LABEL=\\"baseline #1\\"\\nKEEP=left\\nCLEAR=seed\\nBLANK=\\nUNSET_BASE\\nEXPR=\\"${MODE}\\"\\n","overlay":"MODE=\\"reference run\\"\\nCLEAR=\\nKEEP\\nUNSET_OVERLAY\\nNEW_LABEL=\\"revised #2\\"\\nEMPTY_QUOTES=\\"\\"\\n"}\n',unpack(raw),{'merged': {'BLANK': '', 'CLEAR': '', 'EMPTY_QUOTES': '', 'EXPR': '${MODE}', 'KEEP': 'left', 'MODE': 'reference run', 'NEW_LABEL': 'revised #2', 'RUN_LABEL': 'baseline #1'}, 'added': ['EMPTY_QUOTES', 'NEW_LABEL'], 'changed': ['CLEAR', 'MODE'], 'unassigned': {'base': ['UNSET_BASE'], 'overlay': ['KEEP', 'UNSET_OVERLAY']}, 'explicit_empty': {'base': ['BLANK'], 'overlay': ['CLEAR', 'EMPTY_QUOTES']}},True)))
    except (OSError,ValueError,TypeError,KeyError) as e:
        print(e,file=sys.stderr)
        sys.exit(2)
