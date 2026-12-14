import json
from pathlib import Path
import shutil
import tempfile
import unittest
from library_catalog import ROOT, BUILD, build_catalog, lookup, read_evidence

class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=build_catalog()
    def test_catalog_matches_evidence(self):
        self.assertEqual(self.catalog,json.loads((ROOT/'library-catalog.json').read_text()))
        self.assertEqual(self.catalog['unique_passing_distributions'],62)
        self.assertEqual(sum(r['verdict']=='pass' for r in self.catalog['entries']),62)
        self.assertFalse(self.catalog['hosted_verified'])
    def test_same_library_different_routes(self):
        q=lookup(self.catalog,'textdistance','4.6.3')
        self.assertEqual({(r['route'],r['verdict']) for r in q['entries']},{('zip','fail'),('directory','pass')})
    def test_read_write_separated(self):
        q=lookup(self.catalog,'openpyxl','3.1.5','directory',BUILD)
        self.assertEqual({(r['operation'],r['verdict']) for r in q['entries']},{('XLSX write','fail'),('XLSX read-only','pass')})
        self.assertFalse(q['hosted_verified'])
    def test_unknown_build_version_or_route(self):
        self.assertEqual(lookup(self.catalog,'imageio',build='0'*64)['status'],'unverified_build')
        self.assertEqual(lookup(self.catalog,'imageio','9.9.9')['status'],'not_tested')
        self.assertEqual(lookup(self.catalog,'imageio',route='zip')['status'],'not_tested')
    def test_rejection_is_not_failure_or_execution(self):
        q=lookup(self.catalog,'tqdm')['entries']
        self.assertEqual(len(q),1);self.assertEqual(q[0]['verdict'],'preparation_rejected')
        self.assertIsNone(q[0]['runtime_build']);self.assertNotIn('observed_fuel',q[0])
    def test_wrong_runtime_evidence_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);name='verification-more-libraries.jsonl';rows=(ROOT/name).read_text().splitlines();env=json.loads(rows[0]);env['runtime_build']='0'*64;rows[0]=json.dumps(env)
            (root/name).write_text('\n'.join(rows)+'\n')
            with self.assertRaisesRegex(ValueError,'wrong evidence environment'):read_evidence(root,name)
    def test_dependency_role_not_whole_package(self):
        q=lookup(self.catalog,'mdurl')['entries']
        self.assertEqual(q[0]['role'],'dependency_import')
        self.assertEqual(lookup(self.catalog,'Unidecode')['entries'][0]['distribution'],'unidecode')

if __name__=='__main__':unittest.main()
