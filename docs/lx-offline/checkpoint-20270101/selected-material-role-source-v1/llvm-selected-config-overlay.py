"""Inactive selected WASIp1 LLVM config overlay source-only formatter.
No actor and no filesystem writes on import or plan. Do not apply to sealed stock root.
Caller must authenticate exact same-run stock and generated output receipts, retain
the original tree, and separately measure actual ownership/resource/fit. Source
projection is not proof of linkability, graph admission or target runtime.
"""
import hashlib,json,re,stat

LOCKS={"llvm/BUILD.bazel":[152955,"fae26f4c5d01d253b78767a1f5c9348bd0ec1c1f1fc7d8db2df8a2b9b37af9f0"],"llvm/config.bzl":[4596,"fedb80a1c73740ec9d0a6c3fb91de283a8d52d25aede616b0cee0536469442c3"],"mlir/BUILD.bazel":[383309,"ca98d58c3eb3a565c23bced0474af2f17da391a6150ce5e5c2f7dc32dd0335e2"],"llvm/include/llvm/Config/config.h":[9654,"38c076cb4d8f3209d21721962a897f48c70512ab847763d0689576c2acd7d8fc"],"llvm/include/llvm/Config/llvm-config.h":[4576,"fd0654df0261a5b449896905b8ac99b7c79f9057d6d83f2cb8ac902d9a2b7b1d"]}
ANCHORS={"abi":"expand_template(\n    name = \"abi_breaking_h_gen\",\n    out = \"include/llvm/Config/abi-breaking.h\",\n    substitutions = {\n        # Define to enable checks that alter the LLVM C++ ABI\n        \"#cmakedefine01 LLVM_ENABLE_ABI_BREAKING_CHECKS\": \"#define LLVM_ENABLE_ABI_BREAKING_CHECKS 0\",\n\n        # Define to enable reverse iteration of unordered llvm containers\n        \"#cmakedefine01 LLVM_ENABLE_REVERSE_ITERATION\": \"#define LLVM_ENABLE_REVERSE_ITERATION 0\",\n    },\n    template = \"include/llvm/Config/abi-breaking.h.cmake\",\n)\n","ml":"expand_template(\n    name = \"mlir_config_h_gen\",\n    out = \"include/mlir/Config/mlir-config.h\",\n    substitutions = {\n        \"#cmakedefine01 MLIR_DEPRECATED_GPU_SERIALIZATION_ENABLE\": \"#define MLIR_DEPRECATED_GPU_SERIALIZATION_ENABLE 0\",\n        \"#cmakedefine01 MLIR_ENABLE_EXPENSIVE_PATTERN_API_CHECKS\": \"#define MLIR_ENABLE_EXPENSIVE_PATTERN_API_CHECKS 0\",\n        \"#cmakedefine MLIR_GREEDY_REWRITE_RANDOMIZER_SEED ${MLIR_GREEDY_REWRITE_RANDOMIZER_SEED}\": \"/* #undef MLIR_GREEDY_REWRITE_RANDOMIZER_SEED */\",\n        \"#cmakedefine01 MLIR_ENABLE_NVPTXCOMPILER\": \"#define MLIR_ENABLE_NVPTXCOMPILER 0\",\n        \"#cmakedefine01 MLIR_ENABLE_PDL_IN_PATTERNMATCH\": \"#define MLIR_ENABLE_PDL_IN_PATTERNMATCH 1\",\n        \"#cmakedefine01 MLIR_ENABLE_ROCM_CONVERSIONS\": \"#define MLIR_ENABLE_ROCM_CONVERSIONS 0\",\n    },\n    template = \"include/mlir/Config/mlir-config.h.cmake\",\n)\n","support":"cc_library(\n    name = \"Support\",\n    srcs = glob([\n        \"lib/Support/*.c\",\n        \"lib/Support/*.cpp\",\n        \"lib/Support/*.h\",\n        \"lib/Support/*.inc\",\n        # To avoid a dependency cycle.\n        \"include/llvm/Option/*.h\",\n    ]) + select({\n        \"@platforms//os:windows\": glob([\n            \"lib/Support/Windows/*.inc\",\n        ]),\n        \"//conditions:default\": glob([\n            \"lib/Support/Unix/*.h\",\n            \"lib/Support/Unix/*.inc\",\n        ]),\n    }) + [\n        \"lib/Support/BLAKE3/blake3.c\",\n        \"lib/Support/BLAKE3/blake3_dispatch.c\",\n        \"lib/Support/BLAKE3/blake3_impl.h\",\n        \"lib/Support/BLAKE3/blake3_portable.c\",\n        \"lib/Support/BLAKE3/llvm_blake3_prefix.h\",\n    ] + select({\n        \"@platforms//cpu:aarch64\": [\n            # TODO(b/234415414): temporary disabled\n            #            \"lib/Support/BLAKE3/blake3_neon.c\",\n        ],\n        \"@platforms//cpu:x86_64\": [\n            # TODO(b/234415414): temporary disabled\n            # \"lib/Support/BLAKE3/blake3_avx2_x86-64_unix.S\",\n            # \"lib/Support/BLAKE3/blake3_avx512_x86-64_unix.S\",\n            # \"lib/Support/BLAKE3/blake3_sse2_x86-64_unix.S\",\n            # \"lib/Support/BLAKE3/blake3_sse41_x86-64_unix.S\",\n        ],\n        \"//conditions:default\": [\n        ],\n    }),\n    hdrs = glob([\n        \"include/llvm/Support/**/*.h\",\n        \"include/llvm/ADT/*.h\",\n    ]) + [\n        \"include/llvm-c/Core.h\",\n        \"include/llvm-c/DataTypes.h\",\n        \"include/llvm-c/Deprecated.h\",\n        \"include/llvm-c/DisassemblerTypes.h\",\n        \"include/llvm-c/Error.h\",\n        \"include/llvm-c/ErrorHandling.h\",\n        \"include/llvm-c/ExternC.h\",\n        \"include/llvm-c/Support.h\",\n        \"include/llvm-c/Types.h\",\n        \"include/llvm-c/blake3.h\",\n        \"include/llvm/ExecutionEngine/JITSymbol.h\",\n        \"include/llvm/Support/Extension.def\",\n        \"include/llvm/Support/VCSRevision.h\",\n    ],\n    copts = llvm_copts,\n    defines = select({\n        # TODO(b/234415414): temporary disabled\n        #\"@platforms//cpu:aarch64\": [\n        #],\n        \"//conditions:default\": [\n            \"BLAKE3_USE_NEON=0\",\n        ],\n    }) + select({\n        # TODO(b/234415414): temporary disabled\n        # \"@platforms//cpu:x86_64\": [\n        # ],\n        \"//conditions:default\": [\n            \"BLAKE3_NO_AVX2\",\n            \"BLAKE3_NO_AVX512\",\n            \"BLAKE3_NO_SSE2\",\n            \"BLAKE3_NO_SSE41\",\n        ],\n    }),\n    includes = [\"include\"],\n    linkopts = select({\n        \"@platforms//os:windows\": [\n            \"ws2_32.lib\",\n            \"ntdll.lib\",\n        ],\n        \"@platforms//os:freebsd\": [\n            \"-pthread\",\n            \"-lexecinfo\",\n            \"-ldl\",\n            \"-lm\",\n        ],\n        \"@platforms//os:macos\": [\n            \"-pthread\",\n            \"-ldl\",\n        ],\n        \"//conditions:default\": [\n            \"-pthread\",\n            \"-ldl\",\n            \"-lm\",\n        ],\n    }),\n    textual_hdrs = glob([\n        \"include/llvm/Support/*.def\",\n    ]),\n    deps = [\n        \":config\",\n        \":Demangle\",\n    ],\n)\n","cfg":"cc_library(\n    name = \"config\",\n    hdrs = [\n        \"include/llvm/Config/abi-breaking.h\",\n        \"include/llvm/Config/llvm-config.h\",\n    ],\n    copts = llvm_copts,\n    defines = llvm_config_defines + llvm_config_target_defines,\n    includes = [\"include\"],\n    textual_hdrs = [\n        \"include/llvm/Config/AsmParsers.def\",\n        \"include/llvm/Config/AsmPrinters.def\",\n        \"include/llvm/Config/Disassemblers.def\",\n        \"include/llvm/Config/Targets.def\",\n        \"include/llvm/Config/TargetExegesis.def\",\n        \"include/llvm/Config/TargetMCAs.def\",\n        # Needed for include scanner to find execinfo.h\n        \"include/llvm/Config/config.h\",\n    ],\n)\n","common":"}) + [\n    \"LLVM_VERSION_MAJOR={}\".format(LLVM_VERSION_MAJOR),\n    \"LLVM_VERSION_MINOR={}\".format(LLVM_VERSION_MINOR),\n    \"LLVM_VERSION_PATCH={}\".format(LLVM_VERSION_PATCH),\n    r'LLVM_VERSION_STRING=\\\"{}\\\"'.format(PACKAGE_VERSION),\n    # These shouldn't be needed by the C++11 standard, but are for some\n    # platforms (e.g. glibc < 2.18. See\n    # https://sourceware.org/bugzilla/show_bug.cgi?id=15366). These are also\n    # included unconditionally in the CMake build:\n    # https://github.com/llvm/llvm-project/blob/cd0dd8ece8e/llvm/cmake/modules/HandleLLVMOptions.cmake#L907-L909\n    \"__STDC_LIMIT_MACROS\",\n    \"__STDC_CONSTANT_MACROS\",\n    \"__STDC_FORMAT_MACROS\",\n]\n"}
SEL="//llvm:lx_wasip1_selected_config"
STOCK_CANONICAL=("llvm/include/llvm/Config/config.h","llvm/include/llvm/Config/llvm-config.h")
STOCK_INPUTS=("llvm/lx-stock-manual-config/config.h.in","llvm/lx-stock-manual-config/llvm-config.h.in")
GEN_PATHS={
 "include/llvm/Config/config.h":"llvm/lx-wasip1-generated/config.h",
 "include/llvm/Config/llvm-config.h":"llvm/lx-wasip1-generated/llvm-config.h",
 "include/llvm/Config/abi-breaking.h":"llvm/lx-wasip1-generated/abi-breaking.h",
 "tools/mlir/include/mlir/Config/mlir-config.h":"mlir/lx-wasip1-generated/mlir-config.h",
}
EXPORT_PATH="lib/cmake/llvm/LLVMExports.cmake"
TARGETS_ON=frozenset(["AARCH64","AMDGPU","ARM","NVPTX","POWERPC","RISCV","SYSTEMZ","X86"])
TARGETS_ALL=frozenset(["AARCH64","AMDGPU","ARC","ARM","AVR","BPF","CSKY","DIRECTX","HEXAGON","LANAI","LOONGARCH","M68K","MIPS","MSP430","NVPTX","POWERPC","RISCV","SPARC","SPIRV","SYSTEMZ","VE","WEBASSEMBLY","X86","XCORE","XTENSA"])
class Hold(Exception):pass
def need(x,c):
    if not x:raise Hold(c)
