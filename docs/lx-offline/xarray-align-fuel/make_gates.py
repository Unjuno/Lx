"""Pin the non-instrumented optimization and separate profiling-only job."""
from hashlib import sha256
from pathlib import Path
import re

SOURCE=Path("../xarray-align-netcdf-job")
for mode in ("trace","optimized"):
    d=Path(mode)
    a=(SOURCE/"gate.py").read_text()
    for n in ("site-wasi-runtime.mjs","project.zip"):
        h=sha256((d/"ordinary"/n).read_bytes()).hexdigest()
        a=re.sub(r'("'+re.escape(n)+r'": ")[a-f0-9]{64}',r'\g<1>'+h,a)
    a=a.replace("ordinary-lx-project-xarray-align-two-netcdf",f"ordinary-lx-xarray-align-{mode}")
    if mode=="trace":
        a=a.replace('and not result["stderr"] and 0<result["fuel_used"]<=report["fuel_cap"]',
        '''and valid_trace(result) and 0<result["fuel_used"]<=report["fuel_cap"]''')
        a=a.replace("def main():",'''PHASES=("stdlib","h5netcdf","numpy","xarray","envelopes","left_loaded","right_loaded","alignment_and_types","serialized")


def valid_trace(result):
    trace=result.get("fuelTrace")
    return (result["stderr"]=="".join("LX_PROFILE:"+p+"\\n" for p in PHASES)
            and type(trace) is list and len(trace)==len(PHASES)
            and all(type(x) is int for x in trace)
            and all(a<b for a,b in zip((0,*trace),( *trace,result["fuel_used"]))))


def main():''')
        a=a.replace("    report=dict(scope=","    report=dict(phase_order=PHASES,scope=")
    (d/"gate.py").write_text(a)
