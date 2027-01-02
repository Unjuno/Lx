# Source-only callable contract for one real PyArrow20 host Cython codegen stage.
# The caller must first authenticate/extract all three official raw sources, and
# execute the returned commands with its existing selected known-release guard.
import hashlib,json,os,stat,sys
from pathlib import Path
ARROW_COMMIT='3ad0370a04ccdae638755b94c3c31c8760a11193'
ARROW_RAW=[17862661,'89efbbf852f5a1f79e9c99ab4c217e2eb7f991837c005cba2d4a2fbd35fad212']
NUMPY_RAW=[20866315,'9a94cf751c9ad8ebaa835bcd3d40dacf8534ad086b88c38029b65123c7999d2a']
CYTHON_WHEEL=[1349151,'9b24b5c8cd536946b62086fcafee6d5509d3f549f72d553d2336af87ffbe0da1']
NUMPY_PXD=[49586,'5ebeacf05054237c65c891ad5ba4ad63c700f77281f619adb18e363a50adea8b']
ARROW_LIB_PYX=[6080,'b0e6cbb7dcc42d2790664c8bdfbdcbf721e8daaba1972fee0213485f3692f5f0']
CYTHON_CMDLINE=[17159,'ef2e086447faf17bc4718695e3c6c1a6f84b876cc531da2d5e3e69da014e5f7a']
CYTHON_MAIN=[34995,'d23ce6b6add77741f3ca2503c589e1b1a92a17644cc0071edad4993755df2b57']
CAP=64*1024*1024
TOTAL_CAP=192*1024*1024
ROLE_CAP={'lib':96*1024*1024,'_fs':80*1024*1024,'_parquet':80*1024*1024}
RESERVE=603_979_776
MARGIN=16*1024*1024
# Candidate base modules. Optional stock module targets are added only for
# genuine actual dependency evidence; no omission is asserted formal.
BASE=('lib','_fs','_parquet')
OPTIONAL=('_compute','_acero','_dataset','_dataset_parquet','_feather','_csv','_json')
def need(c,m):
    if not c:raise ValueError(m)
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def stat9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,str(s.st_mtime_ns),str(s.st_ctime_ns)]
def identity_regular(p,cap,allow_stock_link_count=False):
    s=os.lstat(p);need(stat.S_ISREG(s.st_mode) and (allow_stock_link_count or s.st_nlink==1) and 0<s.st_size<=cap,'regular-size')
    f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(f,'rb') as h:
        a=stat9(os.fstat(h.fileno()));b=h.read(cap+1);z=stat9(os.fstat(h.fileno()))
    need(len(b)==s.st_size and a==z==stat9(s)==stat9(os.lstat(p)),'held-current-file')
    return {'path':str(p),'pin':pin(b),'stat9':a},b
def absroot(p):
    q=Path(p)
    need(q.is_absolute() and q.resolve(strict=True)==q and q.is_dir(),'owned-canonical-root')
    return q
def contained(q,root):
    return q.is_relative_to(root) and q!=root
def manifest_read(role,p,cap=CAP):
    root=absroot(role['root']);q=Path(p)
    need(q.is_absolute() and q.resolve(strict=True)==q and contained(q,root),'exact-source-path')
    rel=q.relative_to(root).as_posix();want=role['regularFiles'].get(rel)
    need(isinstance(want,list) and len(want)==2,'source-manifest-row')
    a,b=identity_regular(q,cap);need(a['pin']==want,'actual-source-body-pin')
    return a,b
