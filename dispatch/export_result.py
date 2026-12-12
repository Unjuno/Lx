"""Read one successful Lx fleet receipt without network access or DB writes."""
import argparse
import hashlib
import hmac
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from verify_text_result import complete_output


SHA256 = re.compile("[0-9a-f]{64}")


def checked_result(db_path, job_id, stream):
    if stream not in {"stdout", "stderr", "receipt"}:
        raise ValueError("unknown output stream")
    try:
        uri = Path(db_path).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute(
                """SELECT state,remote_id,attempt_id,build,code_sha,fingerprint,spec,result,result_sha
                   FROM fleet_jobs WHERE id=?""", (job_id,)
            ).fetchone()
    except sqlite3.Error as exc:
        raise ValueError("cannot read fleet database") from exc
    if row is None:
        raise ValueError("job not found")
    if row["state"] != "succeeded":
        raise ValueError("job not marked successful in the local ledger")
    raw, expected = row["result"], row["result_sha"]
    if not (isinstance(raw,str) and isinstance(expected,str) and SHA256.fullmatch(expected)):
        raise ValueError("result or receipt digest missing")
    data = raw.encode("utf-8",errors="strict")
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):
        raise ValueError("receipt digest mismatch")
    reply, spec = json.loads(raw), json.loads(row["spec"])
    manifest = reply.get("execution_manifest") if isinstance(reply,dict) else None
    if (not isinstance(manifest,dict) or not isinstance(spec,dict)
            or not all(isinstance(row[k],str) and row[k] for k in
                       ("remote_id","attempt_id","build","code_sha","fingerprint"))
            or reply.get("job_id") != row["remote_id"]
            or reply.get("attempt_id") != row["attempt_id"]
            or manifest.get("source_sha256") != row["code_sha"]
            or manifest.get("runtime_build") != row["build"]
            or manifest.get("request_fingerprint") != row["fingerprint"]
            or manifest.get("dependency_ids",[]) != spec.get("dependency_ids",[])):
        raise ValueError("receipt identity mismatch")
    stdout, stderr = complete_output(reply)
    if stream == "receipt":
        return data
    return (stdout if stream == "stdout" else stderr).encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",type=Path,required=True)
    parser.add_argument("job_id")
    parser.add_argument("--stream",choices=("stdout","stderr","receipt"),default="stdout")
    args = parser.parse_args(argv)
    try:
        data = checked_result(args.db,args.job_id,args.stream)
    except (ValueError, OSError) as exc:
        print(f"export refused: {exc}",file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
