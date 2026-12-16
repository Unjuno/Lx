"""Pack the small original-SciPy attenuation test without executing guest."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"sklearn-161"))
import pack_lx_project as lx
a=lx.encode({"lx_model.py":(HERE/"attenuation_job.py").read_bytes(),
             "attenuation_eval.py":(HERE/"attenuation_eval.py").read_bytes(),
             "job.json":(HERE/"fixture.json").read_bytes()})
if len(a)>256*1024:
    raise ValueError("archive cap")
sys.stdout.buffer.write(a)
