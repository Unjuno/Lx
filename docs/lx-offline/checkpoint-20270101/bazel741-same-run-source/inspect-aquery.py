#!/usr/bin/env python3
"""Selected public XLA native-wire aquery source adapter; no process launch.

This parses one complete bounded Bazel 7.4.1 JSON proto after separately
verified owned actor release. It never claims compile or provider admission.
Unknown schema, identity, target, artifact, action or input is fail closed.
"""
import argparse
import collections
import hashlib
import json
import os
import stat
from pathlib import Path, PurePosixPath
import re

MAX_GRAPH = 16 * 1024 * 1024
MAX_POLICY = 16 * 1024 * 1024
MAX_ROWS = 100000
MAX_ACTIONS = 20000
MAX_STEPS = 3000000
MAX_ARG = 32768
MAX_ARGS = 1500000
ROOT_TARGET = "//xla/pjrt/plugin/lx_static_reference:native_wire_codec"
SOURCE_TARGET = {ROOT_TARGET, "@xla" + ROOT_TARGET, "@@xla" + ROOT_TARGET}
WASI_FLAG = "--target=wasm32-wasip1"
SELECTED_MACRO = "-DLX_STATIC_WASIP1_REFERENCE_INTERPRETER"
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
class Hold(Exception): pass

def need(c, code):
    if not c:
        raise Hold(code)

def unique_obj(pairs):
    out = {}
    for k, v in pairs:
        need(k not in out, "duplicate-json-key")
        out[k] = v
    return out

def parse_file(path, cap):
    def ident(st): return (st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= cap, "file-shape-size")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as inp:
        need(ident(st) == ident(os.fstat(inp.fileno())), "file-rejoin")
        raw = inp.read(cap + 1)
        st2 = os.fstat(inp.fileno())
        need(ident(st) == ident(st2) == ident(path.lstat()), "file-rejoin")
    need(len(raw) == st.st_size <= cap, "file-rejoin")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_obj)
    return value, [len(raw), hashlib.sha256(raw).hexdigest()]

def obj(x, keys):
    need(type(x) is dict and set(x) <= set(keys.split()), "schema-fields")
    return x

def ls(x, max_n=MAX_ROWS):
    need(type(x) is list and len(x) <= max_n, "list-shape")
    return x

def st(x, max_n=MAX_ARG):
    need(type(x) is str and 0 < len(x) <= max_n and
         "\x00" not in x and "\r" not in x and "\n" not in x, "string-shape")
    return x

def uint(x, allow_zero=False):
    need(type(x) is int and int(not allow_zero) <= x <= 0xffffffff, "uint32")
    return x

def ids(x, max_n=MAX_ROWS):
    v = [uint(i) for i in ls(x, max_n)]
    need(len(v) == len(set(v)), "duplicate-id-reference")
    return v

def optbool(x, field):
    v = x.get(field, False)
    need(type(v) is bool, "boolean-shape")
    return v

def path(s):
    s = st(s, 4096)
    need(not s.startswith("/") and "\\" not in s and
         all(t not in ("", ".", "..") for t in s.split("/")), "relative-path")
    return s

def pin(p):
    need(type(p) is list and len(p) == 2 and
         type(p[0]) is int and p[0] >= 0 and
         type(p[1]) is str and HEX64.fullmatch(p[1]) is not None, "pin-shape")
    return p

def table(rows, fields):
    result = {}
    for row in ls(rows):
        r = obj(row, fields)
        i = uint(r.get("id"))
        need(i not in result, "table-duplicate-id")
        result[i] = r
    return result

def refs(v, tab):
    for i in v:
        need(i in tab, "unresolved-id")

class Budget:
    def __init__(self): self.n = 0
    def tick(self, n=1):
        self.n += n
        need(self.n <= MAX_STEPS, "graph-step-cap")

def acyclic(graph, budget):
    color = {}
    for root in graph:
        if color.get(root) == 2:
            continue
        stack = [(root, False)]
        while stack:
            n, end = stack.pop()
            budget.tick()
            if end:
                color[n] = 2
                continue
            c = color.get(n, 0)
            need(c != 1, "graph-cycle")
            if c == 2:
                continue
            color[n] = 1
            stack.append((n, True))
            for child in reversed(graph[n]):
                need(child in graph, "unresolved-id")
                if color.get(child) != 2:
                    stack.append((child, False))

