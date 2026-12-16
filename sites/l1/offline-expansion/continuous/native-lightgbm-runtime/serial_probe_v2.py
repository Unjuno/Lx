#!/usr/bin/env python3
"""LX LightGBM 4.6.0 serial probe v2 (Python 3.12+, x86_64 Linux build host).

Supply the original archives, not a mutable installed toolchain:
  https://pypi.org/project/lightgbm/4.6.0/#files
  https://github.com/WebAssembly/wasi-sdk/releases/tag/wasi-sdk-34
  python3 serial_probe_v2.py lightgbm-4.6.0.tar.gz wasi-sdk-34.0-x86_64-linux.tar.gz

Default: verify inputs and emit the build plan only. A separately authorized new
object attempt requires --compile-once NEW_DIRECTORY on a durable filesystem.
Never repeat a started attempt lacking a terminal receipt. No linking, guest,
Booster API or runtime result. This replacement is not a reconstruction of the
historical probe bytes in serial-probe-object-observed.json.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import tarfile

LGB = "lightgbm-4.6.0"
SDK = "wasi-sdk-34.0-x86_64-linux"
SOURCE_SHA = "cb1c59720eb569389c0ba74d14f52351b573af489f230032a1c9f314f8bab7fe"
SDK_SHA = "b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4"
CXX_SHA = "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"
NM_SHA = "54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0"
PROBE_SHA = "beac15216089f0ace0067d62a3db66fcfb8fa5afd4f7f811c0b75edc1c8e7cae"
PROBE = r'''// LX serial probe v2: one upstream tree trained on a fixed regression fixture.
#include <LightGBM/c_api.h>
#include <LightGBM/config.h>
#include <LightGBM/dataset.h>
#include <LightGBM/tree.h>
#include "src/treelearner/serial_tree_learner.h"
#include "src/objective/regression_objective.hpp"
#include <cmath>
#include <cstdio>
#include <limits>
#include <memory>

int main() {
  using namespace LightGBM;
  constexpr char params[] =
      "objective=regression tree_learner=serial device_type=cpu num_threads=1 "
      "deterministic=true force_col_wise=true verbosity=-1 max_depth=1 "
      "num_leaves=2 min_data_in_leaf=1 min_data_in_bin=1 max_bin=255 "
      "feature_pre_filter=false learning_rate=1 boost_from_average=false";
  const double x[] = {0, 1, 2, 3, 4, 5, 6, 7};
  const float y[] = {0, 0, 0, 0, 2, 2, 2, 2};
  DatasetHandle handle = nullptr;
  if (LGBM_DatasetCreateFromMat(x, C_API_DTYPE_FLOAT64, 8, 1, 1, params,
                                nullptr, &handle) || !handle) return 1;
  std::unique_ptr<void, decltype(&LGBM_DatasetFree)> owner(handle, &LGBM_DatasetFree);
  if (LGBM_DatasetSetField(handle, "label", y, 8, C_API_DTYPE_FLOAT32)) return 2;
  const auto* data = static_cast<const Dataset*>(handle);
  Config config;
  config.Set(Config::Str2Map(params));
  RegressionL2loss loss(config);
  loss.Init(data->metadata(), 8);
  double initial[8]{};
  score_t grad[8]{}, hess[8]{};
  loss.GetGradients(initial, grad, hess);
  SerialTreeLearner learner(&config);
  learner.Init(data, loss.IsConstantHessian());
  std::unique_ptr<Tree> tree(learner.Train(grad, hess, true));
  if (!tree || tree->num_leaves() != 2 || tree->split_feature(0) != 0) return 3;
  const double cut = data->RealThreshold(tree->split_feature_inner(0), tree->threshold_in_bin(0));
  const double gain = tree->split_gain(0);
  const double test[] = {1.5, 3.5, 5.5, std::numeric_limits<double>::quiet_NaN()};
  double out[4];
  for (int i = 0; i < 4; ++i) out[i] = tree->Predict(test + i);
  std::printf("%.17g %.17g %.17g %.17g %.17g %.17g\n",
              cut, gain, out[0], out[1], out[2], out[3]);
  // These are checks, not inputs to training or prediction. NaNs fail closed.
  return !(std::abs(cut - 3.5) < 1e-12 && std::abs(gain - 8) < 1e-6 &&
           std::abs(out[0]) < 1e-12 && std::abs(out[1]) < 1e-12 &&
           std::abs(out[2] - 2) < 1e-12 && std::abs(out[3]) < 1e-12);
}
'''.encode("ascii")

CXX = SDK + "/bin/clang++"
NM = SDK + "/bin/llvm-nm"
BUILD = [CXX, "--no-default-config", "--target=wasm32-wasip1",
         "--sysroot=" + SDK + "/share/wasi-sysroot", "-std=c++17", "-O2",
         "-ffp-contract=off", "-fwasm-exceptions", "-mllvm", "-wasm-use-legacy-eh=false",
         "-DEIGEN_MPL2_ONLY", "-DEIGEN_DONT_PARALLELIZE",
         "-I" + LGB, "-I" + LGB + "/include", "-I" + LGB + "/external_libs/eigen",
         "-I" + LGB + "/external_libs/fast_double_parser/include",
         "-I" + LGB + "/external_libs/fmt/include", "-c", "train.cc", "-o", "train.o"]
INSPECT = [NM, "--demangle", "--undefined-only", "train.o"]
NEEDED = ("LGBM_DatasetCreateFromMat", "LGBM_DatasetSetField", "LGBM_DatasetFree",
          "LightGBM::Config::Set(", "LightGBM::Config::Str2Map(",
          "LightGBM::SerialTreeLearner::SerialTreeLearner(",
          "LightGBM::SerialTreeLearner::~SerialTreeLearner(",
          "LightGBM::SerialTreeLearner::Init(", "LightGBM::SerialTreeLearner::Train(")


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pinned(path, size, digest):
    require(path.stat().st_size == size, "wrong length: " + path.name)
    data = path.read_bytes()
    require(sha(data) == digest, "wrong digest: " + path.name)
    return data


def admit(blob, root, files, out=None):
    # Read once from a verified compressed snapshot. No upstream scripts are run.
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as ar:
        for name, digest in files.items():
            entry = ar.getmember(root + "/" + name)
            require(entry.isfile() and sha(ar.extractfile(entry).read()) == digest, name)
        if out is not None:
            ar.extractall(out, filter="data")


def leb32(raw, pos, *, signed=False):
    value = 0
    for shift in range(0, 35, 7):
        require(pos < len(raw), "truncated LEB")
        byte = raw[pos]
        pos += 1
        value |= (byte & 127) << shift
        if byte < 128:
            if signed and byte & 64:
                value -= 1 << (shift + 7)
            lo, hi = (-(1 << 31), 1 << 31) if signed else (0, 1 << 32)
            require(lo <= value < hi, "32-bit LEB overflow")
            return value, pos
    raise ValueError("oversized LEB")


def uleb(raw, pos):
    return leb32(raw, pos)


def vector_spans(raw, *, data):
    count, pos = uleb(raw, 0)
    require(0 < count <= len(raw) - pos, "invalid segment or body count")
    spans = []
    for _ in range(count):
        if data:
            mode, pos = uleb(raw, pos)
            require(mode in (0, 1, 2), "unsupported data mode")
            if mode == 2:
                memory, pos = uleb(raw, pos)
                require(memory == 0, "unexpected data memory")
            if mode != 1:
                require(raw[pos:pos + 1] in (b"\x41", b"\x23"), "invalid data offset expression")
                _, pos = leb32(raw, pos + 1, signed=raw[pos] == 0x41)
                require(raw[pos:pos + 1] == b"\x0b", "unterminated data offset expression")
                pos += 1
        size, pos = uleb(raw, pos)
        end = pos + size
        require(end <= len(raw), "truncated data segment or code body")
        if not data:
            require(size >= 2 and raw[end - 1] == 0x0b, "invalid code body framing")
        spans.append((pos, end))
        pos = end
    require(pos == len(raw), "trailing data or code bytes")
    return spans


def linking_symbol_count(raw):
    version, pos = uleb(raw, 0)
    require(version == 2, "unexpected linking metadata version")
    count = None
    seen = set()
    while pos < len(raw):
        kind, pos = uleb(raw, pos)
        size, pos = uleb(raw, pos)
        end = pos + size
        require(end <= len(raw) and kind not in seen, "invalid linking subsection")
        seen.add(kind)
        if kind == 8:  # WASM_SYMBOL_TABLE
            payload = raw[pos:end]
            count, p = uleb(payload, 0)
            require(0 < count <= (len(payload) - p) // 2, "invalid symbol count")
        pos = end
    require(count is not None, "missing linking symbol table")
    return count


# wasm32 relocation layout from WebAssembly tool-conventions. llvm-nm also
# checks the underlying symbol kinds and whole object. No 64-bit relocations.
WIDTH = {0: 5, 1: 5, 2: 4, 3: 5, 4: 5, 5: 4, 6: 5, 7: 5, 8: 4, 9: 4,
         10: 5, 11: 5, 12: 5, 13: 4, 20: 5, 21: 5, 23: 4, 26: 4}
ADDEND = {3, 4, 5, 8, 9, 11, 21, 23}


def check_relocations(raw, sections, want, spans, symbols, types, target_name=None):
    target, pos = uleb(raw, 0)
    require(target < len(sections) and sections[target][0] == want, "relocation target")
    if want == 0:
        _, payload, name = sections[target]
        require(name == target_name and not name.startswith("reloc."), "custom relocation target")
        spans = [(0, len(payload))]
    count, pos = uleb(raw, pos)
    require(count <= (len(raw) - pos) // 3, "truncated relocation table")
    require(want != 10 or count > 0, "empty code relocations")
    span = previous_end = 0
    for _ in range(count):
        kind, pos = uleb(raw, pos)
        offset, pos = uleb(raw, pos)
        index, pos = uleb(raw, pos)
        require(kind in WIDTH, "unsupported relocation type")
        require(index < (types if kind == 6 else symbols), "relocation index")
        if kind in ADDEND:
            _, pos = leb32(raw, pos, signed=True)
        end = offset + WIDTH[kind]
        require(offset >= previous_end, "out-of-order or overlapping relocations")
        while span < len(spans) and offset >= spans[span][1]:
            span += 1
        require(span < len(spans) and spans[span][0] <= offset and end <= spans[span][1],
                "relocation outside payload or across boundary")
        previous_end = end
    require(pos == len(raw), "trailing relocation bytes")


def check_sections(raw):
    # Pinned serial-probe structural gate, not a general WebAssembly validator.
    require(raw[:8] == b"\0asm\1\0\0\0", "not Wasm v1")
    pos, sections, customs, core = 8, [], {}, {}
    while pos < len(raw):
        kind = raw[pos]
        size, start = uleb(raw, pos + 1)
        pos = start + size
        require(pos <= len(raw), "truncated section")
        payload = raw[start:pos]
        name = None
        if kind == 0:
            length, i = uleb(payload, 0)
            require(i + length <= len(payload), "invalid section name")
            name = payload[i:i + length].decode("utf8")
            if name == "linking" or name.startswith("reloc."):
                require(name not in customs, "duplicate " + name)
            payload = payload[i + length:]
            customs[name] = payload
        else:
            require(kind <= 13 and kind not in core, "invalid or duplicate core section")
            core[kind] = payload
        sections.append((kind, payload, name))
    require(10 in core and 11 in core, "missing code or data section")
    require("linking" in customs and "reloc.CODE" in customs, "missing linking or code relocations")
    code = vector_spans(core[10], data=False)
    data = vector_spans(core[11], data=True)
    if 12 in core:
        count, end = uleb(core[12], 0)
        require(count == len(data) and end == len(core[12]), "data count mismatch")
    types = uleb(core[1], 0)[0] if 1 in core else 0
    symbols = linking_symbol_count(customs["linking"])
    check_relocations(customs["reloc.CODE"], sections, 10, code, symbols, types)
    # A data section needs reloc.DATA only when its payload contains relocations.
    if "reloc.DATA" in customs:
        check_relocations(customs["reloc.DATA"], sections, 11, data, symbols, types)
    for name, payload in customs.items():
        if name.startswith("reloc.") and name not in ("reloc.CODE", "reloc.DATA"):
            check_relocations(payload, sections, 0, [], symbols, types, name[6:])
    return list(customs)


def check_symbols(raw):
    fields = (line.split(None, 1) for line in raw.decode().splitlines())
    symbols = [f[1].strip() for f in fields if len(f) == 2 and f[0] == "U"]
    for name in NEEDED:
        require(any(s.startswith(name) if name.endswith("(") else s == name for s in symbols),
                "missing undefined symbol " + name)


def record(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def bounded(out, cmd, name, limit, result):
    with (out / (name + ".out")).open("xb") as stdout, (out / (name + ".err")).open("xb") as stderr:
        proc = subprocess.Popen(cmd, cwd=out, env={"LC_ALL": "C", "TZ": "UTC", "TMPDIR": "."},
                                start_new_session=True, stdin=subprocess.DEVNULL,
                                stdout=stdout, stderr=stderr)
        try:
            result[name + "_exit"] = proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            result[name + "_exit"] = proc.returncode
            raise
    require(proc.returncode == 0 and not Path(stderr.name).stat().st_size, name + " failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("source", type=Path)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("--compile-once", type=Path, metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    out = args.compile_once
    require(sha(PROBE) == PROBE_SHA, "probe changed")
    source = pinned(args.source, 1703705, SOURCE_SHA)
    sdk = pinned(args.sdk, 192383077, SDK_SHA)
    if out is not None:
        out.mkdir(mode=0o700, exist_ok=False)
    admit(source, LGB, {
        "src/objective/regression_objective.hpp": "0065320726db133b7b941add98962a3a190b92609e5dfc5242f71980f681ef3b",
        "src/treelearner/serial_tree_learner.h": "b87ab4da546b8b387d683f73eb66109fb84bf1fd9a26a5bbba3c4268d72bf567",
        "src/treelearner/serial_tree_learner.cpp": "ad9f9a6c3c7c6beec74b2518644b2f0152c2a68ce1ceb89e95da5722e3586d48",
    }, out)
    admit(sdk, SDK, {"bin/clang-23": CXX_SHA, "bin/llvm-nm": NM_SHA}, out)
    plan = dict(scope="serial-v2-object-only", source=SOURCE_SHA, sdk=SDK_SHA, probe=PROBE_SHA,
                recipe=sha(Path(__file__).read_bytes()), compile=BUILD, inspect=INSPECT)
    if out is None:
        print(json.dumps(dict(plan, status="verified-inputs-only", compiler_runs=0), indent=2))
        return
    require(sha((out / CXX).read_bytes()) == CXX_SHA, "compiler changed")
    require(sha((out / NM).read_bytes()) == NM_SHA, "inspector changed")
    (out / "train.cc").write_bytes(PROBE)
    record(out / "started.json", plan)
    result = dict(plan, status="failed", link_or_guest=False)
    try:
        bounded(out, BUILD, "compiler", 25, result)
        obj = (out / "train.o").read_bytes()
        result.update(object_sha256=sha(obj), object_bytes=len(obj))
        result["sections"] = check_sections(obj)
        bounded(out, INSPECT, "nm", 5, result)
        symbols = (out / "nm.out").read_bytes()
        check_symbols(symbols)
        result.update(undefined_sha256=sha(symbols), status="object-checked-only")
    except Exception as exc:
        result["error"] = str(exc)
        record(out / "terminal.json", result)
        raise
    record(out / "terminal.json", result)


if __name__ == "__main__":
    main()
