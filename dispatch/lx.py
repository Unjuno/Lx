"""Small durable batch client for the owner's existing L1 CPU executor."""
import argparse
import asyncio
import json
import hashlib
import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

DISPATCHER = "runner_submit_site_wasi"
TERMINAL = {"succeeded", "failed", "stopped_outcome_unknown"}


PINNED = "pinned_runtime_unavailable"


def request_id(row):
    return "lx-" + hashlib.sha256(row["id"].encode()).hexdigest()


def fingerprint(row):
    spec = json.loads(row["spec"])
    # Match the field order in the Worker's JSON.stringify(payload).
    payload = {"code": spec["code"], "inputs": {"artifact": "png"} if spec.get("png") else {},
               "language": "site-wasi-python"}
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def owner_build(row, reply):
    manifest = reply.get("execution_manifest")
    source = json.loads(row["spec"])["code"].encode()
    if (not isinstance(manifest, dict) or manifest.get("schema") != "l1.execution/v1"
            or manifest.get("runtime") != "site-wasi-python"
            or manifest.get("source_sha256") != hashlib.sha256(source).hexdigest()
            or type(manifest.get("source_bytes")) is not int or manifest["source_bytes"] != len(source)
            or manifest.get("request_fingerprint") != fingerprint(row)):
        return None
    build = manifest.get("runtime_build")
    return build if isinstance(build, str) and re.fullmatch("[0-9a-f]{64}", build) else None


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def validate(spec):
    if type(spec) is not dict or set(spec) - {
        "id", "code", "packages", "memory_bytes", "input_bytes", "device", "png"
    }:
        raise ValueError("invalid job fields")
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,60}", spec.get("id", "")):
        raise ValueError("invalid job id")
    if type(spec.get("code")) is not str or not spec["code"].strip() or chr(0) in spec["code"]:
        raise ValueError("code must be a nonempty Python string")
    if spec.get("device", "cpu") not in ("cpu", "gpu"):
        raise ValueError("device must be cpu or gpu")
    for field in ("memory_bytes", "input_bytes"):
        if type(spec.get(field, 0)) is not int or spec.get(field, 0) < 0:
            raise ValueError(f"{field} must be a nonnegative integer")
    if type(spec.get("png", False)) is not bool:
        raise ValueError("png must be a boolean")
    packages = spec.get("packages", [])
    if type(packages) is not list or any(
        type(p) is not str or not re.fullmatch(r"[a-zA-Z0-9_]+(:[a-zA-Z0-9_.]+)?", p)
        for p in packages
    ):
        raise ValueError("packages must be names or name:qualified.symbol")
    return spec


def recognized(cap):
    return (cap.get("site") == "L1" and cap.get("automatic_external_execution") is False
            and cap.get("default", {}).get("tool") == DISPATCHER
            and cap.get("implemented_limits", {}).get("active_jobs") == 1)


def admission(spec, cap):
    """None means eligible; a reason means not submitted (never silently rerouted)."""
    if not recognized(cap):
        return "unrecognized_l1_capabilities"
    limits = cap["implemented_limits"]
    default = cap["default"]
    if spec.get("device", "cpu") != "cpu":
        return "cpu_only"
    if len(spec["code"].encode("utf-8")) > limits.get("python_source_bytes", 0):
        return "source_too_large"
    if spec.get("memory_bytes", 0) > limits.get("wasm_guest_linear_memory_bytes", 0):
        return "guest_memory"
    if spec.get("input_bytes", 0):
        return "external_input_not_supported_by_this_client"
    if spec.get("png") and cap.get("artifact_output", {}).get("opt_in") != {"artifact": "png"}:
        return "png_unavailable"
    for req in spec.get("packages", []):
        name, _, feature = req.partition(":")
        pkg = default.get("packages", {}).get(name, {})
        if pkg.get("status") == "bundled" and not feature:
            continue
        if pkg.get("status") in ("bundled", "bundled_subset") and feature and feature in pkg.get("modules", ()):
            continue
        return f"unadvertised_capability:{req}"
    return None


