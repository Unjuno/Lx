#!/usr/bin/env python3
"""Source-only verifier for actual genuine stock Bazel Linux GCC host repos.

Reads only exact named generated controls and exact installed source templates;
the outer guarded actor still inventories the complete generated repo trees,
stock installation, tool binaries/dependencies and all owned process release.
No compiler, build, source generation or file mutation.
"""
import ast
import hashlib
import os
from pathlib import Path
import stat

CAP=1024*1024
PIN={
 "BUILD.toolchains.tpl":[659,"7e1dc1a99b856e22bb90d772f593d51699e0f255f688f076249f069364395177"],
 "unix_cc_toolchain_config.bzl":[60244,"dfee9d4e56421497002c1bb932a1cf9323eca9273374419ca436e7d4b1421134"],
 "armeabi_cc_toolchain_config.bzl":[2985,"c2352924e391dd002714c10a129e17310385e677527c5a9ed0c28d0e35e9de23"],
 "linux_cc_wrapper.sh.tpl":[1316,"efc839ff94acbeb1325aa4a5cb03f7855e86fb5600c3490a2ab092220decee64"],
 "validate_static_library.sh.tpl":[1881,"dac4472af5a1367ecd8a3c27a71fbbf308c03af97312973eca07cb3577bb6b97"],
}
def need(c,code):
    if not c:raise RuntimeError(code)
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read(path):
    a=path.lstat()
    need(stat.S_ISREG(a.st_mode) and 0<=a.st_size<=CAP,"source-file")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(ident(a)==ident(os.fstat(f.fileno())),"source-rejoin")
        raw=f.read(CAP+1)
        need(len(raw)==a.st_size<=CAP and ident(a)==ident(os.fstat(f.fileno()))==
             ident(path.lstat()),"source-rejoin")
    return raw,[len(raw),hashlib.sha256(raw).hexdigest()]
def source_link(link,expected):
    a=link.lstat()
    need(stat.S_ISLNK(a.st_mode) and link.resolve(strict=True)==expected,"stock-template-link")
    content,pin=read(expected)
    need(ident(a)==ident(link.lstat()) and link.resolve(strict=True)==expected,
         "stock-template-link-rejoin")
    return content,pin
def named_call(text,name,kw_name=None,kw_value=None):
    mod=ast.parse(text)
    out=[]
    for node in mod.body:
        if not isinstance(node,ast.Expr) or not isinstance(node.value,ast.Call):continue
        c=node.value
        if not isinstance(c.func,ast.Name) or c.func.id!=name:continue
        if kw_name is not None:
            keys={k.arg:k.value for k in c.keywords}
            if kw_name not in keys or ast.literal_eval(keys[kw_name])!=kw_value:continue
        out.append(c)
    need(len(out)==1,"stock-build-call")
    return out[0]
def literal_kw(call):
    need(not call.args and all(k.arg is not None for k in call.keywords),"stock-call-arguments")
    values={k.arg:ast.literal_eval(k.value) for k in call.keywords}
    need(len(values)==len(call.keywords),"stock-call-duplicate")
    return values
def exact_assign_list(text,name):
    m=ast.parse(text);rows=[]
    for x in m.body:
        if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==name:
            rows.append(ast.literal_eval(x.value))
    need(len(rows)==1,"stock-assignment")
    return rows[0]
