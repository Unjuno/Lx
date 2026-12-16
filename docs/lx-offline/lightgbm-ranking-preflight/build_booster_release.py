#!/usr/bin/env python3
"""Recreate the exact, audited LightGBM Booster command from pinned archives.

Default performs admission only. --build-once NEW_DIR is an explicit build,
never an implicit retry or a guest run. Preserve a started/terminal journal.
"""
import argparse
import json
from pathlib import Path
import hashlib
import io
import os
import signal
import subprocess
import tarfile
from types import SimpleNamespace

LGB = "lightgbm-4.6.0"
SDK = "wasi-sdk-34.0-x86_64-linux"
CXX = SDK + "/bin/clang++"
SOURCE_SHA = "cb1c59720eb569389c0ba74d14f52351b573af489f230032a1c9f314f8bab7fe"
SDK_SHA = "b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4"
CXX_SHA = "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"
BUILD = [CXX, "--no-default-config", "--target=wasm32-wasip1",
         "--sysroot=" + SDK + "/share/wasi-sysroot", "-std=c++17", "-O2",
         "-ffp-contract=off", "-fwasm-exceptions", "-mllvm", "-wasm-use-legacy-eh=false",
         "-DEIGEN_MPL2_ONLY", "-DEIGEN_DONT_PARALLELIZE",
         "-I" + LGB, "-I" + LGB + "/include", "-I" + LGB + "/external_libs/eigen",
         "-I" + LGB + "/external_libs/fast_double_parser/include",
         "-I" + LGB + "/external_libs/fmt/include", "-c", "train.cc", "-o", "train.o"]

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def pinned(file, size, digest):
    require(file.stat().st_size == size, "archive length: " + file.name)
    raw = file.read_bytes()
    require(sha(raw) == digest, "archive hash: " + file.name)
    return raw

def admit(raw, root, files, out=None):
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as ar:
        for name, digest in files.items():
            entry = ar.getmember(root + "/" + name)
            require(entry.isfile() and sha(ar.extractfile(entry).read()) == digest, name)
        if out is not None:
            ar.extractall(out, filter="data")

def record(path, data):
    with path.open("x") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def bounded(out, command, name, limit, evidence):
    record(out / (name + ".started.json"), {"argv": command})
    with (out / (name + ".out")).open("xb") as stdout, (out / (name + ".err")).open("xb") as stderr:
        proc = subprocess.Popen(command, cwd=out, env={"LC_ALL":"C","TZ":"UTC","TMPDIR":"."},
                                start_new_session=True, stdin=subprocess.DEVNULL,
                                stdout=stdout, stderr=stderr)
        try:
            evidence[name + "_exit"] = proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            evidence[name + "_exit"] = proc.returncode
            raise
    require(proc.returncode == 0 and not Path(stderr.name).stat().st_size, name + " failed without retry")

gate = SimpleNamespace(LGB=LGB, SDK=SDK, CXX=CXX, BUILD=BUILD, SOURCE_SHA=SOURCE_SHA,
                       SDK_SHA=SDK_SHA, CXX_SHA=CXX_SHA, require=require, sha=sha,
                       pinned=pinned, admit=admit, record=record, bounded=bounded)

