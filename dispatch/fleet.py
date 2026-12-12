"""Durable, owner-scoped CPU batch client for verified private Lx Sites."""
import argparse
import asyncio
import hashlib
import json
import os
import re
import sqlite3
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from lx import admission, encode, validate
from verify_text_result import complete_output

SITE = re.compile(r"L(?:[1-9]|10)\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
END = {"succeeded", "failed", "stopped_outcome_unknown"}
HELD = {"invalid_input", "input_too_large", "idempotency_conflict", "request_history_full"}


def digest_list(value, minimum, maximum):
    return (type(value) is list and minimum <= len(value) <= maximum
            and all(type(x) is str and HASH.fullmatch(x) for x in value)
            and len(set(value)) == len(value))


def fleet_validate(spec):
    if type(spec) is dict:
        if type(spec.get("require_complete_text", False)) is not bool:
            raise ValueError("require_complete_text must be a boolean")
        if "dependency_ids" in spec and not digest_list(spec["dependency_ids"], 1, 3):
            raise ValueError("dependency_ids must be 1–3 distinct SHA-256 hashes")
        spec = {k: v for k, v in spec.items() if k not in ("dependency_ids", "require_complete_text")}
    validate(spec)


def dependency_reason(spec, entry, cap):
    required = spec.get("dependency_ids", [])
    if not required:
        return None
    if urlsplit(entry["url"]).path != "/mcp":
        return "dependency_requires_mcp"
    registered = entry.get("dependency_ids", [])
    if not digest_list(registered, 0, 128) or not all(x in registered for x in required):
        return "dependency_not_registered"
    inline = cap.get("inline_dependencies")
    count = inline.get("count") if isinstance(inline, dict) else None
    if not (type(count) is int and len(required) <= min(count, 3)
            and inline.get("runtime") == "pure_python_zipimport"
            and inline.get("tool") == "runner_submit_site_wasi"
            and inline.get("input") == "inputs.dependency_ids"
            and inline.get("native_extensions") is False):
        return "dependency_runtime_not_advertised"
    return None


def eligibility_reason(spec, entry, cap):
    return admission(spec, cap) or dependency_reason(spec, entry, cap)


def dependency_manifest_matches(spec, manifest):
    expected = spec.get("dependency_ids", [])
    return manifest.get("dependency_ids", []) == expected


def registry(raw):
    if not isinstance(raw, dict) or not raw:
        raise ValueError("empty verified Site registry")
    seen = set()
    for label, entry in raw.items():
        if (type(label) is not str or not SITE.fullmatch(label) or type(entry) is not dict
                or not {"url", "build"} <= set(entry) <= {"url", "build", "dependency_ids"}
                or type(entry["url"]) is not str or type(entry["build"]) is not str):
            raise ValueError("invalid Site entry")
        p = urlsplit(entry["url"])
        if (p.scheme != "https" or p.netloc != p.hostname
                or not p.hostname.endswith(".chatgpt.site")
                or p.hostname.split(".")[0] != label.lower()
                or p.path not in ("/mcp", "/api/lx/jobs/v1") or p.query or p.fragment
                or not HASH.fullmatch(entry["build"]) or entry["url"] in seen):
            raise ValueError("invalid or duplicate verified MCP origin")
        if "dependency_ids" in entry and (p.path != "/mcp"
                                            or not digest_list(entry["dependency_ids"], 0, 128)):
            raise ValueError("dependency inventory requires MCP and distinct SHA-256 hashes")
        seen.add(entry["url"])
    return raw


def plan_jobs(db, entries, caps):
    """Read a single snapshot and give reasons without claiming a slot."""
    rows = list(db.execute("""SELECT id,spec,worker,origin,build,state FROM fleet_jobs
                              WHERE state IN ('queued','sending','active','busy') ORDER BY rowid"""))
    occupied = {r["worker"] for r in rows if r["state"] in {"sending","active","busy"}}
    output = []
    for r in rows:
        spec = json.loads(r["spec"])
        sites = {}
        for name, entry in entries.items():
            cap = caps.get(name, "capabilities_unavailable")
            if r["worker"] and name != r["worker"]:
                reason = "assigned_elsewhere"
            elif r["worker"] and (entry["url"], entry["build"]) != (r["origin"], r["build"]):
                reason = "assigned_endpoint_or_build_changed"
            elif not isinstance(cap, dict):
                reason = cap if cap in ("missing_credentials","capabilities_unavailable") else "capabilities_unavailable"
            elif cap.get("runtime_build") != entry["build"]:
                reason = "runtime_build_not_verified"
            elif r["state"] in ("sending","active"):
                reason = "same_site_receipt" if r["state"] == "sending" else "same_site_result"
            elif r["state"] == "busy":
                reason = dependency_reason(spec, entry, cap) or "same_site_retry_when_free"
            else:
                reason = eligibility_reason(spec, entry, cap) or ("slot_already_assigned" if name in occupied else "eligible")
            sites[name] = reason
        blocked = r["worker"] is not None and r["worker"] not in entries
        output.append({"job":r["id"],"state":r["state"],"assigned_site":r["worker"],
                       "assigned_site_missing":blocked,"sites":sites})
    return output


class Ledger:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA synchronous=FULL")
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS fleet_meta (name TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS fleet_jobs (
          id TEXT PRIMARY KEY, spec TEXT NOT NULL, request_id TEXT NOT NULL UNIQUE,
          code_sha TEXT NOT NULL, worker TEXT, origin TEXT, build TEXT,
          state TEXT NOT NULL DEFAULT 'queued', remote_id TEXT, attempt_id TEXT,
          fingerprint TEXT, result TEXT, result_sha TEXT, reason TEXT
        );
        CREATE UNIQUE INDEX IF NOT EXISTS fleet_one_slot ON fleet_jobs(worker)
          WHERE state IN ('sending','active','busy');
        """)
        with self.tx():
            self.conn.execute("INSERT OR IGNORE INTO fleet_meta VALUES('scope',?)", (uuid.uuid4().hex,))

    @contextmanager
    def tx(self):
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise

    def enqueue(self, specs):
        if not isinstance(specs, list) or not specs:
            raise ValueError("batch must be a nonempty array")
        with self.tx():
            salt = self.conn.execute("SELECT value FROM fleet_meta WHERE name='scope'").fetchone()[0]
            for spec in specs:
                fleet_validate(spec)
                data = encode(spec)
                prior = self.conn.execute("SELECT spec FROM fleet_jobs WHERE id=?", (spec["id"],)).fetchone()
                if prior is not None:
                    if prior[0] != data:
                        raise ValueError("different payload for existing job")
                    continue
                req = "lx-" + hashlib.sha256((salt + "\n" + data).encode()).hexdigest()
                self.conn.execute("INSERT INTO fleet_jobs(id,spec,request_id,code_sha) VALUES(?,?,?,?)", (
                    spec["id"], data, req, hashlib.sha256(spec["code"].encode()).hexdigest()))

    def claim(self, name, entry, cap):
        with self.tx():
            row = self.conn.execute("SELECT * FROM fleet_jobs WHERE worker=? AND state IN ('sending','active','busy')", (name,)).fetchone()
            if row:
                if (row["origin"], row["build"]) != (entry["url"], entry["build"]):
                    return None, "assigned_endpoint_or_build_changed"
                if row["state"] == "busy":
                    if dependency_reason(json.loads(row["spec"]), entry, cap) is not None:
                        return None, "dependency_not_available_on_assigned_site"
                    self.conn.execute("UPDATE fleet_jobs SET state='sending' WHERE id=?", (row["id"],))
                    return row, "submit"
                return row, "receipt" if row["state"] == "sending" else "result"
            for r in self.conn.execute("SELECT * FROM fleet_jobs WHERE state='queued' AND worker IS NULL ORDER BY rowid"):
                spec = json.loads(r["spec"])
                if eligibility_reason(spec, entry, cap) is not None:
                    continue
                self.conn.execute("UPDATE fleet_jobs SET worker=?, origin=?, build=?, state='sending' WHERE id=?", (
                    name, entry["url"], entry["build"], r["id"]))
                return r, "submit"
            return None, "no_eligible_job"

    def note(self, row, reason):
        with self.tx():
            self.conn.execute("UPDATE fleet_jobs SET reason=? WHERE id=? AND state IN ('sending','active')", (reason, row["id"]))

    def accept(self, row, reply, source, expected_build):
        if source == "receipt" and reply.get("request_id") != row["request_id"]:
            self.note(row, reply.get("code", "unmatched_receipt")); return "held_for_receipt"
        if source == "submit" and reply.get("code") in HELD | {"busy"}:
            mode = "busy" if reply["code"] == "busy" else "held"
            with self.tx():
                self.conn.execute("UPDATE fleet_jobs SET state=?,reason=? WHERE id=? AND state='sending'", (
                    mode, reply["code"], row["id"]))
            return mode
        manifest = reply.get("execution_manifest") or {}
        if not isinstance(reply.get("job_id"), str) or not reply["job_id"]:
            self.note(row, reply.get("code", "missing_job_id")); return "held_for_receipt"
        if manifest and (manifest.get("source_sha256") != row["code_sha"] or manifest.get("runtime_build") != expected_build):
            self.note(row, "source_or_build_mismatch"); return "held_for_receipt"
        if (source == "submit" or manifest) and not dependency_manifest_matches(json.loads(row["spec"]), manifest):
            self.note(row, "dependency_manifest_mismatch"); return "held_for_receipt"
        fingerprint = reply.get("request_fingerprint") or manifest.get("request_fingerprint")
        if not isinstance(fingerprint, str) or not HASH.fullmatch(fingerprint):
            self.note(row, "missing_fingerprint"); return "held_for_receipt"
        with self.tx():
            self.conn.execute("""UPDATE fleet_jobs SET state='active',remote_id=?,attempt_id=?,fingerprint=?,reason=NULL
                                  WHERE id=? AND state='sending'""", (reply["job_id"], reply.get("attempt_id"), fingerprint, row["id"]))
        return "accepted"

    def collect(self, row, reply):
        m = reply.get("execution_manifest") or {}
        attempt = reply.get("attempt_id")
        if (reply.get("job_id") != row["remote_id"]
                or (row["attempt_id"] and attempt != row["attempt_id"])
                or m.get("source_sha256") != row["code_sha"]
                or m.get("runtime_build") != row["build"]
                or m.get("request_fingerprint") != row["fingerprint"]
                or not dependency_manifest_matches(json.loads(row["spec"]), m)):
            self.note(row, "missing_or_mismatched_result"); return "held_for_result"
        if reply.get("state") not in END or reply.get("stop_observed") is not True:
            if attempt and not row["attempt_id"]:
                with self.tx():
                    self.conn.execute("UPDATE fleet_jobs SET attempt_id=? WHERE id=? AND attempt_id IS NULL AND state='active'", (attempt, row["id"]))
            return "waiting"
        state = reply["state"]
        reason = None
        if state == "succeeded" and json.loads(row["spec"]).get("require_complete_text") is True:
            try:
                complete_output(reply)
            except ValueError:
                # Preserve remote execution evidence without accepting its incomplete output.
                state, reason = "failed", "incomplete_text_output"
        b = encode(reply)
        with self.tx():
            self.conn.execute("UPDATE fleet_jobs SET state=?,attempt_id=?,result=?,result_sha=?,reason=? WHERE id=? AND state='active'", (
                state, attempt, b, hashlib.sha256(b.encode()).hexdigest(), reason, row["id"]))
        return "collected_incomplete_output" if reason else "collected"

    async def step(self, name, entry, call):
        cap = await call("runner_capabilities", {})
        if cap.get("runtime_build") != entry["build"]:
            return "runtime_build_not_verified"
        row, action = self.claim(name, entry, cap)
        if row is None:
            return action
        try:
            if action == "submit":
                spec = json.loads(row["spec"])
                args = {"request_id": row["request_id"], "code": spec["code"]}
                inputs = {"artifact": "png"} if spec.get("png") else {}
                if "dependency_ids" in spec:
                    inputs["dependency_ids"] = spec["dependency_ids"]
                if inputs:
                    args["inputs"] = inputs
                return self.accept(row, await call("runner_submit_site_wasi", args), "submit", entry["build"])
            if action == "receipt":
                return self.accept(row, await call("runner_request_receipt", {"request_id": row["request_id"]}), "receipt", entry["build"])
            return self.collect(row, await call("runner_result", {"job_id": row["remote_id"]}))
        except (OSError, TimeoutError, ValueError):
            self.note(row, "transport_or_response_uncertain")
            return "waiting_without_reroute"

    def status(self):
        return [dict(r) for r in self.conn.execute(
            "SELECT id,worker,origin,state,reason,remote_id,attempt_id,result_sha,result FROM fleet_jobs ORDER BY rowid")]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):
        return None


def transport(url, token):
    service = urlsplit(url).path == "/api/lx/jobs/v1"
    opener = urllib.request.build_opener(NoRedirect())
    headers = {"Content-Type": "application/vnd.lx.job+json" if service else "application/json",
               "Accept": "application/json, text/event-stream",
               ("OAI-Sites-Authorization" if service else "Authorization"): "Bearer " + token}

    def sync(tool, params):
        payload = {"name": tool, "arguments": params} if service else {
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": tool, "arguments": params}}
        request = urllib.request.Request(url, encode(payload).encode(), headers)
        with opener.open(request, timeout=25) as response:
            raw = response.read(512001).decode()
        if len(raw) > 512000:
            raise ValueError("oversize MCP response")
        if raw.startswith(("event:", "data:")):
            raw = next((l[6:] for l in raw.splitlines() if l.startswith("data: ")), "")
        decoded = json.loads(raw)
        if service:
            if not isinstance(decoded, dict) or "error" in decoded:
                raise ValueError("Site service error")
            return decoded
        result = decoded.get("result") or {}
        if result.get("isError"):
            raise ValueError("MCP tool error")
        if isinstance(result.get("structuredContent"), dict):
            return result["structuredContent"]
        for c in result.get("content", []):
            if c.get("type") == "text":
                value = json.loads(c["text"])
                if isinstance(value, dict):
                    return value
        raise ValueError("No structured MCP response")

    async def call(tool, params):
        return await asyncio.to_thread(sync, tool, params)
    return call


def configured_calls(entries):
    return {k: transport(v["url"], token)
            for k,v in entries.items() if (token := os.environ.get("LX_TOKEN_"+k))}


async def live_capabilities(entries, concurrency):
    semaphore = asyncio.Semaphore(concurrency)
    calls = configured_calls(entries)
    async def fetch(name):
        if name not in calls:
            return name, "missing_credentials"
        async with semaphore:
            try:
                reply = await calls[name]("runner_capabilities", {})
                return name, reply if isinstance(reply,dict) else "capabilities_unavailable"
            except (OSError, TimeoutError, ValueError):
                return name, "capabilities_unavailable"
    return dict(await asyncio.gather(*(fetch(n) for n in entries)))


async def run(ledger, entries, concurrency, rounds):
    semaphore = asyncio.Semaphore(concurrency)
    calls = configured_calls(entries)

    async def slot(name):
        if name not in calls:
            return name, "missing_credentials"
        async with semaphore:
            try:
                return name, await ledger.step(name, entries[name], calls[name])
            except (OSError, TimeoutError, ValueError):
                return name, "capabilities_unavailable"

    # Only these configured endpoints are eligible; missing credentials never trigger auto-discovery.
    for _ in range(rounds):
        print(encode(dict(await asyncio.gather(*(slot(n) for n in entries)))), flush=True)
        await asyncio.sleep(.75)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, required=True)
    s = p.add_subparsers(dest="action", required=True)
    s.add_parser("enqueue").add_argument("batch", type=Path)
    s.add_parser("status")
    a = s.add_parser("run")
    a.add_argument("--sites", type=Path, required=True)
    a.add_argument("--concurrency", type=int, default=2)
    a.add_argument("--rounds", type=int, default=8)
    b = s.add_parser("plan")
    b.add_argument("--sites", type=Path, required=True)
    b.add_argument("--concurrency", type=int, default=2)
    args = p.parse_args()
    os.umask(0o077)
    if args.action == "plan":
        if not 1 <= args.concurrency <= 10:
            p.error("concurrency must be 1–10")
        entries = registry(json.loads(args.sites.read_text()))
        with sqlite3.connect(args.db.resolve().as_uri()+"?mode=ro", uri=True) as db:
            db.row_factory = sqlite3.Row
            caps = asyncio.run(live_capabilities(entries, args.concurrency))
            print(json.dumps({"advisory":True,"jobs":plan_jobs(db,entries,caps)},ensure_ascii=False,indent=2))
        return
    q = Ledger(args.db)
    if args.action == "enqueue":
        q.enqueue(json.loads(args.batch.read_text()))
    elif args.action == "run":
        if not 1 <= args.concurrency <= 10 or not 1 <= args.rounds <= 30:
            p.error("concurrency must be 1–10, rounds 1–30")
        asyncio.run(run(q, registry(json.loads(args.sites.read_text())), args.concurrency, args.rounds))
    print(json.dumps(q.status(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
