"""Prepare continuation from a certified start result; verify the pair without a guest."""
import argparse
import json
from pathlib import Path
import runpy
import sys

root=Path(__file__).resolve().parent
shared=runpy.run_path(str(root/"project_tool.py"))["scope"]
sys.path.insert(0,str(root))
from workload import read_workload
from verify_workload import analytic

def recover(directory,accepted,result):
    bundle=(directory/"project.zip").read_bytes()
    profile=json.loads((directory/"manifest.json").read_bytes())
    terminal=json.loads(result.read_bytes())
    certificate=shared["certify"](bundle,profile,json.loads(accepted.read_bytes()),terminal)
    from zipfile import ZipFile
    from io import BytesIO
    data=ZipFile(BytesIO(bundle)).read("workload.json")
    row=json.loads(terminal["result"]["stdout"])["cases"][0]
    return data,row,certificate

def continuation(data,row,times):
    c=read_workload(data)[0]
    if c["mode"]!="start" or row["mode"]!="start":
        raise ValueError("expected certified first segment")
    next_input={"schema":1,"mode":"continue","model":c["model"],"checkpoint":row["checkpoint"],
                "checkpoint_sha256":row["checkpoint_sha256"],"times":times}
    encoded=shared["encode"](next_input)
    read_workload(encoded)
    return encoded

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("next","verify-pair"))
    for key in ("first_directory","accepted","terminal","continuation_or_directory"):
        p.add_argument(key,type=Path)
    p.add_argument("remaining",nargs="+")
    a=p.parse_args()
    data,row,first=recover(a.first_directory,a.accepted,a.terminal)
    if a.mode=="next":
        payload=continuation(data,row,[float(x) for x in a.remaining])
        with a.continuation_or_directory.open("xb") as f:f.write(payload)
        print(row["checkpoint_sha256"])
        return
    if len(a.remaining)!=2:raise ValueError("expected second accepted and terminal")
    second_data,second,second_certificate=recover(a.continuation_or_directory,*map(Path,a.remaining))
    if second_data!=continuation(data,row,second["times"]) or first["job_id"]==second_certificate["job_id"]:
        raise ValueError("continuation is not tied to the first authenticated result")
    import mpmath as mp
    original=read_workload(data)[0]
    with mp.workdps(60):
        err=max(abs(mp.mpf(str(x))-y) for t,z in zip(second["times"],second["trajectory"])
                for x,y in zip(z,analytic(original["model"],original["initial"],t)))
        if err>=mp.mpf("2e-6"):raise ValueError("continuation differs from uninterrupted closed form")
        print(json.dumps(dict(first_job=first["job_id"],second_job=second_certificate["job_id"],
                              checkpoint=row["checkpoint_sha256"],uninterrupted_analytic_abs_error=mp.nstr(err,16))))

if __name__=="__main__":main()