class Queue:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, spec TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'queued', reason TEXT, remote_id TEXT,
            attempt_id TEXT, result TEXT)""")
        # Additive metadata only: never change a previous pin or migrate the job records.
        self.db.execute("""CREATE TABLE IF NOT EXISTS queue_pins (
            id TEXT PRIMARY KEY, remote_id TEXT NOT NULL, runtime_build TEXT NOT NULL)""")

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def enqueue(self, jobs):
        if type(jobs) is not list or not jobs:
            raise ValueError("batch must be a nonempty JSON array")
        with self.transaction():
            for spec in jobs:
                validate(spec)
                data = encode(spec)
                old = self.db.execute("SELECT spec FROM jobs WHERE id=?", (spec["id"],)).fetchone()
                if old and old["spec"] != data:
                    raise ValueError(f"different payload for job {spec['id']!r}")
                if not old:
                    self.db.execute("INSERT INTO jobs(id,spec) VALUES(?,?)", (spec["id"], data))

    def snapshot(self):
        jobs = [dict(row) for row in self.db.execute(
            "SELECT id,state,reason,remote_id,attempt_id,result FROM jobs ORDER BY seq")]
        for job in jobs:
            if job["reason"] == PINNED:
                build = self.pin(job["id"], job["remote_id"])
                if build:
                    job["pinned_build"] = build
            if job["result"] is not None:
                job["result"] = json.loads(job["result"])
        return jobs

    def pin(self, local_id, remote_id):
        saved = self.db.execute("SELECT runtime_build FROM queue_pins WHERE id=? AND remote_id=?",
                                (local_id, remote_id)).fetchone()
        return saved[0] if saved else None

    def remember_pin(self, row, reply):
        build = owner_build(row, reply)
        if build:
            self.db.execute("INSERT OR IGNORE INTO queue_pins(id,remote_id,runtime_build) VALUES (?,?,?)",
                            (row["id"], reply["job_id"], build))

    def needs_hold(self, row, reply, cap):
        if reply.get("state") != "queued":
            return False
        if reply.get("recovery_reason") == PINNED or reply.get("safe_to_retry") is False:
            return True
        # Older Workers do not signal a hold. Never continue under a known different build.
        owner = owner_build(row, reply)
        expected = self.pin(row["id"], reply["job_id"])
        return (not recognized(cap) or not owner or cap.get("runtime_build") != owner
                or (expected is not None and expected != owner))

    def hold(self, row, reply):
        with self.transaction():
            updated = self.db.execute("""UPDATE jobs SET reason=? WHERE id=? AND state='active'
                                         AND remote_id=? AND reason IS NULL""",
                                      (PINNED, row["id"], row["remote_id"]))
            if updated.rowcount:
                self.remember_pin(row, reply)
        return PINNED

    async def recover_pinned(self, call, cap, job_id):
        """Read one already stopped job. Never continue, submit or advance the queue."""
        from verify_text_result import complete_output

        row = self.db.execute("SELECT * FROM jobs WHERE state='active' AND remote_id=?", (job_id,)).fetchone()
        build = cap.get("runtime_build")
        if (not row or row["reason"] != PINNED or cap.get("site") != "L1" or not isinstance(build, str)
                or not re.fullmatch("[0-9a-f]{64}", build) or self.pin(row["id"], job_id) != build
                or not re.fullmatch("[0-9a-f]{32}", job_id)):
            return PINNED
        lookup = {"request_id": request_id(row), "expected_fingerprint": fingerprint(row)}
        receipt = await call("runner_request_receipt", lookup)
        attempt = receipt.get("attempt_id")
        if (receipt.get("site") != "L1" or receipt.get("job_id") != job_id
                or receipt.get("request_id") != lookup["request_id"]
                or receipt.get("request_fingerprint") != lookup["expected_fingerprint"]
                or not isinstance(attempt, str) or not re.fullmatch("[0-9a-f]{32}", attempt)
                or (row["attempt_id"] and row["attempt_id"] != attempt)
                or receipt.get("state") not in ("succeeded", "failed")
                or receipt.get("stop_observed") is not True):
            return PINNED
        result = await call("runner_result", {"job_id": job_id})
        if (any(result.get(k) != receipt[k] for k in ("site", "job_id", "attempt_id", "state"))
                or result.get("stop_observed") is not True or owner_build(row, result) != build):
            return PINNED
        if result["state"] == "succeeded":
            try:
                complete_output(result)
            except ValueError:
                return PINNED
            if json.loads(row["spec"]).get("png"):
                artifact = result["result"].get("artifact")
                if (not isinstance(artifact, dict) or artifact.get("mime_type") != "image/png"
                        or type(artifact.get("bytes")) is not int or not 45 <= artifact["bytes"] <= 65536
                        or not isinstance(artifact.get("sha256"), str)
                        or not re.fullmatch("[0-9a-f]{64}", artifact["sha256"])):
                    return PINNED
        elif not isinstance(result.get("error"), str) or not result["error"]:
            return PINNED
        with self.transaction():
            updated = self.db.execute("""UPDATE jobs SET state=?,attempt_id=?,result=?,reason=NULL
                                         WHERE id=? AND remote_id=? AND state='active' AND reason=?""",
                                      (result["state"], attempt, encode(result), row["id"], job_id, row["reason"]))
        return "collected" if updated.rowcount else PINNED

    async def tick(self, call, cap):
        """Perform at most one remote advance. call(name, args) must deliver one MCP reply."""
        with self.transaction():
            row = self.db.execute(
                "SELECT * FROM jobs WHERE state IN ('sending','active') ORDER BY seq LIMIT 1"
            ).fetchone()
            if row and row["state"] == "sending":
                return "awaiting_submission_receipt"
            if row and row["reason"] == PINNED:
                return PINNED
            if not row:
                for job in self.db.execute("SELECT * FROM jobs WHERE state='queued' ORDER BY seq").fetchall():
                    spec = json.loads(job["spec"])
                    reason = admission(spec, cap)
                    if reason:
                        self.db.execute("UPDATE jobs SET state='held',reason=? WHERE id=?",
                                        (reason, job["id"]))
                        continue
                    self.db.execute("UPDATE jobs SET state='sending' WHERE id=?", (job["id"],))
                    row = job
                    break
                if not row:
                    return "idle"
        if row["state"] == "active":
            args = {"job_id": row["remote_id"]}
            result = await call("runner_result", args)
            if (result.get("site") != "L1" or result.get("job_id") != row["remote_id"]
                    or (row["attempt_id"] and result.get("attempt_id") != row["attempt_id"])):
                return "awaiting_matching_result"
            if self.needs_hold(row, result, cap):
                return self.hold(row, result)
            if result.get("state") in TERMINAL and result.get("stop_observed") is True:
                expected = self.pin(row["id"], row["remote_id"])
                if expected and owner_build(row, result) != expected:
                    return self.hold(row, result)
                with self.transaction():
                    updated = self.db.execute("""UPDATE jobs SET state=?,attempt_id=?,result=?
                            WHERE id=? AND remote_id=? AND state='active' AND reason IS NULL
                              AND (attempt_id IS NULL OR attempt_id=?)""",
                            (result["state"], result.get("attempt_id"), encode(result),
                             row["id"], row["remote_id"], result.get("attempt_id")))
                return "collected" if updated.rowcount else "awaiting_matching_result"
            if result.get("attempt_id") and not row["attempt_id"]:
                with self.transaction():
                    self.db.execute("""UPDATE jobs SET attempt_id=?
                                       WHERE id=? AND state='active' AND attempt_id IS NULL AND reason IS NULL""",
                                    (result["attempt_id"], row["id"]))
            if result.get("state") == "queued":
                if row["attempt_id"] or result.get("attempt_id"):
                    return "awaiting_matching_result"
                # Another tick can have persisted a hold while runner_result was in flight.
                with self.transaction():
                    current = self.db.execute("""SELECT reason FROM jobs WHERE id=? AND state='active'
                                                 AND remote_id=? AND attempt_id IS NULL""",
                                              (row["id"], row["remote_id"])).fetchone()
                    if not current:
                        return "awaiting_matching_result"
                    if current["reason"] == PINNED:
                        return PINNED
                    self.remember_pin(row, result)
                    if self.pin(row["id"], row["remote_id"]) != owner_build(row, result):
                        self.db.execute("UPDATE jobs SET reason=? WHERE id=?", (PINNED, row["id"]))
                        return PINNED
                reply = await call("runner_continue", args)  # same server job ID only
                if reply.get("state") == "queued":
                    if reply.get("site") != "L1" or reply.get("job_id") != row["remote_id"]:
                        return "awaiting_matching_result"
                    if self.needs_hold(row, reply, cap):
                        return self.hold(row, reply)
            return "awaiting_stop"
        spec = json.loads(row["spec"])
        args = {"code": spec["code"], "request_id": request_id(row)}
        if spec.get("png"):
            args["inputs"] = {"artifact": "png"}
        result = await call(DISPATCHER, args)
        if result.get("code") in {"busy", "checkpoint_changed", "invalid_input",
                                  "input_too_large", "idempotency_conflict", "request_history_full"}:
            reason = result["code"]
            state = "queued" if reason in {"busy", "checkpoint_changed"} else "held"
            with self.transaction():
                self.db.execute("UPDATE jobs SET state=?,reason=? WHERE id=? AND state='sending'",
                                (state, reason, row["id"]))
            return "awaiting_capacity" if state == "queued" else "held"
        if (result.get("site") != "L1" or type(result.get("job_id")) is not str
                or not result["job_id"]):
            return "awaiting_submission_receipt"
        reason = PINNED if self.needs_hold(row, result, cap) else None
        with self.transaction():
            updated = self.db.execute("""UPDATE jobs SET state='active',remote_id=?,attempt_id=?,reason=?
                                         WHERE id=? AND state='sending'""",
                                      (result["job_id"], result.get("attempt_id"), reason, row["id"]))
            if updated.rowcount:
                self.remember_pin(row, result)
        return PINNED if reason else "submitted"


def document(value):
    if value.isError:
        raise RuntimeError("MCP error; kept queued or awaiting receipt; see L1")
    if isinstance(value.structuredContent, dict):
        return value.structuredContent
    for content in value.content:
        if content.type == "text":
            data = json.loads(content.text)
            if isinstance(data, dict):
                return data
    raise RuntimeError("No structured L1 reply")


def l1_url():
    url = os.getenv("LX_L1_URL", "https://l1.unjuno.chatgpt.site/mcp")
    p = urlsplit(url)
    if (p.scheme != "https" or not p.hostname or not p.hostname.endswith(".chatgpt.site")
            or p.netloc != p.hostname or p.path != "/mcp" or p.query or p.fragment):
        raise ValueError("LX_L1_URL must be an HTTPS ChatGPT Sites /mcp URL")
    return url


async def dispatch(queue, args):
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    import httpx

    if not 1 <= args.steps <= 30:
        raise ValueError("--steps must be between 1 and 30")
    # No auth discovery or external provider selection: use a token already issued for L1.
    token = os.environ["LX_L1_TOKEN"]
    async with httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"},
                                 follow_redirects=False, timeout=30) as http:
        async with streamable_http_client(l1_url(),
                                          http_client=http) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()

                async def call(name, params):
                    return document(await session.call_tool(name, params))

                cap = await call("runner_capabilities", {})
                if args.recover_pinned is not None:
                    await queue.recover_pinned(call, cap, args.recover_pinned)
                    return
                for _ in range(args.steps):
                    outcome = await queue.tick(call, cap)
                    if outcome in ("idle", "awaiting_submission_receipt", "awaiting_matching_result", PINNED):
                        break
                    if outcome in ("awaiting_stop", "awaiting_capacity"):
                        await asyncio.sleep(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="local private SQLite state file")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("enqueue").add_argument("batch", type=Path)
    run = actions.add_parser("run")
    run.add_argument("--steps", type=int, default=12)
    run.add_argument("--recover-pinned", metavar="JOB_ID",
                     help="After exact-owner recovery, read one terminal receipt and result only. Never starts work.")
    actions.add_parser("status")
    args = parser.parse_args()
    os.umask(0o077)
    queue = Queue(args.db)
    if args.action == "enqueue":
        queue.enqueue(json.loads(args.batch.read_text(encoding="utf-8")))
    elif args.action == "run":
        asyncio.run(dispatch(queue, args))
    print(json.dumps(queue.snapshot(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
