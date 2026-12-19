import errno, os, runpy, sys
assert sys.platform == 'wasi'
assert sys.flags.isolated and sys.dont_write_bytecode
paths = ['/work/project.zip', '/lx-deps', '/work/dependency-0.zip', '/work/dependency-1.zip']
for source_path in [paths[0], '/lx-deps/dask/dask.yaml', *paths[2:]]:
    for denied_mode in (os.O_WRONLY, os.O_RDWR):
        try:
            fd = os.open(source_path, denied_mode)
        except OSError as error:
            if error.errno not in (errno.EACCES, errno.EPERM, errno.EROFS, getattr(errno, 'ENOTCAPABLE', 76)):
                raise
        else:
            os.close(fd)
            raise RuntimeError('fixed Dask input was not read-only')
    with open(source_path, 'rb') as source:
        assert source.read(1)
os.environ['DASK_CONFIG'] = '/work/.no-dask-user-config'
sys.path[:0] = paths
import dask
assert dask.__file__ == '/lx-deps/dask/__init__.py'
sys.argv = ['lx_original_dask_sync']
runpy.run_module('lx_original_dask_sync', run_name='__main__', alter_sys=True)
