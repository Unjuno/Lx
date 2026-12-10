"""Trusted executor component for L1: one CPython job, no host files/network."""
import ctypes
import errno
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = """import json
with open('/job/request.json', 'r', encoding='utf-8') as file:
    job = json.load(file)
ns = dict(__name__='__main__', inputs=job['inputs'])
exec(compile(job['code'], 'l1-job.py', 'exec'), ns, ns)
"""
def set_limits():
    for key,n in ((resource.RLIMIT_CPU,6),(resource.RLIMIT_AS,1536*1024*1024),
                  (resource.RLIMIT_FSIZE,65536),(resource.RLIMIT_CORE,0),
                  (resource.RLIMIT_NOFILE,64)):
        resource.setrlimit(key,(n,n))

def install_filter(fd):
    lib=ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes=[ctypes.c_uint32]
    lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_export_bpf.argtypes=[ctypes.c_void_p,ctypes.c_int]
    lib.seccomp_release.argtypes=[ctypes.c_void_p]
    ctl=lib.seccomp_init(0x7fff0000)
    if not ctl: raise RuntimeError("seccomp unavailable")
    try:
        for names,error in (
          ("socket socketpair connect bind listen accept accept4 sendto sendmsg sendmmsg recvfrom recvmsg recvmmsg socketcall",errno.EPERM),
          ("unshare setns fork vfork clone ptrace process_vm_readv process_vm_writev bpf io_uring_setup io_uring_enter io_uring_register",errno.EPERM),
          ("clone3",errno.ENOSYS)):
            for name in names.split():
                syscall=lib.seccomp_syscall_resolve_name(name.encode())
                if syscall>=0 and lib.seccomp_rule_add(ctl,0x00050000|error,syscall,0):
                    raise RuntimeError("seccomp configuration failed")
        if lib.seccomp_export_bpf(ctl,fd)!=0:raise RuntimeError("seccomp export failed")
        os.lseek(fd,0,os.SEEK_SET)
    finally:lib.seccomp_release(ctl)

def run(job):
    raw=json.dumps(job,ensure_ascii=False).encode()
    if len(raw)>6500 or not isinstance(job.get('code'),str) or len(job['code'])>1024 or not isinstance(job.get('inputs',{}),dict):
        raise ValueError("invalid job")
    root=str(Path(sys.base_prefix).resolve())
    executable='/py/bin/python3'
    if not shutil.which("bwrap") or not Path(root,"bin","python3").exists():
        raise RuntimeError("required sandbox unavailable")
    with tempfile.TemporaryDirectory(prefix='l1-isolated-') as temp, tempfile.TemporaryFile() as filt, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        t=Path(temp);(t/'entry.py').write_text(ENTRY)
        (t/'request.json').write_text(json.dumps(dict(code=job['code'],inputs=job.get('inputs',{}))))
        install_filter(filt.fileno())
        cmd=['bwrap','--unshare-user','--unshare-pid','--unshare-ipc','--unshare-uts',
             '--die-with-parent','--new-session','--clearenv','--ro-bind',root,'/py',
             '--ro-bind','/usr/lib','/usr/lib','--ro-bind','/usr/lib64','/usr/lib64',
             '--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
             '--proc','/proc','--dev','/dev','--size','16777216','--tmpfs','/tmp',
             '--ro-bind',temp,'/job','--chdir','/tmp','--setenv','OPENBLAS_NUM_THREADS','1',
             '--setenv','OMP_NUM_THREADS','1','--setenv','MKL_NUM_THREADS','1',
             '--setenv','HOME','/tmp','--seccomp',str(filt.fileno()),executable,'-I','/job/entry.py']
        try:
            p=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=out,stderr=err,timeout=12,
                             pass_fds=(filt.fileno(),),env={'PATH':'/usr/bin:/bin'},preexec_fn=set_limits)
            status=p.returncode if p.returncode>=0 else min(255,128-p.returncode)
        except subprocess.TimeoutExpired:status=124
        out.seek(0);err.seek(0)
        return dict(stdout=out.read(12000).decode('utf-8','replace')[:4000],
                    stderr=err.read(6000).decode('utf-8','replace')[:2000],exit_code=status)

if __name__=='__main__':
    try:
        lines=sys.stdin.buffer.read(8193)
        if len(lines)>8192:raise ValueError("input too large")
        report=run(json.loads(lines))
    except (RuntimeError,ValueError,OSError,KeyError,TypeError) as e:
        report=dict(stdout="",stderr="runner setup or input failed: "+str(e)[:500],exit_code=126)
    print(json.dumps(report,ensure_ascii=False))