def verify_contents(installed,generated,policy):
    # Pure byte-level stock template/semantic control comparison. The actual
    # caller has independently verified exact owned roots and all tool pins.
    for name,p in PIN.items():
        b=installed[name]
        need([len(b),hashlib.sha256(b).hexdigest()]==p,"installed-template-pin")
    gcc=policy["actualNativeGccDriverAlias"]
    host_tools=policy["actualVerifiedHostToolPaths"]
    need(type(host_tools) is dict and set(("gcc","ar","ld","cpp","nm","objdump","strip"))<=set(host_tools)
         and host_tools["gcc"]==gcc,"actual-host-tools")
    need(generated["cc_toolchain_config.bzl"]==installed["unix_cc_toolchain_config.bzl"] and
         generated["armeabi_cc_toolchain_config.bzl"]==installed["armeabi_cc_toolchain_config.bzl"],
         "stock-config-source")
    need(generated["tools/cpp/empty.cc"]==b"int main() {}","stock-probe-source")
    need(generated["cc_wrapper.sh"]==installed["linux_cc_wrapper.sh.tpl"].replace(
         b"%{cc}",gcc.encode()).replace(b"%{env}",b""),"stock-gcc-wrapper")
    need(generated["toolchains.BUILD"]==installed["BUILD.toolchains.tpl"].replace(
         b"%{name}",b"k8"),"stock-toolchains-build")
    b=literal_kw(named_call(generated["BUILD"].decode("utf-8"),"cc_toolchain_config","name","local"))
    need(b["cpu"]=="k8" and b["compiler"]=="gcc" and b["toolchain_identifier"]=="local" and
         b["host_system_name"]=="local" and b["target_system_name"]=="local" and
         b["target_libc"]=="local" and b["cxx_flags"]==["-std=c++17"] and
         b["conly_flags"]==[],"stock-host-config")
    paths=b["tool_paths"]
    need(type(paths) is dict and all(paths.get(k)==v for k,v in host_tools.items()),
         "stock-host-tool-paths")
    inc=b["cxx_builtin_include_directories"]
    need(type(inc) is list and inc and len(inc)==len(set(inc)) and
         all(type(x) is str and x.startswith("/") and "wasm32-wasip1" not in x
             for x in inc),"stock-host-includes")
    header=("This file is generated by cc_configure and contains builtin include directories\n"
        "that %s reported. This file is a dependency of every compilation action and\n"
        "changes to it will be reflected in the action cache key. When some of these\n"
        "paths change, Bazel will make sure to rerun the action, even though none of\n"
        "declared action inputs or the action commandline changes.\n\n" % gcc)
    need(generated["builtin_include_directory_paths"]==(header+"\n".join(inc)+"\n").encode(),
         "stock-host-include-list-rejoin")
    need(b["opt_compile_flags"]==["-g0","-O2","-D_FORTIFY_SOURCE=1","-DNDEBUG",
         "-ffunction-sections","-fdata-sections"],"stock-host-opt")
    libs0=["-lstdc++","-lm"]
    libs1=[x for v in libs0 for x in ("-Wl,--push-state,-as-needed",v,"-Wl,--pop-state")]
    need(b["link_libs"] in (libs0,libs1),"stock-host-link-libs")
    # Real stock host flags may reflect successful probes; never reconstruct
    # their success or claim target-WASI compatibility from these attrs.
    for field in ("compile_flags","link_flags","opt_link_flags","unfiltered_compile_flags"):
        vals=b[field]
        need(type(vals) is list and all(type(v) is str and "wasm32-wasip1" not in v for v in vals),
             "stock-host-flag-shape")
    if "validate_static_library.sh" in generated:
        need("nm" in paths and "c++filt" in paths,"stock-validate-tools")
        expected=installed["validate_static_library.sh.tpl"].replace(b"%{nm}",paths["nm"].encode()).replace(
            b"%{nm_extra_args}",b"").replace(b"%{c++filt}",paths["c++filt"].encode())
        need(generated["validate_static_library.sh"]==expected,"stock-validate-script")
    alias=literal_kw(named_call(generated["platform.BUILD.bazel"].decode(),"alias","name","host"))
    need(alias["actual"]=="@internal_platforms_do_not_use//host","stock-host-platform-alias")
    constraints=exact_assign_list(generated["host.constraints.bzl"].decode(),"HOST_CONSTRAINTS")
    need(constraints==["@platforms//cpu:x86_64","@platforms//os:linux"],"stock-host-constraints")
    return {"status":"GO-stock-generated-named-controls-only",
            "actualSelectedHostCpu":"k8","actualHostCompilerFamily":"gcc",
            "actualNativeHostConstraints":constraints,"actualBuiltinIncludeRows":len(inc),
            "actualVerifiedHostToolRows":len(host_tools),
            "actualGeneratedNamedControlPins":{k:[len(v),hashlib.sha256(v).hexdigest()]
                for k,v in sorted(generated.items())},
            "actualStockArmeabiStubNotSelected":True,
            "actualNoFullToolOrGeneratedTreeOrActualCompileClaim":True}
def verify_named_files(inst,cc,toolchains,platform,host,policy):
    installed={}
    for k in PIN:
        v,p=read(inst/k);need(p==PIN[k],"installed-template-pin");installed[k]=v
    generated={}
    for k in ("BUILD","tools/cpp/empty.cc","cc_wrapper.sh","builtin_include_directory_paths",
              "validate_static_library.sh"):
        v,_=read(cc/k);generated[k]=v
    for k,target in (("cc_toolchain_config.bzl","unix_cc_toolchain_config.bzl"),
                     ("armeabi_cc_toolchain_config.bzl","armeabi_cc_toolchain_config.bzl")):
        v,p=source_link(cc/k,inst/target);need(p==PIN[target],"stock-source-link-pin")
        generated[k]=v
    for k,p in (("toolchains.BUILD",toolchains/"BUILD"),
               ("platform.BUILD.bazel",platform/"BUILD.bazel"),
               ("host.constraints.bzl",host/"constraints.bzl")):
        generated[k]=read(p)[0]
    return verify_contents(installed,generated,policy)
