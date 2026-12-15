#!/usr/bin/env python3
"""Test exact saved synthetic input admission, with no runtime imports or guest calls."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
import os
import sys

import admit_handoff as g

H=Path(__file__).resolve().parent
D=H.parent
P=H.parents[2]/"scipy-interp"/"compact-linear-acceptance"
manifest=(H/"handoff-manifest.json").read_bytes()
payload=(D/"handoff.bin").read_bytes()
source_receipt=(P/"guest-terminal.json").read_bytes()
stats={"bad_proofs_refused":0,"mock downstream admissions":0,"concurrent_contenders":0,"real_guest_starts":0}

def mutant(blob,path,value):
    item=json.loads(blob)
    base=item
    for x in path[:-1]:
        base=base[x]
    base[path[-1]]=value
    return g.canonical(item)

class Handoff(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="lx-handoff-test-",dir=H)
        self.root=Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def gate(self,m=manifest,d=payload,p=source_receipt):
        return g.verify_and_reserve(m,d,p,self.root)

    def bad(self,cause,m=manifest,d=payload,p=source_receipt):
        with self.assertRaisesRegex(g.Reject,"^"+cause+"$"):
            self.gate(m,d,p)
        self.assertEqual(list(self.root.iterdir()),[])
        stats["bad_proofs_refused"]+=1

    def test_exact_producer_once(self):
        first=self.gate()
        if first==g.ADMITTED:
            stats["mock downstream admissions"]+=1
        self.assertEqual(first,g.ADMITTED)
        f,=self.root.iterdir()
        self.assertEqual(f.name,g.ticket_id(manifest)+".json")
        self.assertEqual(f.stat().st_mode&0o777,0o600)
        self.assertEqual(json.loads(f.read_bytes())["payload_sha256"],g.DATA_SHA)
        self.assertEqual(self.gate(),g.SPENT)
        self.assertEqual(self.gate(),g.SPENT)

    def test_changed_payload_rejected_before_reserve(self):
        for key,cause in (
            (payload.replace(b"-7.0",b"-8.0",1),"payload_digest"),
            (payload+b" ","payload_byte_length"),
            (payload.replace(b'"shape":[2,9]',b'"shape":[2,8]',1),"payload_declared_shape"),
            (mutant(payload,["shape"],[2.0,9]),"payload_declared_shape"),
            (mutant(payload,["values",0],[1.0]*8),"payload_values_shape"),
            (mutant(payload,["fills",1],[1.0]*3),"payload_fills_shape"),
            (mutant(payload,["values",0,0],1),"payload_values_float64"),
            (payload.replace(b'"values":[[1.0',b'"values":[[1e400',1),"payload_values_float64"),
            (payload.replace(b'"dtype":"float64"',b'"dtype":"float32"',1),"payload_metadata"),
            (payload.replace(b'"version":"1.18.1"',b'"version":"1.18.2"',1),"payload_metadata"),
            (payload.replace(b'"boundary_rejects":2',b'"boundary_rejects":1',1),"payload_metadata"),
            (payload.replace(b'"dtype":"float64"',b'"dtype":"float64","dtype":"float32"',1),"duplicate_json_member"),
            (b"\xff"+payload,"invalid_json"),
            (payload.replace(b'"values":[[1.0',b'"values":[[NaN',1),"nonfinite_json"),
            (b" "*4097,"bounded_json"),
        ):
            with self.subTest(cause=cause):
                self.bad(cause,d=key)

    def test_forged_manifest_and_receipt_rejected_before_reserve(self):
        for edited,cause in (
            (mutant(manifest,["payload","shape"],[2,8]),"manifest_payload"),
            (mutant(manifest,["payload","query",8],11.0),"manifest_payload"),
            (mutant(manifest,["payload","axis"],0),"manifest_payload"),
            (mutant(manifest,["consumer","wasm_sha256"],"0"*64),"manifest_consumer"),
            (mutant(manifest,["consumer","fuel_cap"],650000001),"manifest_consumer"),
            (mutant(manifest,["consumer","policy_sha256"],"0"*64),"manifest_consumer"),
            (mutant(manifest,["producer","terminal_receipt_sha256"],"0"*64),"manifest_producer"),
            (mutant(manifest,["mount","read_only"],False),"manifest_mount"),
            (mutant(manifest,["mount","path"],"/work/not-this.bin"),"manifest_mount"),
            (manifest+b" ","manifest_not_exact_canonical_bytes"),
        ):
            with self.subTest(cause=cause):
                self.bad(cause,m=edited)
        self.bad("producer_receipt_digest",p=source_receipt+b" ")

    def test_concurrent_exact_admission_exclusive(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes=list(pool.map(lambda _:self.gate(),range(24)))
        stats["concurrent_contenders"]+=len(outcomes)
        self.assertEqual(outcomes.count(g.ADMITTED),1)
        self.assertEqual(outcomes.count(g.SPENT),23)
        self.assertEqual(len(list(self.root.iterdir())),1)

    def test_uncertain_fsync_is_held_never_retried(self):
        with patch.object(g.os,"fsync",side_effect=OSError("controlled fsync uncertainty")):
            self.assertEqual(self.gate(),g.UNCERTAIN)
        self.assertEqual(self.gate(),g.SPENT)
        self.assertEqual(len(list(self.root.iterdir())),1)

    def test_partial_or_symlink_ticket_is_not_repaired(self):
        dest=self.root/(g.ticket_id(manifest)+".json")
        dest.write_bytes(b"")
        self.assertEqual(self.gate(),g.SPENT)
        self.assertEqual(dest.read_bytes(),b"")
        dest.unlink()
        dest.symlink_to(self.root/"never_opened")
        self.assertEqual(self.gate(),g.SPENT)
        self.assertFalse((self.root/"never_opened").exists())

    def test_non_private_directory_holds_without_ticket(self):
        os.chmod(self.root,0o755)
        self.assertEqual(self.gate(),g.UNCERTAIN)
        self.assertEqual(list(self.root.iterdir()),[])

if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Handoff)
    verdict=unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps(dict(stats,passed=verdict.wasSuccessful(),tests=verdict.testsRun),sort_keys=True))
    if not verdict.wasSuccessful():
        sys.exit(1)

