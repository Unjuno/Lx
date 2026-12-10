"""Numerical Python profile for the owner-only Site. Not a general OS sandbox."""
import ast
import json
import math
import re
import sys
import numpy as _np

_FILENAME = '<l1-site-job>'
_NAMES = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,31}\Z')
_NP_NAMES = {'array', 'dot', 'matmul', 'sum', 'mean', 'std', 'max', 'min'}
_LINALG_NAMES = {'solve', 'norm', 'det'}
_BUILTINS = {'print', 'range', 'len', 'sum', 'min', 'max', 'abs'}
_RESERVED = _BUILTINS | {'np', 'inputs'}
_AST = (ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.For, ast.If, ast.Pass,
        ast.Break, ast.Continue, ast.FunctionDef, ast.arguments, ast.arg, ast.Return,
        ast.Load, ast.Store, ast.Name, ast.Constant, ast.List, ast.Tuple, ast.Subscript,
        ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.Call, ast.Attribute,
        ast.Add, ast.Sub, ast.Mult, ast.MatMult, ast.Div, ast.FloorDiv, ast.Mod, ast.UAdd, ast.USub,
        ast.Not, ast.And, ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
        ast.Import, ast.alias)
class Rejected(ValueError):
    pass

def number(x):
    if type(x) not in (int,float) or abs(x)>1e15 or not math.isfinite(x):
        raise Rejected('number_out_of_range')
    return x

def checked(value, depth=0):
    if depth>4:
        raise Rejected('array_depth')
    if type(value) in (list,tuple):
        if len(value)>128:
            raise Rejected('array_length')
        return [checked(x,depth+1) for x in value]
    if type(value) is bool or value is None:
        return value
    if type(value) is str:
        if len(value)>160:
            raise Rejected('text_limit')
        return value
    return number(value)

def binop(op,x,y):
    if op=='MatMult': return _out_array(_np.matmul(_array(x),_array(y)))
    x,y=number(x),number(y)
    if op=='Add': r=x+y
    elif op=='Sub': r=x-y
    elif op=='Mult': r=x*y
    elif op=='Div': r=x/y
    elif op=='FloorDiv': r=x//y
    else:r=x%y
    return number(r)

def unary(op,x):
    return number(-number(x) if op=='USub' else number(x))

def small_range(*a):
    if not 1<=len(a)<=3 or any(type(x) is not int or abs(x)>100000 for x in a):
        raise Rejected('range_bounds')
    r=range(*a)
    if len(r)>300:raise Rejected('range_bounds')
    return r

def vector(x):
    if type(x) not in (tuple,list) or not 1<=len(x)<=128:
        raise Rejected('numeric_vector_required')
    return [number(i) for i in x]

def _array(x):
    if type(x) is _np.ndarray:
        a=x
    elif type(x) in (tuple,list):
        a=_np.asarray(checked(x),dtype=_np.float64)
    else:
        raise Rejected('numeric_array_required')
    if a.ndim not in (1,2) or not 1 <= a.size <= 4096 or any(d>64 for d in a.shape):
        raise Rejected('array_shape_limit')
    if not _np.isfinite(a).all() or _np.any(_np.abs(a)>1e15):
        raise Rejected('number_out_of_range')
    return a

def _out_array(a):
    return _array(a) if type(a) is _np.ndarray else number(float(a))

class _NumericalLinearAlgebra:
    @staticmethod
    def solve(a,b):return _out_array(_np.linalg.solve(_array(a),_array(b)))
    @staticmethod
    def norm(a):return number(float(_np.linalg.norm(_array(a))))
    @staticmethod
    def det(a):return number(float(_np.linalg.det(_array(a))))

class _NumericalNumpy:
    linalg=_NumericalLinearAlgebra()
    @staticmethod
    def array(x):return _array(x)
    @staticmethod
    def dot(a,b):return _out_array(_np.dot(_array(a),_array(b)))
    @staticmethod
    def matmul(a,b):return _out_array(_np.matmul(_array(a),_array(b)))
    @staticmethod
    def sum(x):return number(float(_np.sum(_array(x))))
    @staticmethod
    def mean(x):return number(float(_np.mean(_array(x))))
    @staticmethod
    def std(x):return number(float(_np.std(_array(x))))
    @staticmethod
    def min(x):return number(float(_np.min(_array(x))))
    @staticmethod
    def max(x):return number(float(_np.max(_array(x))))

