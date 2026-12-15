"""Independent stdlib oracle: no pandas, NumPy, xarray or host fallback."""
import json
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent

def oracle(fixture):
    labels=sorted(set(fixture["cohort"]))
    reduction=[[sum(row[j] for tag,row in zip(fixture["cohort"],fixture["values"],strict=True) if tag==label)
                for j in range(len(fixture["feature"]))] for label in labels]
    reverse=[[reduction[labels.index(k)][fixture["feature"].index(v)]
              for v in ("cost","gain")] for k in ("beta","alpha")]
    return labels,reduction,reverse

class IndependentGroupedOracle(unittest.TestCase):
    def test_complete_labeled_result(self):
        raw=json.loads((HERE/"labeled-input.json").read_text())
        got=json.loads((HERE/"expected-stdout.json").read_text())
        labels, group, selection=oracle(raw)
        self.assertEqual(got["cohort"],labels)
        self.assertEqual(got["group_sum"],group)
        self.assertEqual(got["reordered"],selection)
        self.assertEqual(got["dims"],["cohort","feature"])
        self.assertEqual(got["feature"],raw["feature"])
        self.assertEqual(got["sample_original"],raw["sample"])
        self.assertEqual(got["selected_beta_cost"],18)
        self.assertEqual(got["name"],"reading")
        self.assertEqual(got["units"],"score")
        self.assertTrue(all(type(x) is int for row in got["group_sum"] for x in row))

if __name__=="__main__":
    unittest.main()
