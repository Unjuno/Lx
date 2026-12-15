from io import StringIO
from importlib.metadata import version
import json
from rich import box
from rich.console import Console
from rich.table import Table

versions={n:version(n) for n in ("rich","pygments","markdown-it-py","mdurl")}
assert versions=={"rich":"15.0.0","pygments":"2.21.0","markdown-it-py":"4.3.0","mdurl":"0.1.2"}
rows=[("r2/β",[-9,-4,1]),("r1/α",[4,5,12])]
t=Table(box=box.ASCII,padding=(0,1),expand=False)
for title,width,where in (("sensor",6,"left"),("n",1,"right"),("mean",5,"right"),("span",4,"right")):
    t.add_column(title,width=width,no_wrap=True,justify=where)
for label,readings in rows:
    t.add_row(label,str(len(readings)),f"{sum(readings)/len(readings):+.2f}",str(max(readings)-min(readings)))
s=StringIO()
c=Console(file=s,width=48,color_system=None,force_terminal=False,highlight=False,legacy_windows=False)
c.print(t)
print(json.dumps({"table":s.getvalue(),"versions":versions},sort_keys=True))