def pin(raw):return [len(raw),hashlib.sha256(raw).hexdigest()]
def exact_replace(t,old,new):
    need(type(t) is str and type(old) is str and type(new) is str and old and t.count(old)==1 and old!=new,"selected-config-anchor")
    result=t.replace(old,new,1)
    need(result.count(new)==1 and result.replace(new,old,1)==t,"selected-config-reverse")
    return result
def indent4(t):
    return "".join(("    "+line if line.strip() else line) for line in t.splitlines(keepends=True))
def q(s):return json.dumps(s,ensure_ascii=True,separators=(",",":"))
def template_rule(old,host_template,target_template):
    a="    substitutions = {\n";z="    },\n    template = "+q(host_template)+",\n"
    need(old.count(a)==old.count(z)==1,"selected-config-template")
    inner=old.split(a,1)[1].split(z,1)[0]
    old_segment=a+inner+z
    new_segment=("    substitutions = select({\n        "+q(SEL)+": {},\n"
       +"        \"//conditions:default\": {\n"+indent4(inner)+"        },\n    }),\n"
       +"    template = select({\n        "+q(SEL)+": "+q(target_template)+",\n"
       +"        \"//conditions:default\": "+q(host_template)+",\n    }),\n")
    return exact_replace(old,old_segment,new_segment)