def expand_paths(fragments, budget):
    parents = {}
    labels = {}
    for i, row in fragments.items():
        label = st(row.get("label"), 1024)
        need("/" not in label and "\\" not in label and label not in (".", ".."),
             "path-label")
        labels[i] = label
        p = uint(row.get("parentId", 0), True)
        parents[i] = [p] if p else []
    acyclic(parents, budget)
    out = {}
    for root in parents:
        n = root
        chain = []
        while n and n not in out:
            budget.tick()
            chain.append(n)
            need(len(chain) <= 128, "path-depth")
            n = parents[n][0] if parents[n] else 0
        pref = out[n] if n else ""
        for q in reversed(chain):
            pref = pref + "/" + labels[q] if pref else labels[q]
            out[q] = path(pref)
    return out

def dep_members(root_ids, deps, budget):
    seen = set()
    artifacts = set()
    stack = list(root_ids)
    while stack:
        i = stack.pop()
        budget.tick()
        if i in seen:
            continue
        seen.add(i)
        direct, trans = deps[i]
        budget.tick(len(direct) + len(trans))
        artifacts.update(direct)
        stack.extend(trans)
    return artifacts

def pair_rows(value):
    keys = set()
    for r in ls(value):
        r = obj(r, "key value")
        k = st(r.get("key"), 1024)
        need(k not in keys, "duplicate-key-value")
        keys.add(k)
        v = r.get("value", "")
        need(type(v) is str and len(v) <= MAX_ARG and "\x00" not in v,
             "key-value-shape")
    return keys

def argstr(x):
    need(type(x) is str and len(x) <= MAX_ARG and "\x00" not in x, "argument-shape")
    return x

def arguments(action):
    argv = [argstr(x) for x in ls(action.get("arguments", []), MAX_ARGS)]
    plans = {}
    for r in ls(action.get("paramFiles", [])):
        r = obj(r, "execPath arguments")
        p = path(r.get("execPath"))
        need(p not in plans, "duplicate-param")
        plans[p] = [argstr(x) for x in ls(r.get("arguments", []), MAX_ARGS)]
    used = set()
    expanded = []
    for a in argv:
        if a.startswith("@") and a[1:] in plans:
            need(a[1:] not in used, "duplicate-param-use")
            used.add(a[1:])
            args = plans[a[1:]]
            need(not any(q.startswith("@") for q in args), "nested-param")
            expanded.extend(args)
        else:
            expanded.append(a)
    need(used == set(plans) and len(expanded) <= MAX_ARGS, "unused-or-excess-param")
    return argv, expanded

def compiler_operand_boundary(argv):
    # Param-file expansion must resolve every response operand, including
    # response operands forwarded to the compiler/linker/assembler.
    for x in argv:
        if x.startswith("@") or (x.startswith(("-Wl,","-Wa,","-Wp,")) and
                any(i.startswith("@") for i in x.split(",")[1:])):
            return False
    return True

def selected_macro_state(argv):
    name = "LX_STATIC_WASIP1_REFERENCE_INTERPRETER"
    exact = 0
    conflict = False
    for i,x in enumerate(argv):
        if x == SELECTED_MACRO:
            if i and argv[i-1] in ("-Xclang","-Xpreprocessor","-Xassembler","-Xlinker"):
                conflict = True
            else:
                exact += 1
        elif x.startswith(("-D"+name,"-U"+name)) or \
             (x in ("-D","-U") and i+1<len(argv) and argv[i+1].startswith(name)) or \
             (x.startswith(("-Wp,","-Xclang=")) and name in x):
            conflict = True
    return exact,conflict

