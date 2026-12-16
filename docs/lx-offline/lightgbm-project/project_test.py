import copy,json,runpy,tempfile,unittest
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
        b,profile,_,submit=D["prepare"](fixture,"fixture-1","ab"*32)
        m=dict(schema="l1.execution/v1",runtime="site-wasi-python",runtime_build=profile["runtime_build"],
               request_fingerprint="ab"*32,project=dict(project_id=profile["project_id"],entry_module="lx_lightgbm_table",argv=[]),
               limits=dict(guest_linear_memory_bytes=100663296,fuel=650000000,stdout_bytes=4000,stderr_bytes=2000))
        accepted=dict(job_id="ab"*16,execution_manifest=m,submitted_at=1000,state="queued")
        reserved=D["reservation"](profile,submit);bound=D["binding"](profile,reserved,accepted)
        self.assertEqual(bound["request_id"],"fixture-1")
        for bad in ("stop","job","build","mount","timestamps","lost"):
            t=copy.deepcopy(accepted);t.update(attempt_id="01"*16,state="succeeded",stop_observed=True,
                                               start_committed_at=1001,finished_at=1010)
            if bad=="stop":t["stop_observed"]=False
            if bad=="job":t["job_id"]="00"*16
            if bad=="build":t["execution_manifest"]["runtime_build"]="00"*32
            if bad=="mount":t["execution_manifest"]["project"]["dependency_id"]="00"*32
            if bad=="timestamps":t["finished_at"]=998
            if bad=="lost":t=dict(code="unknown_job")
            with self.subTest(key=bad),self.assertRaises((ValueError,KeyError)):D["certify"](b,profile,accepted,t,reserved,bound)
        impostor=copy.deepcopy(accepted);impostor.update(job_id="cd"*16,submitted_at=1300)
        with self.assertRaisesRegex(ValueError,"dispatch binding differs"):
            D["certify"](b,profile,impostor,impostor,reserved,bound)
        with self.assertRaisesRegex(ValueError,"dispatch binding differs"):
            D["certify"](b,profile,accepted,accepted,reserved,None)
        with self.assertRaises(ValueError):D["reservation"](profile,{**submit,"request_id":"other"})

    def test_model_substitution_and_schema_order(self):
        # Bounded header fixture for host validation only, not a loadable model.
        model=b"tree\nversion=v4\nnum_class=1\nnum_tree_per_iteration=1\nlabel_index=0\nmax_feature_idx=1\nobjective=binary sigmoid:1\nfixture"
        src=dict(fit_job_id="ac"*16,fit_project_id="ad"*32,fit_request_fingerprint="ae"*32,model_sha256=D["sha"](model))
        job=dict(id="sample",objective="binary",features=["feature1","feature2"],source=src)
        cert=dict(action="fit",runtime_build="aa"*32,jobs=[job])
        with tempfile.TemporaryDirectory() as td:
            path=Path(td); (path/"model_sample.txt").write_bytes(model)
            self.assertEqual(D["project_models"]([job],cert,path,"aa"*32),{"sample":model})
            swapped={**job,"features":["feature2","feature1"]}
            with self.assertRaisesRegex(ValueError,"schema or provenance changed"):D["project_models"]([swapped],cert,path,"aa"*32)
            forged={**job,"source":{**src,"fit_job_id":"ff"*16}}
            with self.assertRaisesRegex(ValueError,"schema or provenance changed"):D["project_models"]([forged],cert,path,"aa"*32)
            (path/"model_sample.txt").write_bytes(model+b" different")
            with self.assertRaisesRegex(ValueError,"model digest mismatch"):D["project_models"]([job],cert,path,"aa"*32)
            with self.assertRaises(ValueError):API["check_model"](model,"regression",2)
            with self.assertRaises(ValueError):API["check_model"](model,"binary",1)

if __name__=="__main__":unittest.main()