def manual_rule(name,out,host_template,target_template):
    return ("expand_template(\n    name = "+q(name)+",\n    out = "+q(out)+",\n"
          +"    substitutions = {},\n    template = select({\n        "+q(SEL)+": "+q(target_template)+",\n"
          +"        \"//conditions:default\": "+q(host_template)+",\n    }),\n)\n")
def checked_source_transform(stock,os_linkopts):
    """Exact original five input bodies, source-only reversible transform."""
    need(type(stock) is dict and set(stock)==set(LOCKS),"selected-config-stock-roster")
    need(all(type(v) is bytes and pin(v)==LOCKS[k] for k,v in stock.items()),"selected-config-stock-pin")
    need(type(os_linkopts) is list and len(os_linkopts)==len(set(os_linkopts))<=5
         and all(type(x) is str and x in ("-lm","-latomic","-lrt","-ldl","-lexecinfo") for x in os_linkopts),"selected-config-linkopts")
    changes=[];res={}
    def apply(path,t,old,new):
        n=exact_replace(t,old,new);changes.append((path,old,new));return n
    p="llvm/BUILD.bazel";old=stock[p].decode("utf8","strict");t=old
    selector=("config_setting(\n    name = \"lx_wasip1_selected_config\",\n"
          +"    constraint_values = [\"@platforms//cpu:wasm32\", \"@platforms//os:wasi\"],\n"
          +"    visibility = [\"//visibility:public\"],\n)\n\n")
    manual=(manual_rule("lx_config_h_gen","include/llvm/Config/config.h","lx-stock-manual-config/config.h.in","lx-wasip1-generated/config.h")+"\n"+
            manual_rule("lx_llvm_config_h_gen","include/llvm/Config/llvm-config.h","lx-stock-manual-config/llvm-config.h.in","lx-wasip1-generated/llvm-config.h")+"\n")
    abi=template_rule(ANCHORS["abi"],"include/llvm/Config/abi-breaking.h.cmake","lx-wasip1-generated/abi-breaking.h")
    t=apply(p,t,ANCHORS["abi"],selector+manual+abi)
    sc=ANCHORS["cfg"]
    nc=exact_replace(sc,"    defines = llvm_config_defines + llvm_config_target_defines,\n",
       "    defines = llvm_config_defines + select({\n        "+q(SEL)+": [],\n        \"//conditions:default\": llvm_config_target_defines,\n    }),\n")
    t=apply(p,t,sc,nc)
    ss=ANCHORS["support"]
    ns=exact_replace(ss,"    linkopts = select({\n","    linkopts = select({\n        "+q(SEL)+": "+q(os_linkopts)+",\n")
    t=apply(p,t,ss,ns);res[p]=t
    p="llvm/config.bzl";t=stock[p].decode("utf8","strict")
    for name in ("os_defines = select({\n","builtin_thread_pointer = select({\n","llvm_config_defines = os_defines + builtin_thread_pointer + select({\n"):
        t=apply(p,t,name,name+"    "+q(SEL)+": [],\n")
    common=ANCHORS["common"]
    need(common.startswith("}) + [\n") and common.endswith("]\n"),"selected-config-common")
    body=common[len("}) + [\n"):-2]
    new=("}) + select({\n    "+q(SEL)+": [\n        \"__STDC_LIMIT_MACROS\",\n"
         +"        \"__STDC_CONSTANT_MACROS\",\n        \"__STDC_FORMAT_MACROS\",\n    ],\n"
         +"    \"//conditions:default\": [\n"+indent4(body)+"    ],\n})\n")
    t=apply(p,t,common,new);res[p]=t
    p="mlir/BUILD.bazel";t=stock[p].decode("utf8","strict")
    t=apply(p,t,ANCHORS["ml"],template_rule(ANCHORS["ml"],"include/mlir/Config/mlir-config.h.cmake","lx-wasip1-generated/mlir-config.h"));res[p]=t
    for path,t in res.items():
        z=t
        for p,old,new in reversed(changes):
            if p==path:z=exact_replace(z,new,old)
        need(z.encode("utf8")==stock[path],"selected-config-reverse")
    return {k:v.encode("utf8") for k,v in res.items()},[
        {"path":p,"oldAnchorPin":pin(old.encode("utf8")),"newAnchorPin":pin(new.encode("utf8"))} for p,old,new in changes]
