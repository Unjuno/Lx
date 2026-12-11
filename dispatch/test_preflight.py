import asyncio
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fleet import Ledger, plan_jobs, registry
from test_dependency_dispatch import BUILD,D,E,LIVE

class PreflightTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=Path(tmp.name)/'state.sqlite'
        self.ledger=Ledger(self.db)
        self.addCleanup(self.ledger.conn.close)
        self.sites=registry({
            'L1':{'url':'https://l1.example.chatgpt.site/mcp','build':BUILD,'dependency_ids':[D,E]},
            'L7':{'url':'https://l7.example.chatgpt.site/mcp','build':BUILD,'dependency_ids':[D]},
            'L4':{'url':'https://l4.example.chatgpt.site/api/lx/jobs/v1','build':BUILD}})
        self.caps={n:LIVE for n in self.sites}
    def plan(self):
        with sqlite3.connect(self.db.as_uri()+'?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row
            return plan_jobs(db,self.sites,self.caps)
    def test_only_matching_sites_and_no_writes_or_source(self):
        self.ledger.enqueue([{'id':'one','code':'print("secret")','dependency_ids':[E]}])
        old=self.db.read_bytes()
        row=self.plan()[0]
        self.assertEqual(row['sites'],{'L1':'eligible','L7':'dependency_not_registered',
                                       'L4':'dependency_requires_mcp'})
        self.assertNotIn('secret',str(row))
        self.assertEqual(self.db.read_bytes(),old)
    def test_missing_credentials_dont_hide_another_site(self):
        self.ledger.enqueue([{'id':'one','code':'print(3)'}])
        self.caps={'L1':'missing_credentials','L7':LIVE,'L4':'capabilities_unavailable'}
        self.assertEqual(self.plan()[0]['sites']['L7'],'eligible')
        self.assertEqual(self.plan()[0]['sites']['L1'],'missing_credentials')
    def test_already_sent_centers_same_site_and_detects_build_change(self):
        self.ledger.enqueue([{'id':'one','code':'print(3)','dependency_ids':[D]}])
        self.ledger.claim('L7',self.sites['L7'],LIVE)
        old=self.db.read_bytes()
        self.assertEqual(self.plan()[0]['sites'],{'L1':'assigned_elsewhere','L7':'same_site_receipt',
                                                'L4':'assigned_elsewhere'})
        self.caps['L7']={**LIVE,'runtime_build':'c'*64}
        self.assertEqual(self.plan()[0]['sites']['L7'],'runtime_build_not_verified')
        self.assertEqual(self.db.read_bytes(),old)
