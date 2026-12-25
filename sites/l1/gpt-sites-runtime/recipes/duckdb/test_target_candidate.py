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
    def test_common_plan_and_prior_groups(self):
        l=c.load_lock();r=c.plan_common_unity(l)
        self.assertEqual(r["roles"],["duckdb_build/ub_src_common.cpp","duckdb_build/ub_src_common_exception.cpp","duckdb_build/ub_src_function.cpp"])
        self.assertEqual(len(r["priorMeasuredCodeFunctionIndexReferences"]),190)
        self.assertEqual(len({x["symbol"] for x in r["priorMeasuredCodeFunctionIndexReferences"]}),49)
        self.assertEqual(len(c.common_overlay_rows(l)),4)
        for p in (c.plan,c.plan_bindings,c.plan_binding_residuals,c.plan_binding_secondary,c.plan_engine_unity):
            self.assertTrue(set(r["roles"]).isdisjoint(p(l)["roles"]))
        self.assertFalse(r["native"]);self.assertFalse(r["guest"]);self.assertFalse(r["link"])
    def test_binding_postgres_plan(self):
        l=c.load_lock();r=c.plan_binding_postgres(l)
        self.assertEqual(r["roles"],["src/native/python_conversion.cpp","src/native/python_objects.cpp","src/numpy/raw_array_wrapper.cpp","duckdb_build/third_party/libpg_query/postgres_parser.cpp"])
        self.assertEqual(len(r["priorMeasuredCodeFunctionIndexReferences"]),13)
        self.assertEqual(len({x["symbol"] for x in r["priorMeasuredCodeFunctionIndexReferences"]}),12)
        self.assertEqual(sum(x["priorCodeFunctionIndexRelocations"] for x in r["priorMeasuredCodeFunctionIndexReferences"]),57)
        self.assertEqual(len(r["priorAggregateOnly"]),1)
        self.assertEqual(r["priorAggregateOnly"][0]["priorCodeFunctionIndexRelocations"],1)
        self.assertNotIn("caller",r["priorAggregateOnly"][0])
        self.assertEqual(len(r["includeDirectories"]),47)
        for p in (c.plan,c.plan_bindings,c.plan_binding_residuals,c.plan_binding_secondary,c.plan_engine_unity,c.plan_common_unity):
            self.assertTrue(set(r["roles"]).isdisjoint(p(l)["roles"]))
        self.assertFalse(r["native"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"]);self.assertFalse(r["site"])
    def test_cast_buffer_plan(self):
        l=c.load_lock();r=c.plan_cast_buffer(l)
        self.assertEqual(r["roles"],["duckdb_build/ub_src_common_operator.cpp","duckdb_build/ub_src_storage_buffer.cpp"])
        a=r["priorMeasuredAggregateCodeFunctionIndexReferences"]
        self.assertEqual(len({x["name"] for x in a}),23)
        self.assertEqual(sum(x["priorRoleOccurrences"] for x in a),50)
        self.assertEqual(sum(x["priorCodeFunctionIndexRelocations"] for x in a),920)
        self.assertTrue(all("caller" not in x for x in a))
        self.assertEqual(len(r["excludedMultiply"]),2)
        self.assertEqual(sum(x["priorCodeFunctionIndexRelocations"] for x in r["excludedMultiply"]),33)
        self.assertEqual([x["currentTwoRoleCodeIndexRelocations"] for x in r["excludedMultiply"]],[30,4])
        self.assertTrue(all(x["currentTwoRoleDefined"] is False for x in r["excludedMultiply"]))
        self.assertEqual(len(r["stockSourceRoutes"]),3)
        for p in (c.plan,c.plan_bindings,c.plan_binding_residuals,c.plan_binding_secondary,c.plan_engine_unity,c.plan_common_unity,c.plan_binding_postgres):
            self.assertTrue(set(r["roles"]).isdisjoint(p(l)["roles"]))
        self.assertFalse(r["native"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"]);self.assertFalse(r["site"])
    def test_cast_buffer_include_fixture(self):
        route={"include":"src/common/operator/x.cpp","line":2}
        line=b'#include "src/common/operator/x.cpp"'
        c.check_cast_buffer_include(b"// wrapper\n"+line+b"\n",route)
        with self.assertRaises(ValueError):c.check_cast_buffer_include(line+b"\n",route)
        with self.assertRaises(ValueError):c.check_cast_buffer_include(b"// wrapper\n"+line+b"\n"+line+b"\n",route)
    def test_scalar_operator_plan(self):
        l=c.load_lock();r=c.plan_scalar_operator(l)
        self.assertEqual(r["roles"],["duckdb_build/ub_src_function_scalar_operator.cpp"])
        x=r["priorMeasuredCodeFunctionIndexReferences"]
        self.assertEqual(len({(v["caller"],v["symbol"]) for v in x}),6)
        self.assertEqual(len({v["symbol"] for v in x}),2)
        self.assertEqual(sum(v["priorCodeFunctionIndexRelocations"] for v in x),68)
        self.assertEqual(len(r["actualDirectProviderEvidence"]),6)
        self.assertEqual(len({v["name"] for v in r["separateAggregateCandidateEvidence"]}),26)
        self.assertEqual(sum(v["priorRoleOccurrences"] for v in r["separateAggregateCandidateEvidence"]),34)
        self.assertEqual(sum(v["priorCodeFunctionIndexRelocations"] for v in r["separateAggregateCandidateEvidence"]),181)
        self.assertTrue(r["machineEvidence"]["aggregateIncludesMandatoryTwo"])
        self.assertEqual(r["stockSourceRoute"]["line"],5)
        self.assertTrue(r["stockSourceRoute"]["implementationNotSeparatelyListed"])
        self.assertEqual([v["line"] for v in r["wrapperIncludes"]],[1,3,5,7])
        for p in (c.plan,c.plan_bindings,c.plan_binding_residuals,c.plan_binding_secondary,c.plan_engine_unity,c.plan_common_unity,c.plan_binding_postgres,c.plan_cast_buffer):
            self.assertTrue(set(r["roles"]).isdisjoint(p(l)["roles"]))
        self.assertFalse(r["native"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"]);self.assertFalse(r["site"])
    def test_scalar_operator_dependency_fixture(self):
        l=c.load_lock();stage=pathlib.Path("/stage")
        routes=l["scalarOperatorWrapperIncludes"]
        paths=[str(stage/("duckdb_build/"+x["include"])) for x in routes]
        c.check_scalar_operator_dependencies(paths,stage,l)
        for p in paths:
            with self.assertRaises(ValueError):c.check_scalar_operator_dependencies([x for x in paths if x!=p],stage,l)
    def test_function_cast_plan(self):
        l=c.load_lock();r=c.plan_function_cast(l)
        self.assertEqual(r["roles"],["duckdb_build/ub_src_function_cast.cpp"])
        x=r["priorMeasuredCodeFunctionIndexReferences"];self.assertEqual(len(x),3)
        self.assertEqual(len({v["symbol"] for v in x}),2)
        self.assertEqual(sum(v["priorCodeFunctionIndexRelocations"] for v in x),105)
        self.assertEqual(len(r["actualDirectProviderEvidence"]),3)
        a=r["separateAggregateCandidateEvidence"];self.assertEqual(len(a),6)
        self.assertEqual(sum(v["priorRoleOccurrences"] for v in a),8)
        self.assertEqual(sum(v["priorCodeFunctionIndexRelocations"] for v in a),118)
        self.assertEqual(r["stockSourceRoute"]["line"],11)
        self.assertEqual([v["line"] for v in r["wrapperIncludes"]],list(range(1,38,2)))
        for fn in (c.plan,c.plan_bindings,c.plan_binding_residuals,c.plan_binding_secondary,c.plan_engine_unity,c.plan_common_unity,c.plan_binding_postgres,c.plan_cast_buffer,c.plan_scalar_operator):
            self.assertTrue(set(r["roles"]).isdisjoint(fn(l)["roles"]))
        self.assertFalse(r["native"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"]);self.assertFalse(r["site"])
    def test_function_cast_dependency_fixture(self):
        l=c.load_lock();stage=pathlib.Path("/stage");routes=l["functionCastWrapperIncludes"]
        paths=[str(stage/("duckdb_build/"+x["include"])) for x in routes]
        c.check_function_cast_dependencies(paths,stage,l)
        for p in paths:
            with self.assertRaises(ValueError):c.check_function_cast_dependencies([x for x in paths if x!=p],stage,l)
        lines=[b"" for _ in range(37)]
        for x in routes:lines[x["line"]-1]=('#include "'+x["include"]+'"').encode()
        raw=b"\n".join(lines)+b"\n"
        for x in routes:c.check_cast_buffer_include(raw,x)
        with self.assertRaises(ValueError):c.check_cast_buffer_include(raw.replace(lines[10],b""),routes[5])
    def test_storage_statistics_plan(self):
        l=c.load_lock();r=c.plan_storage_statistics(l)
        self.assertEqual(r["roles"],["duckdb_build/ub_src_storage_statistics.cpp"])
        x=r["priorMeasuredCodeFunctionIndexReferences"]
        self.assertEqual(len({(v["caller"],v["symbol"]) for v in x}),6)
        self.assertEqual(len({v["symbol"] for v in x}),6)
        self.assertEqual(sum(v["priorCodeFunctionIndexRelocations"] for v in x),134)
        self.assertEqual(len(r["actualDirectProviderEvidence"]),6)
        a=r["separateAggregateCandidateEvidence"];self.assertEqual(len(a),10)
        self.assertEqual(sum(v["priorRoleOccurrences"] for v in a),10)
        self.assertEqual(sum(v["priorCodeFunctionIndexRelocations"] for v in a),162)
        self.assertTrue(r["machineEvidence"]["aggregateIncludesMandatorySix"])
        self.assertEqual(r["machineEvidence"]["serializationLexicalHoldNames"],2)
        self.assertEqual(r["stockSourceRoute"]["line"],11)
        self.assertEqual([v["line"] for v in r["wrapperIncludes"]],list(range(1,18,2)))
        for fn in (c.plan,c.plan_bindings,c.plan_binding_residuals,c.plan_binding_secondary,c.plan_engine_unity,c.plan_common_unity,c.plan_binding_postgres,c.plan_cast_buffer,c.plan_scalar_operator,c.plan_function_cast):
            self.assertTrue(set(r["roles"]).isdisjoint(fn(l)["roles"]))
        self.assertFalse(r["native"]);self.assertFalse(r["link"]);self.assertFalse(r["guest"]);self.assertFalse(r["site"])
    def test_storage_statistics_dependency_fixture(self):
        l=c.load_lock();stage=pathlib.Path("/stage");routes=l["statisticsWrapperIncludes"]
        paths=[str(stage/("duckdb_build/"+x["include"])) for x in routes]
        c.check_storage_statistics_dependencies(paths,stage,l)
        for p in paths:
            with self.assertRaises(ValueError):c.check_storage_statistics_dependencies([x for x in paths if x!=p],stage,l)
        lines=[b"" for _ in range(17)]
        for x in routes:lines[x["line"]-1]=('#include "'+x["include"]+'"').encode()
        raw=b"\n".join(lines)+b"\n"
        for x in routes:c.check_cast_buffer_include(raw,x)
        with self.assertRaises(ValueError):c.check_cast_buffer_include(raw.replace(lines[10],b""),routes[5])
    def test_common_exact_insertion_and_inverse(self):
        old=b"abcdef";expected=b"a1bcd2ef"
        spec={"oldPin":c.pin(old),"oldGit":c.git(old),"newPin":c.pin(expected),"newGit":c.git(expected),"spans":[[1,1,"1"],[4,4,"2"]]}
        self.assertEqual(c.corrected_common(old,spec),expected)
        with self.assertRaises(ValueError):c.corrected_common(old+b"x",spec)
        with self.assertRaises(ValueError):c.corrected_common(old,{**spec,"spans":[[4,4,"2"],[1,1,"1"]]})
        with self.assertRaises(ValueError):c.corrected_common(old,{**spec,"newPin":c.pin(b"wrong")})
    def test_common_lexical_guard(self):
        l=c.load_lock();variant=pathlib.Path("/overlay");sdk=pathlib.Path("/sdk")
        h=variant/l["eraVariant"]["role"];p=variant/l["commonVariant"]["rows"][0]["role"];e=variant/l["commonVariant"]["rows"][1]["role"]
        raw=(f'# 65 "{sdk}/share/wasi-sysroot/include/wasm32-wasip1/langinfo.h"\n#define ERA 0x2002C\n'
             f'# 17 "{h}"\n#undef ERA\nenum class DatePartSpecifier : uint8_t {{\nERA,\n}};\n'
             f'# 1094 "{e}"\n#undef ERA\nDatePartSpecifier::ERA;\n'
             f'# 60 "{p}"\nif (isatty(1)) {{}}\nreturn 80;\n').encode()
        self.assertTrue(c.common_lexical(raw,variant,sdk,l)["GO"])
        for a,b in ((b"::ERA",b"::0x2002C"),(b"80;",b"81;"),(b"isatty",b"other"),(b"return 80;",b"ioctl(1);return 80;"),(b"#undef ERA",b"#define ERA 1")):
            self.assertFalse(c.common_lexical(raw.replace(a,b),variant,sdk,l)["GO"])
        self.assertFalse(c.common_lexical(raw+b"DatePartSpecifier::ERA;\n",variant,sdk,l)["GO"])
    def test_common_overlay_dependency_gate(self):
        l=c.load_lock();stage=pathlib.Path("/stage");variant=pathlib.Path("/overlay")
        rows=c.common_overlay_rows(l);paths=[str(variant/n) for n,_ in rows]
        c.check_common_dependencies(paths,stage,variant,l)
        for n,_ in rows:
            with self.assertRaises(ValueError):c.check_common_dependencies(paths+[str(stage/n)],stage,variant,l)
            with self.assertRaises(ValueError):c.check_common_dependencies([p for p in paths if p!=str(variant/n)],stage,variant,l)
if __name__=="__main__":unittest.main()
