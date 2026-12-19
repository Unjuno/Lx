import base64
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("lx_readback_audit", HERE / "check_saved_readback.py")
assert SPEC and SPEC.loader
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)

JOB, ATTEMPT = "1" * 32, "2" * 32
PROJECT, BUILD, FINGERPRINT, INPUT = (d * 64 for d in "3456")
REQUEST = "captured-original"
OUTPUT = b'{"input_sha256":"' + INPUT.encode() + b'","result":[1,3]}\n'
DIGEST = lambda value: sha256(value).hexdigest()


def capture(named=False, lost=False):
    output_name = "integral-result"
    expected = {
        "request_id": REQUEST, "request_fingerprint": FINGERPRINT, "project_id": PROJECT,
        "runtime_build": BUILD, "entry_module": "fixture", "input_sha256": INPUT,
        "output": {"kind": "named", "name": output_name} if named else {"kind": "stdout"},
    }
    output_meta = {"name": output_name, "bytes": len(OUTPUT), "sha256": DIGEST(OUTPUT),
                   "dataset_id": DIGEST(OUTPUT), "mime_type": "application/octet-stream"}
    manifest = {
        "runtime_build": BUILD, "request_fingerprint": FINGERPRINT, "result_retention": "archived",
        "project": {"project_id": PROJECT, "entry_module": "fixture", "argv": []},
        **({"outputs": [{"name": output_name, "max_bytes": 4096}]} if named else {}),
    }
    run = {"request_id": REQUEST, "project_id": PROJECT, "entry_module": "fixture", "argv": [],
           "inputs": {"retain_result": True}}
    term = {
        "job_id": JOB, "attempt_id": ATTEMPT, "state": "succeeded", "stop_observed": True,
        "execution_manifest": manifest,
        "result": {"exit_code": 0, "stdout": "" if named else OUTPUT.decode(),
                   "stderr": "", "stdout_truncated": False, "stderr_truncated": False,
                   **({"binary_outputs": [output_meta]} if named else {})},
    }
    events = []

    def event(method, arguments, response):
        events.append({"call_id": f"trace-{len(events)}", "method": method, "arguments": arguments,
                       "response": deepcopy(response)})

    event("runner_project_run", run, None if lost else {
        "job_id": JOB, "state": "queued", "execution_manifest": manifest,
    })
    if lost:
        event("runner_request_receipt", {"request_id": REQUEST, "expected_fingerprint": FINGERPRINT}, {
            "job_id": JOB, "attempt_id": ATTEMPT, "request_id": REQUEST,
            "request_fingerprint": FINGERPRINT, "state": "succeeded", "stop_observed": True,
            "dispatch": "not_requested",
        })
    for _ in range(2):
        event("runner_result", {"job_id": JOB}, term)
        if named:
            event("runner_output_read", {"job_id": JOB, "name": output_name, "offset": 0, "length": len(OUTPUT)}, {
                **output_meta, "job_id": JOB, "attempt_id": ATTEMPT, "offset": 0, "length": len(OUTPUT),
                "chunk_sha256": DIGEST(OUTPUT), "base64": base64.b64encode(OUTPUT).decode("ascii"),
            })
    return {"schema": "lx.saved-readback-capture/v1", "expected": expected, "calls": events}


class Readback(unittest.TestCase):
    def test_two_stdout_reads(self):
        report = audit.check_capture(capture())
        self.assertEqual(report["output_sha256"], DIGEST(OUTPUT))
        self.assertEqual(report["output_bytes"], len(OUTPUT))
        self.assertEqual(report["job_id"], JOB)
        self.assertEqual(report["attempt_id"], ATTEMPT)
        self.assertEqual(report["observed_submit_calls"], 1)
        self.assertFalse(report["provenance_attested"])
        self.assertFalse(report["archive_source_attested"])

    def test_ack_loss_receipt_and_two_named_reads(self):
        report = audit.check_capture(capture(named=True, lost=True))
        self.assertEqual(report["output_sha256"], DIGEST(OUTPUT))
        self.assertEqual(report["observed_result_calls"], 2)
        self.assertEqual(report["observed_range_calls"], 2)
        self.assertTrue(report["acceptance_recovered_from_receipt"])

    def rejects(self, mutate, reason, *, named=False, lost=False):
        obj = capture(named, lost)
        mutate(obj)
        with self.assertRaisesRegex(audit.Rejected, reason):
            audit.check_capture(obj)

    def test_resend_or_manual_continue_is_not_allowed(self):
        self.rejects(lambda t: t["calls"].append({**t["calls"][0], "call_id": "extra"}), "one submission")
        self.rejects(lambda t: t["calls"][-1].update(method="runner_continue"), "unexpected tool")

    def test_duplicate_read_id_and_missing_second_reply(self):
        self.rejects(lambda t: t["calls"][2].update(call_id=t["calls"][1]["call_id"]), "distinct call")
        self.rejects(lambda t: t["calls"].pop(), "two result")

    def test_other_job_or_attempt_not_allowed(self):
        self.rejects(lambda t: t["calls"][-1]["response"].update(job_id="a" * 32), "job")
        self.rejects(lambda t: t["calls"][-1]["response"].update(attempt_id="a" * 32), "attempt")

    def test_wrong_identity_or_incomplete_terminal(self):
        self.rejects(lambda t: t["calls"][-1]["response"]["execution_manifest"].update(runtime_build="b"*64), "manifest")
        self.rejects(lambda t: t["calls"][-1]["response"]["execution_manifest"].update(request_fingerprint="b"*64), "manifest")
        self.rejects(lambda t: t["calls"][-1]["response"].update(stop_observed=False), "stopped")
        self.rejects(lambda t: t["calls"][-1]["response"]["result"].update(stdout_truncated=True), "stdout")

    def test_stdout_bytes_not_normalized(self):
        self.rejects(lambda t: t["calls"][-1]["response"]["result"].update(stdout=OUTPUT.decode().rstrip()), "identical")

    def test_unreadable_or_wrong_receipt(self):
        self.rejects(lambda t: t["calls"].pop(1), "original receipt", lost=True)
        self.rejects(lambda t: t["calls"][1]["response"].update(request_fingerprint="f" * 64), "receipt", lost=True)

    def test_invalid_range_markers(self):
        self.rejects(lambda t: t["calls"][-1]["response"].update(chunk_sha256="b" * 64), "range", named=True)
        self.rejects(lambda t: t["calls"][-1]["response"].update(attempt_id="c" * 32), "range", named=True)
        self.rejects(lambda t: t["calls"][-1]["arguments"].update(offset=1), "range", named=True)

    def test_input_hash_mismatch(self):
        self.rejects(lambda t: t["expected"].update(input_sha256="f" * 64), "input digest")

    def test_duplicate_json_keys_not_hidden(self):
        with self.assertRaises(audit.Rejected):
            audit.load_json(b'{"schema":"first","schema":"second"}')


if __name__ == "__main__":
    unittest.main()
