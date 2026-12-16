"""Select a fixed LX QuTiP adapter; the supplied model is data, never code."""
import json

FORMATS={"lx-qutip-model-v1": "dynamics", "lx-qutip-bipartite-v1":"bipartite"}

def select(raw):
    if not 0<len(raw)<=8192:
        raise ValueError("input_byte_limit")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:
                raise ValueError("duplicate_key")
            d[k]=v
        return d
    try:
        model=json.loads(raw,object_pairs_hook=unique)
        if type(model) is not dict or type(model.get("format")) is not str:
            raise ValueError
        return FORMATS[model["format"]]
    except (UnicodeError,ValueError,KeyError,RecursionError):
        raise ValueError("invalid_model_format") from None

def dispatch(adapters,path="/work/model.json"):
    try:
        with open(path,"rb") as file:
            mode=select(file.read(8193))
    except (OSError,ValueError) as err:
        print(json.dumps({"format":"lx-qutip-profile-error-v1","error":str(err) if isinstance(err,ValueError)
                          else "model_unreadable"},separators=(",",":")))
        raise SystemExit(2) from None
    adapters[mode]["entry"](path)
