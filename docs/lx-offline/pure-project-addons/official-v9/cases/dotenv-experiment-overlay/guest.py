"""Compare two provided, synthetic dotenv streams without using a process environment."""
import hashlib
import io
import json
import re
import sys
import zipfile

SCHEMA="lx.dotenv-experiment-overlay/v1"
VERSION="1.2.2"
CAP=4096


def unique(items):
    result={}
    for key,value in items:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key]=value
    return result


def decode(raw):
    if not 0<len(raw)<=CAP:
        raise ValueError("input byte cap")
    result=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    if type(result) is not dict or set(result)!={"base","overlay"}:
        raise ValueError("provide only base and overlay synthetic strings")
    if any(type(value) is not str or "\x00" in value or len(value.encode("utf-8"))>2048
           for value in result.values()):
        raise ValueError("invalid synthetic setting stream")
    return result


def compute(raw):
    from dotenv import dotenv_values
    from dotenv.version import __version__

    if __version__!=VERSION:
        raise ValueError("incorrect python-dotenv release")
    doc=decode(raw)
    layers={}
    for name,text in doc.items():
        # Explicit text stream and disabled interpolation: never discover a file,
        # query ambient values for expansion, or install process variables.
        parsed=dotenv_values(stream=io.StringIO(text),interpolate=False)
        if len(parsed)>32 or any(re.fullmatch(r"[A-Z_][A-Z0-9_]{0,63}",key) is None or
                (value is not None and len(value.encode("utf-8"))>240)
                for key,value in parsed.items()):
            raise ValueError("invalid bounded experiment settings")
        layers[name]=parsed
    base={k:v for k,v in layers["base"].items() if v is not None}
    over={k:v for k,v in layers["overlay"].items() if v is not None}
    return {"schema":SCHEMA,"platform":sys.platform,"version":__version__,
            "input_sha256":hashlib.sha256(raw).hexdigest(),"interpolate":False,
            "merged":base|over,"added":sorted(k for k in over if k not in base),
            "changed":sorted(k for k in over if k in base and base[k]!=over[k]),
            "unassigned":{n:sorted(k for k,v in layer.items() if v is None) for n,layer in layers.items()},
            "explicit_empty":{n:sorted(k for k,v in layer.items() if v=="") for n,layer in layers.items()}}


def run():
    with zipfile.ZipFile("/work/project.zip") as bundle, bundle.open("input.json") as stream:
        raw=stream.read(CAP+1)
    result=json.dumps(compute(raw),sort_keys=True,separators=(",",":"))
    if len(result.encode())+1>=4000:
        raise ValueError("output does not fit LX stdout")
    print(result)


if __name__=="__main__":
    run()
