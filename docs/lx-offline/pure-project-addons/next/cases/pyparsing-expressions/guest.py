import importlib.metadata as metadata
import json
from fractions import Fraction
import pyparsing as pp

assert metadata.version('pyparsing')=='3.3.2'
assert pp.__version__=='3.3.2' and pp.__file__.startswith('/work/project.zip/pyparsing/')
number=pp.Regex(r"[0-9]+(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?")
grammar=pp.infix_notation(number, [
    ('^',2,pp.OpAssoc.RIGHT),
    (pp.one_of('* /'),2,pp.OpAssoc.LEFT),
    (pp.one_of('+ -'),2,pp.OpAssoc.LEFT),
])
queries=['2*(3+4)-5^2','1e-3+2.5*(4-0.7)']
trees=[grammar.parse_string(text,parse_all=True).as_list()[0] for text in queries]

def value(tree):
    if type(tree) is str: return Fraction(tree)
    acc=value(tree[0])
    for op,raw in zip(tree[1::2],tree[2::2]):
        right=value(raw)
        if op=='+':acc+=right
        elif op=='-':acc-=right
        elif op=='*':acc*=right
        elif op=='/':acc/=right
        else:
            assert op=='^' and right.denominator==1
            acc=acc**right.numerator
    return acc

bad='2*(3+)'
try:grammar.parse_string(bad,parse_all=True)
except pp.ParseException: reject=True
else: raise AssertionError('bad expression was accepted')
values=[value(tree) for tree in trees]
print(json.dumps({'api':'pyparsing.infix_notation','version':pp.__version__,'inputs':queries,'trees':trees,
      'values':[[v.numerator,v.denominator] for v in values],'malformed_rejected':reject},
      sort_keys=True,separators=(',',':')))
