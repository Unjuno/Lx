"""Network-free checks for the L1 small named I/O format; never sends jobs."""
import base64
import contextlib
import copy
import hashlib
import io
import json
import unittest

from l1_inline import BUILD, prepare
from verify_text_result import receipt as captured

REQUEST = "lx-test-only-0001"
EXAMPLE = """x=list(map(int,lx_input('signal').split(b',')))
w=list(map(int,lx_input('weights').split(b',')))
terms=[a*b for a,b in zip(x,w,strict=True)]
lx_emit('dot',str(sum(terms)).encode())
lx_emit('terms',','.join(map(str,terms)).encode())
"""
INPUTS = {"signal": b"1,2,3,4", "weights": b"2,1,0,1"}
OUTPUTS = {"dot": 16, "terms": 32}


def run_here(job):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(job.code, {})
    return buf.getvalue()


def records(job, stdout, stderr=""):
    raw = job.code.encode()
    ids = dict(site="L1", job_id="1"*32, attempt_id="2"*32)
    fingerprint = job.lookup()["expected_fingerprint"]
    ticket = dict(ids, state="succeeded", stop_observed=True, request_id=job.request_id,
                  request_fingerprint=fingerprint)
    manifest = dict(schema="l1.execution/v1", runtime="site-wasi-python", runtime_build=BUILD,
                    request_fingerprint=fingerprint, file_versions=[], source_bytes=len(raw),
                    source_sha256=hashlib.sha256(raw).hexdigest())
    return ticket, dict(captured(stdout, stderr), **ids, execution_manifest=manifest)


class TestInline(unittest.TestCase):
    def setUp(self):
        self.job = prepare(REQUEST, EXAMPLE, INPUTS, OUTPUTS)
        self.text = run_here(self.job)

    def test_fixed_example(self):
        self.assertEqual(self.job.arguments(), {"request_id": REQUEST, "code": self.job.code})
        self.assertEqual(hashlib.sha256(self.job.code.encode()).hexdigest(),
                         "505a089f0d8f5db6aa9ae436ff5eecde71031bfb315ee0ba2899208470e131cc")
        self.assertEqual(hashlib.sha256(self.text.encode()).hexdigest(),
                         "7d23fd29914900e398abedc635f6cc7f0e8ca5c3e5a0c312f72fdbede35f38af")
        self.assertEqual(self.job.lookup(), {"request_id": REQUEST,
            "expected_fingerprint": "5f39e313f5f290f4ad648ad8d5683e9f0f47f650d6a4cf3b5838ccc2ceb61dbd"})
        evidence = records(self.job, self.text)
        for _ in range(2):
            self.assertEqual(self.job.collect(*evidence), {"dot": b"8", "terms": b"2,2,0,4"})

    def test_bound_fingerprint_and_dispatcher_id(self):
        job = prepare("lx-" + "a"*64, EXAMPLE, INPUTS, OUTPUTS)
        ticket, result = records(job, self.text)
        result["execution_manifest"]["request_fingerprint"] = ticket["request_fingerprint"] = "b"*64
        with self.assertRaisesRegex(ValueError, "not a matching"):
            job.collect(ticket, result)
        with self.assertRaises(ValueError):
            prepare("z"*81, EXAMPLE, INPUTS, OUTPUTS)

    def test_binary_round_trip(self):
        data = bytes(range(256))
        inputs = {name: data for name in "abcd"}
        outputs = dict.fromkeys("abcd", 256)
        job = prepare(REQUEST, "for n in 'dcba': lx_emit(n, lx_input(n))", inputs, outputs)
        inputs.clear()
        outputs.clear()
        got = job.collect(*records(job, run_here(job)))
        self.assertEqual(list(got), list("abcd"))
        self.assertEqual(list(got.values()), [data]*4)

    def test_capture_and_identity(self):
        ticket, result = records(self.job, self.text)
        for where, key, value in [
            ("receipt", "request_id", "mismatched"), ("receipt", "site", "other"),
            ("receipt", "state", "running"), ("receipt", "stop_observed", False),
            ("result", "job_id", "4"*32), ("result", "attempt_id", None),
            ("result", "stop_observed", False), ("manifest", "runtime_build", "4"*64),
            ("manifest", "source_sha256", "5"*64), ("manifest", "file_versions", ["other"]),
            ("manifest", "request_fingerprint", "6"*64), ("manifest", "source_bytes", 0),
            ("payload", "stdout_truncated", True), ("payload", "exit_code", False),
            ("payload", "stdout_total_bytes", 200), ("payload", "stderr_truncated", None),
        ]:
            with self.subTest(where=where, key=key), self.assertRaises(ValueError):
                t, r = copy.deepcopy((ticket, result))
                target = {"receipt": t, "result": r, "manifest": r["execution_manifest"],
                          "payload": r["result"]}[where]
                target[key] = value
                self.job.collect(t, r)
        with self.assertRaises(ValueError):
            self.job.collect(*records(self.job, self.text, "warning"))

    def test_bad_output(self):
        tag, rows = json.loads(self.text)
        def encode(items):
            return json.dumps([tag, items], separators=(",", ":")) + "\n"
        bad = [self.text.strip(), "noise\n"+self.text, encode(rows[:1]),
               encode(rows[::-1]), encode(rows * 2), encode([rows[0], rows[0]])]
        for index, value in enumerate(("wrong", True, "5"*64, "OB==")):
            altered = copy.deepcopy(rows)
            altered[0][index] = value
            bad.append(encode(altered))
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.job.collect(*records(self.job, text))

    def test_boundaries(self):
        # Both input data and the wrapper count toward the 16384-byte budget.
        code = "lx_emit('x',b'x')\n#"
        room = 16384 - len(prepare(REQUEST, code, {}, {"x": 1}).code.encode())
        exact = prepare(REQUEST, code+"a"*room, {}, {"x": 1})
        self.assertEqual(len(exact.code.encode()), 16384)
        with self.assertRaises(ValueError):
            prepare(REQUEST, code+"a"*room+"字", {}, {"x": 1})
        for inputs, outputs in [({"bad name": b"x"}, {"x": 1}), ({"x": b"x"*15000}, {"x": 1}),
                                ({}, {"x": True}), ({}, {}), ({}, {"x": 3000}),
                                ({}, dict.fromkeys("abcde", 1))]:
            with self.assertRaises(ValueError):
                prepare(REQUEST, code, inputs, outputs)

    def test_guest_rejects_invalid_outputs_and_input_hash(self):
        for code in ("pass", "lx_emit('x',b'')", "lx_emit('y',b'x')",
                     "try: lx_emit('x',b'xx')\nexcept ValueError: lx_emit('x',b'x')",
                     "lx_emit('x',b'x')\ntry: lx_emit('x',b'x')\nexcept ValueError: pass"):
            with self.subTest(code=code), self.assertRaises(ValueError):
                run_here(prepare(REQUEST, code, {}, {"x": 1}))
        old = base64.b64encode(INPUTS["signal"]).decode("ascii")
        with self.assertRaisesRegex(ValueError, "input hash mismatch"):
            exec(self.job.code.replace(old, "eA=="), {})
