"""Generate a fixture for existing dispatch/workflow_plan.py; offline only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

TRAIN_DIGEST="7dd850835b61380de500f761ce4f8dc58df1743a6b2f75b1b397e44199228234"
BLIND_DIGEST="606069d795b50a51920b4b8195944b702d20610f9eacb0c2c103c510179b8997"
FIT_SOURCE="08e3b8792ecc867553438a1385e0a51d3c299259de8328aee99103d1515b764c"
PREDICT_SOURCE="03a54793d2ab1ee25a46f04a39fb21d7e200c261dc5502788346989ef6f2c0cb"


def sha(data):
    return sha256(data).hexdigest()


def source_steps(code,data,blind,workflow_id,origin,build):
    if (len(data)!=137 or sha(data)!=TRAIN_DIGEST or len(blind)!=54 or sha(blind)!=BLIND_DIGEST):
        raise ValueError("fixture data identity")
    text=code.decode("utf8",errors="strict")
    first, second=text+"\nfit()\n",text+"\npredict()\n"
    if sha(first.encode())!=FIT_SOURCE or sha(second.encode())!=PREDICT_SOURCE:
        raise ValueError("fixture code identity")
    def ref(name,blob):
        identity=sha(blob)
        return {"name":name,"dataset_id":identity,"offset":0,"length":len(blob),"sha256":identity}
    return {"workflow_id":workflow_id,"origin":origin,"runtime_build":build,"steps":[
      {"id":"fit","code":first,"datasets":[ref("measurements",data)],
       "outputs":[{"name":"moments","max_bytes":88},{"name":"fit","max_bytes":512}]},
      {"id":"predict","code":second,"needs":["fit"],"datasets":[
          {"name":"moments","from_step":"fit","output":"moments"},
          {"name":"fit","from_step":"fit","output":"fit"},ref("blind",blind)],
       "outputs":[{"name":"validation","max_bytes":2048}]},
    ]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workflow-id",required=True)
    p.add_argument("--origin",required=True)
    p.add_argument("--build",required=True)
    args=p.parse_args()
    root=Path(__file__).resolve().parent
    result=source_steps((root/"calibration.py").read_bytes(),(root/"measurements.csv").read_bytes(),
                        (root/"blind.csv").read_bytes(),args.workflow_id,args.origin,args.build)
    print(json.dumps(result,sort_keys=False,separators=(",",":"),ensure_ascii=False))


if __name__=="__main__":
    main()