def target_driver_boundary(argv, sysroot):
    target = [x for x in argv if x.startswith("--target=")]
    roots = [x for x in argv if x.startswith("--sysroot=")]
    if target != [WASI_FLAG] or roots != ["--sysroot="+sysroot]:
        return False
    for x in argv:
        # All noncanonical, split, forwarded and contradictory target/sysroot
        # spellings H rather than accepting evidence by mere token presence.
        if (x in ("--","--target","-target","--sysroot","-isysroot","-triple",
                  "-aux-triple","-arch","-m32","-m64","-cc1") or
            x.startswith(("-target=","-isysroot","-triple=","-aux-triple=",
                          "-arch=","-Xclang=-triple","-Xlinker=--sysroot",
                          "-Xclang=--target")) or
            (x.startswith(("-Wl,","-Wa,","-Wp,")) and
             any(q in ("--target","-target","--sysroot","-isysroot","-triple") or
                 q.startswith(("--target=","-target=","--sysroot=","-isysroot","-triple="))
                 for q in x.split(",")[1:]))):
            return False
    # A forwarded canonical token is not a driver target or sysroot.
    for i,x in enumerate(argv[:-1]):
        if x in ("-Xclang","-Xlinker","-Xassembler","-Xpreprocessor") and \
                (argv[i+1] in ("--target","-target","--sysroot","-isysroot","-triple","-aux-triple") or
                 argv[i+1].startswith(("--target=","-target=","--sysroot=","-isysroot","-triple=","-aux-triple="))):
            return False
    return True

def bounded_optional_action_fields(a):
    for k in ("templateContent","fileContents"):
        if k in a:
            v=a[k]
            need(type(v) is str and len(v)<=MAX_GRAPH and "\x00" not in v,
                 "action-content-field")
    if "unresolvedSymlinkTarget" in a:
        st(a["unresolvedSymlinkTarget"],4096)
    if "executionPlatform" in a:
        v=a["executionPlatform"]
        need(type(v) is str and len(v)<=4096 and "\x00" not in v and
             "\n" not in v and "\r" not in v,"execution-platform")
    optbool(a,"isExecutable")

def root_policy(p):
    p = obj(p, "actualInputInventoryPin actualPreownedSourcePins actualPreownedGeneratedPins actualToolchainInputArtifacts actualTargetSdkRoot actualTargetSysroot actualTargetCompilerPaths actualHostCompilerPaths actualHostExecutionPlatforms actualAllowedHostGeneratorMnemonics")
    pin(p.get("actualInputInventoryPin"))
    for k in ("actualPreownedSourcePins", "actualPreownedGeneratedPins"):
        d = p.get(k)
        need(type(d) is dict and len(d) <= MAX_ROWS, "inventory-shape")
        for name, p0 in d.items():
            path(name)
            pin(p0)
    toolchain = [path(x) for x in ls(p.get("actualToolchainInputArtifacts", []))]
    need(len(toolchain) == len(set(toolchain)) and
         all(x in p["actualPreownedSourcePins"] for x in toolchain), "toolchain-input-policy")
    sdk = st(p.get("actualTargetSdkRoot"), 4096)
    sysroot = st(p.get("actualTargetSysroot"), 4096)
    need(sdk.startswith("/") and sysroot.startswith(sdk + "/") and
         all(t not in ("", ".", "..") for t in sdk[1:].split("/")) and
         all(t not in ("", ".", "..") for t in sysroot[1:].split("/")), "sdk-path")
    ttools = p.get("actualTargetCompilerPaths")
    need(type(ttools) is dict and set(ttools) == {"clang", "clangxx", "ar"} and
         ttools == {k:sdk + "/bin/" + v for k,v in
                    (("clang","clang"),("clangxx","clang++"),("ar","llvm-ar"))},
         "target-tool-policy")
    for k in ("actualHostCompilerPaths", "actualHostExecutionPlatforms", "actualAllowedHostGeneratorMnemonics"):
        v = [st(x, 4096) for x in ls(p.get(k), 128)]
        need(v and len(v) == len(set(v)), "host-policy")
    need(all(x.startswith("/") for x in p["actualHostCompilerPaths"]), "host-tool-path")
    return p

