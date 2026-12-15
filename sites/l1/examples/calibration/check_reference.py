"""Independent host oracle for the fixed two-stage lab record."""
from hashlib import sha256
from fractions import Fraction
import json
import math
from pathlib import Path
import sys

REFERENCE = {"data_sha":"7dd850835b61380de500f761ce4f8dc58df1743a6b2f75b1b397e44199228234","heldout_sha":"606069d795b50a51920b4b8195944b702d20610f9eacb0c2c103c510179b8997","t95":2.228138851986274,"beta":[0.9992142857142855,0.9262142857142852],"details":[[1.25,2.17,2.156982142857142,0.00039626428571428623,0.12797619047619044,[2.141114978997733,2.1728493067165506],[2.1098752256470235,2.2040890600672602],True],[2.75,3.547,3.54630357142857,0.00039626428571428623,0.08511904761904761,[3.5333631596744706,3.559243983182669],[3.5001002272155666,3.592506915641573],True],[4.5,5.38,5.167178571428569,0.00039626428571428623,0.19761904761904764,[5.147461195414585,5.186895947442554],[5.1186392092883795,5.215717933568759],False]]}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def near(a, b):
    return type(a) in (int,float) and math.isfinite(a) and abs(a-b) <= 5.01e-10


def check(record):
    base = record["fit"]
    report = record["report"]
    require(record["fit_starts"] == record["prediction_starts"] == 1
            and record["distinct_processes"] is True
            and record["bad_refs_refused_before_start"] == 4, "new process or unintended replay")
    require(record["fit_mounts"] == ["/work/input-measurements.bin"] and
            record["prediction_mounts"] == ["/work/input-moments.bin","/work/input-fit.bin","/work/input-blind.bin"],
            "fit data available to prediction")
    require(record["measurements_sha256"]==base["measurements_sha256"]==REFERENCE["data_sha"],
            "measurement identity mismatch")
    require(report["blind_sha256"]==record["blind_sha256"]==REFERENCE["heldout_sha"],
            "held-out identity mismatch")
    refs={x["name"]:x for x in record["first_outputs"]}
    require(set(refs)=={"moments","fit"} and refs["moments"]["length"]==88 and refs["fit"]["length"]==305,
            "first output dimensions")
    require(report["moments_sha256"]==base["moments_sha256"]==refs["moments"]["sha256"]
            and report["fit_sha256"]==refs["fit"]["sha256"], "lineage mismatch")
    require(near(float(Fraction(base["intercept_mv"]))/1000,REFERENCE["beta"][0]) and
            near(float(Fraction(base["gain_mv_per_mkpa"])),REFERENCE["beta"][1]),"bad coefficients")
    require(len(report["rows"])==len(REFERENCE["details"])==3,"row count")
    for row, (pressure, actual, predicted, residual_var, leverage, mean, pred, inside) in zip(
            report["rows"],REFERENCE["details"],strict=True):
        require(near(row["pressure_kpa"],pressure) and near(row["observed_v"],actual)
                and near(row["fitted_v"],predicted),"point predictions")
        require(len(row["mean95_v"])==len(row["prediction95_v"])==2,"interval dimensions")
        require(all(near(a,b) for a,b in zip(row["mean95_v"],mean,strict=True))
                and all(near(a,b) for a,b in zip(row["prediction95_v"],pred,strict=True))
                and row["inside_prediction95"] is inside,"interval or coverage result")
        require(pred[1]-pred[0]>mean[1]-mean[0],"inappropriate uncertainty widths")
        require(near(float(Fraction(base["rss_mv2"]))/base["df"]/1e6,residual_var),
                "residual variance")
    require(report["rows"][2]["observed_v"]>report["rows"][2]["prediction95_v"][1],
            "held-out range violation not detected")
    report_bytes=(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    require(len(report_bytes)==record["final_output"]["length"]==808
            and sha256(report_bytes).hexdigest()==record["final_output"]["sha256"],
            "final report hash mismatch")


if __name__=="__main__":
    check(json.load(sys.stdin))
    print("PASS: independent calibration, 95% intervals, output identity and one-process-per-stage proof")
