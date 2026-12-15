"""Local KMeans Python closure: genuine v59 payloads plus deferred optional imports."""
import argparse
import ast
import builtins
import symtable
from copy import copy
import hashlib
import importlib._bootstrap_external as code_cache
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZIP_DEFLATED

BASE_SHA="7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3"
BASE_BYTES=33388683
PAIR="sklearn/metrics/pairwise.pyc"
CLUSTER="sklearn/cluster/__init__.pyc"
METRICS="sklearn/metrics/__init__.py"
ESTIMATOR="sklearn/cluster/_kmeans.pyc"
BASE_MEMBERS={
 PAIR:"5c4bd8e687777cfee3e0ff2157e495207a4c40954dd4a7913873967b4c07a309",
 CLUSTER:"0c1e3539cdf4893903598729632ffc6266742f83b043598ee6fe113f52ec0bfc",
 METRICS:"41fc8b9299b7115531eafe96f2e8709fc6b43ad19a1101a08d342e6e799b80cc",
 ESTIMATOR:"4eac941f6aee8df980f3cc9ed4a24d70a32da06d5be854383feaa06387e16cdb",
}
OPTIONAL={
 "sklearn.metrics._pairwise_distances_reduction":{"ArgKmin"},
 "sklearn.metrics._pairwise_fast":{"_chi2_kernel_fast","_sparse_manhattan"},
 "sklearn.preprocessing":{"normalize"},
}
root=Path(__file__).parent
sha=lambda b:hashlib.sha256(b).hexdigest()


def git_source(name,expect):
    b=(root/"official-git"/name).read_bytes()
    assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==expect
    return b


def unoptional(n):
    return isinstance(n,ast.ImportFrom) and n.module in OPTIONAL and {a.name for a in n.names}==OPTIONAL[n.module]


def genuine_euclidean(raw):
    original=raw.decode()
    assert original.endswith("\n")
    t=ast.parse(original)
    stable_names={"_return_float_dtype","_find_floating_dtype_allow_sparse",
                  "check_pairwise_arrays","euclidean_distances",
                  "_euclidean_distances","_euclidean_distances_upcast"}
    expected_imports={"math","np","issparse","check_array","gen_batches","_fill_diagonal",
        "_find_matching_floating_dtype","_is_numpy_namespace","_max_precision_float_dtype",
        "_modify_in_place_if_numpy","get_namespace","get_namespace_and_device","validate_params",
        "row_norms","safe_sparse_dot"}
    nodes={n.name:n for n in t.body if isinstance(n,ast.FunctionDef)}
    funcs={n.get_name():n for n in symtable.symtable(original,"official pairwise.py","exec").get_children()
           if n.get_type()=="function"}
    def global_refs(table):
        direct={x.get_name() for x in table.get_symbols() if x.is_global() and x.is_referenced()}
        for c in table.get_children(): direct.update(global_refs(c))
        return direct
    needed=set()
    edges={}
    for name in stable_names:
        fn=nodes[name]
        refs=global_refs(funcs[name])
        for deco in fn.decorator_list+fn.args.defaults+fn.args.kw_defaults:
            if deco is not None:
                refs.update(m.id for m in ast.walk(deco) if isinstance(m,ast.Name) and isinstance(m.ctx,ast.Load))
        edges[name]=sorted(refs&stable_names)
        needed.update(refs-stable_names-set(dir(builtins)))
    assert needed==expected_imports,(needed-expected_imports,expected_imports-needed)
    imports=[]
    recorded=set()
    export_names=set()
    for n in t.body:
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            selected=[]
            for alias in n.names:
                k=alias.asname or alias.name.split(".",1)[0]
                if not k.startswith("_"): export_names.add(k)
                if k in needed:
                    selected.append(alias);recorded.add(k)
            if selected:
                stmt=ast.Import(names=selected) if isinstance(n,ast.Import) else ast.ImportFrom(module=n.module,names=selected,level=n.level)
                imports.append(ast.unparse(ast.fix_missing_locations(stmt)))
        elif isinstance(n,(ast.FunctionDef,ast.ClassDef)) and not n.name.startswith("_"):
            export_names.add(n.name)
        elif isinstance(n,ast.Assign):
            export_names.update(k.id for k in n.targets if isinstance(k,ast.Name) and not k.id.startswith("_"))
    assert recorded==needed
    lines=original.splitlines(keepends=True)
    selections=[]
    for n in t.body:
        if isinstance(n,ast.FunctionDef) and n.name in stable_names:
            start=min([n.lineno]+[d.lineno for d in n.decorator_list])
            selections.append("".join(lines[start-1:n.end_lineno]))
    fallback=(
        "from importlib import import_module as _lx_import_module\n"
        f"__all__ = {sorted(export_names)!r}\n"
        "def __getattr__(name):\n"
        "    if name.startswith('__'):\n"
        "        raise AttributeError(f'{__name__!r} has no attribute {name!r}')\n"
        "    value = getattr(_lx_import_module('sklearn.metrics._lx_pairwise_full'), name)\n"
        "    globals()[name] = value\n"
        "    return value\n"
        "def __dir__():\n"
        "    return sorted(set(globals()) | set(__all__))\n"
    )
    patch=('"""Original scikit-learn Euclidean path; broader pairwise code loads on demand."""\n'
           +"\n".join(imports)+"\n\n"+"\n\n".join(selections)+"\n\n"+fallback).encode()
    ast_new={n.name:n for n in ast.parse(patch).body if isinstance(n,ast.FunctionDef)}
    for name in stable_names:
        assert ast.dump(nodes[name],include_attributes=False)==ast.dump(ast_new[name],include_attributes=False)
    return patch,sorted(stable_names),edges,sorted(needed)


