"""Verify retained original Dense translation, optionally compile it once; no linker/guest."""
import hashlib,json,os,re,resource,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path

H=Path(__file__).resolve().parent
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
DRIVER='569db572f65cc2a69d170ff2c400ed12242864a2ad23ece0d791c4a21c119eb7'
TERMINAL='976db88913c640e3f2e1cfb0b5ea151240673ae0b08908ca3d95cfee25363f4b'
CPP='cdc3d2f360d7ad4a62511269ec8c8e171fb4e79c989d23428f1f12e471c9650e'
DEP='6470c390c5d630757c3906a3150eb893ebdd62d1d86238a57513a4c44aef2b8f'
BLAS='9474f9b84246a25a446892917b9bd90b90cd2e8c5f4e1fa364381bcbfbaeab2a'
COMPILE_SECONDS=45
CAP=8*1024*1024

def main():
    b,t=map(lambda s:Path(s).resolve(),sys.argv[1:3])
    argv=sys.argv[3:]
    assert argv==['--preflight'] or(len(argv)==2 and argv[1]=='--explicit-retained-clang-only')
    driver=H/'compile_only.py'
    assert sha(driver)==DRIVER
    prev=H/'compile-journal-1/terminal.json'
    assert sha(prev)==TERMINAL
    assert json.loads(prev.read_bytes())['phase']=='verify_cython_dependencies'
    g=runpy.run_path(str(driver))
    save,dep_paths=g['save'],g['dep_paths']
    verified=subprocess.check_output([sys.executable,'-BI',str(H/'verify_staged.py'),str(b)],timeout=10)
    assert hashlib.sha256(verified).hexdigest()==g['STATIC']
    u=t/'upstream'
    cpp,dep=t/'dense.cpp',t/'dense.cpp.dep'
    assert sha(cpp)==CPP and sha(dep)==DEP
    pins=json.loads((H/'upstream-pins.json').read_bytes())['sources']
    for n,record in pins.items(): assert sha(u/n)==record['sha256'],n
    actual=dep_paths(dep,t)
    scipy,numpy,cython=b/'scipy-build',b/'numpy-build',b/'tools/pylib/Cython/Includes'
    blas=scipy/'scipy/linalg/cython_blas.pxd'
    assert sha(blas)==BLAS and blas not in actual
    assert sorted(x.resolve() for q in (scipy,numpy,cython,u) for x in q.rglob('cython_blas.pxd'))==[blas]
    assert {u/'qutip/core/data'/n for n in ('dense.pyx','dense.pxd','base.pxd','adjoint.pxd','trace.pxd')}<=actual
    assert scipy/'scipy/linalg/__init__.pxd' in actual
    inventory={}
    for p in sorted(actual):
        if p.is_relative_to(u):
            key='quTiP/'+p.relative_to(u).as_posix()
            assert key.removeprefix('quTiP/') in pins
        else:
            assert any(p.is_relative_to(q) for q in (scipy,numpy,cython))
            key='toolchain/'+p.relative_to(b).as_posix()
        inventory[key]=sha(p)
    c=cpp.read_text()
    assert 'scipy.linalg.cython_blas' in c and '__pyx_t_5scipy_6linalg_11cython_blas_blas_int' in c
    assert not re.search(r'PyImport_ImportModule\s*\(\s*"scipy\.linalg\.cython_blas"',c)
    native=sorted(set(re.findall(r'PyImport_ImportModule\("(qutip\.core\.data\.[\w.]+)"\)',c)))
    assert native==['qutip.core.data.'+n for n in ('adjoint','base','csr','dia','trace')]
    cross=b/'Python-3.15.2/cross-build/wasm32-wasip1'
    assert sha(cross/'pyconfig.h')==g['CROSS_CONFIG']
    sdk=b/'tools/wasi-sdk-34.0-x86_64-linux'
    flags=['--target=wasm32-wasip1',f'--sysroot={sdk}/share/wasi-sysroot','-fwasm-exceptions','-O2',
           '-I'+str(b/'Python-3.15.2/Include'),'-I'+str(cross),
           '-I'+str(numpy.parent/'numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include'),
           '-I'+str(u/'qutip/core/data')]
    identity=dict(retained_cpp_sha256=CPP,cython_depfile_sha256=DEP,prior_terminal_sha256=TERMINAL,
                  depfile_count=len(inventory),dep_inventory_sha256=hashlib.sha256(json.dumps(inventory,sort_keys=True).encode()).hexdigest(),
                  omitted_blas_declaration_sha256=BLAS,blas_literal_runtime_import=False,quTiP_runtime_native_imports=native,
                  no_link=True,no_guest=True,no_qobj=True,compiler_target='wasm32-wasip1',compiler_timeout_seconds=COMPILE_SECONDS,individual_file_cap=CAP)
    if argv==['--preflight']:
        print(json.dumps(dict(status='preflight_verified_no_compile',**identity),sort_keys=True))
        return 0
    assert shutil.disk_usage('/tmp').free>=128*1024*1024
    journal=Path(argv[0]).resolve()
    assert not journal.exists()
    journal.mkdir(mode=0o700)
    out=Path(tempfile.mkdtemp(prefix='lx-retained-clang-',dir='/tmp'))
    obj,hdr=out/'dense.o',out/'headers.d'
    save(journal/'attempt.json',dict(state='invocation_pending_or_started',**identity))
    save(journal/'cython-dependencies.json',inventory)
    resource.setrlimit(resource.RLIMIT_FSIZE,(CAP,CAP))
    result=dict(identity)
    def execute(args,log,timeout):
        with (out/log).open('xb') as f:
            subprocess.run(args,cwd=out,env={'PATH':os.defpath,'LC_ALL':'C','HOME':str(out),'TMPDIR':str(out)},
                           stdout=f,stderr=subprocess.STDOUT,timeout=timeout,check=True)
    phase='clang_object_only'
    try:
        execute([str(sdk/'bin/clang++'),*flags,'-MD','-MF',str(hdr),'-c',str(cpp),'-o',str(obj)],'clang.log',COMPILE_SECONDS)
        phase='verify_wasm_object'
        with obj.open('rb') as f: assert f.read(8)==b'\0asm\x01\0\0\0'
        execute([str(sdk/'bin/llvm-nm'),str(obj)],'symbols.txt',5)
        nm=(out/'symbols.txt').read_text()
        assert re.search(r'(?m)^\w+\s+T\s+PyInit_dense\s*$',nm)
        headers=dep_paths(hdr,out)
        manifest={}
        for p in sorted(headers):
            key='toolchain/'+p.relative_to(b).as_posix() if p.is_relative_to(b) else 'retained/'+p.relative_to(t).as_posix()
            manifest[key]=sha(p)
        save(journal/'clang-headers.json',manifest)
        shutil.copyfile(obj,journal/'dense.o')
        shutil.copyfile(out/'symbols.txt',journal/'symbols.txt')
        result.update(status='wasm_object_verified',object_sha256=sha(obj),object_bytes=obj.stat().st_size,
                      header_count=len(manifest),undefined_symbols=len(re.findall(r'(?m)^\s+U\s+',nm)))
    except (OSError,ValueError,AssertionError,subprocess.SubprocessError) as ex:
        result.update(status='clang_gate_blocked',phase=phase,error_type=type(ex).__name__)
        print(str(ex)[:1000],file=sys.stderr)
    finally:
        for n in ('clang.log','symbols.txt'):
            p=out/n
            if p.exists() and not (journal/n).exists():
                with p.open('rb') as f: (journal/n).write_bytes(f.read(65536))
        result['stop_observed']=True
        save(journal/'terminal.json',result)
        print(json.dumps(result,sort_keys=True))
    return result['status']!='wasm_object_verified'

if __name__=='__main__': sys.exit(main())