SOURCES = {
  "c_api.cpp": "2117b97c301f0d565159cca968d161e7a8c1981bfdae57eb098cc37fa85d80e7",
  "io/config.cpp": "08dc6f974f4ab31f68431dd9fa2b935edcfb0bc518c244339e21f10ad1015926",
  "io/config_auto.cpp": "70ca30b8fb6c006f77249b8b649ff4b95f2e392c931fcaa90526ce9b9deb7b5c",
  "treelearner/serial_tree_learner.cpp": "ad9f9a6c3c7c6beec74b2518644b2f0152c2a68ce1ceb89e95da5722e3586d48",
  "io/dataset_loader.cpp": "783d5118b246323c91361a93078e5ea047df5181dee27723b4495d59926b9a6f",
  "io/dataset.cpp": "809a8d9ebdb2a4e1860d10fa0d7803894a52f9ecbe5f8a8aef5243811e52cf0e",
  "io/bin.cpp": "3386767e6bbc29c5adb3edafb7e29f5cbd1edde3a4fd72cc462c1c3698e0de33",
  "io/file_io.cpp": "7be1c477d008a4d2112eba13c2a40abaa436a54d742e17006707040bf90b9593",
  "io/json11.cpp": "67f89a7bd8c6fba373abf8b35bf99f7d59aefef15745b243b6636b27b88f6d63",
  "io/metadata.cpp": "da5f1f5ed55aabefa789f1780b2f62e84098e09528fa5a2a78e585abc09a13c0",
  "io/parser.cpp": "8ebc43e2f45175ae09ff54020c71bddf78ad74c080a2ba9822ebe64a77152ce5",
  "io/train_share_states.cpp": "7ad679149f1871d327383f55b6f173d2e296438a947734bc25e689debfc0fef0",
  "io/tree.cpp": "0d5f59647140af32ddcb342a4780b0f6945df37eafe5abe3bfa12fb9278f33ba",
  "treelearner/feature_histogram.cpp": "ac3c781e1cc726f725e187cb087b2981635c6cf0c52100b964f8e5032d9d5cff",
  "treelearner/gradient_discretizer.cpp": "1a0a7c56abb909d7c40dad27ad42e8959d60904c949b62937855e14cacc679e5",
  "utils/openmp_wrapper.cpp": "106aae7d6ee89bf2a780d1324657ef5e3d308f582a75e876a0e159e2a4cf63b2",
  "boosting/boosting.cpp": "d1f3649987c2311553a8f3771319ab4d8fc5a0f47be5ac46182088f4ff0936ed",
  "boosting/gbdt.cpp": "66f370c737709623608b17af671a5a9fbbcd5fc37b859a6d09379a1eaee32716",
  "boosting/gbdt_model_text.cpp": "8461fd96b377b6ba87e796ee911dc2abd8593063840ec5fe7bdb7c0cc7095414",
  "boosting/gbdt_prediction.cpp": "7aa3e0dc25d71bd46af0bc3ea146d0c93d4ff5393296d94643e4e02eb81f34fb",
  "boosting/prediction_early_stop.cpp": "e94295060c87397e7ac1642ce1bdd959dda2577ccbacb68a6bd4de15f972fad3",
  "boosting/sample_strategy.cpp": "01ec75472f199fd95cf4b247a1946c2c5a5c602b11e9bf6a176e63a701f49757",
  "treelearner/tree_learner.cpp": "574dbf1d89d08e377cbe767df301566d1d932a4236f661ea2957c23d6e576e59",
  "treelearner/linear_tree_learner.cpp": "ed355925ae9a734b8bca0645cab189e3d28b2edf647e3882af3d9d6863aafa25",
  "treelearner/data_parallel_tree_learner.cpp": "8f4dbc690d2d445263eaa6eb721b1a65b1459ab08793190ce7e250f1459ec6a8",
  "treelearner/feature_parallel_tree_learner.cpp": "f68e65f0c3a40d1fcc5366c788e48875775625b93aa01521a0d51f07a2ae28fd",
  "treelearner/voting_parallel_tree_learner.cpp": "9b577330322003f07b602f7050769b7496880eeadc71b187ab4da002e3321ee7",
  "metric/metric.cpp": "3f3d311a24e0834f9493102c2cedd1cb0738a6d5e45a7f7befb83e1bde2126fa",
  "metric/dcg_calculator.cpp": "410d6b6c2a2822c7a36f26f1f7eaf84c767f4f387acb0c6f8e8bace9f97e0e10",
  "objective/objective_function.cpp": "2ce83bf44da2d06b523ee9f22df7000d813362f21791d19683dbbfa734eccc69"
}
LOCAL = {
  "booster_probe.cc": "717117c837909a4a231da670cc4a29e0869160f3781ccd0d73fdd5224570e8ee",
  "serial_network_wasip1.cc": "9731f2b8d91634854cd99d707ac153b1ff89f92e28f6d2079808ebc2d0976e67"
}
OBJECTS = {
  "booster_probe.cc": "ac3e783d47907e0bc44f7f948f046515b25f2ed20bca575ab2e15927726bff78",
  "serial_network_wasip1.cc": "90b9ec88cb85467fc74e59a7a4ee305c85541ba2d23ff79e1b2561d8c0a41134",
  "io/file_io.cpp": "f063399178aff9642f714fdb96ca142d40a3813f0763e401151e164ab4df1e7d",
  "io/json11.cpp": "5109c87abcb907e99b87bb848d5d284e2b27a0e32bb933c49f76af9b24495be6",
  "io/parser.cpp": "983735e33c90c034438a750f8106e2f7984d039f8e7c134722d4b42827b85ce9",
  "io/metadata.cpp": "b88018a57a5de7204118a11606f5dd729bc2aee9cc97d6f98e90dcecf9c53e50",
  "io/train_share_states.cpp": "e7bf88731ed24b3e6a598639655eebb4cb8a58b0470f8f4d3cb0fa2c8f28ca68",
  "io/tree.cpp": "e3442eaf446e2dde5ba761ec4a6da14a31bc1cd73030b58102a6b8eec62738ca",
  "treelearner/gradient_discretizer.cpp": "0ba23476692dd309193325c6339df1f5626aa31357b4315d50fe2a466a848902",
  "utils/openmp_wrapper.cpp": "b0f0045243733a14bfc94d2b4e9278f86874725541820e5f35297b7b8950975b",
  "boosting/boosting.cpp": "e102e53ca3068d2e1ab2b9fd96d30c67a686aac946241c95a67c48b222cd2a67",
  "treelearner/feature_histogram.cpp": "912868722bcb6eb8dd5b7d3f9cbc3f0e51d3931ecc58e1cef7ba58b81681d329",
  "boosting/gbdt.cpp": "6a8a1e155229d81b02b6a3d05443f952c25847511695b2989eaf10e66be0af52",
  "boosting/gbdt_model_text.cpp": "724186d1d8847b9a38e55036e94e1bfcd01032b4478afca33148c7c90504c9ba",
  "boosting/gbdt_prediction.cpp": "1c9c74511b6cad2a6bf2dda4bb38dee7c52880e38936b7f18e0984993062a24f",
  "boosting/prediction_early_stop.cpp": "81fd70e9d869013c85f63ab0fdd62576c31b287a1ba9cfc1dac36cd40ad92ac9",
  "boosting/sample_strategy.cpp": "1c01ce07d141bc010673afe8d64ed49af5b2c5801efc2e5b841c4f6ac26ab54c",
  "treelearner/tree_learner.cpp": "9afc6d4edeac1338f99d10e9d21eea2b18e487f7f2852dc3f9962fd6ab92aae6",
  "treelearner/linear_tree_learner.cpp": "5015def04308953747e45575271b15ef47dda413ec795fd13dede548e0d76f9f",
  "treelearner/data_parallel_tree_learner.cpp": "9e2000dfe8c025633464181b2686e809dba3fb18d965d0e1fbc818d57b786716",
  "treelearner/feature_parallel_tree_learner.cpp": "167e03f90b4cc1bf7d2c38a38d4a75f4386b291e525bcca8bbeba18506396954",
  "metric/metric.cpp": "2ea550b8200e37d9b1460e75ff75bcea54a9fc035f7dc47e75fd680f88c0a14d",
  "metric/dcg_calculator.cpp": "2a9237b5b90802fdd0d5ef3135d3522a0b5abd51b2a913086c058f89811a4e4f",
  "treelearner/voting_parallel_tree_learner.cpp": "1deb5250b4c1cc56daef1290cfeef4ff86346b7aa4f89c0be2d73297bb67bd78",
  "objective/objective_function.cpp": "7ce82055b3b5d576bf393f9b0c9bf27bb80b00e810ab86d856e415cbd7482bc9",
  "io/config_auto.cpp": "599fd49c0e2b8af261366e230765b72deb8d399c7038b13daf2d090a08086690",
  "io/config.cpp": "4815b51b349de71652c798f4522db3f4ba86dba1fd0e2113ca11ed3c1f92619a",
  "io/dataset_loader.cpp": "bf2b7372d9b116b729d4c3b283a5a27aa8cc49a359dc9ca47cce5ed4e72017c9",
  "io/dataset.cpp": "57387b7fdfa6879c37aac7f7ed1e166cf56c1499ce102e797fc2303b9b533be1",
  "treelearner/serial_tree_learner.cpp": "e083f6ba3d5529449b9400d1eb5172d5a445263dfd9b6a2802d33c56b5f49220",
  "io/bin.cpp": "25f0ac09b727f217835fb47777889e6e9afac5b3979f61873ea41da9889898d0",
  "c_api.cpp": "55d2ced0d41e0bdd5e825293b386bc47034a9d3d1024277e5226572ebd8bff29"
}
REUSED_STAGE = ["io/config_auto.cpp","io/config.cpp","io/dataset_loader.cpp","io/dataset.cpp","treelearner/serial_tree_learner.cpp","io/bin.cpp"]
RAW_SHA = "76de59774c50f06e64cf442097cfb555a37f65ce086207e33e04302dda012d1c"
UNWIND_SHA = "7f54f7d31f7c31cf7921b7ea1c4addda6c72771eecf33a34cf491d8033d2feb9"
LINKER_SHA = "ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043"
UNWIND = gate.SDK + "/share/wasi-sysroot/lib/wasm32-wasip1/eh/libunwind.a"

