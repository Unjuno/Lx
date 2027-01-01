import fcntl,hashlib,inspect,json,os,stat,subprocess,sys
probe="import fcntl,json,os,stat; s=os.fstat(0); q=os.stat(os.devnull,follow_symlinks=False); print(json.dumps({'mode':fcntl.fcntl(0,fcntl.F_GETFL)&os.O_ACCMODE,'char':stat.S_ISCHR(s.st_mode),'rdevMatches':s.st_rdev==q.st_rdev,'inodeMatches':(s.st_dev,s.st_ino)==(q.st_dev,q.st_ino)}))"
def one(inp):
 p=subprocess.run([sys.executable,"-I","-B","-c",probe],stdin=inp,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True,check=True,timeout=2)
 return json.loads(p.stdout)
old=one(subprocess.DEVNULL)
fd=os.open(os.devnull,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
try:
 s=os.fstat(fd);q=os.stat(os.devnull,follow_symlinks=False)
 assert stat.S_ISCHR(s.st_mode) and (s.st_dev,s.st_ino,s.st_rdev)==(q.st_dev,q.st_ino,q.st_rdev)
 assert fcntl.fcntl(fd,fcntl.F_GETFL)&os.O_ACCMODE==os.O_RDONLY and not os.get_inheritable(fd)
 new=one(fd)
 assert os.fstat(fd)==s
finally:os.close(fd)
assert old==dict(mode=os.O_RDWR,char=True,rdevMatches=True,inodeMatches=True) and new==dict(mode=os.O_RDONLY,char=True,rdevMatches=True,inodeMatches=True)
print(json.dumps({"pythonVersion":sys.version.split()[0],"actualTinySyntheticChildren":2,"oldDevnull":old,"explicitReadOnly":new,"parentHeldFdRejoined":True,"noRealWorkload":True,"localGetDevnullSourceSHA":hashlib.sha256(inspect.getsource(subprocess.Popen._get_devnull).encode()).hexdigest()},sort_keys=True))
