#!/usr/bin/env python3
"""Offline, fixed-scope admission evidence. No operation here can run WASI."""
import hashlib
import json
import math
import os
from pathlib import Path
import stat

DATA_SHA = "de613806cde54654267cdb15b405cb43646ffa6a63abb5d83b021740742b5749"
PRODUCER_RECEIPT_SHA = "6f13ba776051fd39e18fb4e6f719a08b616ba5b8675e402aeb4c00aa044c13e8"
LOADER_SHA = "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5"
ADMITTED = "ADMITTED_VERIFICATION_ONLY"
SPENT = "HELD_ALREADY_RESERVED"
UNCERTAIN = "HELD_STORAGE_UNCERTAIN"
MAX_JSON_BYTES = 4096

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(data):
    return (json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("utf8")

def contract():
    return {
        "schema":"lx.offline.fixed_interp_sparse_handoff.v1",
        "purpose":"verify admission only; no retained or hosted dispatcher",
        "producer":{
            "wasm_sha256":"d78784c3d9e733141adbd942b012e9ec2073c3191089df4ffe20947b271a8a4a",
            "zip_sha256":"5b5769f8f255cb6ee2cf6ac0c07be4dea0220958cbf6ced6bb93acab5dc3e295",
            "source_sha256":"de47546d92ef31467eed6dedc746165cefb7ccb6f5014531b5e5422ddcbb267f",
            "terminal_receipt_sha256":PRODUCER_RECEIPT_SHA,
        },
        "consumer":{
            "wasm_sha256":"bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066",
            "zip_sha256":"1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362",
            "source_sha256":"1b6289124e8f5dda4fcd5d13f837d125d032159e9933170178970721cd929e66",
            "expected_stdout_sha256":"adaf3037348c85849630cdb0425c9ecb834d4b7961909b6deb398d9164685a26",
            "policy_sha256":LOADER_SHA,
            "fuel_cap":650000000,"max_memory_mib":96,
        },
        "payload":{
            "bytes":225,"sha256":DATA_SHA,"format":"utf8_json",
            "shape":[2,9],"dtype":"float64","axis":1,
            "query":[-8.0,-6.0,-4.0,-2.0,0.0,3.0,4.0,8.0,12.0],
            "scipy":"1.18.1","boundary_rejects":2,
        },
        "mount":{"path":"/work/dataset.bin","read_only":True,"archived_cap_bytes":262144},
    }

class Reject(ValueError):
    pass

def require(condition, cause):
    if not condition:
        raise Reject(cause)

def strict_json(data):
    def fields(pairs):
        out={}
        for k,v in pairs:
            require(k not in out,"duplicate_json_member")
            out[k]=v
        return out
    def no_nonfinite(_):
        raise Reject("nonfinite_json")
    require(type(data) is bytes and 0<len(data)<=MAX_JSON_BYTES,"bounded_json")
    try:
        return json.loads(data.decode("utf8","strict"),object_pairs_hook=fields,parse_constant=no_nonfinite)
    except Reject:
        raise
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Reject("invalid_json") from None

def parse_manifest(blob):
    item=strict_json(blob)
    expected=contract()
    require(type(item) is dict and set(item)==set(expected),"manifest_keys")
    for field in expected:
        try:
            ok=canonical(item[field])==canonical(expected[field])
        except (ValueError, RecursionError):
            ok=False
        require(ok,"manifest_"+field)
    require(blob==canonical(expected),"manifest_not_exact_canonical_bytes")
    return item

def validate_payload(blob, expected):
    value=strict_json(blob)
    require(type(value) is dict and set(value)=={"boundary_rejects","dtype","fills","shape","values","version"},
            "payload_keys")
    shape=value["shape"]
    require(type(shape) is list and all(type(x) is int for x in shape) and shape==expected["shape"],
            "payload_declared_shape")
    require(value["dtype"]==expected["dtype"] and value["version"]==expected["scipy"]
            and type(value["boundary_rejects"]) is int
            and value["boundary_rejects"]==expected["boundary_rejects"],"payload_metadata")
    for name,cols in (("values",9),("fills",4)):
        array=value[name]
        require(type(array) is list and len(array)==2 and
                all(type(row) is list and len(row)==cols for row in array),"payload_"+name+"_shape")
        require(all(type(v) is float and math.isfinite(v) for row in array for v in row),
                "payload_"+name+"_float64")
    require(len(blob)==expected["bytes"],"payload_byte_length")
    require(digest(blob)==expected["sha256"],"payload_digest")

def validate_receipt(blob, data, item):
    require(type(blob) is bytes and 0<len(blob)<=MAX_JSON_BYTES
            and digest(blob)==item["producer"]["terminal_receipt_sha256"],"producer_receipt_digest")
    receipt=strict_json(blob)
    check=item["producer"]
    require(receipt["verified"] is True and receipt["stop_observed"] is True
            and type(receipt["guest_calls"]) is int and receipt["guest_calls"]==1
            and receipt["exit_code"]==0 and receipt["termination"] is None
            and receipt["candidate_sha256"]==check["wasm_sha256"]
            and receipt["zip_sha256"]==check["zip_sha256"]
            and receipt["source_sha256"]==check["source_sha256"]
            and receipt["stdout_sha256"]==item["payload"]["sha256"]
            and receipt["stdout_bytes"]==len(data) and receipt["stdout"].encode("utf8")==data,
            "producer_receipt_contract")

def ticket_id(manifest):
    # Fixed identity includes producer receipt and consumer bytes/runtime/operation, not caller-supplied replay IDs.
    return digest(b"LX/OFFLINE/FIXED-HANDOFF/V1\x00"+manifest)

def verify_and_reserve(manifest, payload, producer_receipt, private_dir):
    """Return one proof-only admission; any preexisting reservation remains held."""
    item=parse_manifest(manifest)
    validate_payload(payload,item["payload"])
    validate_receipt(producer_receipt,payload,item)
    ticket=ticket_id(manifest)
    name=ticket+".json"
    record=canonical({
        "ticket":ticket,"manifest_sha256":digest(manifest),"payload_sha256":digest(payload),
        "producer_receipt_sha256":item["producer"]["terminal_receipt_sha256"],
        "state":"VERIFICATION_ONLY_RESERVED_NO_EXECUTION_AUTHORITY",
    })
    try:
        directory=os.open(os.fspath(private_dir),os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    except OSError:
        return UNCERTAIN
    try:
        info=os.fstat(directory)
        if info.st_uid!=os.geteuid() or stat.S_IMODE(info.st_mode)&0o077:
            return UNCERTAIN
        try:
            fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=directory)
        except FileExistsError:
            return SPENT
        except OSError:
            return UNCERTAIN
        # No auto-retry or remove: a partially written record also prevents another admission.
        try:
            with os.fdopen(fd,"wb") as out:
                out.write(record)
                out.flush()
                os.fsync(out.fileno())
            os.fsync(directory)
        except OSError:
            return UNCERTAIN
        return ADMITTED
    finally:
        os.close(directory)

if __name__=="__main__":
    # Explicit print-only manifest generator; there is no CLI action to dispatch or reset.
    import sys
    sys.stdout.buffer.write(canonical(contract()))

