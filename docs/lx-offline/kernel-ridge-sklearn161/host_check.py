from pathlib import Path
import ast,sys,json,types,zipfile
import sklearn,scipy
import sklearn.linear_model,sklearn.metrics.pairwise
from krr_extract import closure
from krr_eval import evaluate
from oracle import D,audit
with zipfile.ZipFile(sys.argv[1]) as f:
    pieces=closure(Path(__file__).with_name("upstream"),f.read("sklearn/metrics/pairwise.py"))
for file in ("sklearn/metrics/pairwise.py","sklearn/linear_model/_ridge.py","sklearn/kernel_ridge.py"):
    name=file[:-3].replace("/",".")
    m=types.ModuleType(name)
    m.__package__=name.rsplit(".",1)[0]
    code=pieces[file]
    if name=="sklearn.metrics.pairwise":
        # Host 1.8 removed an unrelated private import of the 1.6.1 base
        # pairwise module. Use host validation support but exact selected bodies.
        base=sys.modules[name]
        m.__dict__.update({n:getattr(base,n) for n in
            ("check_pairwise_arrays","safe_sparse_dot","validate_params","Interval","StrOptions","Real","Integral","Hidden","np")})
        tree=ast.parse(code)
        tree.body=[t for t in tree.body if getattr(t,"name",None) in
                   {"polynomial_kernel","pairwise_kernels"} or
                   isinstance(t,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="PAIRWISE_KERNEL_FUNCTIONS" for x in t.targets)]
        code=tree
    exec(compile(code,name,"exec"),m.__dict__)
    sys.modules[name]=m
from sklearn.kernel_ridge import KernelRidge
from sklearn.metrics.pairwise import polynomial_kernel
print(json.dumps({"host_sklearn":sklearn.__version__,"host_scipy":scipy.__version__,
  "selected_source":"1.6.1","guest_count":0,**audit(evaluate(KernelRidge,polynomial_kernel,D))},sort_keys=True))
