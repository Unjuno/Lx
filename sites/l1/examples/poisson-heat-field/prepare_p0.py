"""No-send planner for the pinned scikit-fem directory on LX's existing P0 transfer."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import time

SIZE = 622_740
SHA256 = "32f2cb282e8bee724e52d3bb3eac206c9115cb4c4b2e14dbf89ec8febc7ad3a5"
P0_LIMIT = 1024 * 1024
CHUNK = 64 * 1024
WIRE_LIMIT = 104 * 1024
REQUEST = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
START = "runner_transfer_start"
APPEND = "runner_transfer_append"
FINISH = "runner_transfer_finish"
STATUS = "runner_transfer_status"

class PlanError(ValueError):
    """A local input or transport precondition did not match."""

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def action(tool, args):
    return {"tool": tool, "args": args}

def _wire(tool, args):
    rpc = {"jsonrpc": "2.0", "id": "0" * 32, "method": "tools/call",
           "params": {"name": tool, "arguments": args}}
    return len(json.dumps(rpc, ensure_ascii=True, separators=(",", ":")).encode("ascii"))

def _check_raw(raw, request_id):
    if not isinstance(request_id, str) or not REQUEST.fullmatch(request_id):
        raise PlanError("invalid_transfer_request_id")
    if type(raw) is not bytes or len(raw) != SIZE or len(raw) > P0_LIMIT or digest(raw) != SHA256:
        raise PlanError("unexpected_poisson_directory")

def _parts(raw):
    return [
        {"offset_bytes": offset, "length_bytes": len(part), "sha256": digest(part)}
        for offset in range(0, len(raw), CHUNK)
        for part in [raw[offset:offset + CHUNK]]
    ]

def make_plan(raw: bytes, request_id: str) -> dict:
    """Preview the exact parts and the first, *not yet attempted*, start request."""
    _check_raw(raw, request_id)
    parts = _parts(raw)
    return {
        "schema": "lx.poisson-directory-p0/v1", "request_id": request_id, "bytes": SIZE,
        "sha256": SHA256, "chunk_bytes": CHUNK, "write_requests_if_clean": len(parts) + 2,
        "parts": parts, "start": action(START, {"request_id": request_id,
                                                "bytes": SIZE, "sha256": SHA256}),
    }

def _blocked(reason):
    return {"state": "blocked", "reason": reason, "safe_to_retry": False}

def _decode_receipt(receipt, upload_id, parts):
    """Accept only the existing contiguous P0 metadata, never an indexed transfer."""
    fields = {"upload_id", "bytes", "sha256", "confirmed_offset", "state",
              "expires_at", "chunks"}
    if type(receipt) is not dict:
        raise PlanError("missing_transfer_receipt")
    status = receipt.get("state")
    if status not in ("receiving", "verified"):
        raise PlanError("unexpected_transfer_state")
    if status == "verified":
        fields.add("dataset_id")
    # The P0 API includes this flag only on an acknowledged duplicate append.
    if receipt.get("already_received") is True:
        fields.add("already_received")
    if set(receipt) != fields:
        raise PlanError("unsupported_or_unrecognized_transfer_receipt")
    if (receipt["upload_id"] != upload_id or type(receipt["bytes"]) is not int
            or receipt["bytes"] != SIZE or receipt["sha256"] != SHA256):
        raise PlanError("transfer_identity_mismatch")
    offset, expires = receipt["confirmed_offset"], receipt["expires_at"]
    if type(offset) is not int or type(expires) is not int or expires <= 0:
        raise PlanError("invalid_transfer_receipt")
    if type(receipt["chunks"]) is not list:
        raise PlanError("invalid_transfer_chunk_receipts")
    prefix = receipt["chunks"]
    if len(prefix) > len(parts):
        raise PlanError("invalid_transfer_chunk_receipts")
    for actual, expected in zip(prefix, parts):
        if (type(actual) is not dict or set(actual) != set(expected)
                or type(actual["offset_bytes"]) is not int
                or type(actual["length_bytes"]) is not int or actual != expected):
            raise PlanError("transfer_chunk_receipt_mismatch")
    if offset != sum(row["length_bytes"] for row in parts[:len(prefix)]):
        raise PlanError("transfer_offset_mismatch")
    if status == "verified" and (offset != SIZE or receipt["dataset_id"] != SHA256):
        raise PlanError("final_dataset_mismatch")
    return status, offset, expires, len(prefix)

def _pending_end(pending, parts):
    if type(pending) is not dict:
        raise PlanError("unknown_pending_operation")
    if pending == {"tool": FINISH}:
        return None
    if (set(pending) != {"tool", "offset_bytes"} or pending["tool"] != APPEND
            or type(pending["offset_bytes"]) is not int):
        raise PlanError("unknown_pending_operation")
    part = next((p for p in parts if p["offset_bytes"] == pending["offset_bytes"]), None)
    if part is None:
        raise PlanError("unknown_pending_offset")
    return part["offset_bytes"] + part["length_bytes"]

def next_step(raw: bytes, request_id: str, accepted_start, observed=None, *,
              pending=None, now_ms=None) -> dict:
    """Describe at most one next step, using the actual start reply and current observation.

    A start receipt alone yields a read-only STATUS request, even across expiry. A later
    write can only be planned from the latest accepted append reply or a fresh status result.
    Mark a possibly submitted append/finish whose reply is missing as pending. This stateless
    planner verifies the receipt's contents, not its provenance or freshness; it never sends.
    """
    _check_raw(raw, request_id)
    if accepted_start is None:
        return _blocked("original_start_receipt_required")
    parts = _parts(raw)
    # Check the existing API's correlation rule; never report an inferred ID as a receipt.
    expected_id = digest(("l1-p0:" + request_id).encode("ascii"))
    state, offset, expires, count = _decode_receipt(accepted_start, expected_id, parts)
    if state != "receiving" or offset != 0 or "already_received" in accepted_start:
        raise PlanError("expected_original_start_receipt")
    upload_id = accepted_start["upload_id"]
    end = _pending_end(pending, parts) if pending is not None else None
    if observed is None:
        # A stored START acknowledgement does not tell us whether an append or FINISH
        # was attempted since. Even after expiry, STATUS can recover a verified FINISH.
        return {"state": "read", "next": action(STATUS, {"upload_id": upload_id})}
    if type(observed) is dict and "code" in observed:
        if observed["code"] == "transfer_expired":
            return _blocked("transfer_expired")
        return _blocked("latest_transfer_status_unavailable")
    state, offset, expires, count = _decode_receipt(observed, expected_id, parts)
    if expires != accepted_start["expires_at"]:
        raise PlanError("transfer_expiry_mismatch")
    clock = time.time_ns() // 1_000_000 if now_ms is None else now_ms
    if type(clock) is not int or clock < 0:
        raise PlanError("invalid_current_time")
    if state == "receiving" and clock >= expires:
        return _blocked("transfer_expired")
    if pending is not None:
        if end is None:
            if state != "verified":
                return _blocked("finish_not_observed")
        elif state != "receiving" or offset != end:
            return _blocked("pending_append_not_verified")
    if state == "verified":
        return {"state": "verified", "directory_dependency_id": SHA256, "bytes": SIZE}
    if count == len(parts):
        return {"state": "ready", "next": action(FINISH, {"upload_id": upload_id})}
    next_part = parts[count]
    offset = next_part["offset_bytes"]
    data = raw[offset:offset + next_part["length_bytes"]]
    args = {"upload_id": upload_id, "offset_bytes": offset, "sha256": next_part["sha256"],
            "base64": base64.b64encode(data).decode("ascii")}
    space = _wire(APPEND, args)
    if space > WIRE_LIMIT:
        raise PlanError("append_body_exceeds_existing_mcp_bound")
    return {"state": "ready", "next": action(APPEND, args), "wire_bytes_at_32_id_chars": space}

def _read_json(file):
    if file is None:
        return None
    with file.open("rb") as handle:
        data = handle.read(16385)
    if len(data) > 16384:
        raise PlanError("receipt_file_too_large")
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise PlanError("duplicate_receipt_field")
            obj[k] = v
        return obj
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "next"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--request-id", required=True)
    parser.add_argument("--accepted-start", type=Path)
    parser.add_argument("--observed", type=Path)
    pending = parser.add_mutually_exclusive_group()
    pending.add_argument("--pending-append-offset", type=int)
    pending.add_argument("--pending-finish", action="store_true")
    a = parser.parse_args()
    if a.mode == "plan" and (a.accepted_start or a.observed or a.pending_finish
                              or a.pending_append_offset is not None):
        parser.error("plan is for an unattempted start; use next to review a receipt")
    try:
        with a.directory.open("rb") as f:
            raw = f.read(P0_LIMIT + 1)
        if a.mode == "plan":
            out = make_plan(raw, a.request_id)
        else:
            outstanding = ({"tool": FINISH} if a.pending_finish else
                           {"tool": APPEND, "offset_bytes": a.pending_append_offset}
                           if a.pending_append_offset is not None else None)
            out = next_step(raw, a.request_id, _read_json(a.accepted_start), _read_json(a.observed),
                            pending=outstanding)
    except (ValueError, OSError) as exc:
        parser.exit(2, "P0 preparation refused: " + str(exc) + "\n")
    print(json.dumps(out, ensure_ascii=True, separators=(",", ":")))

if __name__ == "__main__":
    main()
