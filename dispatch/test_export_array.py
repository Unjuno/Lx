"""Test receipt validation and bounded, pickle-free numeric array export."""
import hashlib
import io
import json
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import export_array


def envelope(payload, shape, dtype):
    return {"schema":"lx-array-hex-v1","dtype":dtype,"shape":shape,
            "hex":payload.hex(),"sha256":hashlib.sha256(payload).hexdigest()}


class ArrayExport(unittest.TestCase):
    def test_binary_matches_numpy_loader(self):
        values=(1.25,-2.,-0.,0.125,8.,-7.5)
        raw=struct.pack("<6d",*values)
        out=export_array.array_npy(json.dumps(envelope(raw,[2,3],"<f8")).encode())
        self.assertEqual(out[:8],b"\x93NUMPY\x01\x00")
        size=struct.unpack("<H",out[8:10])[0]
        self.assertEqual((size+10)%64,0)
        self.assertEqual(out[10+size:],raw)
        try:
            import numpy as np
        except ImportError:
            return
        decoded=np.load(io.BytesIO(out),allow_pickle=False,max_header_size=256)
        self.assertEqual(decoded.shape,(2,3))
        self.assertEqual(decoded.dtype.str,"<f8")
        self.assertEqual(decoded.tobytes(),raw)
        self.assertTrue(np.signbit(decoded[0,2]))
        independent=io.BytesIO()
        np.save(independent,np.asarray(values,dtype='<f8').reshape((2,3)),allow_pickle=False)
        self.assertEqual(out,independent.getvalue())

    def test_raw_limit(self):
        raw=struct.pack("<450i",*range(450))
        ok=export_array.array_npy(json.dumps(envelope(raw,[450],"<i4")).encode())
        self.assertTrue(ok.endswith(raw))
        raw+=struct.pack("<i",450)
        with self.assertRaises(ValueError):
            export_array.array_npy(json.dumps(envelope(raw,[451],"<i4")).encode())

    def test_rejects_noncanonical_or_inconsistent_envelopes(self):
        valid=envelope(struct.pack("<f",1.0),[1],"<f4")
        for changes in ({"dtype":"|O"},{"shape":[True]},{"shape":[0]},{"shape":[2]},
                        {"shape":[1,1,1]},{"sha256":"0"*64},{"hex":"0011"},
                        {"hex":"00 00803f"},{"extra":1},{"dtype":[]},
                        {"shape":[450,450]}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                export_array.array_npy(json.dumps(valid|changes).encode())
        base=json.dumps(valid)
        for raw in ((base[:-1]+',"shape":[1]}').encode(),base[:-1].encode(),
                    base.encode()+b"\ntext",b"\xff",b"{}"+b" "*3999):
            with self.subTest(raw=raw[:30]), self.assertRaises(ValueError):
                export_array.array_npy(raw)

    def test_cli_reads_checked_ledger_and_rejects_truncated_output(self):
        with tempfile.TemporaryDirectory() as d:
            db_path=Path(d)/"private.sqlite"
            raw=struct.pack("<3i",-7,0,88)
            payload=json.dumps(envelope(raw,[3],"<i4"))+"\n"
            m={"source_sha256":"a"*64,"runtime_build":"b"*64,"request_fingerprint":"c"*64}
            out={"exit_code":0,"termination":None,"stdout":payload,"stderr":""}
            for channel in ("stdout","stderr"):
                n=len(out[channel].encode())
                out[channel+"_captured_bytes"]=n
                out[channel+"_total_bytes"]=n
                out[channel+"_truncated"]=False
            r=dict(job_id="remote-id",attempt_id="attempt-id",state="succeeded",stop_observed=True,execution_manifest=m,result=out)
            with sqlite3.connect(db_path) as db:
                db.execute("CREATE TABLE fleet_jobs (id,state,remote_id,attempt_id,build,code_sha,fingerprint,spec,result,result_sha)")
                def save():
                    receipt=json.dumps(r)
                    digest=hashlib.sha256(receipt.encode()).hexdigest()
                    db.execute("DELETE FROM fleet_jobs")
                    db.execute("INSERT INTO fleet_jobs VALUES(?,?,?,?,?,?,?,?,?,?)",
                               ("local","succeeded","remote-id","attempt-id","b"*64,"a"*64,"c"*64,"{}",receipt,digest))
                    db.commit()
                def run():
                    return subprocess.run([sys.executable,str(Path(__file__).with_name("export_array.py")),
                                           "--db",str(db_path),"local"],capture_output=True)
                save()
                before=db_path.read_bytes()
                got=run()
                self.assertEqual(got.returncode,0,got.stderr)
                self.assertTrue(got.stdout.endswith(raw))
                self.assertEqual(db_path.read_bytes(),before)
                out["stdout_truncated"]=True
                save()
                fail=run()
                self.assertEqual(fail.returncode,2)
                self.assertEqual(fail.stdout,b"")

if __name__=="__main__":
    unittest.main()
