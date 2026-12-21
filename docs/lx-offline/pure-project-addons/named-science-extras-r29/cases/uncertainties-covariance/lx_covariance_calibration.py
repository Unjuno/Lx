"""Synthetic sensor calibration with a shared offset and exact covariance numerators."""
from hashlib import sha256
import json
import os

import uncertainties
from uncertainties import covariance_matrix, ufloat

NAME="covariance-summary"
INPUT_BYTES=127
INPUT_SHA="4fc1b23e5c11e965c353911abc6bdf9ba0928c9c446c8dfec41d33ba1408e472"
EXPECTED_SCHEMA="lx.uncertainties.shared-sensor/v1"
OUTPUT_SCHEMA="lx.uncertainties.shared-sensor-result/v1"
OUTPUT_CAP=1024
VERSION="3.2.3"


def exact_numerator(value, denominator):
    q=value*denominator
    n=int(q)
    if q!=n:
        raise ValueError("covariance is not exactly representable in the agreed units")
    return n


def calculate(raw):
    if len(raw)!=INPUT_BYTES or sha256(raw).hexdigest()!=INPUT_SHA:
        raise ValueError("fixed calibration input")
    if uncertainties.__version__!=VERSION:
        raise ValueError("fixed calibration library")
    record=json.loads(raw)
    if record["schema"]!=EXPECTED_SCHEMA or record["unit"]!="mV" or record["denominator"]!=8:
        raise ValueError("fixed calibration schema")
    scale=record["denominator"]
    make=lambda p:ufloat(p[0]/scale,p[1]/scale)
    shared=make(record["shared_offset"])
    a=make(record["raw"]["a"])+shared
    b=make(record["raw"]["b"])+shared
    observations=(a,b,a-b,(a+b)/2)
    cov=covariance_matrix(observations)
    order=["a","b","difference","mean"]
    num=[[exact_numerator(v,scale*scale) for v in row] for row in cov]
    doc={"schema":OUTPUT_SCHEMA,"version":uncertainties.__version__,"input_sha256":INPUT_SHA,
         "unit":record["unit"],"nominal":{"denominator":scale,"order":order,
         "numerators":[exact_numerator(x.nominal_value,scale) for x in observations]},
         "covariance":{"denominator":scale*scale,"numerators":num},
         "difference_variance_if_independent_numerator":num[0][0]+num[1][1]}
    return (json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")


def run_named(input_path,fd_config):
    fds=json.loads(fd_config)
    if type(fds) is not dict or set(fds)!={NAME} or type(fds[NAME]) is not int or fds[NAME]<3:
        raise ValueError("fixed covariance output stream")
    with open(input_path,"rb") as file:
        result=calculate(file.read(INPUT_BYTES+1))
    if not 0<len(result)<=OUTPUT_CAP:
        raise ValueError("fixed covariance output limit")
    sent=0
    while sent<len(result):
        n=os.write(fds[NAME],result[sent:])
        if not 0<n<=len(result)-sent:
            raise OSError("short covariance output")
        sent+=n


if __name__=="__main__":
    run_named("/work/input-calibration.bin",os.environ["L1_OUTPUT_FDS"])
