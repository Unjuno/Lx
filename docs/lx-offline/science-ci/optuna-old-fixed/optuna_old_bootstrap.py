import errno, importlib.util, os, runpy, sys
assert sys.platform == 'wasi'
assert sys.flags.isolated and sys.dont_write_bytecode
paths = ['/work/project.zip', '/lx-deps', '/work/dependency-0.zip', '/work/dependency-1.zip']
for input_path in [paths[0], '/lx-deps/optuna/__init__.py', *paths[2:]]:
    for denied_mode in (os.O_WRONLY, os.O_RDWR):
        try:
            fd = os.open(input_path, denied_mode)
        except OSError as error:
            if error.errno not in (errno.EACCES, errno.EPERM, errno.EROFS, getattr(errno, 'ENOTCAPABLE', 76)):
                raise
        else:
            os.close(fd)
            raise RuntimeError('old Optuna input must be read-only')
    with open(input_path, 'rb') as verified_input:
        assert verified_input.read(1)
sys.path[:0] = paths
spec = importlib.util.find_spec('optuna')
assert spec is not None and spec.origin == '/lx-deps/optuna/__init__.py'
sys.argv = ['lx_legacy_optuna_grid']
runpy.run_module('lx_legacy_optuna_grid', run_name='__main__', alter_sys=True)