def macro(text,name,expected):
    found=re.findall(r"(?m)^#[ \t]*define[ \t]+"+re.escape(name)+r"[ \t]+([^\r\n]+)$",text)
    need(found==[expected],"selected-config-generated-macro")
def generated_contract(generated,readback,formatter):
    """Readback evidence from exact same-run genuine CMake stock result.
    Caller supplies verified bytes read from exact existing descriptors and
    authoritative run/receipt binding; never accept caller's guessed flags.
    This function does not independently execute or read a file."""
    need(type(generated) is dict and set(generated)==set(GEN_PATHS)|{EXPORT_PATH},"selected-config-generated-roster")
    need(type(readback) is dict and readback.get("actualGenuineCMakeKnownReleaseBound") is True and
         readback.get("actualTargetABIArtifactsWasmHeaderOnly") is True and
         readback.get("actualFullTargetMaterialAdmission") is False,"selected-config-generated-release")
    rows=readback.get("actualGeneratedHeaderAndExportReadbacks")
    need(type(rows) is dict,"selected-config-generated-receipt")
    for k,v in generated.items():
        cap=8*(1<<20) if k==EXPORT_PATH else 256*1024
        need(type(v) is bytes and 0<len(v)<=cap and b"\0" not in v,"selected-config-generated-bytes")
        row=rows.get(k)
        need(type(row) is dict and row.get("pin")==pin(v),"selected-config-generated-pin")
        st=row.get("stat9")
        need(type(st) is list and len(st)==9 and all(type(x) is int and x>=0 for x in st) and
             stat.S_ISREG(st[2]) and st[3]==1 and st[6]==len(v),"selected-config-generated-stat")
        if k!=EXPORT_PATH:need(b"#cmakedefine" not in v,"selected-config-generated-unexpanded")
    llvm=generated["include/llvm/Config/llvm-config.h"].decode("utf8","strict")
    need(set(re.findall(r"(?m)^#[ \t]*define[ \t]+LLVM_HAS_([A-Z0-9]+)_TARGET[ \t]+[01]$",llvm))==TARGETS_ALL,"selected-config-generated-target-roster")
    for target in sorted(TARGETS_ALL):macro(llvm,"LLVM_HAS_"+target+"_TARGET","1" if target in TARGETS_ON else "0")
    for k,v in (("LLVM_ENABLE_THREADS","0"),("LLVM_DEFAULT_TARGET_TRIPLE",'"wasm32-wasip1"'),
                ("LLVM_HOST_TRIPLE",'"wasm32-wasip1"'),("LLVM_VERSION_MAJOR","21"),("LLVM_VERSION_MINOR","0"),
                ("LLVM_VERSION_PATCH","0"),("LLVM_VERSION_STRING",'"21.0.0git"')):macro(llvm,k,v)
    abi=generated["include/llvm/Config/abi-breaking.h"].decode("utf8","strict")
    for k in ("LLVM_ENABLE_ABI_BREAKING_CHECKS","LLVM_ENABLE_REVERSE_ITERATION"):macro(abi,k,"0")
    # Same actual generated interface parser, no approximation or injection.
    support=formatter["support_export"](generated[EXPORT_PATH])
    need(support==readback.get("actualObservedSupportInterface") and support.get("components")==["LLVMDemangle"]
         and support.get("actualSystemLibrariesLinkableClaim") is False,"selected-config-support-rejoin")
    return support["observedSystemLinkopts"]
def plan_configured_overlay(stock,generated,readback,formatter,selected):
    need(selected is True,"selected-config-scope")
    opts=generated_contract(generated,readback,formatter)
    replacements,changes=checked_source_transform(stock,opts)
    for a,b in zip(STOCK_CANONICAL,STOCK_INPUTS):replacements[b]=stock[a]
    for a,b in GEN_PATHS.items():replacements[b]=generated[a]
    need(len(replacements)==9 and not set(STOCK_CANONICAL)&set(replacements),"selected-config-derived-roster")
    return {"schema":"lx-selected-wasip1-generated-config-overlay-v1","actualCompleteSourceTransform":True,
            "replaceOrAdd":replacements,"omitOnlyFromDerivedRole":list(STOCK_CANONICAL),
            "exactSourceAnchorChanges":changes,"replacementPins":{k:pin(v) for k,v in replacements.items()},
            "actualSelectedSystemLinkopts":opts,"actualSystemLibrariesLinkableClaim":False,
            "actualStockRoleMustRemainImmutable":True,"actualNoFilesystemMutationByFormatter":True,
            "actualFullTargetMaterialAdmission":False}
