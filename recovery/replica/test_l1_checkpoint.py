"""Synthetic L1 checkpoint rehearsal. No arguments, storage APIs, worker, or exports.

This checks ordering and rejection rules, NOT real admission control, source
access, rollback or an actual backup. Only deterministic fixture objects exist
here. The separate pinned runtime/legacy assets and diagnostics are out of scope.
A matching inventory twice is never a substitute for a real producer freeze.
"""
import base64
from dataclasses import dataclass, replace
from hashlib import sha256
import json
import unittest

V68 = "a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf"
# Historical local dummy-suffix identity; NOT the owner's rebuilt candidate.
CANDIDATE = "a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa"
R = "research-runner/"
V = R + "v1/"
STATE, WORKSPACE = V + "state.json", V + "workspace.json"
T, INDEX = R + "v2/transfers/", R + "v3/dataset-index/"
SNAP = R + "maintenance-snapshots/v1/synthetic-only/"
START = SNAP + "START"
MANIFEST, COMMIT = SNAP + "manifest.json", SNAP + "COMMITTED"
DAY = 86_400_000
NOW = DAY * 3
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def require(condition):
    if not condition:
        raise ValueError("synthetic checkpoint refused")


@dataclass(frozen=True)
class Guard:
    build: str
    project: str
    binding: str
    frozen: bool
    ready: bool
    unresolved: int
    private: bool


def mock_guard(build):
    """Test stipulation, never a read or a claim about a real producer lock."""
    return Guard(build=build, project="synthetic-project", binding="synthetic-private-store",
                 frozen=True, ready=True, unresolved=0, private=True)


@dataclass(frozen=True)
class Object:
    data: bytes
    version: str = "fixture-1"
    mime: str = "application/json"

    def row(self, key):
        return (key, self.version, self.mime, len(self.data), digest(self.data))


def fixture(build):
    """Construct known keys only, including a request no longer in hot history."""
    require(build in (V68, CANDIDATE))
    src = {}
    def put(key, value, mime="application/json"):
        require(key not in src)
        src[key] = Object(value if isinstance(value, bytes) else encode(value), mime=mime)

    put(WORKSPACE, {"files": [{"name": "x.txt", "content": "x", "bytes": 1,
                                "sha256": digest(b"x")}]})
    requests, past = [], []
    for i in range(1, 4 if build == CANDIDATE else 3):
        job, attempt = f"{i:032x}", f"{10+i:032x}"
        stamp = NOW - (100 if i == 1 else DAY + i)
        req = dict(id=job, request_id=f"fixture-{i}", fingerprint=digest(bytes([i])),
                   submitted_at=stamp-1)
        requests.append(req)
        result = {"exit_code": 0, "stdout": "ok\n"}
        m = dict(runtime_build=CANDIDATE if i == 3 else V68, request_fingerprint=req["fingerprint"])
        if i == 1:
            m["artifact"] = {"mime_type": "image/png", "max_bytes": 65536}
            put(f"{V}artifacts/{job}/{attempt}/{digest(PNG)}", PNG, "image/png")
            result["artifact"] = dict(sha256=digest(PNG), bytes=len(PNG), filename="plot.png",
                                      mime_type="image/png", width=1, height=1)
        if i == 3:
            m.update(result_retention="archived", outputs=[dict(name="answer", max_bytes=16,
                                                                  mime_type="application/octet-stream")])
            data = b"42"
            put(V+"datasets/"+digest(data), data, "application/octet-stream")
            result["binary_outputs"] = [dict(name="answer", bytes=2, dataset_id=digest(data),
                                               sha256=digest(data), mime_type="application/octet-stream")]
        outcome = dict(state="succeeded", result=result)
        put(f"{V}terminal/{job}/{attempt}.json", dict(job_id=job, attempt_id=attempt,
            stop_observed=True, finished_at=stamp, outcome=outcome))
        done = dict(req, **outcome, attempt_id=attempt, finished_at=stamp, stop_observed=True,
                    execution_manifest=m)
        if i == 1:
            past.append(done)
        if i == 3:
            put(f"{V}archived-result/{job}.json", done)
    put(STATE, dict(active=None, past=past, requests=requests))
    for indexed, data in [(False, b"fixture-raw"), (True, b"fixture-index")]:
        upload, sha = digest(b"id-"+data), digest(data)
        root = T+upload+"/"
        parts = [dict(offset=0, bytes=len(data), hash=sha)]
        put(root+"parts/0/"+sha, data, "application/octet-stream")
        put(root+"state", dict(state="verified", bytes=len(data), sha256=sha,
            offset=len(data), parts=parts, expires_at=NOW+DAY, raw=True, index=indexed))
        if indexed:
            put(INDEX+sha+".json", dict(schema="l1-dataset-index/v1", upload_id=upload,
                sha256=sha, bytes=len(data), block_bytes=4*1024*1024, parts=parts))
        else:
            put(V+"datasets/"+sha, data, "application/octet-stream")
    return src


