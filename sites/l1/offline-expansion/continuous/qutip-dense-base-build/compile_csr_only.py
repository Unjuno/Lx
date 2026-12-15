"""One exact original QuTiP CSR WASI compile-only gate. No link, import, or guest."""
import hashlib, json, os, re, resource, shlex, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

here=Path(__file__).resolve().parent
hash_file=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
STATIC='9d1ffde72e7415776443aadb39d4461f28071185106e3d071074275be5944cc0'
VERIFY='8f30d4581d2704fd5ad5a48bbdd240208d42c9b602cda0575dedce7f7770085c'
PREFIX='ff1729120496ed7ae2c1bed7ea45a71993b9069b7bb4f04bc30691100ad0b624'
CROSS_CONFIG='cd3cc769fbf9af8c64e327b6f0e24fb24ea44e375a047a661ae606b2b3ed2456'
CAP=8*1024*1024

def dep_paths(dep,wd):
    body=dep.read_text().replace(chr(92)+'\n',' ')
    assert ':' in body
    inputs=shlex.split(body.split(':',1)[1])
    return {(wd/x).resolve() for x in inputs}

def save(p,d):
    with p.open('x') as f: f.write(json.dumps(d,sort_keys=True)+'\n')

def main():
    assert len(sys.argv)==4 and sys.argv[3]=='--explicit-csr-compile-only'
    b,j=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    assert hash_file(here/'static-gate.json')==STATIC and hash_file(here/'verify_staged.py')==VERIFY
    checked=subprocess.check_output([sys.executable,'-BI',str(here/'verify_staged.py'),str(b)],timeout=10)
    assert hashlib.sha256(checked).hexdigest()==STATIC
    prior={'clang-journal-1':('8bbb644cafedbe9cae7c95741b1880106eb80ee983bbc44e95de36ec60ea1f81','dense.o','ad223dd0e0ef0ea62d3ed816b2b4227b3f7a532b8657818ea70535f6462cf0f5'),
           'base-compile-journal-1':('d2aa8aa35f07012eed30ee7cb7b2411860d9e39f644a83c99ce73e5902480677','base.o','583d445406564c7e8edaa06912ab583dd871c081892a80e84b2567e6658a8494')}
    for directory,(terminal,obj_name,obj_sha) in prior.items():
        assert hash_file(here/directory/'terminal.json')==terminal
        assert hash_file(here/directory/obj_name)==obj_sha
    extra=here/'csr-dia-inputs'
    assert hash_file(extra/'static-inputs.json')=='0027b6a5f77356a732ccce66447920a328fd3a8b00569de0593878ffb26e75f4'
    extra_pins=json.loads((extra/'static-inputs.json').read_text())['sources']
    for name in ('qutip/core/data/csr.pyx','qutip/core/data/tidyup.pxd'):
        assert hash_file(extra/'upstream'/name)==extra_pins[name]['sha256']
    pfx=here.parent/'project.zip'
    assert hash_file(pfx)==PREFIX
    cross=b/'Python-3.15.2/cross-build/wasm32-wasip1'
    assert hash_file(cross/'pyconfig.h')==CROSS_CONFIG
    assert shutil.disk_usage('/tmp').free>=128*1024*1024
    assert j.name=='csr-compile-journal-1' and not j.exists()
    j.mkdir(mode=0o700)
    tmp=Path(tempfile.mkdtemp(prefix='lx-qutip-csr-',dir='/tmp'))
    up=tmp/'upstream'
    shutil.copytree(here/'upstream',up)
    for name in ('qutip/core/data/csr.pyx','qutip/core/data/tidyup.pxd'):
        shutil.copyfile(extra/'upstream'/name,up/name)
    with zipfile.ZipFile(pfx) as z:
        for n in ('qutip/__init__.py','qutip/core/__init__.py','qutip/core/data/__init__.py'):
            (up/n).write_bytes(z.read(n))
    cython=b/'tools/pylib/cython.py'
    numpy=b/'numpy-build'
    scipy=b/'scipy-build'
    blas=scipy/'scipy/linalg/cython_blas.pxd'
    assert hash_file(blas)=='9474f9b84246a25a446892917b9bd90b90cd2e8c5f4e1fa364381bcbfbaeab2a'
    assert sorted(x.resolve() for q in (scipy,numpy,b/'tools/pylib/Cython/Includes',up) for x in q.rglob('cython_blas.pxd'))==[blas]
    tool=b/'tools/wasi-sdk-34.0-x86_64-linux'
    cxx=tool/'bin/clang++'
    csrc=tmp/'csr.cpp'
    obj=tmp/'csr.o'
    source=up/'qutip/core/data/csr.pyx'
    cmd1=[sys.executable,'-sB',str(cython),'--cplus','--module-name','qutip.core.data.csr','--depfile',
          '-I',str(up),'-I',str(numpy),'-I',str(scipy),'-o',str(csrc),str(source)]
    cmd2=[str(cxx),'--target=wasm32-wasip1',f'--sysroot={tool}/share/wasi-sysroot','-fwasm-exceptions','-O2',
          '-I'+str(b/'Python-3.15.2/Include'),'-I'+str(cross),
          '-I'+str(b/'numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include'),
          '-I'+str(up/'qutip/core/data'),'-MD','-MF',str(tmp/'csr.headers.d'),'-c',str(csrc),'-o',str(obj)]
    def serial(cmd,timeout,name):
        with (tmp/name).open('xb') as log:
            subprocess.run(cmd,cwd=tmp,env={'PATH':os.defpath,'PYTHONPATH':str(b/'tools/pylib'),'LC_ALL':'C','HOME':str(tmp),'TMPDIR':str(tmp)},
                           stdout=log,stderr=subprocess.STDOUT,timeout=timeout,check=True)
    identity=dict(scope='original CSR object compile only',static_gate=STATIC,prefix_sha256=PREFIX,
                  limits=dict(cython_s=45,clang_s=45,nm_s=5,individual_file_bytes=CAP,min_tmp_bytes=128*1024*1024),
                  no_guest=True,no_link=True,no_qobj=True,cython_launcher_sha256=hash_file(cython))
    save(j/'attempt.json',{**identity,'state':'invocation_pending_or_started'})
    at='cython'; result=dict(identity)
    resource.setrlimit(resource.RLIMIT_FSIZE,(CAP,CAP))
    try:
        serial(cmd1,45,'cython.log')
        at='verify_cython_dependencies'
        dep=Path(str(csrc)+'.dep')
        actual=dep_paths(dep,tmp)
        pinned_source=set(json.loads((here/'upstream-pins.json').read_text())['sources'])
        assert (up/'qutip/core/data/src/intdtype.h').read_text()=='typedef int32_t idxint;\nint _idxint_size=32;\n'
        required={source,numpy/'numpy/__init__.cython-30.pxd'}
        required.update(up/'qutip/core/data'/n for n in ('base.pxd','csr.pxd','dense.pxd','dia.pxd','adjoint.pxd','trace.pxd','tidyup.pxd'))
        if blas not in actual:
            translated=csrc.read_text()
            assert 'scipy.linalg.cython_blas' in translated
            assert not re.search(r'PyImport_ImportModule\s*\(\s*"scipy\.linalg\.cython_blas"',translated)
        result.update(blas_declaration_sha256=hash_file(blas),blas_emitted_in_depfile=blas in actual)
        assert required<=actual, ('missing declarations', sorted(str(p) for p in required-actual))
        inventory={}
        for p in sorted(actual):
            if p.is_relative_to(up):
                rel=p.relative_to(up).as_posix()
                key='quTiP/'+rel
                if rel in pinned_source:
                    assert hash_file(p)==hash_file(here/'upstream'/rel)
                else:
                    assert rel in ('qutip/core/data/csr.pyx','qutip/core/data/tidyup.pxd')
                    assert hash_file(p)==extra_pins[rel]['sha256']
            elif p.is_relative_to(b) and any(p.is_relative_to(q) for q in (scipy,numpy,b/'tools/pylib/Cython/Includes')):
                key='toolchain/'+p.relative_to(b).as_posix()
            else:
                raise ValueError('unapproved Cython dependency: '+p.name)
            inventory[key]=hash_file(p)
        save(j/'cython-dependencies.json',inventory)
        result.update(cython_dependencies=len(inventory),generated_cpp_sha256=hash_file(csrc))
        at='clang_object_only'
        serial(cmd2,45,'clang.log')
        assert obj.open('rb').read(8)==b'\0asm\x01\0\0\0'
        at='verify_symbols'
        serial([str(tool/'bin/llvm-nm'),str(obj)],5,'symbols.txt')
        nm=(tmp/'symbols.txt').read_text()
        assert re.search(r'(?m)^\w+\s+T\s+PyInit_csr\s*$',nm)
        dependencies=dep_paths(tmp/'csr.headers.d',tmp)
        save(j/'clang-headers.json',{str(x.relative_to(b)) if x.is_relative_to(b) else 'staged/'+str(x.relative_to(tmp)):hash_file(x) for x in sorted(dependencies)})
        result.update(object_sha256=hash_file(obj),object_bytes=obj.stat().st_size,undefined_symbols=len(re.findall(r'(?m)^\s+U\s+',nm)))
        shutil.copyfile(obj,j/'csr.o')
        shutil.copyfile(tmp/'symbols.txt',j/'symbols.txt')
        result.update(status='wasm_object_verified',stop_observed=True)
    except (OSError,ValueError,AssertionError,subprocess.SubprocessError) as err:
        result.update(status='compile_gate_blocked',phase=at,error_type=type(err).__name__,stop_observed=True)
        for key in ('cython.log','clang.log','symbols.txt'):
            p=tmp/key
            if p.is_file(): result[key]=p.stat().st_size
        print(str(err)[:2000],file=sys.stderr)
    finally:
        for name in ('cython.log','clang.log'):
            p=tmp/name
            if p.exists():
                with p.open('rb') as f: (j/name).write_bytes(f.read(65536))
        save(j/'terminal.json',result)
        print(json.dumps(result,sort_keys=True))
    return result.get('status')!='wasm_object_verified'

if __name__=='__main__':
    sys.exit(main())
