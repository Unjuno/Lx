"""Normalize a bounded CSS3 palette with the unmodified webcolors API."""
import hashlib
import json
import sys
import zipfile

LIMIT=4096
VERSION="24.8.0"
SCHEMA="lx.css3-palette/v1"


def unique(items):
    out={}
    for key,value in items:
        if key in out:
            raise ValueError("duplicate color key")
        out[key]=value
    return out


def not_constant(_):
    raise ValueError("non-finite JSON")


def decode(raw):
    if not 0<len(raw)<=LIMIT:
        raise ValueError("palette input byte limit")
    doc=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=not_constant)
    if type(doc) is not dict or set(doc)!={"colors"}:
        raise ValueError("expected colors field")
    data=doc["colors"]
    if type(data) is not list or not 1<=len(data)<=24:
        raise ValueError("expected 1–24 colors")
    out=[]
    for row in data:
        if type(row) is not dict or len(row)!=1:
            raise ValueError("each color requires exactly one format")
        [(kind,value)]=row.items()
        if kind in ("name","hex"):
            if type(value) is not str or not 1<=len(value.encode())<=48:
                raise ValueError("expected bounded CSS color string")
        elif kind=="rgb":
            if type(value) is not list or len(value)!=3 or any(type(v) is not int or not 0<=v<=255 for v in value):
                raise ValueError("expected three RGB integers from 0 through 255")
        else:
            raise ValueError("use name, hex, or rgb")
        out.append((kind,value))
    return out


def compute(raw):
    import webcolors as colors
    if colors.__version__!=VERSION:
        raise ValueError("incorrect webcolors release")
    result=[]
    for kind,value in decode(raw):
        try:
            if kind=="name":
                hex_value=colors.name_to_hex(value,spec=colors.CSS3)
            elif kind=="hex":
                hex_value=colors.normalize_hex(value)
            else:
                hex_value=colors.rgb_to_hex(tuple(value))
        except ValueError:
            if kind=="rgb":
                raise
            result.append({"kind":kind,"error":"unknown_css3_name" if kind=="name" else "invalid_css_hex"})
            continue
        try:
            canonical=colors.hex_to_name(hex_value,spec=colors.CSS3)
        except ValueError:
            canonical=None
        result.append({"kind":kind,"hex":hex_value,"rgb":list(colors.hex_to_rgb(hex_value)),
                       "css3_name":canonical})
    return {"schema":SCHEMA,"version":colors.__version__,"spec":"css3","platform":sys.platform,
            "input_sha256":hashlib.sha256(raw).hexdigest(),"results":result}


def run():
    with zipfile.ZipFile("/work/project.zip") as z, z.open("input.json") as f:
        raw=f.read(LIMIT+1)
    out=json.dumps(compute(raw),sort_keys=True,separators=(",",":"))
    if len(out.encode())+1>=4000:
        raise ValueError("result would exceed LX stdout")
    print(out)


if __name__=="__main__":
    run()
