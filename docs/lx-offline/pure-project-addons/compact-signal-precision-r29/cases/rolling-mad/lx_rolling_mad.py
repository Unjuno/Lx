"""Apply a five-point rolling median absolute deviation to a fixed synthetic series."""
from hashlib import sha256
import json
import os

import sortedcontainers
from sortedcontainers import SortedList

INPUT_BYTES=186
INPUT_SHA="bd7aa0e0e5c1dfcf2e622d9ccc8ee0446edbe588b3fd3c830d0d50dd21e64685"
VERSION="2.4.0"
OUT="mad-summary"
CAP=1024


def evaluate(raw):
    if len(raw)!=INPUT_BYTES or sha256(raw).hexdigest()!=INPUT_SHA:
        raise ValueError("fixed temperature input")
    if sortedcontainers.__version__!=VERSION:
        raise ValueError("unexpected sortedcontainers version")
    p=json.loads(raw)
    if (p["schema"]!="lx.sensor.rolling-mad/v1" or p["unit"]!="deci-celsius"
        or (p["window"],p["multiplier"],p["scale_floor"],p["spacing_seconds"])!=(5,3,1,60)):
        raise ValueError("fixed MAD contract")
    data=p["values"]
    if type(data) is not list or not 6<=len(data)<=48 or any(type(v) is not int or not -1000<=v<=2000 for v in data):
        raise ValueError("fixed temperature series")
    w=p["window"]
    state=SortedList(data[:w])
    rows=[]
    alerts=[]
    for i in range(w,len(data)):
        current=data[i]
        median=state[w//2]
        abs_deviations=SortedList(abs(v-median) for v in state)
        mad=abs_deviations[w//2]
        threshold=p["multiplier"]*max(mad,p["scale_floor"])
        flagged=abs(current-median)>threshold
        rows.append([i,current,median,mad,threshold,flagged])
        if flagged:
            alerts.append(i)
        state.remove(data[i-w])  # one oldest observation, including repeated values
        state.add(current)       # current observation enters only after its test
    answer={"schema":"lx.sensor.rolling-mad-result/v1","unit":p["unit"],"spacing_seconds":p["spacing_seconds"],
        "window":w,"warmup_count":w,"input_sha256":INPUT_SHA,"sortedcontainers":sortedcontainers.__version__,
        "column_order":["index","observed","median","mad","threshold","alert"],"alert_indices":alerts,"evaluations":rows}
    return (json.dumps(answer,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")


def run_named(input_path, descriptors):
    fds=json.loads(descriptors)
    if type(fds) is not dict or set(fds)!={OUT} or type(fds[OUT]) is not int or fds[OUT]<3:
        raise ValueError("fixed MAD output stream")
    with open(input_path,"rb") as f:
        out=evaluate(f.read(INPUT_BYTES+1))
    if not 0<len(out)<=CAP:
        raise ValueError("fixed MAD output cap")
    cursor=0
    while cursor<len(out):
        n=os.write(fds[OUT],out[cursor:])
        if not 0<n<=len(out)-cursor:
            raise OSError("short named output")
        cursor+=n


if __name__=="__main__":
    run_named("/work/input-temperature-series.bin",os.environ["L1_OUTPUT_FDS"])
