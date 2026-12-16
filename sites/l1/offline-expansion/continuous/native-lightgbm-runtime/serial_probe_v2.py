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


def uleb(raw, pos):
    value = 0
    for shift in range(0, 35, 7):
        require(pos < len(raw), "truncated ULEB")
        byte = raw[pos]
        pos += 1
        require(shift != 28 or byte < 16, "u32 overflow")
        value |= (byte & 127) << shift
        if byte < 128:
            return value, pos
    raise ValueError("bad ULEB")


def check_sections(raw):
    # Wasm producers may pad section sizes to 5 bytes. Do not use objdump -f.
    require(raw[:8] == b"\0asm\1\0\0\0", "not Wasm v1")
    pos, ids, names = 8, [], []
    while pos < len(raw):
        kind = raw[pos]
        size, start = uleb(raw, pos + 1)
        pos = start + size
        require(pos <= len(raw), "truncated section")
        if kind == 0:
            length, i = uleb(raw, start)
            require(i + length <= pos, "invalid section name")
            name = raw[i:i + length].decode("utf8")
            names.append(name)
            if name in ("linking", "reloc.CODE", "reloc.DATA"):
                body = raw[i + length:pos]
                tag, j = uleb(body, 0)
                if name == "linking":
                    require(tag == 2 and j < len(body), "linking metadata")
                else:
                    expected = 10 if name == "reloc.CODE" else 11
                    require(tag < len(ids) and ids[tag] == expected, "relocation target")
                    count, k = uleb(body, j)
                    require(count > 0 and k < len(body), "empty relocations")
        ids.append(kind)
    for name in ("linking", "reloc.CODE", "reloc.DATA"):
        require(names.count(name) == 1, "missing or duplicate " + name)
    return names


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