def directory(source):
    if source == "c_api.cpp":
        return "c-api-provider-20261216T0058Z"
    if source in REUSED_STAGE:
        return "serial-provider-closure-20261216T0100Z"
    return "booster-provider-object-link-20261216T0104Z"

def object_name(source):
    return source.replace("/", "__").rsplit(".", 1)[0] + ".o"

def compiler_arguments():
    args = [gate.CXX, *gate.BUILD[1:-4]]
    args = ["../" + arg if i == 0 else "--sysroot=../" + arg.split("=", 1)[1] if arg.startswith("--sysroot=")
            else "-I../" + arg[2:] if arg.startswith("-I") else "-O0" if arg == "-O2" else arg
            for i, arg in enumerate(args)]
    return args + ["-ffunction-sections", "-fdata-sections"]

def compiler_for(source):
    path = "../../" + source if source in LOCAL else "../" + gate.LGB + "/src/" + source
    return compiler_arguments() + ["-c", path, "-o", object_name(source)]

def linker():
    args = compiler_arguments()
    return [args[0], "--no-default-config", "--target=wasm32-wasip1", args[3],
            "-fwasm-exceptions", "-Wl,--gc-sections", "-Wl,--fatal-warnings", "-Wl,--error-limit=0",
            *["../" + directory(f) + "/" + object_name(f) for f in [*LOCAL, *SOURCES]],
            "-Wl,--max-memory=100663296", "-Wl,-z,stack-size=1048576",
            "../" + UNWIND, "-o", "booster.wasm"]