def inspect(graph, policy):
    policy = root_policy(policy)
    g = obj(graph, "artifacts actions targets depSetOfFiles configuration aspectDescriptors ruleClasses pathFragments")
    budget = Budget()
    fragments = table(g.get("pathFragments", []), "id label parentId")
    paths = expand_paths(fragments, budget)
    artifacts = table(g.get("artifacts", []), "id pathFragmentId isTreeArtifact")
    apaths = {}
    tree = set()
    for i, r in artifacts.items():
        f = uint(r.get("pathFragmentId"))
        need(f in paths, "artifact-path")
        apaths[i] = paths[f]
        if optbool(r, "isTreeArtifact"):
            tree.add(i)
    need(len(apaths) == len(set(apaths.values())), "ambiguous-artifact-path")
    classes = table(g.get("ruleClasses", []), "id name")
    for r in classes.values():
        st(r.get("name"), 1024)
    targets = table(g.get("targets", []), "id label ruleClassId")
    root_target_ids = set()
    for i, r in targets.items():
        label = st(r.get("label"), 4096)
        need(uint(r.get("ruleClassId")) in classes, "target-rule-class")
        if label in SOURCE_TARGET:
            root_target_ids.add(i)
    need(len(root_target_ids) == 1, "selected-root-target")
    configurations = table(g.get("configuration", []), "id mnemonic platformName checksum isTool")
    for r in configurations.values():
        st(r.get("mnemonic"), 1024)
        st(r.get("checksum"), 1024)
        st(r.get("platformName"), 1024)
        optbool(r, "isTool")
    aspects = table(g.get("aspectDescriptors", []), "id name parameters")
    for row in aspects.values():
        st(row.get("name"))
        pair_rows(row.get("parameters", []))
    dep_rows = table(g.get("depSetOfFiles", []), "id transitiveDepSetIds directArtifactIds")
    deps = {}
    for i, r in dep_rows.items():
        direct = ids(r.get("directArtifactIds", []))
        trans = ids(r.get("transitiveDepSetIds", []))
        refs(direct, artifacts)
        refs(trans, dep_rows)
        deps[i] = (direct, trans)
        budget.tick(len(direct) + len(trans))
    acyclic({k: v[1] for k, v in deps.items()}, budget)
    actions = ls(g.get("actions", []), MAX_ACTIONS)
    need(actions, "no-actions")
    outputs = {}
    inputs = set()
    parsed = []
    arg_total = 0
    count = collections.Counter()
    hold = collections.Counter()
    target_role_rows = 0
    for idx, a in enumerate(actions):
        a = obj(a, "targetId aspectDescriptorIds actionKey mnemonic configurationId arguments environmentVariables inputDepSetIds outputIds discoversInputs executionInfo paramFiles primaryOutputId executionPlatform templateContent substitutions fileContents unresolvedSymlinkTarget isExecutable")
        tid = uint(a.get("targetId"))
        need(tid in targets, "action-target")
        cid = uint(a.get("configurationId"))
        need(cid in configurations, "action-config")
        st(a.get("actionKey"), 1024)
        mnemonic = st(a.get("mnemonic"), 1024)
        cfg = configurations[cid]
        is_tool = optbool(cfg, "isTool")
        refs(ids(a.get("aspectDescriptorIds", [])), aspects)
        pair_rows(a.get("environmentVariables", []))
        pair_rows(a.get("executionInfo", []))
        pair_rows(a.get("substitutions", []))
        bounded_optional_action_fields(a)
        arg0, expanded = arguments(a)
        arg_total += len(expanded) + len(arg0)
        need(arg_total <= MAX_ARGS, "argument-count-cap")
        dep_ids = ids(a.get("inputDepSetIds", []))
        refs(dep_ids, deps)
        inputs.update(dep_ids)
        out_ids = ids(a.get("outputIds", []))
        refs(out_ids, artifacts)
        need(out_ids, "no-output")
        for oid in out_ids:
            need(oid not in outputs, "duplicate-producer")
            outputs[oid] = idx
        primary = uint(a.get("primaryOutputId", 0), True)
        need(primary == 0 or primary in out_ids, "primary-output")
        if optbool(a, "discoversInputs"):
            hold["planned-input-discovery"] += 1
        if any(i in tree for i in out_ids):
            hold["tree-output"] += 1
        if a.get("unresolvedSymlinkTarget"):
            hold["unresolved-symlink-action"] += 1
        # No action is executed. Every unmodeled action becomes pending/H for
        # any future compiler admission, even when this parse is structurally GO.
        if mnemonic in ("CppCompile", "CppArchive", "CppLink"):
            need(expanded and arg0 and all(x and "\n" not in x and "\r" not in x for x in expanded), "missing-or-invalid-compile-args")
            if not compiler_operand_boundary(expanded):
                hold["unlisted-response-operand"] += 1
            if "--" in expanded:
                hold["bare-option-terminator"] += 1
            role = "host" if is_tool else "target"
            count[role + "-" + mnemonic] += 1
            if tid in root_target_ids and not is_tool:
                target_role_rows += 1
            if role == "target":
                t = policy["actualTargetCompilerPaths"]
                valid_tools = [t["clang"],t["clangxx"]] if mnemonic == "CppCompile" else \
                    [t["ar"]] if mnemonic == "CppArchive" else [t["clangxx"]]
                if expanded[0] not in valid_tools:
                    hold["target-tool"] += 1
                if mnemonic != "CppArchive" and not target_driver_boundary(
                        expanded, policy["actualTargetSysroot"]):
                    hold["target-triple-sysroot"] += 1
                # Exact known incompatible Linux fallthrough from official
                # LLVM Bazel configuration. Never normalize it away.
                forbidden = ("-pthread", "-lpthread", "-ldl", "-shared", "-fPIC",
                    "-fpic", "-fpie", "-fPIE", "-flto", "-Wl,--allow-undefined",
                    "-DLLVM_ENABLE_THREADS=1", "-DHAVE_LIBPTHREAD=1",
                    "-DHAVE_BACKTRACE=1", "-DHAVE_REGISTER_FRAME=1",
                    "-DHAVE_LIBPTHREAD", "-DHAVE_BACKTRACE", "-DHAVE_REGISTER_FRAME",
                    "-Wl,-ldl", "-Wl,-lpthread")
                if any(x in forbidden or x.startswith("-flto=") or
                       "x86_64-unknown-linux-gnu" in x or
                       x.startswith("-Wl,--allow-undefined") for x in expanded):
                    hold["target-linux-or-dynamic"] += 1
                exact_macro,macro_conflict=selected_macro_state(expanded)
                if macro_conflict:
                    hold["conflicting-selected-macro"] += 1
                if mnemonic == "CppCompile" and tid in root_target_ids and exact_macro==0:
                    hold["missing-selected-macro"] += 1
            else:
                host_macro,host_macro_conflict=selected_macro_state(expanded)
                if expanded[0] not in policy["actualHostCompilerPaths"] or \
                        host_macro or host_macro_conflict or any(
                            x == WASI_FLAG or ("wasm32" in x and ("target" in x or "triple" in x)) or
                            policy["actualTargetSysroot"] in x for x in expanded):
                    hold["host-tool-or-target-flag"] += 1
        elif mnemonic in ("FileWrite", "TemplateExpand", "Symlink"):
            count["internal-write-or-symlink"] += 1
        elif mnemonic == "TdGenerate" and mnemonic in policy["actualAllowedHostGeneratorMnemonics"]:
            count["host-generator"] += 1
            if not expanded:
                hold["generator-no-args"] += 1
            elif not compiler_operand_boundary(expanded):
                hold["unlisted-response-operand"] += 1
        else:
            count["other"] += 1
            hold["unmodeled-action"] += 1
        exec_platform = a.get("executionPlatform", "")
        if expanded and exec_platform not in policy["actualHostExecutionPlatforms"]:
            hold["unknown-exec-platform"] += 1
        parsed.append((dep_ids, out_ids, mnemonic, expanded))
    need(target_role_rows > 0, "no-selected-target-actions")
    # Exact action/depset relation without flattening every action closure.
    relation = {("a",i): [("d",d) for d in p[0]] for i,p in enumerate(parsed)}
    for i,(direct,trans) in deps.items():
        relation[("d",i)] = ([("d",j) for j in trans] +
                              [("a",outputs[a]) for a in direct if a in outputs])
    acyclic(relation, budget)
    all_used = dep_members(inputs, deps, budget)
    leaves = set()
    for i in all_used:
        if i in outputs:
            continue
        p = apaths[i]
        leaves.add(p)
        # Prior actual material inventory is a prerequisite, not acquired by
        # this adapter. Graph action_key is not input identity.
        if p.startswith("bazel-out/"):
            if p not in policy["actualPreownedGeneratedPins"]:
                hold["unowned-generated-input"] += 1
        elif p not in policy["actualPreownedSourcePins"]:
            hold["unowned-source-input"] += 1
    # Link/archive input closure is expensive; bounded expansion only for
    # planned link/archive commands; all other graph relations retained.
    path_ids = {p:i for i,p in apaths.items()}
    for dep_ids, out_ids, mnemonic, argv in parsed:
        if mnemonic == "TdGenerate" and argv:
            tool_id = path_ids.get(argv[0])
            tool_action = outputs.get(tool_id)
            if (tool_id is None or tool_id not in dep_members(dep_ids, deps, budget) or
                tool_action is None or parsed[tool_action][2] != "CppLink" or
                not optbool(configurations[actions[tool_action]["configurationId"]],"isTool")):
                hold["unproved-host-generator-input"] += 1
        if mnemonic not in ("CppArchive", "CppLink"):
            continue
        ap = {apaths[i] for i in dep_members(dep_ids, deps, budget)}
        toolchain = set(policy["actualToolchainInputArtifacts"])
        declared = {i for i in ap if i.endswith((".a", ".o", ".obj", ".lib")) and i not in toolchain}
        actual = {x for x in argv[1:] if x.endswith((".a", ".o", ".obj", ".lib")) and
                  not x.startswith("-") and x not in {apaths[i] for i in out_ids}}
        if any(x.endswith((".so", ".dylib", ".dll")) for x in argv[1:]):
            hold["dynamic-link-input"] += 1
        # A target link may also use driver-resolved -l libraries. Their
        # stock SDK identity must be proven separately before actual compile.
        # Remove only the named action's output artifact, not other inputs.
        if (actual - declared - toolchain) or (declared - actual):
            hold["planned-link-input-binding"] += 1
    return {"stage":"public-native-wire-aquery", "graphStructurallyVerified":True,
            "targetActionRows":target_role_rows,"artifactCount":len(artifacts),
            "treeArtifacts":len(tree),"depSetCount":len(deps),
            "actionCount":len(actions),"sourceLeafCount":len(leaves),
            "argumentCount":arg_total,"boundedGraphSteps":budget.n,
            "roleCounts":dict(sorted(count.items())),
            "futureCompileHoldCounts":dict(sorted(hold.items())),
            "noActualBuildClaim":True,"futureCompileAdmission":False}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("graph", type=Path)
    p.add_argument("policy", type=Path)
    p.add_argument("inventory", type=Path)
    a = p.parse_args()
    try:
        g, gp = parse_file(a.graph, MAX_GRAPH)
        pol, pp = parse_file(a.policy, MAX_POLICY)
        inventory, ip = parse_file(a.inventory, MAX_POLICY)
        need(ip == pol.get("actualInputInventoryPin"), "input-inventory-pin")
        fields = ("actualPreownedSourcePins", "actualPreownedGeneratedPins", "actualToolchainInputArtifacts")
        need(type(inventory) is dict and set(inventory) == set(fields) and
             all(inventory[k] == pol.get(k) for k in fields), "input-inventory-join")
        result = inspect(g, pol)
        result["graphPin"] = gp
        result["policyPin"] = pp
        result["inputInventoryPin"] = ip
        result["status"] = "H" if result["futureCompileHoldCounts"] else "GO-graph-only"
        print(json.dumps(result, sort_keys=True,separators=(",",":")))
        return 0 if result["status"] == "GO-graph-only" else 2
    except Hold as e:
        print(json.dumps({"stage":"public-native-wire-aquery","status":"H","code":e.args[0]}))
        return 2
    except Exception:
        print('{"stage":"public-native-wire-aquery","status":"H","code":"unexpected-bounded-parse"}')
        return 2

if __name__=="__main__":
    raise SystemExit(main())
