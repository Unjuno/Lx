import errno, os, runpy, sys
assert sys.platform == 'wasi'
assert sys.flags.isolated and sys.dont_write_bytecode
try:
    fd = os.open('/lx-deps/ase/__init__.py', os.O_WRONLY)
except OSError as error:
    assert error.errno in (errno.EACCES, errno.EPERM, errno.EROFS, getattr(errno, 'ENOTCAPABLE', 76)), error
else:
    os.close(fd)
    raise RuntimeError('dependency mount was writeable')
import numpy, scipy
from scipy.spatial import cKDTree
assert (numpy.__version__, scipy.__version__) == ('2.5.4', '1.18.1')
assert cKDTree.__module__ == 'scipy.spatial._ckdtree'
sys.path[:0] = ['/work/project.zip', '/lx-deps']
sys.argv = ['wasi_ase_cu_emt']
runpy.run_module('wasi_ase_cu_emt', run_name='__main__', alter_sys=True)
