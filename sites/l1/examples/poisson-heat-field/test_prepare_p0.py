"""Planner-only checks against retained public data and synthetic receipts."""
import base64
import hashlib
import os
from pathlib import Path
import unittest

from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location("lxp0", Path(__file__).with_name("prepare_p0.py"))
assert spec is not None and spec.loader is not None
p0 = module_from_spec(spec)
spec.loader.exec_module(p0)
APPEND, CHUNK, FINISH = p0.APPEND, p0.CHUNK, p0.FINISH
SHA256, SIZE, START, STATUS = p0.SHA256, p0.SIZE, p0.START, p0.STATUS
PlanError, make_plan, next_step = p0.PlanError, p0.make_plan, p0.next_step

REQUEST = "offline-poisson-p0"
NOW = 30
EXPIRES = 3_000

def sha(data):
    return hashlib.sha256(data).hexdigest()

class P0(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get("LX_HEAT_DIRECTORY")
        if not path:
            raise unittest.SkipTest("set LX_HEAT_DIRECTORY to the pinned reconstructed directory")
        with Path(path).open("rb") as f:
            cls.raw = f.read(1024 * 1024 + 1)
        cls.plan = make_plan(cls.raw, REQUEST)
        cls.parts = cls.plan["parts"]
        cls.upload_id = sha(("l1-p0:" + REQUEST).encode("ascii"))

    def receipt(self, count=0, verified=False):
        chunks = [x.copy() for x in self.parts[:count]]
        value = dict(upload_id=self.upload_id, bytes=SIZE, sha256=SHA256,
                     confirmed_offset=sum(x["length_bytes"] for x in chunks),
                     state="verified" if verified else "receiving", expires_at=EXPIRES, chunks=chunks)
        if verified:
            value["dataset_id"] = SHA256
        return value

    def step(self, observation=None, **kwargs):
        clock = kwargs.pop("now_ms", NOW)
        return next_step(self.raw, REQUEST, self.receipt(), observation, now_ms=clock, **kwargs)

    def test_start_and_exact_ten_parts(self):
        self.assertEqual(self.plan["start"], dict(tool=START, args=dict(request_id=REQUEST, bytes=SIZE, sha256=SHA256)))
        self.assertEqual(self.plan["write_requests_if_clean"], 12)
        self.assertEqual([x["length_bytes"] for x in self.parts], [CHUNK] * 9 + [32_916])
        self.assertEqual(self.parts[-1]["offset_bytes"], 589_824)

    def test_no_receipt_does_not_infer_upload_id(self):
        answer = next_step(self.raw, REQUEST, None, now_ms=NOW)
        self.assertEqual(answer, dict(state="blocked", reason="original_start_receipt_required", safe_to_retry=False))

    def test_pinned_directory_and_ascii_request_id(self):
        expect = bytearray(self.raw)
        expect[12] ^= 1
        with self.assertRaisesRegex(PlanError, "unexpected_poisson_directory"):
            make_plan(bytes(expect), REQUEST)
        with self.assertRaisesRegex(PlanError, "invalid_transfer_request_id"):
            make_plan(self.raw, "not.allowed")

    def test_each_chunk_binds_exact_bytes_offset_and_wire_bound(self):
        seen = []
        for i, part in enumerate(self.parts):
            result = self.step(self.receipt(i))
            self.assertEqual(result["next"]["tool"], APPEND)
            v = result["next"]["args"]
            data = base64.b64decode(v["base64"], validate=True)
            self.assertEqual(v["offset_bytes"], part["offset_bytes"])
            self.assertEqual(len(data), part["length_bytes"])
            self.assertEqual(v["sha256"], sha(data))
            self.assertLessEqual(result["wire_bytes_at_32_id_chars"], 104 * 1024)
            seen.append(data)
        self.assertEqual(b"".join(seen), self.raw)

    def test_unknown_append_only_reads_then_requires_matching_progress(self):
        pending = dict(tool=APPEND, offset_bytes=0)
        read = self.step(pending=pending)
        self.assertEqual(read, dict(state="read", next=dict(tool=STATUS, args=dict(upload_id=self.upload_id))))
        blocked = self.step(self.receipt(), pending=pending)
        self.assertEqual(blocked["state"], "blocked")
        self.assertNotIn("next", blocked)
        good = self.step(self.receipt(1), pending=pending)
        self.assertEqual(good["next"]["args"]["offset_bytes"], CHUNK)

    def test_finish_requires_all_parts_and_verified_readback(self):
        self.assertEqual(self.step(self.receipt(10)), dict(state="ready", next=dict(tool=FINISH, args=dict(upload_id=self.upload_id))))
        pending = dict(tool=FINISH)
        self.assertEqual(self.step(pending=pending)["next"]["tool"], STATUS)
        self.assertNotIn("next", self.step(self.receipt(10), pending=pending))
        done = self.step(self.receipt(10, verified=True), pending=pending)
        self.assertEqual(done, dict(state="verified", directory_dependency_id=SHA256, bytes=SIZE))

    def test_wrong_final_digest_is_not_a_dataset(self):
        bad = self.receipt(10, verified=True)
        bad["dataset_id"] = "0" * 64
        with self.assertRaisesRegex(PlanError, "final_dataset_mismatch"):
            self.step(bad)

    def test_indexed_receipt_and_expired_receipt_fail_closed(self):
        bad = self.receipt(1)
        bad["transport"] = "indexed"
        with self.assertRaisesRegex(PlanError, "unsupported_or_unrecognized_transfer_receipt"):
            self.step(bad)
        self.assertEqual(self.step(self.receipt(), now_ms=EXPIRES)["state"], "blocked")

    def test_start_receipt_without_observation_only_offers_status(self):
        for now in (NOW, EXPIRES, EXPIRES + 1):
            with self.subTest(now=now):
                self.assertEqual(self.step(now_ms=now),
                                 dict(state="read", next=dict(tool=STATUS, args=dict(upload_id=self.upload_id))))
        self.assertEqual(self.step(self.receipt())["next"]["tool"], APPEND)

    def test_lost_finish_can_be_recovered_by_status_after_expiry(self):
        pending = dict(tool=FINISH)
        self.assertEqual(self.step(pending=pending, now_ms=EXPIRES + 1)["next"]["tool"], STATUS)
        verified = self.step(self.receipt(10, verified=True), pending=pending, now_ms=EXPIRES + 1)
        self.assertEqual(verified, dict(state="verified", directory_dependency_id=SHA256, bytes=SIZE))
        for observation in (self.receipt(10), {"code": "transfer_expired", "confirmed_offset": SIZE},
                            {"code": "unknown_transfer"}):
            with self.subTest(observation=observation):
                self.assertNotIn("next", self.step(observation, pending=pending, now_ms=EXPIRES + 1))

    def test_wrong_upload_id_prefix_or_offset_refused(self):
        for fault, code in (
            ({"upload_id": "0" * 64}, "transfer_identity_mismatch"),
            ({"confirmed_offset": 1}, "transfer_offset_mismatch"),
            ({"chunks": [{**self.parts[0], "sha256": "0" * 64}]}, "transfer_chunk_receipt_mismatch"),
        ):
            with self.subTest(code=code), self.assertRaisesRegex(PlanError, code):
                self.step({**self.receipt(1), **fault})

if __name__ == "__main__":
    unittest.main()