def inspect(tree):
    nodes=list(ast.walk(tree))
    if len(nodes)>350:raise Rejected('program_too_complex')
    functions={x.name for x in tree.body if isinstance(x,ast.FunctionDef)}
    if len(functions)>12:raise Rejected('function_limit')
    def field(n, allow_reserved=False):
        if not _NAMES.fullmatch(n) or not allow_reserved and n in _RESERVED:
            raise Rejected('identifier_not_allowed')
    for n in nodes:
        if not isinstance(n,_AST):
            raise Rejected('unsupported_syntax')
        if isinstance(n,ast.Name):
            field(n.id, not isinstance(n.ctx,ast.Store))
        elif isinstance(n,ast.Constant):
            checked(n.value)
        elif isinstance(n,ast.Assign):
            if len(n.targets)!=1 or not isinstance(n.targets[0],ast.Name):raise Rejected('assignment_target')
        elif isinstance(n,ast.AugAssign):
            if not isinstance(n.target,ast.Name):raise Rejected('assignment_target')
        elif isinstance(n,ast.For):
            it=n.iter
            if not isinstance(n.target,ast.Name) or not isinstance(it,ast.Call) or not isinstance(it.func,ast.Name) or it.func.id!='range':
                raise Rejected('only_bounded_range_for')
        elif isinstance(n,ast.Attribute):
            direct=isinstance(n.value,ast.Name) and n.value.id=='np' and n.attr in _NP_NAMES|{'linalg'}
            nested=isinstance(n.value,ast.Attribute) and n.value.attr=='linalg' and isinstance(n.value.value,ast.Name) and n.value.value.id=='np' and n.attr in _LINALG_NAMES
            if not (direct or nested):raise Rejected('attribute_not_allowed')
        elif isinstance(n,ast.FunctionDef):
            field(n.name)
            a=n.args
            if n not in tree.body or n.decorator_list or n.returns or getattr(n,'type_params',[]) or a.defaults or a.kw_defaults or a.kwonlyargs or a.posonlyargs or a.vararg or a.kwarg or len(a.args)>8:
                raise Rejected('function_form')
        elif isinstance(n,ast.arg):
            field(n.arg)
            if n.annotation:raise Rejected('annotations_not_allowed')
        elif isinstance(n,ast.Call):
            f=n.func
            if n.keywords or len(n.args)>10 or not (isinstance(f,ast.Attribute) or isinstance(f,ast.Name) and f.id in _BUILTINS|functions):
                raise Rejected('call_not_allowed')
        elif isinstance(n,ast.Import):
            if len(n.names)!=1 or n.names[0].name!='numpy' or n.names[0].asname!='np':
                raise Rejected('only_numpy_import')

class Rewrite(ast.NodeTransformer):
    def visit_Import(self,n):return ast.copy_location(ast.Pass(),n)
    def visit_BinOp(self,n):
        self.generic_visit(n)
        return ast.copy_location(ast.Call(ast.Name('_l1_bin',ast.Load()),[ast.Constant(type(n.op).__name__),n.left,n.right],[]),n)
    def visit_UnaryOp(self,n):
        self.generic_visit(n)
        if isinstance(n.op,ast.Not):return n
        return ast.copy_location(ast.Call(ast.Name('_l1_unary',ast.Load()),[ast.Constant(type(n.op).__name__),n.operand],[]),n)
    def visit_AugAssign(self,n):
        return ast.copy_location(ast.Assign([n.target],self.visit_BinOp(ast.copy_location(ast.BinOp(ast.Name(n.target.id,ast.Load()),n.op,n.value),n))),n)

def l1_job_run(raw):
    lines=[]
    def emit(*a):
        if len(lines)>=24:raise Rejected('stdout_limit')
        line=' '.join(str(checked(_array(x).tolist()) if type(x) is _np.ndarray else checked(x)) for x in a)
        if len(line)>256:raise Rejected('stdout_limit')
        lines.append(line)
    budget=5000
    def trace(frame,event,arg):
        nonlocal budget
        if frame.f_code.co_filename!=_FILENAME:return None
        if event in ('line','call'):
            budget-=1
            if budget<0:raise Rejected('instruction_budget')
        return trace
    def bounded_len(x):
        if type(x) not in (tuple,list,str) or len(x)>160:raise Rejected('length_type')
        return len(x)
    def scalar(x):return type(x) in (int,float)
    def safe_reduce(f,x):return number(f(vector(x)))
    def safe_index(x,i):
        if type(x) not in (tuple,list,str) or type(i) is not int or abs(i)>=len(x):raise Rejected('bad_index')
        return x[i]
    def result(exit_code,err=''):
        s=('\n'.join(lines)+'\n') if lines else ''
        return json.dumps(dict(stdout=s[:4000],stderr=err,exit_code=exit_code,runtime='site_worker',language='site-python',numpy_version=_np.__version__))
    try:
        j=json.loads(raw)
        code=j['code']
        if not isinstance(code,str) or not code.strip() or len(code.encode('utf-8'))>16384:raise Rejected('source_limit')
        vals=j.get('inputs',{})
        if type(vals) is not dict or len(vals)>16 or any(not _NAMES.fullmatch(k) or k in _RESERVED for k in vals):raise Rejected('inputs_not_allowed')
        if len(raw.encode('utf-8'))>100*1024:raise Rejected('input_limit')
        tree=ast.parse(code,filename=_FILENAME)
        inspect(tree)
        tree=ast.fix_missing_locations(Rewrite().visit(tree))
        lib={'print':emit,'range':small_range,'len':bounded_len,'sum':lambda x:safe_reduce(sum,x),
             'min':lambda x:safe_reduce(min,x),'max':lambda x:safe_reduce(max,x),'abs':lambda x:number(abs(number(x)))}
        env={'__builtins__':lib,'_l1_bin':binop,'_l1_unary':unary,'np':_NumericalNumpy()}
        # Only plain validated data enters user locals.
        env.update({k:checked(v) for k,v in vals.items()})
        old=sys.gettrace()
        try:
            sys.settrace(trace)
            exec(compile(tree,_FILENAME,'exec',dont_inherit=True,optimize=0),env,env)
        finally:
            sys.settrace(old)
        return result(0)
    except Rejected as e:return result(1,str(e))
    except Exception as e:return result(1,type(e).__name__)
