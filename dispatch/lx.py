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


def admission(spec, cap):
    """None means eligible; a reason means not submitted (never silently rerouted)."""
    if (cap.get("site") != "L1" or cap.get("automatic_external_execution") is not False
            or cap.get("default", {}).get("tool") != DISPATCHER
            or cap.get("implemented_limits", {}).get("active_jobs") != 1):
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
            if job["result"] is not None:
                job["result"] = json.loads(job["result"])
        return jobs

    async def tick(self, call, cap):
        """Perform at most one remote advance. call(name, args) must deliver one MCP reply."""
        with self.transaction():
            row = self.db.execute(
                "SELECT * FROM jobs WHERE state IN ('sending','active') ORDER BY seq LIMIT 1"
            ).fetchone()
            if row and row["state"] == "sending":
                return "awaiting_submission_receipt"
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
            if result.get("state") in TERMINAL and result.get("stop_observed") is True:
                with self.transaction():
                    self.db.execute("""UPDATE jobs SET state=?,attempt_id=?,result=?
                                       WHERE id=? AND state='active'""",
                                    (result["state"], result.get("attempt_id"), encode(result), row["id"]))
                return "collected"
            if result.get("attempt_id") and not row["attempt_id"]:
                with self.transaction():
                    self.db.execute("""UPDATE jobs SET attempt_id=?
                                       WHERE id=? AND state='active' AND attempt_id IS NULL""",
                                    (result["attempt_id"], row["id"]))
            if result.get("state") == "queued":
                await call("runner_continue", args)  # same server job ID only
            return "awaiting_stop"
        spec = json.loads(row["spec"])
        args = {"code": spec["code"], "request_id": "lx-" + hashlib.sha256(row["id"].encode()).hexdigest()}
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
        with self.transaction():
            self.db.execute("""UPDATE jobs SET state='active',remote_id=?,attempt_id=?,reason=NULL WHERE id=? AND state='sending'""",
                            (result["job_id"], result.get("attempt_id"), row["id"]))
        return "submitted"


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
                for _ in range(args.steps):
                    outcome = await queue.tick(call, cap)
                    if outcome in ("idle", "awaiting_submission_receipt", "awaiting_matching_result"):
                        break
                    if outcome in ("awaiting_stop", "awaiting_capacity"):
                        await asyncio.sleep(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="local private SQLite state file")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("enqueue").add_argument("batch", type=Path)
    actions.add_parser("run").add_argument("--steps", type=int, default=12)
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
