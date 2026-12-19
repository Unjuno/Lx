"""Seal the original no-plot LTI step profile without eagerly importing unused APIs."""
import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
from struct import unpack
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'legacy-control-step'
RULES={
 'control/frdata.py': {
    'from scipy.interpolate import splev, splprep': {
        'splprep': ('from scipy.interpolate import splprep', {'__init__'}),
        'splev': ('from scipy.interpolate import splev', {'eval'}),
    },
 },
 'control/statesp.py': {
    'from scipy.signal import StateSpace as signalStateSpace': {
        'signalStateSpace': ('from scipy.signal import StateSpace as signalStateSpace', {'returnScipySignalLTI'}),
    },
    'from scipy.signal import cont2discrete': {
        'cont2discrete': ('from scipy.signal import cont2discrete', {'sample'}),
    },
 },
 'control/xferfcn.py': {
    'from scipy.signal import TransferFunction as signalTransferFunction': {
        'signalTransferFunction': ('from scipy.signal import TransferFunction as signalTransferFunction', {'returnScipySignalLTI'}),
    },
    'from scipy.signal import cont2discrete, tf2zpk, zpk2tf': {
        'cont2discrete': ('from scipy.signal import cont2discrete', {'sample'}),
        'tf2zpk': ('from scipy.signal import tf2zpk', {'__str__','_repr_html_','_common_den','_c2d_matched'}),
        'zpk2tf': ('from scipy.signal import zpk2tf', {'_c2d_matched','zpk'}),
    },
 },
 'control/timeresp.py': {
    'from scipy.linalg import eig, eigvals, matrix_balance, norm': {
        n: ('from scipy.linalg import '+n, {'_ideal_tfinal_and_dt'})
        for n in ('eig','eigvals','matrix_balance','norm')
    },
 },
 'control/mateqn.py': {
    'from scipy.linalg import eigvals, solve': {
        'eigvals': ('from scipy.linalg import eigvals', {'dare'}),
        'solve': ('from scipy.linalg import solve', {'care','dare'}),
    },
 },
}

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def numerical_ast(data):
    class DropImports(ast.NodeTransformer):
        def visit_Import(self, node):
            return None
        def visit_ImportFrom(self, node):
            return None
    return ast.dump(DropImports().visit(ast.parse(data)),include_attributes=False)

def defer(raw,name,plan):
    """Move the existing imports only, to the pinned functions that use them."""
    lines=raw.decode('utf-8').splitlines(keepends=True)
    parsed=ast.parse(raw,filename=name)
    removed=set()
    want={}
    for line,targets in plan.items():
        hits=[x.lineno for x in parsed.body if isinstance(x,ast.ImportFrom)
              and x.lineno==x.end_lineno and lines[x.lineno-1].strip()==line]
        need(len(hits)==1 and not (want.keys()&targets.keys()),'unexpected original import: '+name)
        removed.add(hits[0]); want.update(targets)

    class Sites(ast.NodeVisitor):
        def __init__(self):
            self.stack=[]
            self.at={x:set() for x in want}
        def visit_FunctionDef(self,node):
            self.stack.append(node)
            self.generic_visit(node)
            self.stack.pop()
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load) and node.id in want:
                need(self.stack and self.stack[-1].name in want[node.id][1],
                     'unexpected eager or new import use: '+node.id)
                self.at[node.id].add(self.stack[-1])

    m=Sites()
    m.visit(parsed)
    inserted={}
    count=0
    for alias,uses in m.at.items():
        statement,expected=want[alias]
        need(len(uses)==len(expected) and {fn.name for fn in uses}==expected,
             'import use sites changed: '+alias)
        for node in uses:
            body=node.body
            first=body[1] if ast.get_docstring(node,clean=False) is not None else body[0]
            source=lines[first.lineno-1]
            indent=source[:len(source)-len(source.lstrip(' '))]
            need(first.col_offset==len(indent) and len(indent)>=4,'unexpected function indentation')
            at=inserted.setdefault(first.lineno,set())
            row=indent+statement+'\n'
            count+=row not in at
            at.add(row)
    patched=''.join(''.join(sorted(inserted.get(i,())))+('' if i in removed else line)
                    for i,line in enumerate(lines,1)).encode('utf-8')
    need(numerical_ast(raw)==numerical_ast(patched),'non-import code changed')
    return patched,count

def decode_profile(body, report):
    need(body[:8]==b'LXDIR001' and len(body)==report['directory_bytes'],
         'wrong existing nonplot profile')
    h=unpack('>I',body[8:12])[0]
    layout=json.loads(body[12:12+h])
    need(12+h<len(body) and layout['schema']=='lx.directory/v1','old profile manifest')
    position=12+h
    items={}
    for row in layout['files']:
        name,n=row['path'],row['bytes']
        need(name not in items and 0<=n<=1024**2 and position+n<=len(body),'old profile member')
        items[name]=body[position:position+n]
        position+=n
    need(position==len(body) and len(items)==report['directory_files'],'old profile entries')
    return items

def create(upstream):
    builder=OLD/'prepare_scoped_step.py'
    need(sha1_git(builder.read_bytes())=='180f6f0be2ebe4dcf2d8c504eff90d85901a7c4b',
         'old nonplot profile recipe changed')
    module=runpy.run_path(str(builder))
    old,report=module['prepare'](upstream)
    sources=decode_profile(old,report)
    details={}
    for name,plan in RULES.items():
        sources[name],details[name]=defer(sources[name],name,plan)
    original=(OLD/'lx_legacy_control_step.py').read_bytes()
    need(sha1_git(original)=='f79c7bfe4cf3d8591b0a0a1cf15aadd90d5753d8','original workload changed')
    sources['lx_legacy_control_step.py']=original
    need(len(sources)<=128 and sum(map(len,sources.values()))<=2*1024**2,'Project capacity')
    out=BytesIO()
    with ZipFile(out,'w',compression=ZIP_DEFLATED,compresslevel=9) as zip_out:
        for name,body in sorted(sources.items()):
            if name.endswith('.py'):
                compile(body,name,'exec')
            z=ZipInfo(name)
            z.create_system=3
            z.external_attr=0o100444<<16
            zip_out.writestr(z,body,compress_type=ZIP_DEFLATED,compresslevel=9)
    project=out.getvalue()
    need(0<len(project)<=256*1024,'Project ZIP exceeds ordinary v59 cap')
    with ZipFile(BytesIO(project)) as z:
        need(z.testzip() is None and z.namelist()==sorted(sources) and
             all(z.read(name)==data for name,data in sources.items()),'Project roundtrip')
    return project,{'schema':'lx.control-old-continuous-project/v1',
                    'upstream_commit':report['upstream_commit'],'scoped_parent_sha256':sha256(old).hexdigest(),
                    'bytes':len(project),'sha256':sha256(project).hexdigest(),'members':len(sources),
                    'only_deferred_imports_by_file':details,'old_program_sha256':sha256(original).hexdigest(),
                    'wasi_executions':0}

def sha1_git(raw):
    from hashlib import sha1
    return sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('upstream',type=Path)
    parser.add_argument('new_project',type=Path)
    args=parser.parse_args()
    blob,record=create(args.upstream)
    with args.new_project.open('xb') as f:
        f.write(blob)
    print(json.dumps(record,sort_keys=True))
