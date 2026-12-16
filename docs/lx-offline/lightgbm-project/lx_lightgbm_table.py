"""Reviewed, fixed project entry. It reads no external code or data."""
from zipfile import ZipFile
import base64
import math
import struct
import sys
import zlib

import lx_lightgbm as lgb
from tabular import SCHEMA, MAX_DATA, MAX_MODEL, MAX_OUTPUT, check_model, encode, hash_of, need, read_request


def read_member(z, name, cap):
    info = z.getinfo(name)
    need(0 < info.file_size <= cap, "project member exceeds size bound")
    with z.open(info) as source:
        ans = source.read(cap+1)
    need(len(ans) == info.file_size, "project member byte mismatch")
    return ans


def main():
    need(len(sys.argv)==1 and sys.platform=="wasi" and lgb.__spec__.origin=="built-in","LX WASI profile required")
    with ZipFile("/work/project.zip") as project:
        data=read_member(project,"workload.json",MAX_DATA)
        action,jobs=read_request(data)
        expected={"workload.json","tabular.py","lx_lightgbm_table.py"}
        if action=="predict":
            expected.update("model_"+q["id"]+".txt" for q in jobs)
        need(len(project.namelist())==len(expected) and set(project.namelist())==expected,"unexpected project inventory")
        answer=[]
        for j in jobs:
            row=dict(id=j["id"],objective=j["objective"])
            if action=="fit":
                booster=lgb.train(j["train"],j["labels"],objective=j["objective"],**j["options"])
                raw=lgb.model_to_string(booster).encode("ascii")
                check_model(raw,j["objective"],len(j["features"]))
                row["model_z85"]=base64.b85encode(zlib.compress(raw,9)).decode("ascii")
                row["model_bytes"]=len(raw)
            else:
                raw=read_member(project,"model_"+j["id"]+".txt",MAX_MODEL)
                text=check_model(raw,j["objective"],len(j["features"]),j["source"]["model_sha256"])
                booster=lgb.model_from_string(text)
                row["source"]=j["source"]
            scores=lgb.predict(booster,j["predict"])
            leaves=lgb.predict(booster,j["predict"],pred_leaf=True)
            trees=lgb.num_trees(booster)
            need(len(scores)==len(leaves)==len(j["predict"]) and 1<=trees<=8
                 and all(len(k)==trees for k in leaves) and all(math.isfinite(k) for k in scores),"invalid native result")
            row.update(predictions=scores,score_sha256=hash_of(b"".join(struct.pack(">d",p) for p in scores)),
                       leaf_sha256=hash_of(bytes(i for k in leaves for i in k)),model_sha256=hash_of(raw),trees=trees)
            answer.append(row)
    payload=encode(dict(schema=SCHEMA,action=action,input_sha256=hash_of(data),jobs=answer))
    need(len(payload)<MAX_OUTPUT,"result exceeds bounded response; use fewer rows or smaller trees")
    print(payload.decode("ascii"))


if __name__ == "__main__":
    main()