def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("source_tarball", type=Path)
    p.add_argument("sdk_tarball", type=Path)
    p.add_argument("--build-once", type=Path, metavar="NEW_DIR")
    args = p.parse_args()
    source = gate.pinned(args.source_tarball, 1703705, gate.SOURCE_SHA)
    sdk = gate.pinned(args.sdk_tarball, 192383077, gate.SDK_SHA)
    local = {f: Path(__file__).with_name(f).read_bytes() for f in LOCAL}
    for f, contents in local.items():
        gate.require(gate.sha(contents) == LOCAL[f], f)
    src_pins = {"src/" + k: v for k, v in SOURCES.items()}
    sdk_pins = {"bin/clang-23": gate.CXX_SHA, "bin/lld": LINKER_SHA,
                UNWIND.removeprefix(gate.SDK + "/"): UNWIND_SHA}
    if args.build_once is None:
        gate.admit(source, gate.LGB, src_pins)
        gate.admit(sdk, gate.SDK, sdk_pins)
        print(json.dumps(dict(status="verified-inputs-only", compilers=0, object_count=len(OBJECTS),
                              linker=linker(), guest_started=False), indent=2))
        return
    work = args.build_once
    work.mkdir(mode=0o700, exist_ok=False)
    gate.record(work / "started.json", dict(source=gate.SOURCE_SHA, sdk=gate.SDK_SHA, guest_allowed=False))
    result = {"objects": {}, "status": "failed", "guest_started": False}
    try:
        root = work / "object-v2"
        root.mkdir(mode=0o700)
        for f, contents in local.items():
            (work / f).write_bytes(contents)
        gate.admit(source, gate.LGB, src_pins, root)
        gate.admit(sdk, gate.SDK, sdk_pins, root)
        gate.require(gate.sha((root / CXX).read_bytes()) == CXX_SHA, "compiler link target")
        gate.require(gate.sha((root / SDK / "bin/wasm-ld").read_bytes()) == LINKER_SHA, "linker link target")
        for f in [*LOCAL, *SOURCES]:
            folder = root / directory(f)
            folder.mkdir(mode=0o700, exist_ok=True)
            name = object_name(f)[:-2]
            progress = {"source": f}
            try:
                gate.bounded(folder, compiler_for(f), name, 65, progress)
                digest = gate.sha((folder / object_name(f)).read_bytes())
                gate.require(digest == OBJECTS[f], "object differs: " + f)
                progress["sha256"] = digest
            finally:
                result["objects"][f] = progress
        link = root / "booster-relink-20261216T0107Z"
        link.mkdir(mode=0o700)
        gate.bounded(link, linker(), "link", 45, result)
        result["wasm_sha256"] = gate.sha((link / "booster.wasm").read_bytes())
        gate.require(result["wasm_sha256"] == RAW_SHA, "linked Wasm differs")
        result["status"] = "linked-byte-identical-not-run"
    except Exception as e:
        result["error"] = str(e)
        raise
    finally:
        gate.record(work / "terminal.json", result)
        print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
