"""Offline, operation-scoped evidence catalog. Never selects or submits a job."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/'recovery/library-compat'
BUILD='a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa'
ZIP_SHA='7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3'
WASM_SHA='03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652'
SCOPE='local_worker_memory_storage_real_wasi'

# Each entry is (distribution, probe, operation, evidence role).
# Explicit allowlist prevents counting generic contract/benchmark cases as libraries.
GROUPS=[
 ('wheel-lock.json','verification-outputs-regression.jsonl','zip',[
  ('six','six','ensure_text'),('decorator','decorator','decorator wrapper'),('iniconfig','iniconfig','INI parse'),
  ('more-itertools','more-itertools','chunked'),('attrs','attrs','define and asdict'),('toolz','toolz','pipe'),
  ('packaging','packaging','version specifier'),('pyparsing','pyparsing','numeric token parse'),('simpy','simpy','event timeout'),
  ('pydot','pydot','DOT edge parse'),('quantities','quantities','unit rescale'),('tomlkit','tomlkit','TOML parse'),
  ('typing-extensions','typing-extensions','Annotated origin'),('patsy','patsy','design matrix'),('emcee','emcee','short ensemble MCMC'),
  ('lark','lark-resources','grammar resource and parse')]),
 ('extra-wheel-lock.json','verification-outputs-extra-regression.jsonl','zip',[
  ('munkres','munkres','assignment cost'),('hilbertcurve','hilbertcurve','point/distance inverse'),('pyquaternion','pyquaternion','3D rotation'),
  ('multipledispatch','multipledispatch','typed dispatch'),('pypng','pypng','PNG bytes roundtrip'),('jsonpatch','jsonpatch','JSON patch'),
  ('jsonpointer','jsonpatch','pointer resolution','dependency_operation'),('markdown-it-py','markdown-it-py','Markdown render'),
  ('mdurl','markdown-it-py','import in rendering probe','dependency_import'),('natsort','natsort','natural sort'),
  ('asteval','asteval','arithmetic expression'),('affine','affine','affine transform inverse'),('geojson','geojson','feature roundtrip'),
  ('textdistance','textdistance','Levenshtein'),('pyDOE3','pyDOE3','factorial design')]),
 ('directory-wheel-lock.json','verification-outputs-directory-regression.jsonl','directory',[
  ('textdistance','textdistance','Levenshtein'),('periodictable','periodictable','element mass and X-ray factors'),
  ('cma','cma','short CMA-ES ask/tell'),('pygad','pygad','two generations'),('cloudpickle','cloudpickle','serialize test callable'),
  ('importlib-resources','importlib-resources','package resource read')]),
 ('extended-wheel-lock.json','verification-extended-libraries.jsonl','directory',[
  ('openpyxl','openpyxl','XLSX write'),('openpyxl','openpyxl-read','XLSX read-only'),('xlsxwriter','xlsxwriter','in-memory XLSX write'),
  ('pypdf','pypdf','blank page write/read'),('construct','construct','binary struct roundtrip'),('fastjsonschema','fastjsonschema','schema validation'),
  ('scikit-opt','scikit-opt','short genetic algorithm'),('platypus-opt','platypus-opt','short NSGA-II'),
  ('numdifftools','numdifftools','numerical derivative'),('scikit-fuzzy','scikit-fuzzy','triangular membership')]),
 ('more-wheel-lock.json','verification-more-libraries.jsonl','directory',[
  ('geographiclib','geographiclib','WGS84 inverse geodesic'),('colorspacious','colorspacious','sRGB/CIELab roundtrip'),
  ('svgpathtools','svgpathtools','SVG line length and midpoint'),('numpy-financial','numpy-financial','NPV and payment'),
  ('pyformlang','pyformlang','DFA acceptance'),('imageio','imageio','PNG bytes roundtrip'),('pygeoif','pygeoif','polygon bounds'),
  ('anytree','anytree','tree traversal'),('pygtrie','pygtrie','longest prefix'),('json5','json5','JSON5 parse'),('xmltodict','xmltodict','XML roundtrip'),
  ('marshmallow','marshmallow','schema load and reject'),('pycparser','pycparser','C function AST'),('sqlparse','sqlparse','SQL statement parse'),
  ('cachetools','cachetools','LRU eviction'),('boltons','boltons','chunked'),('unidecode','unidecode','transliteration'),
  ('tomli-w','tomli-w','TOML roundtrip'),('webcolors','webcolors','color name and RGB')])]
REASONS={('textdistance','zip'):'requires a real resource path',('pydoe3','zip'):'scipy.stats missing',
         ('openpyxl','directory','openpyxl'):'temporary file required; read-only profile',('numdifftools','directory'):'scipy.ndimage missing'}

def normalize(s):
    return re.sub(r'[-_.]+','-',s).lower()

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def read_evidence(root, filename):
    raw=(root/filename).read_bytes(); rows=[json.loads(x) for x in raw.splitlines()]
    if not rows or rows[0].get('kind')!='environment': raise ValueError('missing environment: '+filename)
    env=rows[0]
    if (env.get('runtime_build'),env.get('python_zip_sha256'),env.get('wasm_sha256'),env.get('scope'))!=(BUILD,ZIP_SHA,WASM_SHA,SCOPE):
        raise ValueError('wrong evidence environment: '+filename)
    return rows,sha(raw)

def build_catalog(root=ROOT):
    root=Path(root); entries=[]; evidence={}
    for lockfile,filename,route,probes in GROUPS:
        pins={normalize(x['name']):x for x in json.loads((root/lockfile).read_text())}
        rows,hash_=read_evidence(root,filename); evidence[filename]=hash_
        for dist,probe,operation,*role in probes:
            name=normalize(dist); pin=pins[name]
            matches=[(i+1,r) for i,r in enumerate(rows) if r.get('kind')=='case' and r.get('name')==probe]
            if len(matches)!=1: raise ValueError('ambiguous case: '+probe)
            line,case=matches[0]
            if route=='directory':
                verdicts=[r for r in rows if r.get('kind')=='library_verdict' and r.get('name')==probe]
                if len(verdicts)!=1: raise ValueError('ambiguous verdict: '+probe)
                v=verdicts[0]; m=case['manifest']; result=case['result']; passed=v['pass']
                if m['runtime_build']!=BUILD or v['sha256']!=m['directory_dependency_id']: raise ValueError('mismatched directory: '+probe)
                ids=[m['directory_dependency_id'],*m.get('dependency_ids',[])]; source=m['source_sha256']
                valid=(case['state']=='succeeded' and result['exit_code']==0 and result['stdout_truncated'] is False and result['stderr_truncated'] is False and result['stdout']==probe+' ok\n')
                fuel=result['fuel_used']; size=v['bytes']
            else:
                passed=case['pass']; ids=case['dependency_ids'];source=case['source_sha256'];fuel=case['fuel_used'];size=None
                valid=(case['state']=='succeeded' and case['exit_code']==0 and case['stop_observed'] is True and case['stdout']==probe+' ok\n')
            if type(passed) is not bool or passed!=valid or case['guest_starts']!=1 or not ids or any(not re.fullmatch('[0-9a-f]{64}',x) for x in [source,*ids]):
                raise ValueError('invalid behavior evidence: '+probe)
            e={'distribution':name,'version':pin['version'],'wheel_sha256':pin['sha256'],'lockfile':lockfile,
               'operation':operation,'role':role[0] if role else 'primary_operation','route':route,'probe':probe,
               'verdict':'pass' if passed else 'fail','runtime_build':BUILD,'evidence_file':filename,'evidence_line':line,
               'source_sha256':source,'bundle_ids':ids,'observed_fuel':fuel}
            if size is not None:e['directory_bytes']=size
            if not passed:e['reason']=REASONS.get((name,route,probe),REASONS.get((name,route),'fixed probe failed'))
            entries.append(e)
    # Preparation rejections are not guest executions or blanket runtime failures.
    for lockfile,filename,route in [('more-wheel-lock.json','more-preparation-screen.json','directory'),('extra-wheel-lock.json','extra-preparation-screen.json','zip')]:
        raw=(root/filename).read_bytes(); evidence[filename]=sha(raw)
        pins={normalize(x['name']):x for x in json.loads((root/lockfile).read_text())}
        for r in json.loads(raw):
            name=normalize(r['name']);pin=pins[name]
            entries.append({'distribution':name,'version':pin['version'],'wheel_sha256':pin['sha256'],'lockfile':lockfile,
                'operation':'bundle preparation','role':'preparation','route':route,'verdict':'preparation_rejected',
                'runtime_build':None,'evidence_file':filename,'reason':r['reason']})
    entries.sort(key=lambda x:(x['distribution'],x['route'],x['operation'],x['verdict']))
    return {'schema':'lx.library_evidence/v1','scope':SCOPE,'runtime_build':BUILD,'python_zip_sha256':ZIP_SHA,'wasm_sha256':WASM_SHA,
            'hosted_verified':False,'unique_passing_distributions':len({(r['distribution'],r['version']) for r in entries if r['verdict']=='pass'}),
            'evidence_sha256':evidence,'entries':entries}

def lookup(catalog,name,version=None,route=None,build=None):
    rows=[r for r in catalog['entries'] if r['distribution']==normalize(name) and (version is None or r['version']==version) and (route is None or r['route']==route)]
    status='unverified_build' if build is not None and build!=catalog['runtime_build'] else 'local_evidence_only' if rows else 'not_tested'
    return {'status':status,'hosted_verified':False,'requested_build':build,'evidence_build':catalog['runtime_build'],'entries':rows,
            'note':'Specific recorded probes only. No live compatibility or job admission decision.'}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('name',nargs='?');p.add_argument('--version');p.add_argument('--route',choices=('zip','directory'));p.add_argument('--build');p.add_argument('--check',action='store_true')
    a=p.parse_args(argv);c=build_catalog()
    if a.check:
        if a.name or a.version or a.route or a.build:p.error('--check takes no filters')
        if json.loads((ROOT/'library-catalog.json').read_text())!=c:raise SystemExit('catalog differs from evidence')
        print('catalog matches evidence');return 0
    if not a.name and (a.version or a.route or a.build):p.error('filters require a distribution name')
    out=lookup(c,a.name,a.version,a.route,a.build) if a.name else c
    print(json.dumps(out,indent=2,ensure_ascii=False,sort_keys=True))
    return 3 if out.get('status') in ('unverified_build','not_tested') else 0

if __name__=='__main__':raise SystemExit(main())
