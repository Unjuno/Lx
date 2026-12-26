"""Deterministic tests only; no source archive or target compiler required."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("arrow_recipe_for_provider_tests", HERE / "arrow_recipe.py")
ar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ar)

class ProviderPlanTests(unittest.TestCase):
    def setUp(self):
        self.p = ar.load_provider_lock()
    def test_exact_roster(self):
        self.assertEqual(len(self.p["roles"]), 130)
        self.assertEqual(len(self.p["measuredExpectedOwner"]), 379)
        self.assertEqual([g["count"] for g in self.p["groups"]], [6, 11, 9, 13, 10, 3, 1, 8, 6, 4, 10, 3, 3, 8, 1, 1, 5, 6, 2, 3, 2, 2, 4, 2, 3, 3, 1])
    def test_table_registration_candidate_plan(self):
        roles = ar.selected_provider_roles(self.p, ["table-c-stream-core", "table-dataset-scanner"], [])
        self.assertEqual([(r["path"], r["profile"]) for r in roles], [
            ("cpp/src/arrow/c/bridge.cc", "core"),
            ("cpp/src/arrow/table.cc", "core"),
            ("cpp/src/arrow/record_batch.cc", "core"),
            ("cpp/src/arrow/dataset/scanner.cc", "dataset")])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers", "--group", "table-c-stream-core",
                                      "--group", "table-dataset-scanner"]), 0)
        plan = json.loads(out.getvalue())
        self.assertEqual(plan["priorMeasuredOwners"], [])
        self.assertIsNone(plan["flags"])
        self.assertEqual(plan["flagsByProfile"]["core"], ar.PROVIDER_FLAGS)
        self.assertEqual(plan["flagsByProfile"]["dataset"], ar.DATASET_PROVIDER_FLAGS)
        self.assertFalse(plan["native"]); self.assertFalse(plan["link"])
        self.assertFalse(plan["guest"]); self.assertFalse(plan["site"])
        self.assertFalse(self.p["evidence"]["tableRegistrationSourceCandidates"]["compiled"])
        self.assertFalse(self.p["evidence"]["tableRegistrationSourceCandidates"]["typedOwnerObserved"])
    def test_prior_wires(self):
        self.assertEqual(sum(any(v[:2] == [0, 0] for v in r.get("priorReferenceKinds", []))
                             or r.get("priorReferenceClass") == [0, 0] for r in self.p["measuredExpectedOwner"]), 373)
        self.assertFalse(self.p["evidence"]["fullLink"])
        self.assertFalse(self.p["evidence"]["guest"])
    def test_group_select(self):
        self.assertEqual(len(ar.selected_provider_roles(self.p, ["cast-core", "selection"], [])), 13)
    def test_residual_groups(self):
        roles = ar.selected_provider_roles(self.p, ["cast-internal", "compute-residual"], [])
        self.assertEqual(len(roles), 9)
        paths = {r["path"] for r in roles}
        self.assertIn("cpp/src/arrow/util/fixed_width_internal.cc", paths)
        self.assertEqual(sum(r["source"] in paths for r in self.p["measuredExpectedOwner"]), 28)
    def test_acero_and_core_profiles(self):
        roles = ar.selected_provider_roles(self.p, ["row-helpers", "acero-residual"], [])
        self.assertEqual(len(roles), 14)
        self.assertEqual({r["profile"] for r in roles}, {"core", "acero"})
        roots = {"sdk": Path("/sdk"), "source": Path("/source"),
                 "profile": Path("/profile"), "arrow_config": Path("/config")}
        src, obj, dep = Path("/source/cpp/src/arrow/acero/util.cc"), Path("/out/x.obj"), Path("/out/x.d")
        argv = ar.provider_argv(roots, src, obj, dep, "acero")
        self.assertIn("-DARROW_ACERO_EXPORTING", argv)
        self.assertNotIn("-DARROW_EXPORTING", argv)
        self.assertEqual(argv, [v if v != "-DARROW_EXPORTING" else "-DARROW_ACERO_EXPORTING"
                               for v in ar.provider_argv(roots, src, obj, dep)])
        with self.assertRaises(ValueError):
            ar.provider_argv(roots, src, obj, dep, "unknown")
    def test_mixed_plan_and_observed(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers", "--group", "row-helpers",
                                      "--group", "acero-residual", "--group", "acero-root-factories"]), 0)
        plan = json.loads(out.getvalue())
        self.assertEqual(len(plan["roles"]), 18)
        self.assertEqual(len(plan["priorMeasuredOwners"]), 42)
        self.assertEqual(len(plan["priorObservedStrongDefinitions"]), 4)
        self.assertIsNone(plan["flags"])
        self.assertEqual(set(plan["flagsByProfile"]), {"core", "acero"})
        self.assertFalse(plan["link"])
    def test_partition_and_ree_groups(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers","--group","acero-partition-locks","--group","compute-ree-helpers"]),0)
        plan=json.loads(out.getvalue())
        self.assertEqual(len(plan["roles"]),2)
        self.assertEqual(len(plan["priorMeasuredOwners"]),8)
        self.assertIsNone(plan["flags"])
        self.assertEqual(set(plan["flagsByProfile"]),{"core","acero"})
        self.assertFalse(plan["link"])
    def test_dataset_python_groups_and_exact_profiles(self):
        roles = ar.selected_provider_roles(self.p, ["dataset-residual", "python-residual"], [])
        self.assertEqual(len(roles), 11)
        self.assertEqual(sum(x["group"] in ("dataset-residual","python-residual") for x in self.p["measuredExpectedOwner"]), 42)
        roots = {k:Path("/"+k) for k in ("sdk","source","profile","arrow_config","thrift_config","thrift_source","boost_include","api","cpython_include","numpy_include","snappy_config","zlib_include")}
        ds=ar.provider_argv(roots, Path("/source/cpp/src/arrow/dataset/dataset.cc"), Path("/out/d.obj"), Path("/out/d.d"), "dataset")
        py=ar.provider_argv(roots, Path("/source/python/pyarrow/src/arrow/python/udf.cc"), Path("/out/p.obj"), Path("/out/p.d"), "python")
        self.assertIn("-DARROW_DS_EXPORTING", ds); self.assertIn("/thrift_source", ds)
        self.assertIn("-DARROW_PYTHON_EXPORTING", py); self.assertIn("-I/source/python/pyarrow/src", py)
        self.assertEqual(py[-9:], ["-MD","-MF","/out/p.d","-MT","/out/p.obj","-o","/out/p.obj","-c","/source/python/pyarrow/src/arrow/python/udf.cc"])
        self.assertNotIn("-pthread", ds+py)
    def test_weak_candidates_remain_separate(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers","--group","dataset-writer-init","--group","python-helper-residual"]),0)
        plan=json.loads(out.getvalue())
        self.assertEqual(len(plan["roles"]),5)
        self.assertEqual(len(plan["priorMeasuredOwners"]),48)
        self.assertEqual(len(plan["priorMeasuredWeakCandidates"]),8)
        self.assertTrue(plan["priorStrongOnlyTargetHOLD"])
        self.assertTrue(ar.provider_strong_target_hold(self.p, ar.selected_provider_roles(self.p,["python-helper-residual"],[])))
        self.assertFalse(ar.provider_strong_target_hold(self.p, ar.selected_provider_roles(self.p,["dataset-writer-init"],[])))
        self.assertTrue(all(r["actualFlags"]==5 for r in plan["priorMeasuredWeakCandidates"]))
        self.assertEqual(sum(v[2] for r in plan["priorMeasuredWeakCandidates"] for v in r["priorReferenceKinds"]),23)
        self.assertFalse(plan["native"]);self.assertFalse(plan["link"])
    def test_dataset_projector_scan_node(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers", "--group", "dataset-projector-scan-node"]), 0)
        plan = json.loads(out.getvalue())
        self.assertEqual([r["path"] for r in plan["roles"]], [
            "cpp/src/arrow/dataset/projector.cc", "cpp/src/arrow/dataset/scan_node.cc"])
        owners = plan["priorMeasuredOwners"]
        self.assertEqual(len(owners), 2)
        self.assertEqual(sum(r["priorRoleSymbolOccurrences"] for r in owners), 3)
        self.assertEqual(sum(v[2] for r in owners for v in r["priorReferenceKinds"] if v[:2] == [0, 0]), 4)
        self.assertEqual([r["wire"] for r in owners], [[[127,127,127],[]], [[127],[]]])
        self.assertEqual(set(plan["flagsByProfile"]), {"dataset"})
        self.assertFalse(plan["priorStrongOnlyTargetHOLD"])
        self.assertFalse(plan["native"]); self.assertFalse(plan["link"]); self.assertFalse(plan["guest"])
    def test_python_reader_benchmark_group(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers", "--group", "python-reader-benchmark"]), 0)
        plan = json.loads(out.getvalue())
        self.assertEqual([r["path"] for r in plan["roles"]], [
            "python/pyarrow/src/arrow/python/benchmark.cc",
            "python/pyarrow/src/arrow/python/ipc.cc"])
        self.assertEqual(set(plan["flagsByProfile"]), {"python"})
        self.assertEqual(plan["flags"], ar.PYTHON_PROVIDER_FLAGS)
        self.assertIn("-DARROW_PYTHON_EXPORTING", plan["flags"])
        owners = plan["priorMeasuredOwners"]
        expected = {
            "_ZN5arrow2py24CastingRecordBatchReader4MakeENSt3__210shared_ptrINS_17RecordBatchReaderEEENS3_INS_6SchemaEEE": ("ipc.cc", [[127,127,127],[]]),
            "_ZN5arrow2py19PyRecordBatchReader4MakeENSt3__210shared_ptrINS_6SchemaEEEP7_object": ("ipc.cc", [[127,127,127],[]]),
            "_ZN5arrow2py9benchmark28Benchmark_PandasObjectIsNullEP7_object": ("benchmark.cc", [[127],[]]),
        }
        self.assertEqual(len(owners), 3)
        self.assertEqual({r["symbol"]: (Path(r["source"]).name, r["wire"]) for r in owners}, expected)
        self.assertTrue(all(r["priorReferenceKinds"] == [[0,0,1]] and
                            r["priorRoleSymbolOccurrences"] == 1 for r in owners))
        self.assertEqual(plan["priorMeasuredWeakCandidates"], [])
        self.assertFalse(plan["priorStrongOnlyTargetHOLD"])
        self.assertFalse(plan["native"]); self.assertFalse(plan["link"]); self.assertFalse(plan["guest"]); self.assertFalse(plan["site"])

    def test_reader_benchmark_keeps_earlier_weak_hold(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers", "--group", "python-reader-benchmark",
                                      "--group", "python-helper-residual"]), 0)
        plan = json.loads(out.getvalue())
        self.assertEqual(len(plan["roles"]), 5)
        self.assertEqual(len(plan["priorMeasuredOwners"]), 46)
        self.assertEqual(len(plan["priorMeasuredWeakCandidates"]), 8)
        self.assertTrue(plan["priorStrongOnlyTargetHOLD"])
        self.assertTrue(all(r["actualFlags"] == 5 for r in plan["priorMeasuredWeakCandidates"]))
        self.assertFalse(plan["link"]); self.assertFalse(plan["guest"])
    def test_bit_decimal_groups(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers", "--group", "bit-utilities", "--group", "decimal-utilities"]), 0)
        plan = json.loads(out.getvalue())
        self.assertEqual([Path(r["path"]).name for r in plan["roles"]], [
            "bit_block_counter.cc", "bitmap_ops.cc", "bit_util.cc", "bit_run_reader.cc",
            "basic_decimal.cc", "decimal.cc"])
        self.assertEqual(plan["flags"], ar.PROVIDER_FLAGS)
        self.assertEqual(set(plan["flagsByProfile"]), {"core"})
        owners = plan["priorMeasuredOwners"]
        self.assertEqual(len(owners), 113)
        for group, names, rows, refs in [("bit-utilities",16,145,4879), ("decimal-utilities",97,263,3233)]:
            selected = [r for r in owners if r["group"] == group]
            self.assertEqual(len(selected), names)
            self.assertEqual(sum(r["priorRoleSymbolOccurrences"] for r in selected), rows)
            self.assertEqual(sum(v[2] for r in selected for v in r["priorReferenceKinds"] if v[:2] == [0,0]), refs)
            self.assertTrue(all(r["actualFlags"] == 0 and r["physicalCodeIndex"] >= 0 for r in selected))
        self.assertEqual(plan["priorMeasuredWeakCandidates"], [])
        self.assertFalse(plan["priorStrongOnlyTargetHOLD"])
        self.assertFalse(plan["native"]); self.assertFalse(plan["link"]); self.assertFalse(plan["guest"]); self.assertFalse(plan["site"])

    def test_bit_decimal_keeps_earlier_weak_hold(self):
        roles = ar.selected_provider_roles(self.p, ["bit-utilities", "decimal-utilities", "python-helper-residual"], [])
        self.assertEqual(len(roles), 9)
        self.assertTrue(ar.provider_strong_target_hold(self.p, roles))
        self.assertEqual(len(self.p["measuredWeakCandidates"]), 8)
        self.assertEqual(len(self.p["priorObservedStrongDefinitions"]), 14)

    def test_datum_builder_buffer_group(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers", "--group", "datum-builder-buffer"]), 0)
        plan = json.loads(out.getvalue())
        self.assertEqual([r["path"] for r in plan["roles"]], [
            "cpp/src/arrow/array/builder_base.cc", "cpp/src/arrow/datum.cc", "cpp/src/arrow/buffer.cc"])
        self.assertEqual(plan["flags"], ar.PROVIDER_FLAGS)
        owners = plan["priorMeasuredOwners"]
        self.assertEqual(len(owners), 29)
        self.assertEqual(sum(r["priorRoleSymbolOccurrences"] for r in owners), 258)
        self.assertEqual(sum(v[2] for r in owners for v in r["priorReferenceKinds"] if v[:2] == [0,0]), 1580)
        self.assertTrue(all(r["actualFlags"] == 0 and r["physicalCodeIndex"] >= 0 for r in owners))
        self.assertFalse(plan["priorStrongOnlyTargetHOLD"])
        self.assertTrue(plan["priorScopedMissingOwnerHOLD"])
        self.assertFalse(plan["native"]); self.assertFalse(plan["link"]); self.assertFalse(plan["guest"]); self.assertFalse(plan["site"])

    def test_free_builder_holds_are_separate(self):
        roles = ar.selected_provider_roles(self.p, ["datum-builder-buffer"], [])
        missing = ar.provider_scoped_missing(self.p, roles)
        self.assertEqual(len(missing), 3)
        self.assertEqual(sum(r["priorRoleSymbolOccurrences"] for r in missing), 13)
        self.assertEqual(sum(r["priorCodeIndexRelocations"] for r in missing), 193)
        self.assertTrue(all(r["observedCurrentGroupDefinitions"] == r["observedCurrentGroupUses"] == [] for r in missing))
        self.assertFalse({r["symbol"] for r in missing} & {r["symbol"] for r in self.p["measuredExpectedOwner"]})
        self.assertEqual(ar.provider_scoped_missing(self.p, ar.selected_provider_roles(self.p, ["bit-utilities"], [])), [])
        self.assertTrue(ar.provider_strong_target_hold(self.p, ar.selected_provider_roles(self.p, ["datum-builder-buffer","python-helper-residual"], [])))
        self.assertEqual(len(self.p["measuredWeakCandidates"]), 8)
        self.assertEqual(len(self.p["priorObservedStrongDefinitions"]), 14)

    def test_explicit_compile_selection(self):
        with self.assertRaises(ValueError):
            ar.selected_provider_roles(self.p, [], [], require_explicit=True)
    def test_duplicate_role_or_group(self):
        role = self.p["roles"][0]["path"]
        with self.assertRaises(ValueError):
            ar.selected_provider_roles(self.p, ["registry-baseline"], [role])
        with self.assertRaises(ValueError):
            ar.selected_provider_roles(self.p, ["selection", "selection"], [])
    def test_reject_unknown(self):
        with self.assertRaises(ValueError):
            ar.selected_provider_roles(self.p, [], ["../unsafe.cc"])
    def test_pinned_lock_reject_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "providers.lock.json"
            raw = (HERE / "providers.lock.json").read_bytes()
            path.write_bytes(raw[:-1] + b" ")
            with self.assertRaises(ValueError):
                ar.load_provider_lock(path)
    def test_pinned_lock_reject_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "providers.lock.json"
            path.symlink_to(HERE / "providers.lock.json")
            with self.assertRaises(OSError):
                ar.load_provider_lock(path)
    def test_provider_exact_argv(self):
        roots = {"sdk": Path("/sdk"), "source": Path("/source"),
                 "profile": Path("/profile"), "arrow_config": Path("/config")}
        src, obj, dep = Path("/source/cpp/src/arrow/compute/cast.cc"), Path("/out/cast.obj"), Path("/out/cast.obj.d")
        argv = ar.provider_argv(roots, src, obj, dep)
        self.assertEqual(argv[:10], ["/sdk/bin/clang++", "-I/profile/integrated/cpp/src",
            "--target=wasm32-wasip1", "--sysroot=/sdk/share/wasi-sysroot",
            "-DARROW_EXPORTING", "-DARROW_WITH_TIMING_TESTS", "-I/config",
            "-I/source/cpp/src", "-I/source/cpp/src/generated", "--no-default-config"])
        self.assertEqual(argv[-9:], ["-o", str(obj), "-c", str(src), "-MD", "-MF", str(dep), "-MT", str(obj)])
        self.assertNotIn("-pthread", argv)
    def test_plan_through_cli(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ar.main(["plan-providers", "--group", "selection"]), 0)
        plan = json.loads(out.getvalue())
        self.assertEqual(len(plan["roles"]), 3)
        self.assertEqual(len(plan["priorMeasuredOwners"]), 7)
        self.assertFalse(plan["native"])
        self.assertFalse(plan["guest"])

if __name__ == "__main__":
    unittest.main()