def lazy_init(mapping,note):
    assert all(k.isidentifier() and m.startswith("sklearn.") and a.isidentifier() for k,(m,a) in mapping.items())
    return (
      '"""'+note+'"""\n'
      "from importlib import import_module as _import_module\n"
      f"__all__ = {list(mapping)!r}\n"
      f"_EXPORTS = {mapping!r}\n"
      "def __getattr__(name):\n"
      "    if name not in _EXPORTS:\n"
      "        raise AttributeError(f'{__name__!r} has no attribute {name!r}')\n"
      "    module, symbol = _EXPORTS[name]\n"
      "    value = getattr(_import_module(module), symbol)\n"
      "    globals()[name] = value\n"
      "    return value\n"
      "def __dir__():\n"
      "    return sorted(set(globals()) | set(__all__))\n"
    ).encode()


def cluster_map(raw):
    t=ast.parse(raw)
    table={}
    defs=[]
    for n in t.body:
        if isinstance(n,ast.ImportFrom) and n.module and n.module.startswith("sklearn.cluster."):
            for alias in n.names:
                table[alias.asname or alias.name]=(n.module,alias.name)
        if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=="__all__" for k in n.targets):
            defs.append(ast.literal_eval(n.value))
    assert len(defs)==1 and set(table)==set(defs[0])
    assert table["KMeans"]==("sklearn.cluster._kmeans","KMeans")
    return {k:table[k] for k in defs[0]}


def check_cache(raw,pyc):
    assert pyc[:4]==importlib.util.MAGIC_NUMBER and int.from_bytes(pyc[4:8],"little") & 1
    assert pyc[8:16]==importlib.util.source_hash(raw),"Git bytes do not match paired v59 hash-based bytecode"


