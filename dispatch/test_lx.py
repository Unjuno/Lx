import asyncio
import tempfile
import unittest
from pathlib import Path
from lx import Queue, admission

CAP = {
    'site': 'L1', 'automatic_external_execution': False,
    'default': {'tool': 'runner_submit_site_wasi', 'packages': {
        'numpy': {'status': 'bundled'}, 'torch': {'status': 'not_bundled'},
        'sklearn': {'status': 'bundled_subset', 'modules': ['tree.DecisionTreeClassifier']}}},
    'implemented_limits': {'active_jobs': 1, 'python_source_bytes': 16,
                           'wasm_guest_linear_memory_bytes': 96 << 20},
}

def job(id, **kw):
    return {'id': id, 'code': 'print(1)', **kw}

class TestQueue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'q'
        self.q = Queue(self.path)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.q.db.close)

    def step(self, reply, expect=None, queue=None):
        calls = []
        async def call(name, args):
            calls.append((name, args))
            if isinstance(reply, Exception):
                raise reply
            return reply
        outcome = asyncio.run((queue or self.q).tick(call, CAP))
        self.assertEqual([name for name, _ in calls], [expect] if expect else [])
        return outcome

    def test_batch_single_slot_and_hold(self):
        self.q.enqueue([job('a'), job('gpu', device='gpu'), job('b'), job('torch', packages=['torch'])])
        for local, remote in [('a', '1'), ('b', '2')]:
            self.assertEqual(self.step({'site':'L1','job_id':remote}, 'runner_submit_site_wasi'), 'submitted')
            self.assertEqual(self.step({'site':'L1','job_id':remote,'state':'succeeded'},
                                       'runner_result'), 'awaiting_stop')
            self.assertEqual(self.step({'site':'L1','job_id':remote,'state':'succeeded',
                                        'stop_observed':True}, 'runner_result'), 'collected')
        self.assertEqual(self.step({}), 'idle')
        self.assertEqual([j['state'] for j in self.q.snapshot()], ['succeeded','held','succeeded','held'])

    def test_timeout_then_restart_never_resubmits(self):
        self.q.enqueue([job('a'), job('b')])
        with self.assertRaises(TimeoutError):
            self.step(TimeoutError(), 'runner_submit_site_wasi')
        resumed = Queue(self.path)
        self.addCleanup(resumed.db.close)
        self.assertEqual(self.step({}, queue=resumed), 'awaiting_submission_receipt')
        self.assertEqual([j['state'] for j in resumed.snapshot()], ['sending', 'queued'])

    def test_busy_can_be_retried(self):
        self.q.enqueue([job('a')])
        self.assertEqual(self.step({'code':'busy'}, 'runner_submit_site_wasi'), 'awaiting_capacity')
        self.assertEqual(self.q.snapshot()[0]['state'], 'queued')
        self.assertEqual(self.step({'site':'L1','job_id':'1'}, 'runner_submit_site_wasi'), 'submitted')

    def test_dedupe_and_atomic_batch(self):
        self.q.enqueue([job('a')])
        self.q.enqueue([job('a')])
        with self.assertRaises(ValueError):
            self.q.enqueue([job('b'), job('a', code='print(2)')])
        self.assertEqual([j['id'] for j in self.q.snapshot()], ['a'])

    def test_admission(self):
        self.assertIsNone(admission(job('a', packages=['numpy','sklearn:tree.DecisionTreeClassifier']), CAP))
        self.assertTrue(admission(job('a', packages=['sklearn']), CAP))
        self.assertTrue(admission(job('a', input_bytes=1), CAP))
        self.assertTrue(admission(job('a', memory_bytes=97<<20), CAP))
        self.assertTrue(admission(job('a', code='あ'*6), CAP))
        self.assertTrue(admission(job('a'), {**CAP, 'site':'L2'}))

    def test_attempt_must_match(self):
        self.q.enqueue([job('a')])
        self.step({'site':'L1','job_id':'1','attempt_id':'x'}, 'runner_submit_site_wasi')
        self.assertEqual(self.step({'site':'L1','job_id':'1','attempt_id':'y',
                                    'state':'succeeded','stop_observed':True}, 'runner_result'),
                         'awaiting_matching_result')
        self.assertEqual(self.q.snapshot()[0]['state'], 'active')

if __name__ == '__main__':
    unittest.main()
