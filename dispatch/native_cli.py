"""Complete local LX command interface; no network or hosted fallback.

A run is tied to an explicit request ID. Repeating the identical request
collects its existing outcome or continues its queued claim, never reruns a
running/terminal job. Exports verify every byte before atomic publication.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
import tempfile

from native_engine import PROFILE
from native_jobs import Jobs, Rejected, DATASET_MAX, canonical, digest
from native_workflow_step import run_workflow
from workflow_journal import Journal
from workflow_plan import binary_metadata, plan, validate

JSON_MAX = 4 * 1024 * 1024


def read_json(path):
    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    with Path(path).open("rb") as stream:
        data = stream.read(JSON_MAX + 1)
    if len(data) > JSON_MAX:
        raise ValueError("JSON document exceeds 4 MiB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON number")))


def run_job(jobs, source, request_id, inputs=None):
    """Persist one explicit request, then continue its own existing job once."""
    if inputs is None:
        inputs = {"retain_result": True}
    args = {"execution_profile": PROFILE, "origin": jobs.origin,
            "runtime_build": jobs.pinned_build, "request_id": request_id,
            "code": source, "inputs": inputs}
    queued = jobs.submit(args)
    if queued.get("state") == "queued":
        return jobs.continue_job(queued["job_id"])
    return jobs.result(queued["job_id"])


def export_output(jobs, job_id, destination, name=None):
    """Publish verified bytes to a new file; never replace an existing path."""
    result = jobs.result(job_id)
    if result.get("state") != "succeeded" or result.get("stop_observed") is not True:
        raise Rejected("artifact_unavailable")
    meta = binary_metadata(result, name)
    target = Path(destination).absolute()
    parent = target.parent.resolve(strict=True)
    target = parent / target.name
    if os.path.lexists(target):
        raise FileExistsError("export destination already exists")
    fd, temporary = tempfile.mkstemp(prefix=".lx-export-", dir=parent)
    published = False
    try:
        with os.fdopen(fd, "wb") as stream:
            total = meta["bytes"]
            observed = hashlib.sha256()
            for offset in range(0, total, 8192):
                length = min(8192, total - offset)
                chunk = jobs.read_output(job_id, offset, length, name)
                if (chunk.get("origin") != jobs.origin or chunk.get("job_id") != job_id or
                        chunk.get("attempt_id") != result.get("attempt_id") or
                        chunk.get("offset") != offset or chunk.get("length") != length or
                        any(chunk.get(k) != meta[k] for k in ("dataset_id", "sha256", "bytes", "mime_type"))):
                    raise Rejected("artifact_export_integrity")
                encoded = chunk.get("base64")
                if not isinstance(encoded, str):
                    raise Rejected("artifact_export_integrity")
                try:
                    raw = base64.b64decode(encoded, validate=True)
                except (ValueError, TypeError) as exc:
                    raise Rejected("artifact_export_integrity") from exc
                if (len(raw) != length or digest(raw) != chunk.get("chunk_sha256") or
                        base64.b64encode(raw).decode("ascii") != encoded):
                    raise Rejected("artifact_export_integrity")
                observed.update(raw)
                stream.write(raw)
            if observed.hexdigest() != meta["sha256"]:
                raise Rejected("artifact_export_integrity")
            stream.flush()
            os.fsync(stream.fileno())
        # Same-filesystem hard link provides atomic no-replace publication.
        os.link(temporary, target, follow_symlinks=False)
        published = True
        parent_fd = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    except OSError:
        if published:
            # A directory-fsync error is not proof that publication did not
            # happen. Keep the verified destination; never retry/overwrite it.
            raise Rejected("export_published_durability_unknown")
        raise
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return {"state": "exported", "path": str(target), "origin": jobs.origin,
            "job_id": job_id, "name": name, "sha256": meta["sha256"],
            "bytes": meta["bytes"], "execution_started": False}



def pack_directory(source, destination, format="zip"):
    """Package a bounded regular-file source tree without importing its code."""
    from native_bundles import (pack_files, FILES_MAX, NODES_MAX,
                               FILE_BYTES_MAX, BUNDLE_BYTES_MAX)
    root=Path(source)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("project source must be a regular directory")
    root=root.resolve(strict=True)
    files={};stack=[(root,"")];nodes=0;expanded=0
    while stack:
        directory,prefix=stack.pop()
        selected=[]
        with os.scandir(directory) as entries:
            for entry in entries:
                if nodes+len(selected)>=NODES_MAX:raise ValueError("project node count exceeds limit")
                selected.append(entry)
        selected.sort(key=lambda entry:entry.name)
        for entry in selected:
            nodes+=1
            if nodes>NODES_MAX:raise ValueError("project node count exceeds limit")
            relative=prefix+entry.name
            if len(relative)>240 or len(relative.split("/"))>12:
                raise ValueError("project path exceeds limit")
            kind=entry.stat(follow_symlinks=False).st_mode
            if stat.S_ISDIR(kind):
                stack.append((Path(entry.path),relative+"/"))
            elif stat.S_ISREG(kind):
                if len(files)>=FILES_MAX:raise ValueError("project file count exceeds limit")
                fd=os.open(entry.path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
                with os.fdopen(fd,"rb") as stream:
                    if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                        raise ValueError("project entry is not a regular file")
                    data=stream.read(FILE_BYTES_MAX+1)
                if len(data)>FILE_BYTES_MAX:raise ValueError("project file exceeds limit")
                expanded+=len(data)
                if expanded>BUNDLE_BYTES_MAX:raise ValueError("project expanded bytes exceed limit")
                files[relative]=data
            else:
                raise ValueError("project contains a symlink or non-regular entry")
    data=pack_files(files,format)
    target=Path(destination).absolute();parent=target.parent.resolve(strict=True);target=parent/target.name
    if os.path.lexists(target):raise FileExistsError("pack destination already exists")
    fd,temporary=tempfile.mkstemp(prefix=".lx-pack-",dir=parent)
    published=False
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        os.link(temporary,target,follow_symlinks=False);published=True
        parent_fd=os.open(parent,os.O_RDONLY|getattr(os,"O_DIRECTORY",0))
        try:os.fsync(parent_fd)
        finally:os.close(parent_fd)
    except OSError:
        if published:raise Rejected("pack_published_durability_unknown")
        raise
    finally:
        try:os.unlink(temporary)
        except FileNotFoundError:pass
    return {"state":"packed","path":str(target),"format":format,"dataset_id":digest(data),
            "sha256":digest(data),"bytes":len(data),"expanded_bytes":expanded,
            "file_count":len(files),"execution_started":False}


def inspect_workflow(spec, journal_path=None):
    """Read an existing pinned journal without creating or changing files."""
    if journal_path is None:
        return plan(spec, {})
    uri = Path(journal_path).resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    try:
        pinned = db.execute("SELECT spec FROM workflow_meta WHERE id=1").fetchone()
        if pinned is None or pinned[0] != canonical(spec):
            raise ValueError("journal already pinned to another workflow")
        records = {key: json.loads(value) for key, value in db.execute("SELECT stage,record FROM workflow_records")}
        return plan(spec, records)
    finally:
        db.close()


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, required=True, help="explicit local jobs database")
    subs = p.add_subparsers(dest="action", required=True)
    for name in ("init", "capabilities", "status", "gc", "migrate"):
        subs.add_parser(name)
    q = subs.add_parser("put"); q.add_argument("file", type=Path)
    q = subs.add_parser("pack"); q.add_argument("source", type=Path); q.add_argument("destination", type=Path)
    q.add_argument("--format", choices=("zip", "directory"), default="zip")
    q = subs.add_parser("run"); q.add_argument("source", type=Path)
    q.add_argument("--request-id", required=True); q.add_argument("--inputs", type=Path)
    q = subs.add_parser("result"); q.add_argument("job_id")
    q = subs.add_parser("receipt"); q.add_argument("request_id")
    q = subs.add_parser("export"); q.add_argument("job_id"); q.add_argument("destination", type=Path)
    q.add_argument("--name")
    q = subs.add_parser("list"); q.add_argument("--limit", type=int, default=50); q.add_argument("--before", type=int)
    q = subs.add_parser("cancel"); q.add_argument("job_id"); q.add_argument("--reason", default="operator_cancelled")
    for name in ("purge", "reconcile"):
        q = subs.add_parser(name); q.add_argument("job_id")
    q = subs.add_parser("blob-release", aliases=["release"]); q.add_argument("dataset_id")
    q = subs.add_parser("workflow-plan"); q.add_argument("spec", type=Path); q.add_argument("--journal", type=Path)
    q = subs.add_parser("workflow-run"); q.add_argument("spec", type=Path); q.add_argument("--journal", type=Path, required=True)
    q.add_argument("--max-actions", type=int, default=64)
    return p


def execute(args, jobs):
    action = args.action
    if action == "init":
        return {"state": "initialized", "origin": jobs.origin,
                "runtime_build": jobs.pinned_build, "execution_profile": PROFILE}
    if action == "capabilities":
        return jobs.capabilities()
    if action == "status":
        return jobs.stats()
    if action == "put":
        with args.file.open("rb") as stream:
            return jobs.put(stream.read(DATASET_MAX + 1))
    if action == "pack":
        return pack_directory(args.source, args.destination, args.format)
    if action == "run":
        with args.source.open("rb") as stream:
            source = stream.read(16385).decode("utf-8")
        return run_job(jobs, source, args.request_id, read_json(args.inputs) if args.inputs else None)
    if action == "result":
        return jobs.result(args.job_id)
    if action == "receipt":
        return jobs.receipt(args.request_id)
    if action == "export":
        return export_output(jobs, args.job_id, args.destination, args.name)
    if action == "list":
        return jobs.list_jobs(limit=args.limit, before=args.before)
    if action == "cancel":
        return jobs.cancel(args.job_id, args.reason)
    if action == "purge":
        return jobs.purge(args.job_id)
    if action in ("blob-release", "release"):
        return jobs.release_blob(args.dataset_id)
    if action == "gc":
        return jobs.gc()
    if action == "migrate":
        return jobs.migrate()
    if action == "reconcile":
        return jobs.reconcile(args.job_id)
    if action == "workflow-plan":
        spec = read_json(args.spec)
        validate(spec)
        if spec.get("execution_profile") != PROFILE or spec.get("origin") != jobs.origin or spec.get("runtime_build") != jobs.pinned_build:
            raise ValueError("workflow is not pinned to this local database/build")
        return inspect_workflow(spec, args.journal)
    if action == "workflow-run":
        spec = read_json(args.spec)
        validate(spec)
        if spec.get("execution_profile") != PROFILE or spec.get("origin") != jobs.origin or spec.get("runtime_build") != jobs.pinned_build or jobs.build != jobs.pinned_build:
            raise ValueError("workflow is not pinned to this current local database/build")
        if not 1 <= args.max_actions <= 64:
            raise ValueError("max_actions must be between 1 and 64")
        if args.journal.resolve() == jobs.path or (args.journal.exists() and os.path.samefile(args.journal, jobs.path)):
            raise ValueError("workflow journal and jobs database must be different files")
        if not args.journal.exists():
            fd = os.open(args.journal, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            os.close(fd)
        journal = Journal(args.journal, spec)
        try:
            return run_workflow(jobs, journal, args.max_actions)
        finally:
            journal.close()
    raise ValueError("unknown local command")


def exit_code(action, result):
    if "code" in result:
        return 2
    if action in ("run", "result", "workflow-run", "reconcile"):
        if result.get("result_available") is False:
            return 3
        if result.get("state") in ("failed", "incomplete"):
            return 1
        if result.get("state") in ("held", "queued", "running", "paused", "blocked"):
            return 3
    return 0


def main(argv=None):
    args = parser().parse_args(argv)
    jobs = None
    try:
        jobs = Jobs(args.db, create=args.action == "init")
        result = execute(args, jobs)
        status = exit_code(args.action, result)
    except Rejected as exc:
        result = {"state": "rejected", "code": exc.code}; status = 2
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        result = {"state": "rejected", "code": "local_command_error", "detail": str(exc)}; status = 2
    finally:
        if jobs is not None:
            jobs.close()
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return status


if __name__ == "__main__":
    sys.exit(main())
