"""Bounded arithmetic for a fixed engineering formula: no Python evaluation."""
import json
import math
import re
import sys

import pyparsing as pp


_ALLOWED=re.compile(r"[0-9xyEe+\-*/(). \t]+")
_NUMBER=r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+\-]?[0-9]{1,3})?"
_LEXER=pp.OneOrMore(pp.Regex(_NUMBER)|pp.one_of("+ - * / ( ) x y"))


def _finite(value):
    if not isinstance(value,(float,int)) or isinstance(value,bool):
        raise ValueError("expected a real scalar")
    try:
        val=float(value)
    except OverflowError as error:
        raise ValueError("value exceeds float64") from error
    if not math.isfinite(val):
        raise ValueError("non-finite intermediate")
    return val


def parse_numeric_expression(source,*,x=None,y=None):
    """Evaluate ASCII arithmetic with optional x,y; no names, calls or powers.

    Left-associated + - * /, parentheses and signed decimal/scientific
    literals. Bounds: 256 characters, 64 lexemes, 8 levels of parentheses
    and 8 unary signs per operand. Real finite IEEE-754 values only.
    """
    if not isinstance(source,str) or not 1<=len(source)<=256 or not _ALLOWED.fullmatch(source):
        raise ValueError("invalid expression text")
    try:
        tokens=_LEXER.parse_string(source,parse_all=True).as_list()
    except pp.ParseBaseException as error:
        raise ValueError("invalid arithmetic token") from error
    if len(tokens)>64:
        raise ValueError("too many tokens")
    i=0
    def peek():
        return tokens[i] if i<len(tokens) else ""
    def take():
        nonlocal i
        token=peek()
        i+=1
        return token

    def factor(depth):
        sign,count=1,0
        while peek() in ("+","-"):
            count+=1
            if count>8:
                raise ValueError("too many unary signs")
            if take()=="-":
                sign=-sign
        token=take()
        if token=="(":
            if depth>=8:
                raise ValueError("parentheses nesting exceeds 8")
            value=expression(depth+1)
            if take()!=")":
                raise ValueError("missing closing parenthesis")
        elif token in ("x","y"):
            value=_finite(x if token=="x" else y)
        elif token and (token[0].isdigit() or token[0]=="."):
            value=_finite(float(token))
        else:
            raise ValueError("expected an operand")
        return sign*value

    def product(depth):
        value=factor(depth)
        while peek() in ("*","/"):
            op=take()
            right=factor(depth)
            if op=="/" and right==0.0:
                raise ValueError("division by zero")
            value=_finite(value*right if op=="*" else value/right)
        return value

    def expression(depth):
        value=product(depth)
        while peek() in ("+","-"):
            op=take()
            right=product(depth)
            value=_finite(value+right if op=="+" else value-right)
        return value

    value=expression(0)
    if i!=len(tokens):
        raise ValueError("trailing tokens")
    return value


if __name__=="__main__":
    if sys.platform=="wasi":
        assert pp.__version__=="3.3.3"
        assert pp.__file__.startswith("/usr/local/lib/python315.zip/pyparsing/")
    calibration=parse_numeric_expression("-(x - 2.5e-1) / (3 + y) + .5 * (x - -y)",x=2,y=0.5)
    ordered=parse_numeric_expression("10/2/5 + 2*3")
    assert calibration==0.75 and ordered==7.0
    rejected=0
    for source in ("x(1)","1/0","1e999","x.y","("*9+"1"+")"*9):
        try:
            parse_numeric_expression(source,x=2,y=0.5)
        except ValueError:
            rejected+=1
        else:
            raise AssertionError("unsafe expression accepted")
    out={"calibration":calibration,"ordered":ordered,"rejected":rejected,"pyparsing":pp.__version__}
    sys.stdout.write(json.dumps(out,sort_keys=True,separators=(",",":")))
