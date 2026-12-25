"""Deterministic offline recipe checks; no source downloads or target execution."""
import hashlib
import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("lx_solver_recipe", Path(__file__).with_name("reproduce.py"))
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)

def lineop(line,op,**kw):
    return dict(operation=op,oldLineSha256=hashlib.sha256(line.encode("latin1")).hexdigest(),**kw)

class RecipeTests(unittest.TestCase):
    def test_fixed_manifest(self):
        roles=M.validate_manifest(M.read_json("sources.json"),M.read_json("patch-plan.json"))
        self.assertEqual(len(roles),136)
        self.assertEqual(sum(r["generatedC"][0] for r in roles.values()),2058494)
    def test_diagnostic_array(self):
        old="      call ivout(logfil, 1, [n], ndigit,"
        self.assertEqual(M.patch_line(old,lineop(old,"diagnostic_array",local="lxiv1",variable="n")),
                         ["      lxiv1(1) = n","      call ivout(logfil, 1, lxiv1, ndigit,"])
    def test_dcmplx_and_cgs(self):
        old="      x = cmplx (a,b,Kind=Kind(0d0))"
        self.assertEqual(M.patch_line(old,lineop(old,"dcmplx_two_double_components")),
                         ["      x = dcmplx (a,b)"])
        old="      subroutine scgs(n,k,V,ldv,vnew,index,work)"
        self.assertEqual(M.patch_line(old,lineop(old,"cgs_workspace_header",precision="s")),
                         ["      subroutine lxscgs(n,k,V,ldv,vnew,index,work,ylocal)"])
    def test_fail_closed(self):
        with self.assertRaises(ValueError):
            M.patch_line("different",lineop("expected","dimag_intrinsic"))
        for path in ("/unsafe","../unsafe","a/../unsafe","a//b"):
            with self.assertRaises(ValueError):M.safe_relative(path)
    def test_stage_preserves_endings_and_hash(self):
        old=b"      x = aimag(z)\r\n"
        new=b"      x = dimag(z)\r\n"
        stage={"old":M.pin(old),"oldGit":M.git(old),"new":M.pin(new),"newGit":M.git(new),
               "operations":[dict(lineop(old.decode().rstrip("\r\n"),"dimag_intrinsic"),line=1)]}
        self.assertEqual(M.patch_stage(old,stage),new)
    def test_role_directory(self):
        self.assertEqual(M.role_dir(Path("work"),{"family":"ARPACK","role":"ssaupd"}),Path("work/ARPACK/ssaupd"))
    def test_transform_pin(self):
        b=b"struct {} debug_;\n"
        rep={"old":M.pin(b),"new":M.pin(b"extern "+b),"edits":[[0,0,"","extern "]]}
        self.assertEqual(M.transform_c(b,rep),b"extern "+b)
    def test_no_link_entrypoint(self):
        recipe=M.read_json("recipe.json")
        self.assertEqual(recipe["stage"],"compile-only")
        self.assertEqual(recipe["evidence"]["actualSourcegenRoles"],136)
        self.assertEqual(recipe["evidence"]["actualTargetRepresentativeObjects"],5)

if __name__=="__main__":unittest.main()