def headroom(request_count, finished_at):
    """Instantaneous gate only. Recheck before any canary; no time is reserved."""
    require(type(request_count) is int and len(finished_at) <= request_count <= 2048)
    require(len(finished_at) <= 24 and all(type(t) is int and 0 <= t <= NOW for t in finished_at))
    return request_count < 2048 and len(finished_at) < 24 and all(NOW-t < DAY for t in finished_at)


def pages(src):
    """Opaque test cursors, two entries per page. No real storage input."""
    keys = sorted(src)
    return [(str(i), tuple(src[k].row(k) for k in keys[i:i+2]),
             str(i+2) if i+2 < len(keys) else None) for i in range(0, len(keys), 2)]


def references(records, build):
    """Resolve synthetic links independently, without regenerating the fixture."""
    def read(key):
        require(key in records)
        return records[key]

    ledger = json.loads(read(STATE))
    for f in json.loads(read(WORKSPACE))["files"]:
        raw = f["content"].encode()
        require(len(raw) == f["bytes"] and digest(raw) == f["sha256"])
    hot = {row["id"]: row for row in ledger["past"]}
    require(len(hot) == len(ledger["past"]))
    visible = []
    for req in ledger["requests"]:
        jid = req["id"]
        prefix = V+"terminal/"+jid+"/"
        keys = [k for k in records if k.startswith(prefix)]
        require(len(keys) == 1)
        terminal = json.loads(read(keys[0]))
        aid = terminal["attempt_id"]
        require(keys[0] == prefix+aid+".json" and terminal["job_id"] == jid
                and terminal["stop_observed"] is True and terminal["outcome"]["state"] == "succeeded")
        archive = V+"archived-result/"+jid+".json"
        if jid in hot and NOW-hot[jid]["finished_at"] < DAY:
            job = hot[jid]
            visible.append("recent")
        elif archive in records:
            require(build == CANDIDATE)
            job = json.loads(read(archive))
            require(job["execution_manifest"]["result_retention"] == "archived")
            visible.append("archived")
        else:
            visible.append("result_not_retained")
            continue
        manifest = job["execution_manifest"]
        result = job["result"]
        require(all(job[k] == v for k, v in req.items()) and job["attempt_id"] == aid
                and job["stop_observed"] is True and job["finished_at"] == terminal["finished_at"]
                and job["state"] == terminal["outcome"]["state"] and result == terminal["outcome"]["result"]
                and manifest["request_fingerprint"] == req["fingerprint"])
        if "artifact" in result:
            image = result["artifact"]
            data = read(V+"artifacts/"+jid+"/"+aid+"/"+image["sha256"])
            require(image["mime_type"] == manifest["artifact"]["mime_type"] == "image/png"
                    and len(data) == image["bytes"] <= manifest["artifact"]["max_bytes"]
                    and digest(data) == image["sha256"])
        for out, spec in zip(result.get("binary_outputs", []), manifest.get("outputs", []), strict=True):
            data = read(V+"datasets/"+out["dataset_id"])
            require(build == CANDIDATE and spec["name"] == out["name"]
                    and out["mime_type"] == spec["mime_type"] == "application/octet-stream"
                    and 0 < len(data) == out["bytes"] <= spec["max_bytes"]
                    and digest(data) == out["dataset_id"] == out["sha256"])

    for key in records:
        if not (key.startswith(T) and key.endswith("/state")):
            continue
        state = json.loads(read(key))
        root = key.removesuffix("state")
        sha = state["sha256"]
        if state["index"]:
            index = json.loads(read(INDEX+sha+".json"))
            require(index["schema"] == "l1-dataset-index/v1" and index["block_bytes"] == 4*1024*1024
                    and T+index["upload_id"]+"/" == root and index["sha256"] == sha
                    and index["parts"] == state["parts"] and index["bytes"] == state["bytes"])
        whole = sha256()
        offset = 0
        for part in state["parts"]:
            raw = read(root+"parts/"+str(offset)+"/"+part["hash"])
            require(part["offset"] == offset and len(raw) == part["bytes"] and digest(raw) == part["hash"])
            offset += len(raw)
            whole.update(raw)
        require(state["state"] == "verified" and whole.hexdigest() == sha
                and offset == state["bytes"] == state["offset"])
        if not state["index"]:
            require(digest(read(V+"datasets/"+sha)) == sha)
    return visible


