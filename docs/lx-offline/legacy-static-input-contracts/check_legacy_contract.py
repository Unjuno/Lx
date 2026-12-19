"""Read pinned legacy fixtures and check named source-model contracts; never execute input code.

This checks selected literal models and call arguments, not semantic equivalence,
actual control flow, package identity, or any hosted result.
"""
import argparse
import ast
from hashlib import sha1, sha256
import json
from pathlib import Path

COMMIT = "eb36f74e482edd41fbb5911754a28160037a12a3"
BASE = "a9b74f42da4dac0622629972c12086c723a3c7e3"
ENGINEERING = "9dcc95172a91a5078c9d941d3acd489f8278524e"
SOURCES={"highs":("verify_linux_cpu.py",BASE),
         "poisson-fem":("verify_engineering.py",ENGINEERING),
         "salib":("verify_engineering.py",ENGINEERING),
         "control":("verify_engineering.py",ENGINEERING)}


def demand(condition, reason):
    if not condition:
        raise ValueError(reason)


def bounded(path):
    with path.open("rb") as stream: raw=stream.read(131073)
    demand(0<len(raw)<=131072,"source size not admitted")
    return raw


def git_blob(raw):
    return sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()


def named_assignment(nodes,name):
    pairs=[n.value for n in nodes if isinstance(n,ast.Assign) and
           any(isinstance(z,ast.Name) and z.id==name for z in n.targets)]
    demand(len(pairs)==1,"expected one top-level assignment: "+name)
    return pairs[0]


def old_fixture(raw,case):
    filename,pin=SOURCES[case]
    demand(git_blob(raw)==pin,"old verifier bytes do not match pinned "+filename)
    root=ast.parse(raw,filename=filename)
    items=named_assignment(root.body,"CASES")
    demand(isinstance(items,ast.List),"unexpected case catalog")
    matches=[it.elts[1] for it in items.elts if isinstance(it,ast.Tuple) and len(it.elts)==2 and
             isinstance(it.elts[0],ast.Constant) and it.elts[0].value==case]
    demand(len(matches)==1,"expected one legacy fixture: "+case)
    value=matches[0]
    if isinstance(value,ast.Name):
        value=named_assignment(root.body,value.id)
    demand(isinstance(value,ast.Constant) and type(value.value) is str,"dynamic fixture not admitted")
    return value.value


def qual(a):
    if isinstance(a,ast.Name):return a.id
    if isinstance(a,ast.Attribute):return qual(a.value)+"."+a.attr
    return ""


def calls(root,f):
    return sorted((n for n in ast.walk(root) if isinstance(n,ast.Call) and f(qual(n.func))),
                  key=lambda x:(x.lineno,x.col_offset))


def one_call(root,name):
    result=calls(root,lambda f:f==name)
    demand(len(result)==1,"expected one call: "+name)
    return result[0]


def safe_argument(x,bound):
    if isinstance(x,ast.Name) and x.id in bound:return bound[x.id]
    if isinstance(x,ast.Attribute) and qual(x) in ("highspy.kHighsInf","hi.kHighsInf"):
        return {"legacy_infinite_upper":True}
    try:
        a=ast.literal_eval(x)
    except (ValueError,TypeError,SyntaxError) as e:
        raise ValueError("nonliteral model argument") from e
    def clean(v):
        if type(v) in (int,float,str) or v is None:return v
        if type(v) in (list,tuple):return [clean(y) for y in v]
        raise ValueError("invalid model literal")
    return clean(a)


def input_args(c,bound):
    demand(all(k.arg is not None for k in c.keywords),"dynamic kwargs not admitted")
    return [list(map(lambda x:safe_argument(x,bound),c.args)),
            {k.arg:safe_argument(k.value,bound) for k in c.keywords}]


def highspy_model(tree,bound):
    names=("addVar","changeColCost","addRow")
    cs=calls(tree,lambda n:n.split(".")[-1] in names)
    demand(tuple(qual(x.func).split(".")[-1] for x in cs)==names,"missing, duplicate or reordered model operations")
    receivers={qual(c.func.value) for c in cs if isinstance(c.func,ast.Attribute)}
    demand(len(receivers)==1 and None not in receivers and "" not in receivers,"model operations on different receivers")
    return {key:input_args(call,bound) for key,call in zip(names,cs,strict=True)}


def fixed_highs(old,new):
    expected=highspy_model(old,{})
    helpers=[n for n in new.body if isinstance(n,ast.FunctionDef) and n.name=="one"]
    demand(len(helpers)==1 and [a.arg for a in helpers[0].args.args]==["cost"],
           "unrecognized corrected HiGHS helper")
    src=named_assignment(new.body,"old")
    demand(isinstance(src,ast.Call) and qual(src.func)=="one" and input_args(src,{})==[[1],{}],
           "original HiGHS case no longer selects positive cost")
    current=highspy_model(helpers[0],{"cost":1})
    demand(current==expected,"first HiGHS model inputs differ from legacy")
    demand(input_args(one_call(new,"linprog"),{})==input_args(one_call(old,"linprog"),{}),
           "SciPy LP input differs from legacy")
    return ["same addVar bounds and cost","same addRow","same linprog literal model"]


def exact_ast(a,b,what):
    demand(ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False),
           "legacy contract changed: "+what)


def fixed_poisson(old,new):
    for key in ("load","err"):
        def find(root):
            rows=[x for x in root.body if isinstance(x,ast.FunctionDef) and x.name==key]
            demand(len(rows)==1,"unexpected FEM function "+key)
            return rows[0]
        exact_ast(find(old),find(new),key)
    def loop(root):
        ls=[n for n in root.body if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=="n"]
        demand(len(ls)==1,"wrong Poisson level loop")
        return ls[0].iter
    exact_ast(loop(old),loop(new),"refinements")
    for name in ("Basis","solve","condense"):
        exact_ast(one_call(old,name),one_call(new,name),name)
    return ["same load and error functions","same three levels","same discretization and condensed solve"]


def fixed_salib(old,new):
    for name in ("p","Y"):
        exact_ast(named_assignment(old.body,name),named_assignment(new.body,name),name)
    for name in ("sample.sample","analyze.analyze"):
        exact_ast(one_call(old,name),one_call(new,name),name)
    return ["same problem","same sample/analyze seed and flags","same response formula"]


def fixed_control(old,new):
    for name in ("np.linspace","c.step_response"):
        exact_ast(one_call(old,name),one_call(new,name),name)
    return ["same time grid","same transfer function and response call"]


def verify(case,original,candidate):
    old=old_fixture(original,case)
    rule={"highs":fixed_highs,"poisson-fem":fixed_poisson,"salib":fixed_salib,"control":fixed_control}[case]
    checks=rule(ast.parse(old),ast.parse(candidate))
    return {"source_commit":COMMIT,"legacy_case":case,"legacy_body_sha256":sha256(old.encode("utf-8")).hexdigest(),
            "candidate_sha256":sha256(candidate).hexdigest(),"source_model_checks":checks,
            "scope":"static input contract only","code_executed":False,"guests_started":0}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("case",choices=SOURCES)
    p.add_argument("old_verifier",type=Path)
    p.add_argument("candidate",type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.case,bounded(a.old_verifier),bounded(a.candidate)),sort_keys=True))
