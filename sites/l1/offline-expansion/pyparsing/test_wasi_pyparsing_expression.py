import math
import unittest
from wasi_pyparsing_expression import parse_numeric_expression as parse


class ExpressionTests(unittest.TestCase):
    def test_fixed_engineering_expression(self):
        self.assertEqual(parse('-(x - 2.5e-1) / (3 + y) + .5 * (x - -y)',x=2,y=0.5),0.75)

    def test_precedence_associativity_and_exponent_notation(self):
        data=[
          ('2 + 3 * 4',{},14.0),('10/2/5',{},1.0),('10-2-3',{},5.0),
          ('(2+3)*4',{},20.0),('- - +3.0e+1',{},30.0),
          ('y/x + 2.',{'x':4,'y':-2.0},1.5),('0.25*(x+-y)',{'x':7,'y':3},1.0),
        ]
        for source,values,want in data:
            with self.subTest(source=source):
                self.assertEqual(parse(source,**values),want)

    def test_invalid_syntax_bounds_and_arithmetic_are_rejected(self):
        data=[
          ('',{}),('2 missing',{}),('x',{}),('y',{}),('x+2',{'x':True}),
          ('x',{'x':float('nan')}),('1/0.0',{}),('1e300*1e300',{}),
          ('1e999',{}),('2(3)',{}),('1e',{}),('x.y',{'x':1,'y':2}),
          ('__import__("os")',{}),('2**3',{}),('round(4)',{}),
          ('1\n+2',{}),('3−2',{}),('1+',{}),('(1+2',{}),('1+2)',{}),
          ('1+'*40+'1',{}),(' '*257+'1',{}),('-'*9+'1',{}),
          ('('*9+'1'+')'*9,{}),('1e0001',{}),('x',{'x':10**400}),
        ]
        for source,values in data:
            with self.subTest(source=source[:25]):
                with self.assertRaises(ValueError):
                    parse(source,**values)


if __name__=='__main__':
    unittest.main()
