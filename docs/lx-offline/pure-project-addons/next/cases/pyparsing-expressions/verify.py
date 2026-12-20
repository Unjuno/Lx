import sys
import json
from fractions import Fraction
raw=sys.stdin.buffer.read(4001)
assert len(raw)<4000 and raw.endswith(b'\n') and raw.count(b'\n')==1
x=json.loads(raw)
assert set(x)=={'api','version','inputs','trees','values','malformed_rejected'}
assert x['api']=='pyparsing.infix_notation' and x['version']=='3.3.2'
assert x['inputs']==['2*(3+4)-5^2','1e-3+2.5*(4-0.7)']
assert x['trees']==[
    [['2','*',['3','+','4']],'-',['5','^','2']],
    ['1e-3','+',['2.5','*',['4','-','0.7']]]]
expected=[2*(3+4)-25,Fraction(1,1000)+Fraction(5,2)*(4-Fraction(7,10))]
assert x['values']==[[v.numerator,v.denominator] for v in map(Fraction,expected)]
assert x['malformed_rejected'] is True
print(json.dumps({'cases':2,'exact_fraction_values':[[v.numerator,v.denominator] for v in map(Fraction,expected)],
                  'true_parser_precedence':True,'bad_expression_rejected':True},sort_keys=True))
