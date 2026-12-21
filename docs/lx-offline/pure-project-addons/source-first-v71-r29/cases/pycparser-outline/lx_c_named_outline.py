"""Bounded scientific C outline, as data. No preprocess, compilation or C execution."""
from hashlib import sha256
import json
import os
import sys

INPUT='/work/input-c-source.bin'
NAME='ast-outline'
LIMIT=4096
VERSION='3.0'

def build_outline(raw):
    if type(raw) is not bytes or not 0<len(raw)<=LIMIT:
        raise ValueError('one non-empty bounded C input is required')
    source=raw.decode('utf-8',errors='strict')
    if '\x00' in source:
        raise ValueError('NUL is not valid input')
    import pycparser
    from pycparser import c_ast, c_parser
    from importlib.metadata import version
    # Official archive metadata uses 3.0; the pinned initializer reports 3.00.
    if version('pycparser') != VERSION or pycparser.__version__ != '3.00':
        raise ValueError('unexpected pycparser release or initializer')
    out={
      'schema':'lx.pycparser.ast-outline/v1','input_sha256':sha256(raw).hexdigest(),
      'parser':{'distribution':'pycparser','version':VERSION},'typedefs':[],
      'structs':[],'functions':[],'array_lengths':[],'array_references':0,
      'for_loops':0,'returns':0,'compound_assignments':[],
    }

    class Inspect(c_ast.NodeVisitor):
        def visit_Typedef(self,node):
            out['typedefs'].append(node.name)
            self.generic_visit(node)
        def visit_Struct(self,node):
            if node.decls is not None:
                out['structs'].append({'name':node.name,'fields':[n.name for n in node.decls]})
            self.generic_visit(node)
        def visit_FuncDef(self,node):
            args=node.decl.type.args
            out['functions'].append({'name':node.decl.name,
                                     'parameters':[getattr(x,'name',None) for x in args.params] if args else []})
            self.generic_visit(node)
        def visit_ArrayDecl(self,node):
            dim=node.dim
            out['array_lengths'].append(int(dim.value) if isinstance(dim,c_ast.Constant)
                                        and dim.type=='int' and dim.value.isascii() and dim.value.isdecimal() else None)
            self.generic_visit(node)
        def visit_ArrayRef(self,node):
            out['array_references']+=1
            self.generic_visit(node)
        def visit_For(self,node):
            out['for_loops']+=1
            self.generic_visit(node)
        def visit_Return(self,node):
            out['returns']+=1
            self.generic_visit(node)
        def visit_Assignment(self,node):
            if node.op!='=':
                out['compound_assignments'].append(node.op)
            self.generic_visit(node)

    Inspect().visit(c_parser.CParser().parse(source,filename='fixed-scientific-input.c'))
    return out

def encode_outline(raw):
    result=(json.dumps(build_outline(raw),sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('ascii')
    if not 0<len(result)<=LIMIT:
        raise ValueError('outline exceeds output limit')
    return result

def main():
    args=sys.argv[1:]
    if args==['--offline-stdout']:
        fd=1  # A deliberate, explicitly separate local test transport.
    elif not args:
        outputs=json.loads(os.environ.get('L1_OUTPUT_FDS','null'))
        if not isinstance(outputs,dict) or set(outputs)!={NAME} or type(outputs[NAME]) is not int or not 3<=outputs[NAME]<2**31:
            raise ValueError('the exact named output is required')
        fd=outputs[NAME]
    else:
        raise ValueError('unexpected argument')
    with open(INPUT,'rb') as f:
        raw=f.read(LIMIT+1)
    pending=memoryview(encode_outline(raw))
    while pending:
        n=os.write(fd,pending)
        if not 0<n<=len(pending):
            raise ValueError('partial output was not completed')
        pending=pending[n:]

if __name__=='__main__':
    main()
