from pathlib import Path
import csv,json,sys
f=Path(sys.argv[1]); o=Path(sys.argv[2])
def read(n,binary=False):
    with open(f/n,newline="") as s:
        return [[None if not cell else float(cell) for cell in row] for row in csv.reader(s)]
def table(columns,rows):return {"columns":columns,"rows":rows}
def job(uid,obj,features,target,t,p):
    return dict(id=uid,objective=obj,features=features,target=target,
                train=table(features+[target],t),predict=table(features,[x[:-1] for x in p]),
                options=dict(rounds=3,depth=2,rate=.3))
test=read("binary-holdout.csv")
picked=[r for r in test if None in r]+[r for r in test if None not in r][:7]
x=job("penguin_class","binary",["flipper_mm","body_mass_g","delta15n","delta13c"],"female",read("binary-train.csv"),picked)
y=job("penguin_mass","regression",["bill_length_mm","bill_depth_mm","flipper_mm"],"body_mass_g",
      read("penguins-train.csv"),read("penguins-heldout.csv")[:9])
obj=dict(schema="lx.lightgbm.table/v1",action="fit",jobs=[x,y])
with (o/"example-workload.json").open("x") as f:
    json.dump(obj,f,separators=(",",":"));f.write("\n")
