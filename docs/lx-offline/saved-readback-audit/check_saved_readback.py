"""Check LX Project acceptance and two result reads in an already captured transcript."""
import argparse
import base64
import binascii
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

CAPTURE_LIMIT = 4 * 1024 * 1024
OUTPUT_LIMIT = 64 * 1024
RANGE_LIMIT = 8192


class Rejected(ValueError):
    """The supplied capture cannot support the stated consistency claim."""


def need(condition, problem):
    if not condition:
        raise Rejected(problem)


def obj(value, problem):
    need(type(value) is dict, problem)
    return value


def matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def digest(value):
    return matches(value, r"[a-f0-9]{64}")


def lx_id(value):
    return matches(value, r"[a-f0-9]{32}")


def hash_bytes(value):
    return sha256(value).hexdigest()


def unique(pairs):
    out = {}
    for key, value in pairs:
        need(key not in out, "duplicate JSON field")
        out[key] = value
    return out


def reject_number(_):
    raise Rejected("nonfinite JSON number")


def finite_float(token):
    value = float(token)
    need(math.isfinite(value), "nonfinite JSON number")
    return value


def load_json(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                          parse_constant=reject_number, parse_float=finite_float)
    except Rejected:
        raise
    except (ValueError, RecursionError) as error:
        raise Rejected("invalid JSON or UTF-8") from error


def check_manifest(reply, expected):
    manifest = obj(reply.get("execution_manifest"), "missing execution manifest")
    project = obj(manifest.get("project"), "missing manifest project")
    need(manifest.get("runtime_build") == expected["runtime_build"]
         and manifest.get("request_fingerprint") == expected["request_fingerprint"]
         and manifest.get("result_retention") == "archived"
         and project.get("project_id") == expected["project_id"]
         and project.get("entry_module") == expected["entry_module"], "execution manifest mismatch")
    return manifest