def scan(src, guard, listing):
    require(guard == mock_guard(guard.build) and guard.frozen is True and guard.private is True
            and guard.ready is True and type(guard.unresolved) is int)
    # Exact independent fixture allow-list. No broad listing of a real bucket.
    expected = fixture(guard.build)
    require(src.keys() == expected.keys())
    seen, cursor, rows = set(), "0", []
    for token, items, following in listing:
        require(cursor is not None and token == cursor and token not in seen and bool(items))
        seen.add(token)
        rows.extend(items)
        cursor = following
    require(cursor is None and rows == [src[k].row(k) for k in sorted(expected)])
    state = json.loads(src[STATE].data)
    require("active" in state and state["active"] is None)
    requests, recent = state["requests"], state["past"]
    for field in ("id", "request_id"):
        require(len({r[field] for r in requests}) == len(requests))
    require(headroom(len(requests), [j["finished_at"] for j in recent]))
    for key, obj in src.items():
        if key.startswith(T) and key.endswith("/state"):
            s = json.loads(obj.data)
            require(s["state"] == "verified" and s["bytes"] == s["offset"])
    # The fixture is an independent byte/metadata/version oracle. Snapshotting
    # changed or opaque material is not a supported mode of this test.
    references({k: o.data for k, o in src.items()}, guard.build)
    require(src == expected)
    return encode(dict(scope="synthetic-only", identity=vars(guard), objects=rows))


def checkpoint(src, guard, dest, *, pause=None, before_commit=None):
    """Simulate write-once in memory. Keep partial data invisible until sealed."""
    before = src.copy()
    manifest = scan(src, guard, pages(src))
    staged = {SNAP+digest(obj.data): obj.data for obj in src.values()}
    stamp = digest(manifest).encode()
    require(set(dest) <= set(staged) | {START, MANIFEST, COMMIT})
    require(not dest or dest.get(START) == stamp)
    def add(key, value):
        if key in dest:
            require(dest[key] == value)
        else:
            dest[key] = value
    if COMMIT in dest:
        return readback(guard, dest)
    add(START, stamp)
    if MANIFEST in dest:
        require(all(dest.get(k) == v for k, v in staged.items()) and dest[MANIFEST] == manifest)
    for i, (key, data) in enumerate(staged.items()):
        if i == pause:
            return None
        add(key, data)
    if before_commit:
        before_commit()
    require(before == src and scan(src, guard, pages(src)) == manifest)
    require(all(dest.get(k) == v for k, v in staged.items()))
    require(set(dest) <= set(staged) | {START, MANIFEST} and dest.get(START) == stamp)
    add(MANIFEST, manifest)
    if pause == "manifest":
        return None
    add(COMMIT, stamp)
    return readback(guard, dest)


