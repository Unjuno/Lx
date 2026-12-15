"""Independent checks for finite streaming records and the exact source ZIP."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile
import unittest

import build_toolz_zip as bundle
import wasi_toolz_streaming as case


class StreamingTests(unittest.TestCase):
    def test_chunk_tail_and_groups_match_independent_expected_totals(self):
        self.assertEqual(case.summarize(case.SAMPLE), {
            "batch_sizes":[3,3,2],
            "groups":{"a":[3,11,100,20],"b":[3,7,31,12],"c":[2,10,41,5]},
            "order":["a","|","b","|","c"],"rows":8,"duration_s":28,"energy_ws":172,
        })

    def test_empty_singleton_and_exact_batch_boundary(self):
        h = case.HEADER_TEXT
        self.assertEqual(case.summarize(h), {
            "batch_sizes":[],"groups":{},"order":[],"rows":0,"duration_s":0,"energy_ws":0,
        })
        single = case.summarize(h+"a,0,1\n")
        self.assertEqual(single["groups"], {"a":[1,1,0,0]})
        self.assertEqual(single["order"], ["a"])
        exact = case.summarize(h+"a,1,1\n"*3)
        self.assertEqual(exact["batch_sizes"], [3])
        full_groups = case.summarize(h+"".join(f"g{i},1,1\n" for i in reversed(range(8))))
        self.assertEqual(list(full_groups["groups"]), [f"g{i}" for i in range(8)])
        self.assertEqual(full_groups["energy_ws"], 8)
        limit = case.summarize(h+"a,100000,3600\n"*64)
        self.assertEqual(limit["groups"], {"a":[64,230400,23040000000,100000]})
        self.assertEqual(limit["batch_sizes"], [3]*21+[1])

    def test_incomplete_overlimit_negative_and_invalid_inputs_are_refused(self):
        h = case.HEADER_TEXT
        bad = [
            "", "watts,device,duration_s\na,0,1\n", h+"a,1\n",h+"a,1,2,3\n",
            h+"a,-1,2\n",h+"a,1.5,2\n",h+"a,100001,2\n",h+"a,1,0\n",
            h+"a,1,3601\n",h+"é,1,2\n",h+'a,"1,2\n',h+"\n",
            h+"a,1,2\n"*65,h+"".join(f"g{i},0,1\n" for i in range(9)), h+" "*4096,
        ]
        for raw in bad:
            with self.subTest(raw=raw[:90]), self.assertRaises(ValueError):
                case.summarize(raw)

    def test_bundle_is_stable_includes_license_and_rejects_changed_sources(self):
        root = Path(os.environ["LX_TOOLZ_PINNED_SOURCE"])
        a = bundle.build(root)
        self.assertEqual(a, bundle.build(root))
        self.assertEqual(len(a), 108164)
        self.assertEqual(sha256(a).hexdigest(), bundle.BUNDLE_SHA)
        with ZipFile(BytesIO(a)) as z:
            names = z.namelist()
            self.assertEqual(names, sorted(names))
            self.assertEqual(len(names),15)
            self.assertTrue(all(i.compress_type==ZIP_STORED for i in z.infolist()))
            self.assertIn(b"Copyright (c) 2013 Matthew Rocklin", z.read("toolz/LICENSE.txt"))
            self.assertFalse(any("dist-info" in n or "/tests/" in n for n in names))
        with TemporaryDirectory() as t:
            p = Path(t)/"changed"
            shutil.copytree(root,p)
            q = p/"toolz"/"itertoolz.py"
            q.write_bytes(q.read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError,"immutable source mismatch"):
                bundle.build(p)


if __name__ == "__main__":
    unittest.main()