def as_pyc(raw,path):
    code=compile(raw,"/usr/local/lib/python315.zip/"+path[:-1],"exec",dont_inherit=True)
    return code_cache._code_to_hash_pyc(code,importlib.util.source_hash(raw),False)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("baseline",type=Path,nargs="?")
    ap.add_argument("output",type=Path,nargs="?")
    ap.add_argument("--source-only",action="store_true")
    args=ap.parse_args()
    pair=git_source("pairwise.py","8c64d33b41f225241882d0f858c6300fc2a37dc0")
    cluster=git_source("cluster-init.py","34a0252ecc10a17a1ded02afec12e118f782ea29")
    lazy_pair,fns,edges,imports=genuine_euclidean(pair)
    cmap=cluster_map(cluster)
    metrics={k:("sklearn.metrics._classification",k) for k in ("accuracy_score","confusion_matrix","f1_score")}
    metrics["euclidean_distances"]=("sklearn.metrics.pairwise","euclidean_distances")
    cls_lazy=lazy_init(cmap,"Original scikit-learn public cluster exports, imported on demand in LX.")
    met_lazy=lazy_init(metrics,"Retained v59 classification exports and genuine on-demand Euclidean distances.")
    compile(cls_lazy,"cluster init","exec");compile(met_lazy,"metrics init","exec")
    receipt={"exact_upstream_euclidean_functions":fns,"same_function_ast":True,"function_dependencies":edges,
             "genuine_import_symbols":imports,"cluster_public_exports_preserved":list(cmap),
             "classification_exports_preserved":list(metrics)[:-1],"selected_euclidean_math_ast_unchanged":True,
             "git_pairwise_sha256":sha(pair),"scoped_pairwise_sha256":sha(lazy_pair),
             "version":"1.9.1","estimator_fit_executed":False}
    if args.source_only:
        print(json.dumps(receipt,sort_keys=True,indent=2))
        return
    assert sys.version_info[:3]==(3,15,2)
    base,out=args.baseline,args.output
    assert base and out and not out.exists() and base.stat().st_size==BASE_BYTES
    with base.open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==BASE_SHA
    with ZipFile(base) as old:
        names=old.namelist()
        assert len(names)==len(set(names))==5486
        for n,h in BASE_MEMBERS.items():
            assert sha(old.read(n))==h
        check_cache(pair,old.read(PAIR))
        check_cache(cluster,old.read(CLUSTER))
        replacements={PAIR:as_pyc(lazy_pair,PAIR),CLUSTER:as_pyc(cls_lazy,CLUSTER),METRICS:met_lazy}
        with base.open("rb") as src,out.open("xb") as dest: shutil.copyfileobj(src,dest)
        with ZipFile(out,"a",compresslevel=6) as updated:
            for name,value in replacements.items():
                original=updated.NameToInfo.pop(name)
                updated.filelist.remove(original)
                info=copy(original)
                updated.writestr(info,value,compress_type=ZIP_DEFLATED,compresslevel=6)
            original=copy(old.getinfo(PAIR))
            original.filename="sklearn/metrics/_lx_pairwise_full.pyc"
            updated.writestr(original,old.read(PAIR),compress_type=ZIP_DEFLATED,compresslevel=6)
        with ZipFile(out) as result:
            updated_names=result.namelist()
            assert len(updated_names)==len(set(updated_names))==len(names)+1
            assert set(updated_names)==set(names)|{"sklearn/metrics/_lx_pairwise_full.pyc"}
            assert result.read("sklearn/metrics/_lx_pairwise_full.pyc")==old.read(PAIR)
            for n in names:
                current=result.read(n)
                if n in replacements:
                    assert current==replacements[n] and current!=old.read(n)
                else:
                    assert result.getinfo(n).header_offset==old.getinfo(n).header_offset
                    assert current==old.read(n)
    assert out.stat().st_size<=32*2**20
    with out.open("rb") as f: h=hashlib.file_digest(f,"sha256").hexdigest()
    receipt.update({"scope":"independent local candidate overlay on exact v59",
        "baseline_sha256":BASE_SHA,"candidate_bytes":out.stat().st_size,"candidate_sha256":h,
        "unchanged_archive_members":5483,"changed_members":{n:sha(v) for n,v in replacements.items()},
        "original_estimator_member_sha256":BASE_MEMBERS[ESTIMATOR],"python_zip_member_count":5487,
        "preserved_full_pairwise_fallback_sha256":BASE_MEMBERS[PAIR],
        "wasi_wasm_changed":False,"production_action":False})
    print(json.dumps(receipt,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
