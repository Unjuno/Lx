#!/usr/bin/env python3
"""Assemble the fixed source-first fixtures from pinned, already admitted local upstream files.
No wheel, installer, network, guest execution, storage access, or operation submission."""

import argparse
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import stat
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
BUNDLE_MAX = 256 * 1024
WIRE_MAX = 104 * 1024
EXPANDED_MAX = 2 * 1024 * 1024
LEAF_MAX = 1024 * 1024
MEMBER_MAX = 128
PART_BYTES = 65536
MATERIAL_ROOTS = {"pyyaml", "pycparser", "pycparser-core", "python-dateutil", "tzdata", "xlrd"}
PROFILE_IDS = {"pyyaml-schedule", "pycparser-outline", "calendar-dst", "xlrd-calibration"}
RESOURCE = re.compile(r".+[.](?:py|txt|json|csv|npy|npz|safetensors|lark|rst|md|toml|yaml|yml|ini|cfg|xml|html|css|svg|png|jpg|jpeg|pyi|typed)$")
META = re.compile(r"[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)$")
SAFE = re.compile(r"[A-Za-z0-9_.+-]+(?:/[A-Za-z0-9_.+-]+)*$")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def facts(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def safe(name):
    need(isinstance(name, str) and len(name) <= 240 and SAFE.fullmatch(name)
         and not {".", ".."}.intersection(name.split("/")), "invalid relative path")
    return name


def contained_read(root, path, pin, limit=LEAF_MAX):
    name = safe(path)
    root = root.resolve(strict=True)
    text_path = root / name
    need(text_path.resolve(strict=True) == text_path and text_path.is_file()
         and 0 < pin["bytes"] <= limit and text_path.stat().st_size == pin["bytes"],
         "not an exact regular source: " + name)
    with text_path.open("rb") as source:
        raw = source.read(pin["bytes"] + 1)
    need(facts(raw) == pin, "source identity differs: " + name)
    return raw


def fixed_mmap_shift(raw):
    old = b"\nimport mmap\n\n"
    branch = b"                if self.use_mmap:\n"
    pushed = branch + b"                    import mmap\n"
    need(raw.count(old) == raw.count(branch) == 1, "unexpected xlrd import layout")
    out = raw.replace(old, b"\n", 1).replace(branch, pushed, 1)
    need(out.replace(pushed, branch, 1).replace(b"\nMY_EOF", old + b"MY_EOF", 1) == raw,
         "non-reversible xlrd change")
    return out



def selected_leaf(member, folder, materials):
    origin = member["source"]
    name = safe(origin["path"])
    pin = origin["pin"]
    kind = origin["kind"]
    if kind == "authored_entry":
        need(origin["transform"] is None, "entry may not be transformed")
        raw = contained_read(folder, name, pin)
    elif kind == "generated_tag_version":
        need(member["path"] == name == "dateutil/_version.py"
             and origin["tag"] == "4.0.0"
             and origin["commit"] == "a78cbd81d5d03b5f126eb36edb92bca78972c804"
             and origin["transform"] is None, "unknown tag version contract")
        raw = b'# LX-generated from the official dateutil 4.0.0 tag; not official wheel bytes.\nversion = "4.0.0"\n'
        need(facts(raw)==pin, "generated version bytes differ")
    elif kind in ("official_tag_file", "published_core_metadata"):
        source = origin["material_root"]
        need(source in MATERIAL_ROOTS, "unexpected material root")
        raw = contained_read(materials, source+"/"+name, pin)
        if kind == "official_tag_file":
            oid = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()
            need(oid == origin["git_blob"], "pinned upstream Git blob differs")
        else:
            need(source == "pycparser-core" and name == "METADATA"
                 and origin["transform"] is None, "unrecognized published core metadata")
        if origin["transform"] is not None:
            need(origin["transform"] == "xlrd_2_0_1_mmap_import_in_filename_branch"
                 and source == "xlrd" and name == member["path"] == "xlrd/book.py",
                 "unrecognized source transformation")
            raw = fixed_mmap_shift(raw)
    else:
        raise ValueError("unknown material kind")
    need(facts(raw) == member["pin"], "project member differs: " + member["path"])
    return raw


def make_bundle(bundle, folder, materials):
    members = bundle["members"]
    names = [safe(m["path"]) for m in members]
    need(0 < len(names) == len(set(names)) <= MEMBER_MAX
         and names == sorted(names)
         and all(RESOURCE.fullmatch(n) or META.fullmatch(n) for n in names)
         and sum(m["pin"]["bytes"] for m in members) <= EXPANDED_MAX
         and bundle["compression_level"] in (6, 9), "stock Project bundle bounds")
    body = BytesIO()
    with ZipFile(body, "w") as z:
        for m in members:
            raw = selected_leaf(m, folder, materials)
            need(0 < len(raw) <= LEAF_MAX, "stock leaf size bound")
            info = ZipInfo(m["path"], date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=bundle["compression_level"])
    raw = body.getvalue()
    need(0 < len(raw) <= BUNDLE_MAX and facts(raw) == bundle["pin"],
         "exact ZIP does not match (original Python 3.12.16/zlib 1.4; no replacement accepted)")
    return raw


def rpc_size(name, args):
    msg = {"jsonrpc": "2.0", "id": "0" * 36, "method": "tools/call",
           "params": {"name": name, "arguments": args}}
    return len(json.dumps(msg, separators=(",", ":")).encode("ascii"))


def b64(raw):
    return base64.b64encode(raw).decode("ascii")


def describe_admission(weighed):
    routing = {}
    for role, raw in weighed.items():
        direct = rpc_size("runner_dataset_put", {"base64": b64(raw), "expected_sha256": facts(raw)["sha256"]})
        if direct <= WIRE_MAX:
            routing[role] = {"mode": "stock_dataset_put", "direct_rpc_bytes": direct}
            continue
        need(role in ("project", "dependency"), "not a project/dependency bundle")
        pieces = []
        for offset in range(0, len(raw), PART_BYTES):
            chunk = raw[offset:offset + PART_BYTES]
            part = facts(chunk)
            wire = rpc_size("runner_transfer_append", {"upload_id": "0" * 64, "offset_bytes": offset,
                                                       "sha256": part["sha256"], "base64": b64(chunk)})
            need(wire <= WIRE_MAX, "stock transfer body limit")
            pieces.append({"offset_bytes": offset, **part, "rpc_bytes": wire})
        need(len(pieces) == 2, "only these fixed two-part transfers supported")
        routing[role] = {"mode": "stock_verified_p0_two_part", "direct_rpc_bytes": direct, "parts": pieces}
    return routing


def prepare(case_id, materials):
    need(case_id in PROFILE_IDS, "unrecognized locked case")
    db = json.loads((HERE / "cases.json").read_bytes())
    need(db["schema"] == "lx.source_first.named_projects/v1" and set(db["cases"]) == PROFILE_IDS, "wrong recipe schema")
    case = db["cases"][case_id]
    folder = HERE / "cases" / case_id
    raw = contained_read(folder, case["input"]["fixture"], case["input"]["pin"], 4096)
    weighed = {n: make_bundle(b, folder, materials) for n, b in case["bundles"].items()}
    need(set(weighed) == ({"project", "dependency"} if case_id == "xlrd-calibration" else {"project"}), "bundle slots")
    weighed["input"] = raw
    routing = describe_admission(weighed)
    need(routing == case["admission"], "stock admission differs")
    request = {"project_id": facts(weighed["project"])["sha256"]}
    if "dependency" in weighed:
        request["dependency_id"] = facts(weighed["dependency"])["sha256"]
    request.update(entry_module=case["entry"], argv=[], inputs={
        "retain_result": True,
        "outputs": [{"name": case["output"]["name"], "max_bytes": case["output"]["max_bytes"]}],
        "datasets": [{"name": case["input"]["name"], "dataset_id": facts(raw)["sha256"],
                      "offset": 0, "length": len(raw), "sha256": facts(raw)["sha256"]}],
    })
    return weighed, {"schema": "lx.source_first.named_projects.offline/v1", "case": case_id,
                     "source_proof": "fixed_official_tag_or_published_core_metadata_and_explicit_generated_module",
                     "request_arguments_not_submitted": request, "stock_admission_plan": routing,
                     "expected_result": case["output"], "execution_or_site_operations": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=sorted(PROFILE_IDS))
    parser.add_argument("materials", type=Path, help="existing local pinned source layout, no network")
    parser.add_argument("out", type=Path, help="new private directory only")
    args = parser.parse_args()
    payloads, plan = prepare(args.case,args.materials.resolve(strict=True))
    out = args.out
    need(out.absolute().parent == out.parent.resolve(strict=True), "output parent must be canonical")
    out.mkdir(mode=0o700, exist_ok=False)
    names = {"project": "project.zip", "dependency": "dependencies.zip", "input": "input.bin"}
    for role, data in payloads.items():
        with (out / names[role]).open("xb") as f:
            f.write(data)
    with (out / "admission-plan.json").open("x", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({name: facts(raw) for name, raw in payloads.items()}, sort_keys=True))


if __name__ == "__main__":
    main()
