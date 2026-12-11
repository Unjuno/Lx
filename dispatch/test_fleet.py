import asyncio
import hashlib
import tempfile
import unittest
from pathlib import Path

from fleet import Ledger, registry
from test_lx import CAP

BU = "b" * 64
F = "a" * 64
SITES = registry({n: {"url": f"https://{n.lower()}.test.chatgpt.site/api/lx/jobs/v1", "build": BU} for n in ("L4", "L5")})
CAP = {**CAP, "runtime_build": BU}
CODE = "print(25)"
DIGEST = hashlib.sha256(CODE.encode()).hexdigest()
MANIFEST = {"source_sha256": DIGEST, "request_fingerprint": F, "runtime_build": BU}


class FleetTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "jobs.sqlite"
        self.q = Ledger(self.path)
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(self.q.conn.close)

    def enqueue(self, *ids):
        self.q.enqueue([{"id": n, "code": CODE} for n in ids])

    def step(self, n, reply, expected):
        calls = []
        async def call(tool, args):
            if tool == "runner_capabilities":
                return CAP
            calls.append((tool, args))
            if isinstance(reply, Exception):
                raise reply
            return reply
        v = asyncio.run(self.q.step(n, SITES[n], call))
        self.assertEqual([k for k, p in calls], [expected] if expected else [])
        return v, calls

    def test_separate_endpoints_and_result_integrity(self):
        self.enqueue("a", "b")
        for n, remote in (("L4", "x"), ("L5", "y")):
            a, _ = self.step(n, {"site": "L1", "job_id": remote, "execution_manifest": MANIFEST}, "runner_submit_site_wasi")
            self.assertEqual(a, "accepted")
        for n, remote in (("L4", "x"), ("L5", "y")):
            a, _ = self.step(n, {"site": "L1", "job_id": remote, "attempt_id": "z", "state": "succeeded",
                                 "stop_observed": True, "execution_manifest": MANIFEST}, "runner_result")
            self.assertEqual(a, "collected")
        self.assertEqual([r["worker"] for r in self.q.status()], ["L4", "L5"])
        self.assertTrue(all(len(r["result_sha"]) == 64 for r in self.q.status()))

    def test_lost_ack_is_sticky_and_never_resubmitted(self):
        self.enqueue("a")
        outcome, actions = self.step("L4", TimeoutError(), "runner_submit_site_wasi")
        self.assertEqual(outcome, "waiting_without_reroute")
        req = actions[0][1]["request_id"]
        self.assertEqual(self.step("L5", {}, None)[0], "no_eligible_job")
        self.assertEqual(self.step("L4", {"code": "receipt_not_found", "safe_to_retry": False}, "runner_request_receipt")[0], "held_for_receipt")
        self.assertEqual(self.step("L4", {"request_id": req, "request_fingerprint": F, "job_id": "x"},
                                   "runner_request_receipt")[0], "accepted")
        self.assertEqual(self.q.status()[0]["worker"], "L4")

    def test_build_change_blocks_after_assignment(self):
        self.enqueue("a")
        self.step("L4", TimeoutError(), "runner_submit_site_wasi")
        self.assertEqual(self.q.claim("L4", {**SITES["L4"],"url":"https://l4.other.chatgpt.site/mcp"}, CAP)[1],
                         "assigned_endpoint_or_build_changed")

    def test_manifest_mismatch_does_not_release_slot(self):
        self.enqueue("a")
        self.step("L4", {"job_id": "x", "execution_manifest": MANIFEST}, "runner_submit_site_wasi")
        out, _ = self.step("L4", {"job_id":"x","stop_observed":True, "state":"succeeded",
                                  "execution_manifest":{**MANIFEST,"source_sha256":"c"*64}}, "runner_result")
        self.assertEqual(out, "held_for_result")
        self.assertEqual(self.q.status()[0]["state"], "active")

    def test_busy_never_switches_worker(self):
        self.enqueue("a")
        self.step("L4", {"code": "busy"}, "runner_submit_site_wasi")
        self.assertEqual(self.step("L5", {}, None)[0],"no_eligible_job")
        self.assertEqual(self.step("L4", {"job_id": "x", "execution_manifest": MANIFEST},
                                   "runner_submit_site_wasi")[0], "accepted")

    def test_off_scope_hosts_rejected(self):
        for url in ("https://l5.test.chatgpt.site/mcp", "https://l4.test.chatgpt.site.example.com/mcp",
                    "https://l4.test.chatgpt.site:8443/mcp", "https://l4.test.chatgpt.site/mcp?bad=yes"):
            with self.assertRaises(ValueError):
                registry({"L4": {"url": url, "build": BU}})


if __name__ == "__main__":
    unittest.main()
