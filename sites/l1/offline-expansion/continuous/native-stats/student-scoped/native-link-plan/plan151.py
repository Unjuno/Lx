"""Emit a pinned historical 151 link plan; never invoke a compiler."""
import argparse, hashlib, json, re
from pathlib import Path

NATIVE=(
('scipy.interpolate._fitpack','PyInit__fitpack','798f0a73080ca45452a1761e44df70b145296346b170d455b500a8668acfff33'),
('scipy.interpolate._dierckx','PyInit__dierckx','a7ac0904dd2633a4d9290828259ba06571e585943a22ee21c6044b5f651cb553'),
('scipy.interpolate._ppoly','PyInit__ppoly','78788be7d0d71b78c95139a9e964c73a7bbe3666cd8522cac1ab9554fa8d1836'),
('scipy.interpolate._interpnd','PyInit__interpnd','1534a9fc5fd7e1b918b927f98d94086ace9350431af3feba61a1266c35725d1b'),
('scipy.spatial._qhull','PyInit_scipy_spatial__qhull','02a02bc1407a62f909f73bf1bb67437bdf5d73a12aa7810895322f02adeb5ef2'))
CAPS=['-z','stack-size=16777216','-Wl,--stack-first','-Wl,--initial-memory=41943040','-fwasm-exceptions','-Wl,--max-memory=100663296']
def require(b,msg):
    if not b: raise ValueError(msg)
def pin(p,h):
    with p.open('rb') as f: got=hashlib.file_digest(f,'sha256').hexdigest()
    require(got==h,f'unknown donor or changed input: {p.name} ({got})')
    return p

def extend(c):
    marker=b'static int registered = 0;'
    require(c.count(marker)==1 and c.endswith(b'}\n'),'unexpected constructor shape')
    wrappers=[];calls=[]
    for i,(name,sym,_) in enumerate(NATIVE,146):
        wrappers.append((f'extern PyObject *{sym}(void);\nstatic PyObject *ctx_{i}(void)\n{{\n'
                       f'    const char *old = _PyImport_SwapPackageContext("{name}");\n'
                       f'    PyObject *m = {sym}();\n    _PyImport_SwapPackageContext(old);\n'
                       '    return m;\n}\n\n').encode())
        calls.append((f'    if (PyImport_AppendInittab("{name}", ctx_{i}) != 0)\n'
                      '        Py_FatalError("LX could not register staged SciPy extension");\n').encode())
    w=b''.join(wrappers); k=b''.join(calls)
    out=c.replace(marker,w+marker)[:-2]+k+b'}\n'
    require(hashlib.sha256(out).hexdigest()=='b4dee27f04feb4c32631b68ee28f07a127d751257037a90d3ae5d4e75a16c0b3','constructor SHA drift')
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('commands','inputs','table','highs_manifest','out'):p.add_argument(key,type=Path)
    p.add_argument('--historical-output',type=Path,required=True)
    a=p.parse_args()
    target=a.historical_output
    require(target.is_absolute() and '..' not in target.parts and target.name=='output',
            'historical output must be an absolute output directory')
    require(a.out.resolve()==(target/'candidate-inittab.c').resolve(),
            'C destination must match the planned compiler input')
    cfg=json.loads(pin(a.commands,'cefa2930136766acee4b34b6d07d2f0a0e3ab96c4c05f1f3ebc86e9466bfab6c').read_bytes())
    inputs=json.loads(pin(a.inputs,'2ccdf5991f74881984be76d75913ea94d3211e62a01456fc55fe939038a4db8d').read_bytes())
    table=pin(a.table,'7ed6d27ebcba673218ec86ff64573768462befde1adf177775883340fa5101d2')
    high=json.loads(pin(a.highs_manifest,'e9ae4982c25b16d8bbaff23f53606644af1b818770e73f6e818d080104d5fb41').read_bytes())
    require(len(inputs)==416 and len(high)==176,'donor inventory drift')
    link=cfg['link']; cc=cfg['compile']; sdk=Path(link[0]).parent; build=sdk.parents[2]
    cwd=build/'Python-3.15.2/cross-build/wasm32-wasip1'
    require(link[1:7]==CAPS and link[7]=='-o' and '-Wl,--fatal-warnings' in link and not any('--allow-undefined' in s or '--noinhibit-exec' in s for s in link),'link flags drift')
    pin(sdk/'clang','061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea')
    for n,h in inputs.items(): pin(cwd/n,h)
    highs=[Path(s).resolve() for s in link if s.startswith('/') and Path(s).name=='libhighs.a']
    require(len(highs)==1,'HiGHS link path undefined')
    pin(highs[0],'60514d2b58c512c4695635df7c4711fd2de5d6041c7dda1f0e430bef9d109a9a')
    for n,h in high.items():
        child=(highs[0].parent/n).resolve()
        require(child.parent==highs[0].parent/'libhighs.a.p','invalid HiGHS thin member')
        pin(child,h)
    add=[pin(build/'scipy-modules'/(n.replace('.','/')+'.cpython-315-wasm32-wasi.so'),h) for n,_,h in NATIVE]
    fit=pin(build/'scipy-build/scipy/interpolate/lib__fitpack.a','fb423b5180a57b5be6c15119127d1a377360e571733e11ce5ca50d1ac7350d6a')
    pin(fit.with_name('lib__fitpack.a.p')/'src___fitpack.cc.o','28eb4799f2ae30fae3d6bd578ec20c2dfcb311e5fb3165e53c76a041f326649a')
    add.append(fit)
    require(not set(map(str,add))&set(link),'duplicate interpolation archive')
    old_o=str(Path(link[8]).parent/'candidate-inittab.o')
    old_c=str(table.resolve())
    require(cc.count(old_c)==cc.count(old_o)==link.count(old_o)==link.count('-lc++')==1,'historical input paths or argv drift')
    require(sum(s.startswith('-Wl,-Map=') for s in link)==1,'link map drift')
    cc=[str(target/'candidate-inittab.c') if s==old_c else str(target/'candidate-inittab.o') if s==old_o else
        '-ffile-prefix-map='+str(target)+'=/lx-scipy-stats-splines-offline' if s.startswith('-ffile-prefix-map=') else s for s in cc]
    link[8]=str(target/'candidate-unmetered.wasm')
    link[link.index(old_o)]=str(target/'candidate-inittab.o')
    i=link.index('-lc++');link[i:i]=list(map(str,add))
    link=['-Wl,-Map='+str(target/'candidate.link.map') if s.startswith('-Wl,-Map=') else s for s in link]
    data=extend(table.read_bytes())
    with a.out.open('xb') as f:f.write(data)
    print(json.dumps({'scope':'static_plan_only','cwd':str(cwd),'compile':cc,'link':link,
      'verified_donor_files':599,'required_weak_gate':'179 archives, 18979 weak names, 0 unreviewed, 0 stale patterns',
      'expected_object_sha256':'aad43d88080800c9b2e3c38a780d92e80ee89db2114cdd04d1eec15c2d70fc4c',
      'expected_raw_sha256':'861734a77743af0613868109ff7b919bcd3634ff99952c45180a45738b8bf9ae',
      'expected_stripped_sha256':'697a8df546ba9c246531dfc4ee19f71ea6c3544b5733f22805e13435f73f8304',
      'expected_metered_sha256':'b57f044afec7fead569bba1f87a35d5c13529724ed2d1ed615cbe321d3388350'},indent=2))

if __name__=='__main__':
    try: main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        import sys
        print('plan refused: '+type(exc).__name__,file=sys.stderr)
        sys.exit(1)
