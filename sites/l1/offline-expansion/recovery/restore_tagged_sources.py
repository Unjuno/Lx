"""Recover exact public GitHub release objects into independent bare repositories."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
PIN = re.compile(r"[a-f0-9]{40}")
PUBLIC = re.compile(r"https://github\.com/[A-Za-z0-9-]{1,39}/[A-Za-z0-9_.-]{1,100}")
LIMIT = 1024 * 1024


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def read_lock(path):
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("source lock exceeds byte limit")
    doc = json.loads(data, object_pairs_hook=unique_keys)
    rows = doc.get("packages") if isinstance(doc, dict) else None
    if not isinstance(rows, list) or not 1 <= len(rows) <= 64:
        raise ValueError("source lock must list bounded packages")
    names = set()
    for row in rows:
        name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in names:
            raise ValueError("missing, invalid or duplicated source name")
        names.add(name)
    return sorted(rows, key=lambda row: row["name"]), sha256(data).hexdigest()


def git(args, timeout, *, local=False):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_LAZY_FETCH="1")
    prefix = [
        "git", "-c", "core.hooksPath=" + os.devnull, "-c", "credential.helper=",
        "-c", "protocol.allow=never", "-c", "http.followRedirects=false",
        "-c", "protocol." + ("file" if local else "https") + ".allow=always",
    ]
    return subprocess.run(prefix + args, env=env, timeout=timeout,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True)


def restore_one(spec, output, cache, timeout):
    name = spec["name"]
    origin, tag, target = (spec.get(k) for k in ("upstream", "tag", "commit"))
    pending = {"name": name, "status": "not_recovered"}
    if (not isinstance(origin, str) or not PUBLIC.fullmatch(origin)
            or origin.rsplit("/", 1)[-1] in (".", "..") or not isinstance(tag, str)
            or not TAG.fullmatch(tag) or ".." in tag or tag.endswith((".", ".lock"))
            or not isinstance(target, str) or not PIN.fullmatch(target)):
        return dict(pending, reason="invalid_origin_or_pin")
    if cache is None:
        url = origin if origin.endswith(".git") else origin + ".git"
    else:
        src = cache / name
        if src.is_symlink() or not src.is_dir():
            return dict(pending, reason="local_cache_missing")
        url = src.resolve().as_uri()
    tag_ref = "refs/tags/" + tag
    try:
        with TemporaryDirectory(prefix=".release-", dir=output) as temp:
            stage = Path(temp) / name
            if git(["init", "--bare", "--template=", str(stage)], timeout).returncode != 0:
                return dict(pending, reason="git_init_failed")
            fetched = git(["-C", str(stage), "fetch", "--depth=1", "--no-tags",
                           "--no-recurse-submodules", url, tag_ref + ":" + tag_ref],
                          timeout, local=cache is not None)
            if fetched.returncode != 0:
                return dict(pending, reason="tag_fetch_failed")
            peeled = git(["-C", str(stage), "rev-parse", "--verify", tag_ref + "^{commit}"], timeout)
            if peeled.returncode != 0 or peeled.stdout.strip() != target:
                return dict(pending, reason="tag_commit_mismatch")
            detached = git(["-C", str(stage), "update-ref", "--no-deref", "HEAD", target], timeout)
            if detached.returncode != 0:
                return dict(pending, reason="git_head_verification_failed")
            got = git(["-C", str(stage), "rev-parse", "--verify", "HEAD"], timeout)
            if got.returncode != 0 or got.stdout.strip() != target:
                return dict(pending, reason="git_head_verification_failed")
            stage.rename(output / name)
    except subprocess.TimeoutExpired:
        return dict(pending, reason="git_timeout")
    except OSError:
        return dict(pending, reason="local_git_or_output_unavailable")
    return {"name": name, "tag": tag, "commit": target, "status": "git_objects_verified",
            "local_directory": name}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="new directory, never overwritten")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--local-cache", type=Path, help="prior tagged repositories; never falls back to network")
    modes.add_argument("--fetch-public", action="store_true", help="explicit public HTTPS reads, no credentials")
    parser.add_argument("--timeout", type=int, default=45, help="seconds per Git command, 1..120")
    opts = parser.parse_args()
    if not 1 <= opts.timeout <= 120:
        parser.error("timeout must be between 1 and 120 seconds")
    try:
        rows, checksum = read_lock(opts.lock)
        cache = opts.local_cache.resolve() if opts.local_cache else None
        if cache is not None and not cache.is_dir():
            raise ValueError("local cache directory does not exist")
        opts.output.mkdir(exist_ok=False)
        with ThreadPoolExecutor(max_workers=3) as workers:
            outcomes = list(workers.map(lambda row: restore_one(row, opts.output, cache, opts.timeout), rows))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Git source recovery blocked: {exc}\n")
    report = {"schema": "lx.tagged_source_recovery/v1", "source_lock_sha256": checksum,
              "transport": "local_cache" if cache is not None else "public_github_https",
              "packages": outcomes, "source_preparation": "not_performed",
              "wheel_recovery": "not_performed", "execution": "not_performed"}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if all(row["status"] == "git_objects_verified" for row in outcomes) else 2


if __name__ == "__main__":
    raise SystemExit(main())
