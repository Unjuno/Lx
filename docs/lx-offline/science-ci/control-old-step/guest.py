"""Run the unchanged old continuous-time response on the pinned v59 profile."""
import importlib
import importlib.util
import runpy
import sys

ROOT='/work/project.zip'
SIGNAL='/work/dependencies.zip/scipy/signal'
SIDECAR=('_arraytools','_filter_design','_lti_conversion','_polyutils')

assert sys.platform=='wasi' and sys.flags.isolated and sys.dont_write_bytecode
import numpy, scipy
import scipy.signal
from scipy.linalg import expm, _internal_matfuncs
assert (numpy.__version__,scipy.__version__)==('2.5.4','1.18.1')
signal=scipy.signal
windows=signal.windows
assert signal.__all__==('windows',) and '__getattr__' not in signal.__dict__
assert signal.__loader__.get_data(signal.__file__)==b'from . import windows\n__all__ = ("windows",)\n'
for name in SIDECAR:
    assert importlib.util.find_spec('scipy.signal.'+name) is None
signal.__path__.append(SIGNAL)

def resolve(name):
    if name!='tf2ss':
        raise AttributeError(name)
    return importlib.import_module('scipy.signal._lti_conversion').tf2ss

signal.__getattr__=resolve
tf2ss=signal.tf2ss
assert signal.windows is windows and tf2ss is importlib.import_module('scipy.signal._lti_conversion').tf2ss
for name in SIDECAR:
    assert sys.modules['scipy.signal.'+name].__spec__.origin==SIGNAL+'/'+name+'.py'
assert expm.__globals__['matrix_exponential'] is _internal_matfuncs.matrix_exponential
sys.path.insert(0,ROOT)
import control
assert control.__file__==ROOT+'/control/__init__.py' and control.__version__=='0.10.2'
sys.argv=['lx_legacy_control_step']
counts={'tf2ss':0,'expm_3x3':0,'native_matrix_exponential':0}

def profile(frame,event,arg):
    if event=='call':
        if frame.f_code is tf2ss.__code__:
            counts['tf2ss']+=1
        elif frame.f_code is expm.__code__:
            assert frame.f_locals['A'].shape==(3,3),'not the original augmented unit-step system'
            counts['expm_3x3']+=1
    elif event=='c_call' and arg is _internal_matfuncs.matrix_exponential:
        counts['native_matrix_exponential']+=1

old=sys.getprofile()
sys.setprofile(profile)
try:
    runpy.run_module('lx_legacy_control_step',run_name='__main__',alter_sys=True)
finally:
    sys.setprofile(old)
assert counts=={'tf2ss':1,'expm_3x3':1,'native_matrix_exponential':1},'original continuous step solver calls not observed'
if 'scipy.interpolate' in sys.modules:
    raise RuntimeError('the old continuous step unexpectedly loaded the unsupported optional interpolation package')
