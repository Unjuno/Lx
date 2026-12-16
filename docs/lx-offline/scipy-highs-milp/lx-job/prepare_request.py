"""Render LX MCP arguments from local files without calling a service."""
import argparse
from base64 import b64encode
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re

p=Path(__file__).with_name("job.py")
spec=importlib.util.spec_from_file_location("lx_highs_job",p)
api=importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def main():
    q=argparse.ArgumentParser(description=__doc__)
    sub=q.add_subparsers(dest="action",required=True)
    for name in ("upload","submit"):
        a=sub.add_parser(name)
        a.add_argument("problem",type=Path)
        if name=="submit":
            a.add_argument("--dataset-id",required=True,help="dataset_id returned by runner_dataset_put")
            a.add_argument("--request-id",required=True)
    a=sub.add_parser("receipt")
    a.add_argument("--request-id",required=True)
    a=sub.add_parser("result")
    a.add_argument("--job-id",required=True)
    a=q.parse_args()
    if hasattr(a,"request_id"):
        api.guard(re.fullmatch(r"[A-Za-z0-9_-]{1,80}",a.request_id), "invalid_request_id")
    if a.action in ("upload","submit"):
        with a.problem.open("rb") as f:
            raw=f.read(api.MAX_BYTES+1)
        api.load_model(raw)
        digest=sha256(raw).hexdigest()
        if a.action=="upload":
            method="runner_dataset_put"
            args={"base64":b64encode(raw).decode("ascii"),"expected_sha256":digest}
        else:
            api.guard(digest==a.dataset_id,"dataset_identity_mismatch")
            code=p.read_bytes()
            api.guard(0<len(code)<=16384 and b"\x00" not in code,"job_code_size")
            method="runner_dataset_run"
            args={"request_id":a.request_id,"code":code.decode("utf-8"),"dataset_id":digest,
                  "offset":0,"length":len(raw)}
    elif a.action=="receipt":
        method="runner_request_receipt"
        args={"request_id":a.request_id}
    else:
        api.guard(re.fullmatch(r"[A-Za-z0-9_-]{1,100}",a.job_id),"invalid_job_id")
        method="runner_result"
        args={"job_id":a.job_id}
    print(json.dumps({"tool":method,"arguments":args},sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