def prep(spec):
    for name,want in [('arrow',ARROW_RAW),('numpy',NUMPY_RAW),('cython',CYTHON_WHEEL)]:
        role=spec['sourceRoles'][name];need(role['actualAuthenticatedRawPin']==want,'actual-official-raw-pin-'+name)
        need(role['actualCurrentSourceTreeReceiptPin'] and role['regularFiles'],'actual-source-manifest-'+name)
    A=spec['sourceRoles']['arrow'];N=spec['sourceRoles']['numpy'];C=spec['sourceRoles']['cython']
    ar=absroot(A['root'])/'python';nr=absroot(N['root']);cr=absroot(C['root'])
    need(ar.is_dir() and ar.resolve(strict=True)==ar,'arrow-python-root')
    pr,_=manifest_read(N,nr/'numpy'/'__init__.cython-30.pxd');need(pr['pin']==NUMPY_PXD,'numpy-versioned-pxd')
    a,_=manifest_read(C,cr/'Cython'/'Compiler'/'CmdLine.py');need(a['pin']==CYTHON_CMDLINE,'cython-cmdline')
    a,_=manifest_read(C,cr/'Cython'/'Compiler'/'Main.py');need(a['pin']==CYTHON_MAIN,'cython-main')
    a,_=manifest_read(A,ar/'pyarrow'/'lib.pyx');need(a['pin']==ARROW_LIB_PYX,'arrow-lib-pyx')
    H=spec['actualHostMetadata'];hp=Path(H['pythonPath'])
    h,_=identity_regular(hp,256*1024*1024,allow_stock_link_count=True);need(h['pin']==H['pythonPin'] and hp.resolve(strict=True)==hp,'actual-host-python')
    need(H['actualHostPlatform']!='wasi' and H['actualCythonVersion']=='3.3.0' and H['actualCythonImportPath']==str(cr/'Cython'/'__init__.py'),'actual-host-cython-metadata')
    need(H['knownOwnedRelease'] is True and type(H['rootRC']) is int and H['rootRC']==0,'actual-host-meta-terminal')
    mods=spec['selectedModules'];need(isinstance(mods,list) and mods[:3]==list(BASE) and len(mods)==len(set(mods)) and all(x in BASE+OPTIONAL for x in mods),'genuine-stock-module-roster')
    if len(mods)>3:need(spec.get('actualAdditionalModuleAuthorityPin'),'optional-module-actual-authority')
    out=absroot(spec['buildRoot']);need(out!=ar and not contained(out,ar),'distinct-owned-binary-root')
    need(0<=len(list(out.iterdir()))<=100,'bounded-binary-root')
    env={'PATH':str(hp.parent)+':/usr/bin:/bin','PYTHONPATH':str(cr),'PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1','LC_ALL':'C.UTF-8'}
    roles=[]
    for mod in mods:
        src=ar/'pyarrow'/(mod+'.pyx')
        source,_=manifest_read(A,src)
        outputs=[mod+'.cpp']+([mod+'.h',mod+'_api.h'] if mod=='lib' else [])
        for x in outputs+[mod+'.cpp.dep']:
            need(not os.path.lexists(out/x),'fresh-module-output')
        argv=[str(hp),'-m','cython','--cplus','-I',str(nr),'--depfile','--warning-errors','--no-c-in-traceback','-Xfreethreading_compatible=True','--directive','embedsignature=True','--working',str(ar),'--output-file',str(out/(mod+'.cpp')),str(src)]
        roles.append({'role':mod,'source':source,'argv':argv,'cwd':str(out),'env':env,'outputs':outputs,'depfile':mod+'.cpp.dep'})
    return {'schema':'lx-pyarrow20-stock-cython-generation-plan-v1','arrowCommit':ARROW_COMMIT,'cythonVersion':'3.3.0','numpyPxdSHA256':NUMPY_PXD[1],'actualSourceAuthorityPins':{k:spec['sourceRoles'][k]['actualCurrentSourceTreeReceiptPin'] for k in ['arrow','numpy','cython']},'actualHostMetadataPin':spec['actualHostMetadataPin'],'buildRoot':str(out),'roles':roles,'perFileCap':CAP,'totalInitialThreeCap':TOTAL_CAP,'perRoleReservationBytes':{m:ROLE_CAP.get(m,80*1024*1024) for m in mods},'actualActorsStarted':0}
