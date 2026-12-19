"""Test a source-derived LX directory and real control API on a native host."""
from hashlib import sha256
from pathlib import Path
import json
import os
import runpy
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
PREPARE = HERE / "prepare_scoped_step.py"
SOURCE = Path(os.environ["CONTROL_SOURCE_DIR"]).resolve()

# No dependency replacement. A disallowed plotting import fails, and traces
# count the actual SciPy routines without wrapping or altering them.
CHILD = """
from decimal import Decimal as D, localcontext
import hashlib
import importlib.abc
import inspect
import json
import sys
from pathlib import Path

class NoPlot(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == 'matplotlib' or name.startswith('matplotlib.'):
            raise ImportError('matplotlib is not part of this scoped case')

sys.meta_path.insert(0, NoPlot())
sys.path.insert(0, sys.argv[1])
import control as c
import numpy as np
import scipy as sp
from scipy.signal import tf2ss
from scipy.linalg import expm

assert c.__version__ == '0.10.2' and Path(inspect.getfile(c.tf)).parent == Path(sys.argv[1]) / 'control'
assert c.tf.__module__ == 'control.xferfcn' and c.step_response.__module__ == 'control.timeresp'
code = {tf2ss.__code__: 'tf2ss', expm.__code__: 'expm'}
calls = {'tf2ss': 0, 'expm': 0}
def note(frame, event, _):
    if event == 'call' and frame.f_code in code:
        calls[code[frame.f_code]] += 1

def checked(num, den):
    t = np.linspace(0, 5, 101)
    out = c.step_response(c.tf([num], den), T=t)
    assert out.time.shape == (101,) and out.outputs.shape == (101,)
    with localcontext() as ctx:
        ctx.prec = 70
        gain, decay = D(num) / D(den[1]), D(den[1]) / D(den[0])
        terr = max(abs(D(str(v)) - D(i)/20) for i,v in enumerate(out.time.tolist()))
        err = max(abs(D(str(v)) - gain*(1-(-decay*D(i)/20).exp()))
                  for i,v in enumerate(out.outputs.tolist()))
        assert terr <= D('1e-13') and err < D('1e-10')
    raw = (json.dumps({'time':out.time.tolist(),'response':out.outputs.tolist()},
                      separators=(',',':'),allow_nan=False) + '\\n').encode()
    return dict(points=101,error=str(err),time_error=str(terr),
                final_output=out.outputs[-1],stdout_sha256=hashlib.sha256(raw).hexdigest(),
                stdout_utf8=raw.decode('ascii'))

sys.setprofile(note)
try:
    a = checked(1, [1,1])
    b = checked(-2, [3,6])
finally:
    sys.setprofile(None)
assert calls == {'tf2ss': 2, 'expm': 2}, calls
assert not any(n == 'matplotlib' or n.startswith('matplotlib.') for n in sys.modules)
print(json.dumps({'control': c.__version__, 'scipy': sp.__version__, 'numpy': np.__version__,
                  'original': a, 'negative_gain': b, 'observed_real_kernel_calls': calls,
                  'scope':'native-only; no WASI, Sites, or saved result'}, sort_keys=True))
"""

def api():
    if not PREPARE.is_file():
        raise AssertionError("scoped source preparation is not implemented")
    return runpy.run_path(str(PREPARE))


def unpack(blob):
    magic, n = blob[:8], struct.unpack(">I", blob[8:12])[0]
    assert magic == b"LXDIR001"
    header = json.loads(blob[12:12+n])
    assert header["schema"] == "lx.directory/v1"
    p = 12+n
    result = {}
    for item in header["files"]:
        path, length = item["path"], item["bytes"]
        assert path not in result and length > 0
        result[path] = blob[p:p+length]
        p += length
    assert p == len(blob)
    return result


class ScopedControl(unittest.TestCase):
    def test_segmented_source_bundle_is_small_and_preserves_licensed_source(self):
        m = api()
        a, manifest = m["prepare"](SOURCE)
        b, second = m["prepare"](SOURCE)
        self.assertEqual(a, b)
        self.assertEqual(manifest, second)
        self.assertLessEqual(len(a), 1_048_576)
        self.assertEqual(sha256(a).hexdigest(), manifest["directory_dependency_id"])
        files = unpack(a)
        self.assertEqual(files["control/LICENSE.txt"], (SOURCE/"LICENSE").read_bytes())
        self.assertEqual(files["control/xferfcn.py"], (SOURCE/"control/xferfcn.py").read_bytes())
        self.assertEqual(files["control/statesp.py"], (SOURCE/"control/statesp.py").read_bytes())
        self.assertNotIn("control/timeplot.py", files)

    def test_source_mutation_is_rejected_before_packaging(self):
        m = api()
        sources = m["read_source"](SOURCE)
        sources["control/xferfcn.py"] += b"\\n"
        with self.assertRaises(ValueError):
            m["build"](sources)

    def test_missing_license_and_other_items_are_rejected(self):
        m = api()
        for item in ("LICENSE", "control/timeresp.py"):
            with self.subTest(item=item):
                sources = m["read_source"](SOURCE)
                sources.pop(item)
                with self.assertRaises(ValueError):
                    m["build"](sources)

    def test_real_control_tf_step_and_two_exact_oracles_without_plotting(self):
        blob, _ = api()["prepare"](SOURCE)
        with tempfile.TemporaryDirectory(prefix="control-scoped-", dir=SOURCE.parent) as root:
            dest = Path(root)
            for n, b in unpack(blob).items():
                p = dest/n
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b)
            result = subprocess.run([sys.executable, "-IB", "-c", CHILD, root],
                                    capture_output=True, text=True, check=False, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        value = json.loads(result.stdout)
        self.assertEqual(value["observed_real_kernel_calls"], {"tf2ss":2,"expm":2})
        self.assertEqual(value["original"]["points"], 101)
        self.assertEqual(value["negative_gain"]["points"], 101)
        self.assertGreater(value["original"]["final_output"], 0.99)
        self.assertLess(value["negative_gain"]["final_output"], -0.33)
        raw = {name: value[name].pop("stdout_utf8").encode("ascii")
               for name in ("original", "negative_gain")}
        for name, data in raw.items():
            self.assertEqual(sha256(data).hexdigest(), value[name]["stdout_sha256"])
            self.assertLessEqual(len(data), 4000)
        fresh = os.environ.get("CONTROL_CAPTURE_DIR")
        if fresh:
            dest = Path(fresh)
            dest.mkdir(mode=0o700)
            for name, data in raw.items():
                (dest/f"scoped-native-{name.replace('_', '-')}.json").write_bytes(data)
        print(json.dumps(value, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
