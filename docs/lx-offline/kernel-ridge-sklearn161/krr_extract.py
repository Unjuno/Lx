import ast,hashlib
from pathlib import Path
PINS={
  "sklearn/kernel_ridge.py": "29e744647acc97d3ff7493f2cfc9af4f07ce1bdc",
  "sklearn/linear_model/_ridge.py": "9a94ba1caec1cc84814f94d6b84546d538db001b",
  "sklearn/metrics/pairwise.py": "3e1fe1d68420f9c125c64226db45fc9bfec66347"
}
def closure(root, base_pairwise):
    source={}
    for name,pin in PINS.items():
        raw=(Path(root)/name).read_bytes()
        if hashlib.sha1(b"blob %d\0"%len(raw)+raw).hexdigest()!=pin:
            raise ValueError("wrong upstream blob: "+name)
        source[name]=raw.decode()
    def select(path,name):
        code=source[path]
        node=next(n for n in ast.parse(code).body if getattr(n,"name",None)==name)
        return "".join(code.splitlines(keepends=True)[min([node.lineno]+[v.lineno for v in node.decorator_list])-1:node.end_lineno])
    pair="sklearn/metrics/pairwise.py"
    # Preserve upstream polynomial kernel and precomputed validation; reject other
    # dispatch paths rather than pulling unrelated GPKernel / distance modules.
    dispatch=select(pair,"pairwise_kernels")
    dispatch=dispatch[:dispatch.index("    # import GPKernel")] + dispatch[dispatch.index('    if metric == "precomputed":'):dispatch.index("    elif isinstance(metric, GPKernel):")] + '    raise NotImplementedError("LX kernel dispatch is precomputed only")\n'
    return {
        "sklearn/kernel_ridge.py":source["sklearn/kernel_ridge.py"].encode(),
        "sklearn/linear_model/__init__.py":b"# LX scoped original kernel Ridge solver\n",
        "sklearn/linear_model/_ridge.py":("import warnings\nimport numpy as np\nfrom scipy import linalg\n\n"+select("sklearn/linear_model/_ridge.py","_solve_cholesky_kernel")).encode(),
        pair:base_pairwise+b"\n\n"+(select(pair,"polynomial_kernel")+'\n\nPAIRWISE_KERNEL_FUNCTIONS = {"polynomial": polynomial_kernel}\n\n'+dispatch).encode(),
    }
