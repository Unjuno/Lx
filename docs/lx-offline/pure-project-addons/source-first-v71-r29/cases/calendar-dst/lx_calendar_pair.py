"""Run the fixed fall recurrence in NY and UTC, using only the packaged timezone data."""
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
import zipfile

import dateutil
from dateutil.rrule import WEEKLY, rrule
from dateutil.tz import tzfile
import tzdata

PAYLOADS = {"America/New_York":"calendar-data/New_York.tzif.txt",
            "Etc/UTC":"calendar-data/UTC.tzif.txt"}

INPUT_BYTES = 92
INPUT_SHA = "1806400eda9f3284f3c0e5e46ac4a61f85548485dcbc86a2d0d3e25910391e94"
OUTPUT_NAME = "calendar-summary"
OUTPUT_CAP = 1024

def calculate(path, raw):
    if len(raw) != INPUT_BYTES or sha256(raw).hexdigest() != INPUT_SHA:
        raise ValueError("unexpected fixed calendar input")
    if dateutil.__version__ != "4.0.0" or tzdata.__version__ != "2026.6":
        raise ValueError("unexpected calendar package version")
    for package in (dateutil, tzdata):
        if not package.__file__.startswith(path+"/"):
            raise ValueError("package was not imported from the Project")
    with zipfile.ZipFile(path) as project:
        contract=json.loads(raw)
        if contract != {"schema":"lx.calendar-paired-fall/v1","local_start":"2024-10-27T12:00:00","occurrences":3}:
            raise ValueError("unexpected fixed calendar input")
        start=datetime.fromisoformat(contract["local_start"])
        series={}
        for name, leaf in PAYLOADS.items():
            zone=tzfile(io.BytesIO(project.read(leaf)), filename=name)
            times=list(rrule(WEEKLY,dtstart=start.replace(tzinfo=zone),count=contract["occurrences"]))
            instants=[t.astimezone(timezone.utc) for t in times]
            seconds=[int((b-a).total_seconds()) for a,b in zip(instants,instants[1:])]
            if len(times)!=3 or any(n%3600 for n in seconds):
                raise ValueError("unexpected recurrence shape")
            series[name]={"local_dates":[t.date().isoformat() for t in times],
                          "offset_minutes":[int(t.utcoffset().total_seconds())//60 for t in times],
                          "step_hours":[n//3600 for n in seconds],
                          "utc":[t.isoformat().replace("+00:00","Z") for t in instants]}
    return {"schema":"lx.calendar-paired-fall-result/v1","dateutil":dateutil.__version__,
            "tzdata":tzdata.__version__,"series":series,"input_sha256":INPUT_SHA}

def run_named(project_path, mounted_input, fd_config):
    fds=json.loads(fd_config)
    if type(fds) is not dict or set(fds) != {OUTPUT_NAME} or type(fds[OUTPUT_NAME]) is not int or fds[OUTPUT_NAME] < 3:
        raise ValueError("calendar named descriptor")
    with open(mounted_input, "rb") as named:
        raw=named.read(INPUT_BYTES+1)
    result=(json.dumps(calculate(project_path,raw),sort_keys=True,separators=(",",":"))+"\n").encode("ascii")
    if not 0 < len(result) <= OUTPUT_CAP:
        raise ValueError("calendar named output length")
    sent=0
    while sent < len(result):
        n=os.write(fds[OUTPUT_NAME],result[sent:])
        if not 0<n<=len(result)-sent:
            raise OSError("calendar named write failed")
        sent+=n

def main():
    origin=getattr(__loader__,"archive",None)
    if not origin:
        raise ValueError("requires an immutable zipimport Project")
    run_named(origin,"/work/input-calendar.bin",os.environ["L1_OUTPUT_FDS"])

if __name__=="__main__":
    main()
