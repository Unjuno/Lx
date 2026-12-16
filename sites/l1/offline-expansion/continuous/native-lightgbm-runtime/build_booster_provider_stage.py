#!/usr/bin/env python3
"""Use pinned prior stage objects; compile only missing providers. Build, never run.

Run beside serial_probe_v2.py and verified source archives in the fixed attempt
parent. The original C API and prerequisite provider receipts must exist.
"""
from pathlib import Path
from runpy import run_path
from time import perf_counter
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import json
import tarfile

gate = run_path("serial_probe_v2.py")
sha = gate["sha"]
ROOT = Path("object-v2")
OUT = ROOT / "booster-provider-object-link-20261216T0104Z"
CAPI = ROOT / "c-api-provider-20261216T0058Z/c_api.o"
PRIOR = ROOT / "serial-provider-closure-20261216T0100Z"
TARBALL = Path("lightgbm-4.6.0.tar.gz")
SRC = "lightgbm-4.6.0/src/"
UPSTREAM = {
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
REUSE = {f:o["sha256"] for f,o in {
  "io/config_auto.cpp": {
    "bytes": 627437,
    "sha256": "599fd49c0e2b8af261366e230765b72deb8d399c7038b13daf2d090a08086690"
  },
  "io/config.cpp": {
    "bytes": 559496,
    "sha256": "4815b51b349de71652c798f4522db3f4ba86dba1fd0e2113ca11ed3c1f92619a"
  },
  "io/dataset_loader.cpp": {
    "bytes": 1018826,
    "sha256": "bf2b7372d9b116b729d4c3b283a5a27aa8cc49a359dc9ca47cce5ed4e72017c9"
  },
  "io/dataset.cpp": {
    "bytes": 1148173,
    "sha256": "57387b7fdfa6879c37aac7f7ed1e166cf56c1499ce102e797fc2303b9b533be1"
  },
  "treelearner/serial_tree_learner.cpp": {
    "bytes": 4647598,
    "sha256": "e083f6ba3d5529449b9400d1eb5172d5a445263dfd9b6a2802d33c56b5f49220"
  },
  "io/bin.cpp": {
    "bytes": 1966455,
    "sha256": "25f0ac09b727f217835fb47777889e6e9afac5b3979f61873ea41da9889898d0"
  }
}.items()}
LOCAL = {"serial_network_wasip1.cc":"9731f2b8d91634854cd99d707ac153b1ff89f92e28f6d2079808ebc2d0976e67",
         "booster_probe.cc":"717117c837909a4a231da670cc4a29e0869160f3781ccd0d73fdd5224570e8ee"}

def name(f):
    return f.replace("/", "__").rsplit(".", 1)[0]

def info(path):
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=sha(raw))

def record(file, value):
    gate["record"](OUT / file, value)

def main():
    assert info(ROOT / "train.o")["sha256"] == "5d8beec42aabff7ae8a5ba11dbc2c1dd9cc30831b6546b8bc68d09a240487fee"
    assert info(CAPI)["sha256"] == "55d2ced0d41e0bdd5e825293b386bc47034a9d3d1024277e5226572ebd8bff29"
    assert info(ROOT / gate["CXX"])["sha256"] == gate["CXX_SHA"]
    assert info(TARBALL)["sha256"] == gate["SOURCE_SHA"]
    assert all(info(PRIOR / (name(f) + ".o"))["sha256"] == h for f, h in REUSE.items())
    for f, h in LOCAL.items():
        assert info(Path(f))["sha256"] == h
    with tarfile.open(TARBALL) as ar:
        for f, h in UPSTREAM.items():
            assert sha(ar.extractfile(SRC + f).read()) == info(ROOT / (SRC + f))["sha256"] == h

    OUT.mkdir(mode=0o700, exist_ok=False)
    args = [gate["CXX"], *gate["BUILD"][1:-4]]
    args = ["../" + arg if i == 0 else "--sysroot=../" + arg.split("=", 1)[1] if arg.startswith("--sysroot=")
            else "-I../" + arg[2:] if arg.startswith("-I") else "-O0" if arg == "-O2" else arg
            for i, arg in enumerate(args)]
    args += ["-ffunction-sections", "-fdata-sections"]
    record("started.json", dict(scope="genuine-booster-one-machine", guest_allowed=False,
                                provider_flags=args, reuse=REUSE, source_pins=UPSTREAM, local=LOCAL))

    def one(f):
        n = name(f)
        source = "../../" + f if f in LOCAL else "../" + SRC + f
        cmd = args + ["-c", source, "-o", n + ".o"]
        result = dict(source=f, argv=cmd)
        record(n + ".started.json", result)
        before = perf_counter()
        try:
            gate["bounded"](OUT, cmd, n, 65, result)
            obj = OUT / (n + ".o")
            if obj.read_bytes()[:8] != b"\0asm\1\0\0\0":
                raise ValueError("not Wasm v1")
            result.update(status="compiled", object=info(obj))
        except Exception as e:
            result.update(status="failed", error=str(e))
            err = OUT / (n + ".err")
            if err.is_file():
                result["stderr"] = info(err)
                result["stderr_excerpt"] = err.read_text(errors="replace")[:7000]
        result["wall_seconds"] = round(perf_counter() - before, 3)
        record(n + ".terminal.json", result)
        print(json.dumps({k:v for k,v in result.items() if k != "argv"}), flush=True)
        return result

    # Driver and portability unit first. No redundant compilation of proved objects.
    jobs = iter([*LOCAL, *[f for f in UPSTREAM if f not in REUSE]])
    results = {}
    failed = False
    with ThreadPoolExecutor(max_workers=2) as exe:
        pending = {exe.submit(one, f): f for f in [next(jobs), next(jobs)]}
        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for item in done:
                f = pending.pop(item)
                result = item.result()
                results[f] = result
                failed |= result["status"] != "compiled"
            if not failed:
                for _ in range(2 - len(pending)):
                    f = next(jobs, None)
                    if f is not None:
                        pending[exe.submit(one, f)] = f

    summary = dict(provider_records=list(results.values()), artifact_reuse=REUSE, guest_attempted=False)
    if not failed:
        objects = [(("../" + PRIOR.name + "/") if f in REUSE else "") + name(f) + ".o" for f in UPSTREAM]
        cmd = [args[0], "--no-default-config", "--target=wasm32-wasip1", args[3],
               "-fwasm-exceptions", "-mllvm", "-wasm-use-legacy-eh=false", "-Wl,--gc-sections",
               "-Wl,--fatal-warnings", "-Wl,--error-limit=0",  # No allowance for undefined symbols
               "booster_probe.o", "serial_network_wasip1.o", "../" + CAPI.relative_to(ROOT).as_posix(),
               *objects, "-o", "booster.wasm"]
        link = {"argv": cmd}
        summary["link"] = link
        record("link.started.json", link)
        before = perf_counter()
        try:
            gate["bounded"](OUT, cmd, "link", 45, link)
            link.update(status="linked-not-run", module=info(OUT / "booster.wasm"))
        except Exception as e:
            link.update(status="failed", error=str(e))
            err = OUT / "link.err"
            if err.is_file():
                link["stderr"] = info(err)
                link["stderr_excerpt"] = err.read_text(errors="replace")[:12000]
        link["wall_seconds"] = round(perf_counter() - before, 3)
        print(json.dumps(link, indent=2), flush=True)
    record("terminal.json", summary)
    print("terminal", info(OUT / "terminal.json"), flush=True)
    if failed or summary["link"]["status"] != "linked-not-run":
        raise SystemExit(1)

if __name__ == "__main__":
    main()
