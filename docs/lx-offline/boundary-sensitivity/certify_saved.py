"""Certify the saved exact #119 target receipt. Never requests or executes a job."""
import json, runpy, sys
from pathlib import Path

here=Path(__file__).resolve().parent
tool=runpy.run_path(str(here/"project_tool.py"))["scope"]
prepare=tool["prepare"]

def with_parser_aliases(*args,**kwargs):
    prepared=prepare(*args,**kwargs)
    parser=prepared[-1]
    parser["rejected_constant"]=parser["reject"]
    parser["object_from_pairs"]=parser["duplicates"]
    return prepared

tool["prepare"]=with_parser_aliases
terminal=json.loads(Path(sys.argv[2]).read_bytes())
p=terminal["profile"]
raw=(here/"example.json").read_bytes()
bundle,*_=prepare(raw,p["request_id"],p["runtime_build"])
if bundle!=Path(sys.argv[1]).read_bytes():
    raise ValueError("wrong saved project bytes")
if not (terminal["instances"]==terminal["callbacks"]==terminal["claims"]==terminal["terminal_writes"]==1 and
        terminal["repeat_read_identical"] and terminal["receipt"]["stop_observed"] and
        terminal["receipt"]["outcome"]["result"]==terminal["result"]["result"] and
        json.loads(terminal["result"]["result"]["stdout"])["scipy"]=="1.18.1"):
    raise ValueError("original receipt invariant failed")
result=tool["certify"](bundle,p,terminal["accepted"],terminal["result"])
print(json.dumps(dict(scope="post-run host certification of original captured WASI result; no replay",
                      start_commit=terminal["start_commit"],certificate=result),sort_keys=True))
