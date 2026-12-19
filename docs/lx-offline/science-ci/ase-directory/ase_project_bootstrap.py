import errno, os, runpy, sys
assert sys.platform == 'wasi'
assert sys.flags.isolated and sys.dont_write_bytecode
source_path = '/lx-deps/ase/__init__.py'
for denied_mode in (os.O_WRONLY, os.O_RDWR):
    try:
        fd = os.open(source_path, denied_mode)
    except OSError as error:
        assert error.errno in (errno.EACCES, errno.EPERM, errno.EROFS, getattr(errno, 'ENOTCAPABLE', 76)), error
    else:
        os.close(fd)
        raise RuntimeError('dependency mount was writeable')
with open(source_path, 'rb') as read_only_source:
    assert read_only_source.read(1)
import numpy, scipy
from scipy.spatial import cKDTree
assert (numpy.__version__, scipy.__version__) == ('2.5.4', '1.18.1')
assert cKDTree.__module__ == 'scipy.spatial._ckdtree'
sys.path[:0] = ['/work/project.zip', '/lx-deps']
sys.argv = ['wasi_ase_cu_emt']
runpy.run_module('wasi_ase_cu_emt', run_name='__main__', alter_sys=True)
