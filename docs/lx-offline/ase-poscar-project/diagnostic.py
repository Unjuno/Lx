"""Bounded import-only diagnostic; never reads or writes structures."""
import json,os,sys
os.environ["HOME"]="/work"
os.environ["ASE_CONFIG_PATH"]="/work/ase-disabled.ini"
assert sys.argv[1:]==["aee3b6c4b9f979d34a264f57096071963a60e5b62d58ab1caae7744995c87df4"]
try:
    import ase
    from ase.io.vasp import read_vasp,write_vasp
except Exception as exc:
    print(json.dumps({"ase_poscar_import":"failed","exception_module":type(exc).__module__,"exception_class":type(exc).__name__,"message":str(exc)[:350]},separators=(",",":")))
else:
    print(json.dumps({"ase_poscar_import":"passed","version":ase.__version__},separators=(",",":")))
