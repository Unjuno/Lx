import copy,json,runpy,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
D=runpy.run_path(str(ROOT/"project_tool.py"))
API=D["API"]
fixture=(ROOT/"example-workload.json").read_bytes()
original=json.loads(fixture)

class Contract(unittest.TestCase):
    def test_actual_example_and_reproducible_bundle(self):
        kind,jobs=API["read_request"](fixture)
        self.assertEqual((kind,[j["objective"] for j in jobs]),("fit",["binary","regression"]))
        self.assertEqual([len(j["train"]) for j in jobs],[256,273])
        self.assertEqual(sum(None in r for r in jobs[0]["predict"]),5)
        a=D["prepare"](fixture,"fixture-1","ab"*32)
        b=D["prepare"](fixture,"fixture-1","ab"*32)
        self.assertEqual(a,b)
        self.assertEqual(D["sha"](a[0]),a[2]["expected_sha256"])

    def test_schema_refusals(self):
        def change(path,value):
            x=copy.deepcopy(original);q=x
            for k in path[:-1]:q=q[k]
            q[path[-1]]=value
            return json.dumps(x,allow_nan=True).encode()
        for path,v in [
          (["jobs",0,"features"],["flipper_mm"]*4),
          (["jobs",0,"predict","columns"],["x","body_mass_g","delta15n","delta13c"]),
          (["jobs",0,"train","rows",0,4],None),
          (["jobs",0,"train","rows",0,4],True),
          (["jobs",0,"train","rows",0,4],0.5),
          (["jobs",1,"train","rows",0,0],None),
          (["jobs",0,"predict","rows",0,0],float("nan")),
          (["jobs",0,"predict","rows",0,0],float("inf")),
          (["jobs",0,"predict","rows",0,0],1e10),
          (["jobs",0,"options","depth"],4),
          (["jobs",0,"id"],"../x"),
          (["jobs",0,"predict","rows",0],[])]:
            with self.subTest(path=path,value=v),self.assertRaises(ValueError):
                API["read_request"](change(path,v))
        with self.assertRaises(ValueError): API["read_request"](fixture.replace(b'"action":"fit"',b'"action":"fit","action":"fit"',1))
        with self.assertRaises(ValueError): API["read_request"](b" "*32769)

    def test_outcome_binding_rejects_mismatched_or_unknown_terminal(self):
        b,profile,_,_=D["prepare"](fixture,"fixture-1","ab"*32)
        m=dict(schema="l1.execution/v1",runtime="site-wasi-python",runtime_build=profile["runtime_build"],
               request_fingerprint="ab"*32,project=dict(project_id=profile["project_id"],entry_module="lx_lightgbm_table",argv=[]),
               limits=dict(guest_linear_memory_bytes=100663296,fuel=650000000,stdout_bytes=4000,stderr_bytes=2000))
        accepted=dict(job_id="ab"*16,execution_manifest=m)
        for bad in ("stop","job","build","mount"):
            t=copy.deepcopy(accepted);t.update(attempt_id="one",state="succeeded",stop_observed=True)
            if bad=="stop":t["stop_observed"]=False
            if bad=="job":t["job_id"]="00"*16
            if bad=="build":t["execution_manifest"]["runtime_build"]="00"*32
            if bad=="mount":t["execution_manifest"]["project"]["dependency_id"]="00"*32
            with self.subTest(key=bad),self.assertRaises(ValueError):D["certify"](b,profile,accepted,t)

if __name__=="__main__":unittest.main()
