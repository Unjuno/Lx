"""Independent stdlib reference plus actual Pandas 2.2.3 host tests."""
import copy
import json
from pathlib import Path
import unittest

import pandas as pd

from pandas_labeled_table import table_workflow

HERE=Path(__file__).resolve().parent


def fixture():
    return json.loads((HERE/"table-input.json").read_text())


def oracle(raw):
    left,right=raw["records"],raw["lookup"]
    lookup=dict(zip(right["station"],right["region"],strict=True))
    tuples=[]
    groups={}
    for run,station,reading in zip(left["run"],left["station"],left["reading"],strict=True):
        region=lookup.get(station)
        tuples.append([run,station,reading,region,"both" if station in lookup else "left_only"])
        groups.setdefault(region,[]).append(reading)
    order=sorted(k for k in groups if k is not None)+([None] if None in groups else [])
    reduced=[]
    for name in order:
        row=groups[name]
        known=[x for x in row if x is not None]
        reduced.append([name,len(row),len(known),sum(known) if known else None])
    return tuples,reduced


class LabeledTable(unittest.TestCase):
    def test_actual_legacy_host_and_independent_reference(self):
        self.assertEqual(pd.__version__,"2.2.3")
        result=table_workflow(fixture())
        join, grouped=oracle(fixture())
        self.assertEqual(result["join"],join)
        self.assertEqual(result["grouped"]["rows"],grouped)
        self.assertEqual(result["grouped"]["index_name"],"region")
        self.assertEqual(result["grouped"]["index_dtype"],"string[python]")
        self.assertEqual(result["join_dtypes"],[
            ["run","int64"],["station","string[python]"],["reading","Int64"],
            ["region","string[python]"],["_merge","category"],
        ])
        self.assertEqual(result["grouped"]["dtypes"],[["rows","Int64"],["observed","Int64"],["sum","Int64"]])

    def test_duplicate_lookup_cannot_multiply_input_rows(self):
        raw=fixture()
        raw["lookup"]["station"].append("s1")
        raw["lookup"]["region"].append("west-duplicate")
        with self.assertRaises(pd.errors.MergeError):
            table_workflow(raw)

    def test_null_lookup_key_rejected_explicitly(self):
        raw=fixture()
        raw["lookup"]["station"][0]=None
        with self.assertRaisesRegex(ValueError,"^lookup station must be nonmissing$"):
            table_workflow(raw)

    def test_reordered_roles_and_nonmissing_zero(self):
        raw=fixture()
        raw["records"]["reading"][4]=0
        raw["records"]["run"][0],raw["records"]["run"][-1]=131,101
        result=table_workflow(raw)
        join,grouped=oracle(raw)
        self.assertEqual(result["join"],join)
        self.assertEqual(result["grouped"]["rows"],grouped)
        self.assertIn(["west",1,1,0],grouped)


if __name__=="__main__":
    unittest.main()
