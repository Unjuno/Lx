"""Check the complete saved reference palette using stdlib only."""
import argparse
import hashlib
import json
import pathlib
import re
import sys


def require(ok,message):
    if not ok:
        raise ValueError(message)


def unique(items):
    ans={}
    for k,v in items:
        require(k not in ans,"duplicate JSON key")
        ans[k]=v
    return ans


def decode(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)


def encode(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)


def check(fixture,record,expected,require_wasi=True):
    require(type(record) is dict and set(record)=={"schema","version","spec","platform","input_sha256","results"},
            "unexpected palette result keys")
    require((record["schema"],record["version"],record["spec"],record["input_sha256"])==
            ("lx.css3-palette/v1","24.8.0","css3",hashlib.sha256(fixture).hexdigest()),"unexpected runtime or fixture")
    require(not require_wasi or record["platform"]=="wasi","not the saved WASI marker")
    require(encode(record["results"])==encode(expected),"unexpected CSS3 palette")
    recognized=0
    for supplied,observed in zip(decode(fixture)["colors"],record["results"],strict=True):
        [(kind,value)]=supplied.items()
        require(observed["kind"]==kind,"row order differs")
        if "error" in observed:
            require((kind=="name" and observed["error"]=="unknown_css3_name")
                    or (kind=="hex" and not re.fullmatch(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?",value)
                        and observed["error"]=="invalid_css_hex"),"invalid color classification")
            continue
        canonical=observed["hex"]
        require(re.fullmatch(r"#[0-9a-f]{6}",canonical),"invalid canonical hex")
        channels=[int(canonical[i:i+2],16) for i in (1,3,5)]
        require(channels==observed["rgb"],"mismatched hex channels")
        if kind=="rgb":
            require(value==channels,"RGB source changed")
        elif kind=="hex":
            expanded=value[1:].lower()
            if len(expanded)==3:
                expanded="".join(c*2 for c in expanded)
            require(canonical=="#"+expanded,"shorthand did not expand correctly")
        recognized+=1
    return {"recognized":recognized,"rejected":len(expected)-recognized,
            "input_sha256":hashlib.sha256(fixture).hexdigest()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture",type=pathlib.Path)
    p.add_argument("expected",type=pathlib.Path)
    p.add_argument("--require-wasi",action="store_true")
    a=p.parse_args()
    try:
        fixture=a.fixture.read_bytes()
        expected=decode(a.expected.read_bytes())["results"]
        raw=sys.stdin.buffer.read(4000)
        require(0<len(raw)<4000 and raw.endswith(b"\n"),"invalid saved stdout")
        print(encode(check(fixture,decode(raw),expected,a.require_wasi)))
    except (OSError,ValueError,TypeError,KeyError) as e:
        print(f"invalid palette: {e}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(4000)
        require(0<len(raw)<4000 and raw.endswith(b"\n"),"invalid saved stdout")
        print(encode(check(b'{"colors":[{"name":"ReD"},{"name":"GREY"},{"hex":"#F0a"},{"rgb":[0,128,128]},{"name":"rebeccapurple"},{"hex":"#0Q0"}]}\n',decode(raw),[{'kind': 'name', 'hex': '#ff0000', 'rgb': [255, 0, 0], 'css3_name': 'red'}, {'kind': 'name', 'hex': '#808080', 'rgb': [128, 128, 128], 'css3_name': 'gray'}, {'kind': 'hex', 'hex': '#ff00aa', 'rgb': [255, 0, 170], 'css3_name': None}, {'kind': 'rgb', 'hex': '#008080', 'rgb': [0, 128, 128], 'css3_name': 'teal'}, {'kind': 'name', 'error': 'unknown_css3_name'}, {'kind': 'hex', 'error': 'invalid_css_hex'}],True)))
    except (OSError,ValueError,TypeError,KeyError) as error:
        print(error,file=sys.stderr)
        sys.exit(2)
