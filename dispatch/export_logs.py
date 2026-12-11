"""Export a fleet SQLite snapshot as metadata-only JSONL. No raw-export mode.

Invocation: python export_logs.py fleet.sqlite handoff.jsonl
The final line is a manifest: rows and SHA-256 cover all preceding bytes,
including each record's newline. This checksum is not a signature.
Destination must be new and on a filesystem supporting POSIX hard links.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile

VERSION = 1
MAX_ROWS = 100_000
MAX_RESULT_BYTES = 512_000
TERMINAL = {"succeeded", "failed", "stopped_outcome_unknown"}
STATES = TERMINAL | {"queued", "sending", "active", "busy", "held"}
DIAGNOSTICS = {
    "transport_or_response_uncertain", "missing_or_mismatched_result",
    "missing_job_id", "missing_fingerprint", "source_or_build_mismatch",
    "unmatched_receipt", "result_not_retained", "receipt_not_found",
}
HEX = re.compile(r"[0-9a-f]{64}")
WORKER = re.compile(r"[Ll](?:10|[1-9])")


class ExportError(Exception):
    pass


def line(obj):
    return (json.dumps(obj, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def present_hash(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def recognized(value, options):
    return isinstance(value, str) and value in options


def verified_result(row):
    raw, checksum = row["limited_result"], row["result_sha"]
    if not isinstance(raw, str) or not present_hash(checksum):
        return None
    if hashlib.sha256(raw.encode("utf-8")).hexdigest() != checksum:
        return None
    try:
        result = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(result, dict):
        return None
    manifest = result.get("execution_manifest")
    if not isinstance(manifest, dict):
        return None
    state = row["state"]
    if not (recognized(state, TERMINAL)
            and result.get("state") == state
            and result.get("stop_observed") is True
            and isinstance(row["remote_id"], str) and row["remote_id"]
            and result.get("job_id") == row["remote_id"]
            and result.get("attempt_id") == row["attempt_id"]
            and present_hash(row["code_sha"])
            and manifest.get("source_sha256") == row["code_sha"]
            and present_hash(row["fingerprint"])
            and manifest.get("request_fingerprint") == row["fingerprint"]
            and isinstance(row["build"], str) and row["build"]
            and manifest.get("runtime_build") == row["build"]):
        return None
    return result


def summarize(row, number):
    raw, reason, worker = row["state"], row["reason"], row["worker"]
    state = raw if recognized(raw, STATES) else "unknown"
    diagnostic = reason if recognized(reason, DIAGNOSTICS) else None
    verified = None
    if row["result_bytes"] is None:
        if diagnostic == "result_not_retained":
            availability = "not_retained"
        elif state in {"queued", "sending", "active", "busy"} and diagnostic != "missing_or_mismatched_result":
            availability = "pending"
        else:
            availability = "missing"
    elif row["result_bytes"] > MAX_RESULT_BYTES:
        availability = "not_checked_size_limit"
    else:
        verified = verified_result(row)
        availability = "available_verified" if verified is not None else "integrity_failed"
    completeness = "unknown"
    if verified is not None:
        payload = verified.get("result")
        if not isinstance(payload, dict):
            payload = {}
        flags = [payload.get(key) for key in ("stdout_truncated", "stderr_truncated")]
        if any(flag is True for flag in flags):
            completeness = "truncated"
        elif all(flag is False for flag in flags):
            completeness = "complete"
    return {
        "schema_version": VERSION, "type": "run", "run_ref": number,
        "worker_label": worker.upper() if isinstance(worker, str) and WORKER.fullmatch(worker) else None,
        "state": state, "result_availability": availability,
        "stop_observed": True if verified is not None else None,
        "output_completeness": completeness, "diagnostic_code": diagnostic,
    }


QUERY = """
SELECT worker, build, state, reason, remote_id, attempt_id, fingerprint,
       code_sha, result_sha, length(CAST(result AS BLOB)) AS result_bytes,
       CASE WHEN length(CAST(result AS BLOB)) <= ? THEN result END AS limited_result
FROM fleet_jobs ORDER BY rowid LIMIT ?
"""


def write_snapshot(db, out):
    digest, count = hashlib.sha256(), 0
    uri = Path(db).resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as conn:
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA trusted_schema=OFF")
            conn.execute("PRAGMA query_only=ON")
            conn.execute("BEGIN")
            kind = conn.execute("SELECT type FROM sqlite_master WHERE name='fleet_jobs'").fetchone()
            if kind is None or kind[0] != "table":
                raise ExportError("unsupported fleet ledger schema")
            for count, row in enumerate(conn.execute(QUERY, (MAX_RESULT_BYTES, MAX_ROWS + 1)), 1):
                if count > MAX_ROWS:
                    raise ExportError("snapshot row limit exceeded")
                chunk = line(summarize(row, count))
                out.write(chunk)
                digest.update(chunk)
        finally:
            conn.close()
    out.write(line({"schema_version": VERSION, "type": "manifest",
                    "rows": count, "records_sha256": digest.hexdigest()}))
    return count


def export_logs(db, target):
    path = Path(target)
    directory = path.parent.resolve(strict=True)
    dir_fd = os.open(directory, os.O_DIRECTORY | os.O_RDONLY)
    temporary = None
    try:
        fd, temporary = tempfile.mkstemp(prefix=".lx-export-", dir=directory)
        with os.fdopen(fd, "wb") as out:
            os.fchmod(out.fileno(), 0o600)
            count = write_snapshot(db, out)
            out.flush()
            os.fsync(out.fileno())
        os.link(Path(temporary).name, path.name, src_dir_fd=dir_fd,
                dst_dir_fd=dir_fd, follow_symlinks=False)
        os.unlink(Path(temporary).name, dir_fd=dir_fd)
        temporary = None
        os.fsync(dir_fd)
        return count
    finally:
        if temporary is not None:
            try:
                os.unlink(Path(temporary).name, dir_fd=dir_fd)
            except FileNotFoundError:
                pass
        os.close(dir_fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger")
    parser.add_argument("output")
    args = parser.parse_args(argv)
    try:
        count = export_logs(args.ledger, args.output)
    except FileExistsError:
        print("export refused: destination already exists", file=sys.stderr)
        return 1
    except ExportError as exc:
        print(f"export failed: {exc}", file=sys.stderr)
        return 1
    except (sqlite3.Error, OSError, UnicodeError):
        print("export failed: could not read ledger or write destination", file=sys.stderr)
        return 1
    print(f"exported {count} metadata record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
