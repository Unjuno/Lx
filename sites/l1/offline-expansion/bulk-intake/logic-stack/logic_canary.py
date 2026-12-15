"""Finite synthetic relational join (no external or private observations)."""
import json
import sys
from operator import add
from zipimport import zipimporter

import cons as cons_module
import etuples
import kanren
import multipledispatch
import toolz
import typing_extensions
import unification
from cons import car,cdr,cons
from etuples import etuple
from kanren import eq,membero,run,var
from unification import reify,unify

for package in (cons_module,etuples,kanren,multipledispatch,toolz,typing_extensions,unification):
    assert isinstance(package.__loader__,zipimporter)
    assert package.__loader__.archive==INPUT_ARCHIVE
assert (cons_module.__version__,etuples.__version__,kanren.__version__,toolz.__version__,
        unification.__version__)==("0.4.7","0.3.10","1.0.5","1.2.0","0.4.7")

observations=(("north","wind",2),("north","temp",7),("south","wind",4),
              ("east","wind",6),("east","temp",8))
status=(("north","active"),("east","inactive"),("south","active"))
name,metric,value=var("station"),var("metric"),var("value")
matched=sorted(run(10,(name,value),membero((name,metric,value),observations),
                   eq(metric,"wind"),membero((name,"active"),status)))
control=sorted((n,v) for n,m,v in observations if m=="wind" and (n,"active") in status)
assert matched==control==[("north",2),("south",4)]
contradiction=run(10,name,membero(name,("north",)),membero(name,("south",)))
assert contradiction==()

v=var("same")
solution=unify(("fixed",v,v),("fixed",7,7))
blocked=unify(("fixed",v,v),("fixed",7,8)) is False
assert reify(v,solution)==7 and blocked
value_pair=cons("sensor",(2,3))
assert car(value_pair)=="sensor" and tuple(cdr(value_pair))==(2,3)
evaluated=etuple(add,2,4).evaled_obj
assert evaluated==6
print(json.dumps({"bindings":matched,"contradiction":contradiction,
                  "consistent_binding":reify(v,solution),"repeat_conflict_rejected":blocked,
                  "cons_tail":tuple(cdr(value_pair)),"etuples_eval":evaluated},
                 sort_keys=True,separators=(",",":")))