def parse_depfile(body,working,target):
    lines=body.decode('utf-8','strict').splitlines()
    need(len(lines)>=2 and lines[0].endswith(': \\'),'cython-depfile-target')
    p=lines[0][:-3]
    need((working/p).resolve(strict=True)==target,'actual-depfile-output-target')
    paths=[]
    for i,line in enumerate(lines[1:]):
        need(line.startswith('  '),'cython-depline-indent')
        q=line[2:]
        if i<len(lines)-2:need(q.endswith(' \\'),'cython-depline-continuation');q=q[:-2]
        # Cython Utils.write_depfile escapes spaces. Other escapes are rejected.
        q=q.replace('\\ ',' ')
        need(q and '\\' not in q,'cython-depline-name')
        paths.append((working/q).resolve(strict=True))
    need(len(paths)==len(set(paths)) and len(paths)<=20000,'depfile-unique-bounded')
    return paths
def admit(spec,plan,known_roles,only_role=None):
    need(plan['schema']=='lx-pyarrow20-stock-cython-generation-plan-v1','plan')
    actual_plan_body=(json.dumps(plan,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
    need(pin(actual_plan_body)==spec['actualPlanPin'],'actual-exact-codegen-plan-pin')
    need(plan['actualSourceAuthorityPins']=={k:spec['sourceRoles'][k]['actualCurrentSourceTreeReceiptPin'] for k in ['arrow','numpy','cython']} and plan['actualHostMetadataPin']==spec['actualHostMetadataPin'],'current-source-and-host-receipts')
    A=spec['sourceRoles']['arrow'];N=spec['sourceRoles']['numpy'];C=spec['sourceRoles']['cython']
    roots=[(k,absroot(spec['sourceRoles'][k]['root'])) for k in ['arrow','numpy','cython']]
    out=absroot(plan['buildRoot'])
    selected=plan['roles'] if only_role is None else [x for x in plan['roles'] if x['role']==only_role]
    need((only_role is None or len(selected)==1) and len(known_roles)==len(selected) and spec['actualPlanPin'],'actual-role-roster')
    modules={};total=0;np_seen=False;np_rows={}
    for r,t in zip(selected,known_roles):
        need(t['role']==r['role'] and type(t['rc']) is int and t['rc']==0 and t['directWait'] is True and t['knownGroupRelease'] is True,'actual-generation-terminal')
        need(t['actualArgv']==r['argv'] and t['actualCwd']==r['cwd'] and t['actualEnv']==r['env'] and t['actualPlanPin']==spec['actualPlanPin'],'actual-generation-invocation')
        if only_role is not None:need(spec['actualSelectedRolePlanPin'] and t['actualRolePlanPin']==spec['actualSelectedRolePlanPin'],'actual-selected-sequential-role-admission')
        src,_=manifest_read(A,r['source']['path']);need(src['pin']==r['source']['pin'],'current-source-after')
        output={};role_bytes=0
        for fn in r['outputs']:
            a,b=identity_regular(out/fn,CAP if fn.endswith('.cpp') else 8*1024*1024);total+=a['pin'][0];role_bytes+=a['pin'][0]
            if only_role is None:need(total<=TOTAL_CAP if len(plan['roles'])==3 else total<=len(plan['roles'])*CAP,'total-output-cap')
            else:need(role_bytes<=ROLE_CAP.get(r['role'],80*1024*1024),'actual-role-output-cap')
            if fn.endswith('.cpp'):
                need(('PyInit_'+r['role']).encode() in b and ('pyarrow.'+r['role']).encode() in b,'generated-source-init-markers')
            output[fn]={'bytes':a['pin'][0],'sha256':a['pin'][1],'stat9':a['stat9']}
        df,db=identity_regular(out/r['depfile'],8*1024*1024)
        role_bytes+=df['pin'][0]
        if only_role is not None:need(role_bytes<=ROLE_CAP.get(r['role'],80*1024*1024),'actual-role-output-and-dep-cap')
        deps=parse_depfile(db,absroot(A['root'])/'python',out/(r['role']+'.cpp'))
        depsrows=[];seen_input=False
        for q in deps:
            found=[(k,root) for k,root in roots if contained(q,root)]
            need(len(found)==1,'dep-outside-genuine-source-roots')
            k,_=found[0];a,_=manifest_read(spec['sourceRoles'][k],q)
            depsrows.append({'role':k,**a})
            if str(q)==r['source']['path']:seen_input=True
            if k=='numpy':
                np_rows[str(q)]=a['pin']
                if q.name=='__init__.cython-30.pxd':
                    need(a['pin']==NUMPY_PXD,'actual-numpy-versioned-pxd-dependency');np_seen=True
        need(seen_input,'actual-pyx-dependency')
        modules[r['role']]={'source':r['source']['path'],'sourcePin':r['source']['pin'],'actualGenerationRC':0,'outputs':output,'actualKnownRelease':True,'actualTerminalReceiptPin':t['actualTerminalReceiptPin'],'actualRolePlanPin':t.get('actualRolePlanPin'),'actualDepfile':df,'actualDependencyRows':depsrows,'actualOutputAndDepfileBytes':role_bytes}
    # The stock sources may not cimport NumPy on this selected module set.
    # Do not fabricate a dependency merely to satisfy an expected count. Any
    # actual NumPy depfile path must belong to the admitted official source.
    return {'schema':'lx-pyarrow20-stock-cython-generation-v1','arrowCommit':ARROW_COMMIT,'cythonVersion':'3.3.0','numpyPxdSHA256':NUMPY_PXD[1],'modules':modules,'actualCodegenPlanPin':spec['actualPlanPin'],'actualSourceAuthorityPins':plan['actualSourceAuthorityPins'],'actualVersionedNumPyPxdUsed':np_seen,'actualNumPyDependencyRows':np_rows,'actualGenerationRoleOnly':only_role,'actualGeneratedCppAndHeadersOnly':True,'actualNativeCompiledPyInit':False,'actualLinkOrGuest':False}
def current_plan(spec,plan):
    b=(json.dumps(plan,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
    need(pin(b)==spec['actualPlanPin'],'exact-full-immutable-plan-current')
    need(plan['actualSourceAuthorityPins']=={k:spec['sourceRoles'][k]['actualCurrentSourceTreeReceiptPin'] for k in ['arrow','numpy','cython']} and plan['actualHostMetadataPin']==spec['actualHostMetadataPin'],'current-source-host-proof')
def prior_role_receipt(spec,plan,ref,expected):
    # Caller authenticates this exact completed role receipt and its full
    # owner-only remote backup/readback before supplying the reference.
    need(ref['role']==expected['role'] and ref['actualOwnerBackupFullRemoteVerified'] is True
         and ref['actualOwnerBackupPin'] and type(ref['actualOwnerBackupVersion']) is int and ref['actualOwnerBackupVersion']>=0,'owner-durable-role-authority')
    a,b=identity_regular(Path(ref['receiptPath']),4*1024*1024)
    need(a['pin']==ref['receiptPin'],'actual-completed-role-receipt-pin')
    d=json.loads(b);need(d['schema']=='lx-pyarrow20-stock-cython-generation-v1' and d['actualGenerationRoleOnly']==expected['role']
                         and d['actualCodegenPlanPin']==spec['actualPlanPin'] and d['actualSourceAuthorityPins']==plan['actualSourceAuthorityPins']
                         and set(d['modules'])=={expected['role']},'actual-completed-role-identity')
    m=d['modules'][expected['role']]
    need(m['source']==expected['source']['path'] and m['sourcePin']==expected['source']['pin']
         and type(m['actualGenerationRC']) is int and m['actualGenerationRC']==0
         and m['actualKnownRelease'] is True and set(m['outputs'])==set(expected['outputs'])
         and m['actualTerminalReceiptPin'] and m['actualRolePlanPin'],'actual-completed-role-result')
    return d,m
def role_plan(spec,plan,prior):
    current_plan(spec,plan)
    need(isinstance(prior,list) and len(prior)<len(plan['roles']),'sequential-prior-count')
    for ref,r in zip(prior,plan['roles']):prior_role_receipt(spec,plan,ref,r)
    r=plan['roles'][len(prior)]
    src,_=manifest_read(spec['sourceRoles']['arrow'],r['source']['path'])
    need(src['pin']==r['source']['pin'],'current-next-role-source')
    out=absroot(plan['buildRoot'])
    for fn in r['outputs']+[r['depfile']]:need(not os.path.lexists(out/fn),'next-role-output-fresh')
    cap=ROLE_CAP.get(r['role'],80*1024*1024)
    f=os.statvfs(out);free=f.f_bavail*f.f_frsize
    need(free>=RESERVE+MARGIN+cap,'next-role-actual-free-precharge')
    return {'actualFullPlanPin':spec['actualPlanPin'],'nextSingleRole':r,'actualPriorDurableRoles':len(prior),'actualFree':free,'roleHardReservationBytes':cap,'reserveBytes':RESERVE,'marginBytes':MARGIN,'noActorStarted':True}
def merge_roles(spec,plan,refs):
    current_plan(spec,plan)
    need(len(refs)==len(plan['roles']),'actual-all-role-count')
    modules={};np_seen=False;np_rows={};p=[]
    for ref,r in zip(refs,plan['roles']):
        d,m=prior_role_receipt(spec,plan,ref,r)
        modules[r['role']]=m
        np_seen=np_seen or d['actualVersionedNumPyPxdUsed']
        for q,body_pin in d['actualNumPyDependencyRows'].items():
            need(q not in np_rows or np_rows[q]==body_pin,'same-source-dependency-pin-across-roles')
            np_rows[q]=body_pin
        p.append({'role':ref['role'],'receiptPin':ref['receiptPin'],'actualOwnerBackupPin':ref['actualOwnerBackupPin'],'actualOwnerBackupVersion':ref['actualOwnerBackupVersion']})
    return {'schema':'lx-pyarrow20-stock-cython-generation-v1','arrowCommit':ARROW_COMMIT,'cythonVersion':'3.3.0','numpyPxdSHA256':NUMPY_PXD[1],'modules':modules,'actualCodegenPlanPin':spec['actualPlanPin'],'actualSourceAuthorityPins':plan['actualSourceAuthorityPins'],'actualVersionedNumPyPxdUsed':np_seen,'actualNumPyDependencyRows':np_rows,'actualPerRoleCompletedReceipts':p,'actualGeneratedCppAndHeadersOnly':True,'actualCurrentAllOutputsBeforeNativeCompileH':True,'actualNativeCompiledPyInit':False,'actualLinkOrGuest':False}
def main():
    need(len(sys.argv) in (3,5,6),'usage plan spec | role-plan spec full-plan prior-receipts | admit-role spec full-plan known-single-role-receipts role | merge-roles spec full-plan owner-role-receipts | admit spec full-plan all-role-receipts')
    mode=sys.argv[1]
    def j(p):
        with open(p,'r',encoding='utf-8') as h:return json.load(h)
    spec=j(sys.argv[2])
    if mode=='plan' and len(sys.argv)==3:result=prep(spec)
    elif mode=='admit' and len(sys.argv)==5:result=admit(spec,j(sys.argv[3]),j(sys.argv[4]))
    elif mode=='role-plan' and len(sys.argv)==5:result=role_plan(spec,j(sys.argv[3]),j(sys.argv[4]))
    elif mode=='admit-role' and len(sys.argv)==6:result=admit(spec,j(sys.argv[3]),j(sys.argv[4]),only_role=sys.argv[5])
    elif mode=='merge-roles' and len(sys.argv)==5:result=merge_roles(spec,j(sys.argv[3]),j(sys.argv[4]))
    else:raise ValueError('mode')
    print(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