def named_data(output, attempt, job, manifest, result, ranges):
    name = output["name"]
    limits = manifest.get("outputs")
    files = result.get("binary_outputs")
    need(type(limits) is list and type(files) is list, "missing named output declarations")
    limits = [x for x in limits if type(x) is dict and x.get("name") == name]
    files = [x for x in files if type(x) is dict and x.get("name") == name]
    need(len(limits) == len(files) == 1, "missing or duplicate named output")
    cap = limits[0].get("max_bytes")
    meta = files[0]
    length, whole = meta.get("bytes"), meta.get("sha256")
    need(type(cap) is int and type(length) is int and 0 < length <= cap <= OUTPUT_LIMIT
         and digest(whole) and meta.get("dataset_id") == whole
         and meta.get("mime_type") == "application/octet-stream", "named output metadata mismatch")
    parts, offset = [], 0
    for args, response in ranges:
        count = args.get("length")
        need(set(args) == {"job_id", "name", "offset", "length"}
             and args["job_id"] == job and args["name"] == name
             and type(args["offset"]) is int and args["offset"] == offset
             and type(count) is int and 0 < count <= min(RANGE_LIMIT, length - offset),
             "invalid named output range request")
        need(not response.get("code") and response.get("job_id") == job
             and response.get("attempt_id") == attempt
             and type(response.get("bytes")) is int
             and type(response.get("offset")) is int and response["offset"] == offset
             and type(response.get("length")) is int and response["length"] == count
             and all(response.get(key) == meta[key] for key in
                     ("name", "bytes", "sha256", "dataset_id", "mime_type")),
             "named output range receipt mismatch")
        encoded = response.get("base64")
        need(isinstance(encoded, str) and len(encoded) == 4 * ((count + 2) // 3), "named output range encoding")
        try:
            part = base64.b64decode(encoded, validate=True)
        except (UnicodeError, ValueError, binascii.Error) as error:
            raise Rejected("named output range encoding") from error
        need(len(part) == count and base64.b64encode(part).decode("ascii") == encoded
             and response.get("chunk_sha256") == hash_bytes(part), "named output range digest")
        parts.append(part)
        offset += count
    data = b"".join(parts)
    need(offset == length and hash_bytes(data) == whole, "incomplete or different named output")
    return data


def check_capture(capture):
    capture = obj(capture, "invalid capture")
    need(capture.get("schema") == "lx.saved-readback-capture/v1", "unknown capture schema")
    expected = obj(capture.get("expected"), "missing independent expected pins")
    need(all(digest(expected.get(k)) for k in ("project_id", "runtime_build", "request_fingerprint"))
         and matches(expected.get("request_id"), r"[A-Za-z0-9_-]{1,80}")
         and matches(expected.get("entry_module"), r"[A-Za-z_][A-Za-z0-9_.]{0,99}")
         and ("input_sha256" not in expected or digest(expected["input_sha256"])),
         "invalid expected pins")
    output = obj(expected.get("output"), "missing expected output")
    need(output == {"kind": "stdout"}
         or (set(output) == {"kind", "name"} and output["kind"] == "named"
             and matches(output["name"], r"[a-z0-9][a-z0-9_-]{0,31}")),
         "invalid expected output channel")
    calls = capture.get("calls")
    need(type(calls) is list and 1 <= len(calls) <= 64, "invalid call list")
    calls = [obj(row, "invalid call record") for row in calls]
    ids = [row.get("call_id") for row in calls]
    need(all(isinstance(cid, str) and 0 < len(cid) <= 128 for cid in ids)
         and len(set(ids)) == len(ids), "each recorded tool call needs a distinct call ID")
    need(calls[0].get("method") == "runner_project_run"
         and sum(row.get("method") == "runner_project_run" for row in calls) == 1,
         "exactly one submission must begin the capture")
    args = obj(calls[0].get("arguments"), "missing submit arguments")
    inputs = obj(args.get("inputs"), "missing submit inputs")
    need(all(args.get(key) == expected[key] for key in ("request_id", "project_id", "entry_module"))
         and inputs.get("retain_result") is True, "submit identity or retention mismatch")
    need("response" in calls[0], "record the reply or explicit null for a lost acknowledgement")
    ack = calls[0]["response"]
    job, attempt = None, None
    if ack is not None:
        ack = obj(ack, "invalid acknowledgement")
        need(not ack.get("code") and ack.get("state") == "queued"
             and lx_id(ack.get("job_id")), "submission not accepted")
        check_manifest(ack, expected)
        job = ack["job_id"]

    reads = []
    for row in calls[1:]:
        tool = row.get("method")
        args = obj(row.get("arguments"), "missing read arguments")
        response = obj(row.get("response"), "missing read response")
        if tool == "runner_request_receipt":
            rid, fp = expected["request_id"], expected["request_fingerprint"]
            need(args == {"request_id": rid, "expected_fingerprint": fp}
                 and not response.get("code") and response.get("request_id") == rid
                 and response.get("request_fingerprint") == fp
                 and response.get("dispatch") == "not_requested"
                 and response.get("state") in ("queued", "running", "succeeded")
                 and lx_id(response.get("job_id")) and (job is None or response["job_id"] == job),
                 "original receipt identity mismatch")
            job = response["job_id"]
            found = response.get("attempt_id")
            need((found is None and response["state"] == "queued")
                 or (lx_id(found) and (attempt is None or attempt == found)), "receipt attempt mismatch")
            need(response["state"] != "succeeded" or response.get("stop_observed") is True,
                 "receipt does not show a completed stop")
            attempt = found if found is not None else attempt
        elif tool == "runner_status":
            need(job is not None and args == {"job_id": job}, "status job does not match the original receipt")
        elif tool == "runner_result":
            need(job is not None, "a lost acknowledgement requires the original receipt before result reads")
            need(args == {"job_id": job} and response.get("job_id") == job, "result job mismatch")
            found = response.get("attempt_id")
            need(lx_id(found) and (attempt is None or attempt == found), "result attempt mismatch")
            attempt = found
            need(not response.get("code") and response.get("state") == "succeeded"
                 and response.get("stop_observed") is True, "no successfully stopped result")
            manifest = check_manifest(response, expected)
            result = obj(response.get("result"), "missing result")
            need(type(result.get("exit_code")) is int and result["exit_code"] == 0
                 and isinstance(result.get("stdout"), str) and result.get("stdout_truncated") is False
                 and result.get("stderr") == "" and result.get("stderr_truncated") is False,
                 "result exit, stdout, or stderr is incomplete")
            try:
                stdout = result["stdout"].encode("utf-8")
            except UnicodeError as error:
                raise Rejected("invalid UTF-8 bytes in stdout") from error
            need(len(stdout) <= OUTPUT_LIMIT, "oversized stdout")
            reads.append((manifest, result, stdout, []))
        elif tool == "runner_output_read":
            need(output["kind"] == "named" and reads, "unexpected named output range read")
            reads[-1][3].append((args, response))
        else:
            raise Rejected("unexpected tool after submission")

    need(len(reads) == 2, "exactly two result reads are required")
    need(reads[0][2] == reads[1][2], "stdout reads are not byte-identical")
    if output["kind"] == "stdout":
        data = reads[0][2]
        need(bool(data), "saved stdout is empty")
    else:
        a, b = (named_data(output, attempt, job, manifest, result, ranges)
                for manifest, result, _, ranges in reads)
        need(a == b, "named output reads are not byte-identical")
        data = a
    if "input_sha256" in expected:
        body = obj(load_json(data), "missing input digest in saved JSON output")
        need(body.get("input_sha256") == expected["input_sha256"], "saved output input digest mismatch")
    return {
        "outcome": "consistent-supplied-capture",
        "job_id": job, "attempt_id": attempt, "output_sha256": hash_bytes(data),
        "output_bytes": len(data), "output_kind": output["kind"], "input_sha256": expected.get("input_sha256"),
        "observed_submit_calls": 1, "observed_result_calls": 2,
        "observed_range_calls": sum(len(read[3]) for read in reads),
        "acceptance_recovered_from_receipt": ack is None,
        "retention_declared": True, "provenance_attested": False, "archive_source_attested": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="JSON assembled from the authorized tool transcript")
    args = parser.parse_args(argv)
    try:
        with args.capture.open("rb") as source:
            raw = source.read(CAPTURE_LIMIT + 1)
        need(0 < len(raw) <= CAPTURE_LIMIT, "capture exceeds the local audit limit")
        report = check_capture(load_json(raw))
    except (OSError, Rejected) as error:
        parser.exit(2, "Saved readback rejected: " + (str(error) if isinstance(error, Rejected) else "capture unreadable") + "\n")
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