def readback(guard, dest):
    expected = fixture(guard.build)
    manifest = scan(expected, guard, pages(expected))
    require(dest.get(MANIFEST) == manifest and dest.get(START) == dest.get(COMMIT) == digest(manifest).encode())
    require(set(dest) == {SNAP+digest(o.data) for o in expected.values()} | {START, MANIFEST, COMMIT})
    for obj in expected.values():
        data = dest[SNAP+digest(obj.data)]
        require(len(data) == len(obj.data) and digest(data) == digest(obj.data))
    records = {row[0]: dest[SNAP+row[-1]] for row in json.loads(manifest)["objects"]}
    references(records, guard.build)
    return len(expected)


def visibility(guard, dest):
    """Model receipt visibility. A cold terminal object alone is NOT a result."""
    readback(guard, dest)
    records = {row[0]: dest[SNAP+row[-1]] for row in json.loads(dest[MANIFEST])["objects"]}
    return references(records, guard.build)


class Checkpoint(unittest.TestCase):
    def setUp(self):
        self.guard = mock_guard(V68)
        self.src = fixture(V68)

    def reject(self, src, guard=None, **kwargs):
        dest = {}
        before = src.copy()
        with self.assertRaises(ValueError):
            checkpoint(src, guard or self.guard, dest, **kwargs)
        self.assertNotIn(COMMIT, dest)
        self.assertEqual(src, before)

    def test_versions_and_compatibility(self):
        old = fixture(V68)
        for build in (V68, CANDIDATE):
            src, dest, guard = fixture(build), {}, mock_guard(build)
            original = src.copy()
            self.assertEqual(checkpoint(src, guard, dest), len(src))
            self.assertEqual(src, original)
            self.assertEqual(list(dest)[-2:], [MANIFEST, COMMIT])
            self.assertEqual(readback(guard, dest), len(src))
            if build == CANDIDATE:
                self.assertTrue(all(src[k] == v for k, v in old.items() if k != STATE))
                with self.assertRaises(ValueError):
                    readback(self.guard, dest)

    def test_cold_receipt_is_not_a_replay_or_a_result(self):
        for build in (V68, CANDIDATE):
            dest, guard = {}, mock_guard(build)
            checkpoint(fixture(build), guard, dest)
            expected = ["recent", "result_not_retained"]
            if build == CANDIDATE:
                expected.append("archived")
            before = dest.copy()
            self.assertEqual(visibility(guard, dest), expected)
            self.assertEqual(dest, before)

    def test_references_without_fixed_fixture_oracle(self):
        records = {k: obj.data for k, obj in fixture(CANDIDATE).items()}
        self.assertEqual(references(records, CANDIDATE), ["recent", "result_not_retained", "archived"])
        keys = [key for key in records if key.startswith((V+"datasets/", V+"artifacts/", V+"terminal/",
                                                         INDEX)) or "/parts/" in key]
        for key in keys:
            with self.assertRaises(ValueError):
                references({k: v for k, v in records.items() if k != key}, CANDIDATE)
            if not key.endswith(".json"):
                with self.assertRaises(ValueError):
                    references({**records, key: b"corrupt"}, CANDIDATE)
        index = next(k for k in records if k.startswith(INDEX))
        swapped = dict(json.loads(records[index]), upload_id="f"*64)
        with self.assertRaises(ValueError):
            references({**records, index: encode(swapped)}, CANDIDATE)
        archive = next(k for k in records if k.startswith(V+"archived-result/"))
        job = json.loads(records[archive])
        job["execution_manifest"]["outputs"][0]["name"] = "other"
        with self.assertRaises(ValueError):
            references({**records, archive: encode(job)}, CANDIDATE)

    def test_unsafe_cutover(self):
        for field, value in [("project", "other"), ("binding", ""), ("build", "other"),
                             ("frozen", False), ("private", False), ("ready", False), ("unresolved", 1)]:
            self.reject(self.src, replace(self.guard, **{field: value}))
        for state in ("queued", "running", "recovery_required", "stopped_outcome_unknown"):
            obj = json.loads(self.src[STATE].data)
            obj["active"] = dict(state=state, lease_until=NOW-1)
            self.reject({**self.src, STATE: Object(encode(obj))})
        for key, obj in self.src.items():
            if key.startswith(T) and key.endswith("/state"):
                value = dict(json.loads(obj.data), state="receiving", expires_at=NOW-1)
                self.reject({**self.src, key: Object(encode(value))})

    def test_missing_altered_or_unexpected(self):
        for build in (V68, CANDIDATE):
            src = fixture(build)
            for key, obj in src.items():
                self.reject({k: v for k, v in src.items() if k != key}, mock_guard(build))
                for value in (replace(obj, version="changed"), replace(obj, mime="unexpected"),
                              replace(obj, data=obj.data+b" ")):
                    self.reject({**src, key: value}, mock_guard(build))
        for forbidden in ("unrelated", V+"diagnostics/test", V+"datasets/../state.json", SNAP+"x"):
            self.reject({**self.src, forbidden: Object(b"")})
        state = json.loads(self.src[STATE].data)
        state["requests"].append(state["requests"][0])
        self.reject({**self.src, STATE: Object(encode(state))})

    def test_incomplete_or_repeated_pages(self):
        p = pages(self.src)
        c, rows, following = p[0]
        for bad in ([], p[:-1], p[1:], p[:1]+p[2:], p+p, [p[0]]+p,
                    [(c, rows, c)]+p[1:], [(c, rows, None)]+p[1:],
                    [(c, (rows[0], rows[0]), following)]+p[1:]):
            with self.assertRaises(ValueError):
                scan(self.src, self.guard, bad)

    def test_second_inventory_and_destination_readback(self):
        for owner in ("source", "staging"):
            src, dest = self.src.copy(), {}
            def change():
                if owner == "source":
                    src[STATE] = replace(src[STATE], version="concurrent")
                else:
                    dest[next(k for k in dest if k != START)] = b"changed"
            with self.assertRaises(ValueError):
                checkpoint(src, self.guard, dest, before_commit=change)
            self.assertNotIn(COMMIT, dest)
            self.assertNotIn(MANIFEST, dest)

    def test_interrupted_resume_and_conflict(self):
        for pause in (1, "manifest"):
            dest = {}
            self.assertIsNone(checkpoint(self.src, self.guard, dest, pause=pause))
            with self.assertRaises(ValueError):
                readback(self.guard, dest)
            bad = dest.copy()
            left = dest.copy()
            with self.assertRaises(ValueError):
                checkpoint(fixture(CANDIDATE), mock_guard(CANDIDATE), left)
            self.assertEqual(left, dest)
            key = next(k for k in bad if k != START)
            bad[key] = b"conflict"
            with self.assertRaises(ValueError):
                checkpoint(self.src, self.guard, bad)
            self.assertEqual(bad[key], b"conflict")
            self.assertNotIn(COMMIT, bad)
            checkpoint(self.src, self.guard, dest)
            original = dest.copy()
            checkpoint(self.src, self.guard, dest)
            self.assertEqual(dest, original)
            for key in dest:
                with self.assertRaises(ValueError):
                    readback(self.guard, {**dest, key: b"corrupt"})

    def test_no_eviction_or_replay(self):
        self.assertTrue(headroom(2047, [NOW-DAY+1]*23))
        self.assertFalse(headroom(2048, []))
        self.assertFalse(headroom(24, [NOW]*24))
        self.assertFalse(headroom(1, [NOW-DAY]))
        self.assertFalse(headroom(1, [NOW-DAY-1]))


if __name__ == "__main__":
    unittest.main()
