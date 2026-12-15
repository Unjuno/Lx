"""Build isolated, unexecuted candidate ZIPs from exact cached pure-wheel pins."""
import argparse
from collections import Counter
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import stat
from tempfile import TemporaryDirectory
from zipfile import BadZipFile
import zlib

from packaging import __version__ as packaging_version
from packaging.utils import InvalidWheelFilename, parse_wheel_filename

NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
FILE = re.compile(r"[a-zA-Z0-9_.+-]{1,240}\.whl")
SHA = re.compile(r"[0-9a-f]{64}")
REGISTRY_LIMIT = 1024 * 1024
WHEEL_LIMIT = 8 * 1024 * 1024


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def read_registry(path):
    with path.open("rb") as stream:
        raw = stream.read(REGISTRY_LIMIT + 1)
    if len(raw) > REGISTRY_LIMIT:
        raise ValueError("registry exceeds byte limit")
    obj = json.loads(raw, object_pairs_hook=unique_keys)
    if not isinstance(obj, dict) or obj.get("schema") != "lx.bulk_wheel_intake/v1":
        raise ValueError("invalid bulk wheel registry schema")
    rows = obj.get("candidates")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 256:
        raise ValueError("invalid candidate count")
    names = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid candidate row")
        name, versions, wheels = (row.get(key) for key in ("name", "versions", "wheels"))
        if (not isinstance(name, str) or not NAME.fullmatch(name) or name in names
                or row.get("status") != "pin_only" or not isinstance(versions, list)
                or not isinstance(wheels, list) or len(wheels) != 1 or len(versions) != 1
                or not isinstance(wheels[0], dict)):
            raise ValueError("invalid or duplicate candidate; exactly one pinned wheel per package is required")
        w = wheels[0]
        filename, length, checksum, version = (w.get(k) for k in ("filename", "bytes", "sha256", "version"))
        if (not isinstance(filename, str) or not FILE.fullmatch(filename) or not isinstance(version, str)
                or versions != [version] or not isinstance(checksum, str) or not SHA.fullmatch(checksum)
                or type(length) is not int or not 1 <= length <= WHEEL_LIMIT):
            raise ValueError("invalid wheel pin: " + name)
        try:
            dist, parsed, _, tags = parse_wheel_filename(filename)
        except InvalidWheelFilename as exc:
            raise ValueError("invalid wheel filename: " + name) from exc
        if dist != name or str(parsed) != version or any(t.abi != "none" or t.platform != "any" for t in tags):
            raise ValueError("filename does not match pure-wheel pin: " + name)
        names.add(name)
    return sorted(rows, key=lambda r: r["name"]), hashlib.sha256(raw).hexdigest()


def import_bundler(repo):
    # The caller explicitly supplies a trusted LX checkout, not a wheel or a script to run.
    module_path = repo / "dispatch/prepare_wheels.py"
    if not module_path.is_file():
        raise ValueError("approved LX checkout is missing dispatch/prepare_wheels.py")
    spec = spec_from_file_location("_lx_prepare_wheels", module_path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stage_single(row, wheel_dir, output, scratch, bundle):
    name = row["name"]
    wheel = row["wheels"][0]
    filename = wheel["filename"]
    row_result = {"name": name, "wheel_pin": {key: wheel[key] for key in ("filename", "version", "bytes", "sha256")}}
    source = wheel_dir / filename
    try:
        meta = source.lstat()
    except FileNotFoundError:
        return dict(row_result, status="not_acquired")
    if not stat.S_ISREG(meta.st_mode):
        return dict(row_result, status="rejected", reason="wheel_not_regular")
    if meta.st_size != wheel["bytes"]:
        return dict(row_result, status="rejected", reason="wheel_hash_or_size_mismatch")
    filename_out = name + "-" + wheel["version"] + ".zip"
    scratch_file = scratch / filename_out
    try:
        proof = bundle.make_bundle([(wheel["sha256"], source)], scratch_file, profile="resources")
    except ValueError as exc:
        code = ("wheel_hash_or_size_mismatch" if str(exc) == "wheel size or SHA-256 mismatch"
                else "wheel_not_accepted_by_pinned_bundler")
        return dict(row_result, status="rejected", reason=code)
    except (BadZipFile, KeyError, zlib.error):
        return dict(row_result, status="rejected", reason="wheel_archive_invalid")
    package = proof["packages"][0]
    folder = output / name
    folder.mkdir()
    scratch_file.rename(folder / filename_out)
    return dict(row_result, status="prepared_offline",
                dependency_resolution="not_performed",
                requires_dist=package["requires_dist"],
                requires_python=package["requires_python"],
                omitted_installer_scripts=package["omitted_installer_scripts"],
                archive={"path": f"{name}/{filename_out}", "bytes": proof["bytes"],
                         "sha256": proof["dataset_id"], "entries": proof["entries"],
                         "expanded_bytes": proof["expanded_bytes"]})


def prepare_bulk(registry, wheel_dir, output, repo):
    rows, registry_sha = read_registry(registry)
    bundle = import_bundler(repo)
    if not wheel_dir.is_dir():
        raise ValueError("wheel directory must exist")
    output.mkdir(exist_ok=False)
    with TemporaryDirectory(prefix=".lx-wheel-stage-", dir=output) as tmp:
        scratch = Path(tmp)
        packages = [stage_single(row, wheel_dir, output, scratch, bundle) for row in rows]
    counters = Counter(row["status"] for row in packages)
    report = {
        "schema": "lx.bulk_wheel_stage/v1", "registry_sha256": registry_sha,
        "profile": "resources", "host_toolkit_packaging": packaging_version,
        "host_toolkit_zlib": zlib.ZLIB_RUNTIME_VERSION,
        "counts": {key: counters[key] for key in ("not_acquired", "prepared_offline", "rejected")},
        "packages": packages, "wheel_installation": "not_performed",
        "wheel_import": "not_performed", "dependency_resolution": "not_performed",
        "guest_execution": "not_performed", "hosted_support": "not_established",
    }
    with (output / "batch.json").open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2, sort_keys=True)
        file.write("\n")
    if counters["rejected"]:
        code = 2
    elif counters["prepared_offline"] == 0:
        code = 3
    else:
        code = 0
    return report["counts"], code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path, help="trusted LX checkout with dispatch/prepare_wheels.py")
    parser.add_argument("--registry", required=True, type=Path, help="trusted approved-wheel manifest")
    parser.add_argument("--wheel-dir", required=True, type=Path, help="private local directory of available wheel files")
    parser.add_argument("--output", required=True, type=Path, help="new directory, never overwritten")
    args = parser.parse_args()
    try:
        counts, code = prepare_bulk(args.registry, args.wheel_dir, args.output, args.repo)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"bulk intake blocked: {exc}\n")
    print(json.dumps(counts, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
