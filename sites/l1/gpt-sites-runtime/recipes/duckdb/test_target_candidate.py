import hashlib, tempfile, pathlib, unittest, json
import target_candidate as c
class CandidateTests(unittest.TestCase):
    def test_exact_actual_lock(self):
        l=c.load_lock();self.assertEqual(len(l["roles"]),5)
        self.assertEqual(len(l["cpython"]["files"]),264)
        self.assertEqual(len(l["pybind11"]["files"]),37)
        self.assertTrue(l["evidence"]["correctedSchedulerCompileOnly"])
        self.assertFalse(l["evidence"]["guest"])
    def test_binding_plan_exact_prior_scope(self):
        l=c.load_lock();r=c.plan_bindings(l)
        self.assertEqual(r["roles"],["src/pyconnection.cpp","src/pyrelation.cpp","src/pyresult.cpp","src/pyrelation/initialize.cpp"])
        self.assertEqual(len(r["priorMeasuredReferences"]),8)
        self.assertEqual(len(r["includeDirectories"]),47)
        self.assertFalse(r["native"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"])
        self.assertNotIn("schedulerVariant",r)
        self.assertEqual(l["bindingEvidence"]["actualStrongCallableMatches"],8)
    def test_binding_roster_stock_disjoint(self):
        l=c.load_lock();self.assertEqual(len(l["bindingRoles"]),4)
        self.assertFalse(set(x["path"] for x in l["roles"])&set(x["path"] for x in l["bindingRoles"]))
        self.assertTrue(all(len(x["git"])==40 and len(x["pin"][1])==64 for x in l["bindingRoles"]))
        self.assertEqual(len(c.plan(l)["roles"]),5)
    def test_binding_residual_plan(self):
        l=c.load_lock();r=c.plan_binding_residuals(l)
        self.assertEqual(r["roles"],["src/common/exceptions.cpp","src/pyconnection/type_creation.cpp","src/python_import_cache.cpp","src/python_replacement_scan.cpp","src/numpy/numpy_result_conversion.cpp"])
        self.assertEqual(len(r["priorMeasuredCodeFunctionIndexReferences"]),17)
        self.assertEqual(len({x["symbol"] for x in r["priorMeasuredCodeFunctionIndexReferences"]}),14)
        self.assertEqual(len(r["includeDirectories"]),47)
        self.assertFalse(r["native"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"])
        self.assertNotIn("schedulerVariant",r)
        self.assertFalse(set(r["roles"])&set(c.plan_bindings(l)["roles"]))
    def test_binding_secondary_plan(self):
        l=c.load_lock();r=c.plan_binding_secondary(l)
        self.assertEqual(r["roles"],["src/importer.cpp","src/typing/pytype.cpp","src/dataframe.cpp","src/pandas/scan.cpp","src/python_dependency.cpp","src/numpy/array_wrapper.cpp"])
        self.assertEqual(len(r["priorMeasuredCodeFunctionIndexReferences"]),14)
        self.assertEqual(len({x["symbol"] for x in r["priorMeasuredCodeFunctionIndexReferences"]}),14)
        self.assertEqual(len(r["includeDirectories"]),47)
        self.assertFalse(r["native"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"])
        self.assertNotIn("schedulerVariant",r)
        self.assertFalse(set(r["roles"])&set(c.plan_binding_residuals(l)["roles"]))
    def test_engine_unity_plan(self):
        l=c.load_lock();r=c.plan_engine_unity(l)
        self.assertEqual(len(r["roles"]),6);self.assertEqual(len(r["priorMeasuredCodeFunctionIndexReferences"]),60)
        self.assertEqual(len({x["symbol"] for x in r["priorMeasuredCodeFunctionIndexReferences"]}),34)
        self.assertTrue(r["preprocessBeforeCorrectedRole"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"])
    def test_era_reversible_and_lexical(self):
        old=b"enum class DatePartSpecifier : uint8_t {\n\tERA,\n};\n";ins="#guard\n";new=ins.encode()+old+b"#end\n"
        spec={"oldPin":c.pin(old),"oldGit":c.git(old),"newPin":c.pin(new),"newGit":c.git(new),"spans":[[0,0,ins],[len(old),len(old),"#end\n"]]}
        self.assertEqual(c.corrected_era(old,spec),new)
        with self.assertRaises(ValueError):c.corrected_era(old+b"x",spec)
        sample=b'# 65 "/sdk/share/wasi-sysroot/include/wasm32-wasip1/langinfo.h"\n#define ERA 0x2002C\n# 15 "/overlay/header.hpp"\n'+old
        self.assertTrue(c.era_lexical(sample,pathlib.Path("/overlay/header.hpp"),pathlib.Path("/sdk"))["GO"])
        self.assertFalse(c.era_lexical(sample+b"DatePartSpecifier::0x2002C",pathlib.Path("/overlay/header.hpp"),pathlib.Path("/sdk"))["GO"])
    def test_reversible_synthetic_guard(self):
        old=b"#elif defined(_GNU_SOURCE)";new=old+b" && !(defined(__wasi__) && defined(DUCKDB_NO_THREADS))"
        stock=b"x\n"+old+b"\ny\n";expected=b"x\n"+new+b"\ny\n"
        spec={"oldPin":c.pin(stock),"oldGit":c.git(stock),"newPin":c.pin(expected),"newGit":c.git(expected),
              "span":{"offset":2,"old":old.decode(),"new":new.decode(),"oldPin":c.pin(old),"newPin":c.pin(new)}}
        self.assertEqual(c.corrected_scheduler(stock,spec),expected)
        with self.assertRaises(ValueError):c.corrected_scheduler(stock+b"x",spec)
    def test_plan_only(self):
        r=c.plan(c.load_lock());self.assertFalse(r["native"]);self.assertFalse(r["guest"])
        self.assertEqual(len(r["roles"]),5);self.assertIn("-DDUCKDB_NO_THREADS",r["flags"])
        self.assertFalse(any("DUCKDB_EXTENSION_AUTO" in x for x in r["flags"]))
    def test_named_input_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d).resolve()/"f";p.write_bytes(b"x")
            q=p.with_name("symlink");q.symlink_to(p)
            self.assertEqual(c.read_named(p,c.pin(b"x"))[0],b"x")
            with self.assertRaises(ValueError):c.read_named(q)
    def test_path_rejection_and_private_put(self):
        for name in ("../x","/x","a//b","a\\b"):
            with self.assertRaises(ValueError):c.safe(name)
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d).resolve()/"out";fd=c.new_root(p)
            try:
                self.assertEqual(c.put(fd,"a/b",b"x"),c.pin(b"x"))
                with self.assertRaises(FileExistsError):c.put(fd,"a/b",b"x")
            finally:
                import os;os.close(fd)
    def test_offline_child_policy(self):
        import os, sys
        if os.uname().machine!="x86_64" or os.uname().sysname!="Linux":self.skipTest("candidate Linux x86_64 host")
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp).resolve()/"run";fd=c.new_root(root)
            try:
                script="import socket\ntry: socket.socket()\nexcept PermissionError: pass\nelse: raise SystemExit(99)\n"
                r=c.run_child([sys.executable,"-I","-B","-S","-c",script],fd,"policy",str(root),{"PATH":"/usr/bin:/bin","LANG":"C","HOME":str(root)},5)
                self.assertEqual(r["child"],0);self.assertFalse(r["timed"])
            finally:os.close(fd)
if __name__=="__main__":unittest.main()
