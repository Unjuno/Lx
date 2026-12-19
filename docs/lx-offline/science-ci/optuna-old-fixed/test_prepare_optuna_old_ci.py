"""Offline boundary checks: HTTP fixtures are in-memory and never open a socket."""
from hashlib import sha256
import base64
from importlib import util
from io import BytesIO
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

SCRIPT = Path(__file__).with_name("prepare_optuna_old_ci.py")
NAME = "optuna-4.3.0-py3-none-any.whl"
URL = "https://files.pythonhosted.org/packages/public/optuna-4.3.0-py3-none-any.whl"
BYTES = b"fixed wheel fixture"


def pin(raw=BYTES):
    return {"name": "optuna", "version": "4.3.0", "filename": NAME, "url": URL,
            "size": len(raw), "sha256": sha256(raw).hexdigest()}


class Wire:
    def __init__(self, data=BYTES, status=200, headers=None):
        self.status = status
        self.headers = ({"Content-Length": str(len(BYTES))} if headers is None else headers)
        self.data = BytesIO(data)
        self.calls = []
        self.closed = False

    def open(self, host, *, timeout):
        self.calls.append(("open", host))
        return self

    def request(self, method, target, *, headers):
        self.calls.append(("request", method, target, headers.get("Accept-Encoding")))

    def getresponse(self):
        return self

    def getheader(self, key):
        return self.headers.get(key)

    def read1(self, limit):
        self.calls.append(("body", limit))
        return self.data.read(limit)

    def close(self):
        self.closed = True


class GateTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "the required fixed-artifact verifier is not implemented")
        spec = util.spec_from_file_location("fixed_optuna_prepare", SCRIPT)
        self.mod = util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)

    def test_ci_only_mode_never_opens_a_connection_elsewhere(self):
        w = Wire()
        with self.assertRaises(self.mod.PreparationError):
            self.mod.download_wheels([pin()], environ={}, connect=w.open)
        self.assertEqual(w.calls, [])

    def test_one_get_delivers_exact_pinned_bytes_and_closes(self):
        w = Wire()
        self.assertEqual(self.mod.download_wheels([pin()], environ={"GITHUB_ACTIONS": "true"},
                                                  connect=w.open), {NAME: BYTES})
        self.assertEqual(w.calls[0], ("open", "files.pythonhosted.org"))
        self.assertEqual([x for x in w.calls if x[0] == "request"],
                         [("request", "GET", "/packages/public/" + NAME, "identity")])
        self.assertTrue(w.closed)

    def test_redirect_no_body_retry_or_destination_follow(self):
        w = Wire(status=302, headers={"Location": "https://example.invalid/another.whl"})
        with self.assertRaises(self.mod.PreparationError):
            self.mod.fetch_wheel(pin(), connect=w.open)
        self.assertEqual([x[0] for x in w.calls], ["open", "request"])
        self.assertTrue(w.closed)

    def test_known_origin_and_exact_size_before_body(self):
        w = Wire()
        with self.assertRaises(self.mod.PreparationError):
            self.mod.fetch_wheel({**pin(), "url": URL.replace("files.pythonhosted.org", "example.invalid")},
                                 connect=w.open)
        self.assertEqual(w.calls, [])
        for headers in ({"Content-Length": "23"}, {"Content-Length": str(len(BYTES)), "Content-Encoding": "gzip"}):
            w = Wire(headers=headers)
            with self.subTest(headers=headers), self.assertRaises(self.mod.PreparationError):
                self.mod.fetch_wheel(pin(), connect=w.open)
            self.assertEqual([x[0] for x in w.calls], ["open", "request"])

    def test_truncated_oversize_and_same_length_corrupt_bodies_fail(self):
        for data in (BYTES[:-1], BYTES+b"x", BYTES[:-1]+b"x"):
            w = Wire(data=data)
            with self.subTest(n=len(data)), self.assertRaises(self.mod.PreparationError):
                self.mod.fetch_wheel(pin(), connect=w.open)
            self.assertEqual(sum(x[0] == "request" for x in w.calls), 1)
            self.assertTrue(w.closed)

    def test_a_bad_transfer_stops_the_whole_batch(self):
        w = Wire(status=503)
        with self.assertRaises(self.mod.PreparationError):
            self.mod.download_wheels([pin(), dict(pin())], environ={"GITHUB_ACTIONS": "true"},connect=w.open)
        self.assertEqual([x[0] for x in w.calls], ["open", "request"])

    def test_ldir_requires_exact_members_sizes_and_final_boundary(self):
        parts = [{"path": "optuna/a.py", "bytes": 1}, {"path": "optuna/b.py", "bytes": 2}]
        def package(rows, body):
            m=json.dumps({"schema":"lx.directory/v1", "files":rows}, separators=(",",":")).encode()
            return b"LXDIR001" + len(m).to_bytes(4,"big") + m + body
        b=package(parts,b"abc")
        found=self.mod.inspect_directory(b, expected_entries=2)
        self.assertEqual(found["members"]["optuna/b.py"], sha256(b"bc").hexdigest())
        for bad in (b+b"x", b[:-1],package([parts[0],parts[0]],b"ab")):
            with self.subTest(size=len(bad)),self.assertRaises(self.mod.PreparationError):
                self.mod.inspect_directory(bad,expected_entries=2)

    def test_zip_admission_checks_exact_crc_and_expanded_size(self):
        memory=BytesIO()
        with ZipFile(memory,"w") as z:
            z.writestr("legacy.py",b"test-pinned\t")
        raw=memory.getvalue()
        r=self.mod.inspect_zip(raw)
        self.assertEqual((r["entries"],r["expanded_bytes"],r["members"]["legacy.py"]),
                         (1,12,sha256(b"test-pinned\t").hexdigest()))
        corrupted=raw.replace(b"test-pinned\t",b"test-pinned\n",1)
        self.assertNotEqual(corrupted,raw)
        with self.assertRaises(self.mod.PreparationError):
            self.mod.inspect_zip(corrupted)

    def test_packer_artifact_data_is_checked_against_an_independent_pin(self):
        raw=b"fixed"
        pinned=(5, "992a93455c71fedd36ac9bbc439952c041cf61445958472af479269b8d873513")
        record={"label":"project","bytes":5,"sha256":pinned[1],"base64":"Zml4ZWQ="}
        self.assertEqual(self.mod.decode_record(record,"project",pinned),raw)
        for bad in ({**record,"base64":base64.b64encode(b"other").decode()},
                    {**record,"base64":record["base64"]+"\n"},
                    {**record,"label":"directory"}):
            with self.subTest(record=bad),self.assertRaises(self.mod.PreparationError):
                self.mod.decode_record(bad,"project",pinned)


if __name__ == "__main__":
    unittest.main()
