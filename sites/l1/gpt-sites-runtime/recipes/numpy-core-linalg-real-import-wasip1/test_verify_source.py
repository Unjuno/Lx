import copy
import hashlib
import json
from pathlib import Path
import unittest
import verify_source as v

RAW = Path(__file__).with_name("source-lock.json").read_bytes()

def modified(fn):
    d = json.loads(RAW)
    fn(d)
    raw = json.dumps(d, sort_keys=True).encode()
    return raw, (len(raw), hashlib.sha256(raw).hexdigest())

class PreflightTests(unittest.TestCase):
    def test_exact_draft_plan(self):
        data = v.decode_lock(RAW)
        got = v.plan(data)
        self.assertEqual(got["roleCount"], 138)
        self.assertEqual(got["configuredGeneratorMechanismsMissing"], 15)
        self.assertFalse(got["sourceLockComplete"])
        self.assertFalse(got["verifyReady"])
        self.assertFalse(got["runnable"])
        self.assertFalse(got["siteActivation"])

    def test_lock_byte_change(self):
        with self.assertRaises(v.Hold):
            v.decode_lock(RAW + b" ")

    def test_duplicate_json_key(self):
        raw = b'{"schema":1,"schema":2}'
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, (len(raw), hashlib.sha256(raw).hexdigest()))

    def test_path_escape(self):
        raw, pin = modified(lambda d: d["roles"][0].update(source="../bad"))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_duplicate_role(self):
        raw, pin = modified(lambda d: d["roles"][1].update(role=d["roles"][0]["role"]))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_wrong_partition(self):
        raw, pin = modified(lambda d: d["roles"][0].update(kind="stock"))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_invalid_pin(self):
        raw, pin = modified(lambda d: d["roles"][0].update(sourcePin=[1,"bad"]))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_generated_git_claim(self):
        raw, pin = modified(lambda d: d["roles"][0].update(git="a"*40))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_missing_generator(self):
        raw, pin = modified(lambda d: d["roles"][0].update(generator={}))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_incomplete_cannot_claim_complete(self):
        raw, pin = modified(lambda d: d.update(sourceLockComplete=True))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_missing_prerequisite_not_silenced(self):
        raw, pin = modified(lambda d: d["missing"].pop())
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_no_false_guest(self):
        raw, pin = modified(lambda d: d["evidence"].update(guestExecuted=True))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_no_false_site(self):
        raw, pin = modified(lambda d: d["runtime"].update(siteActivation=True))
        with self.assertRaises(v.Hold):
            v.decode_lock(raw, pin)

    def test_verify_refused(self):
        self.assertEqual(v.main(["verify"]), 2)

if __name__ == "__main__":
    unittest.main()
