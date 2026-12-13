import hashlib
from pathlib import Path
import tempfile
import unittest
from zipfile import ZIP_STORED, ZipFile

from resolve_wheels import prepare, resolve, pack, WASI_MARKERS


class Planner(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def wheel(self, name, version="1.0", requirements=(), root=None, count=1):
        p = self.root / f"{name}-{version}-py3-none-any.whl"
        prefix = root or name
        with ZipFile(p, "w", ZIP_STORED) as z:
            z.writestr(prefix + "/__init__.py", "VALUE=1\n")
            for i in range(count-1):
                z.writestr(prefix + f"/m{i}.py", "VALUE=2\n")
            d = f"{name}-{version}.dist-info/"
            z.writestr(d+"METADATA", f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n" +
                       "".join(f"Requires-Dist: {r}\n" for r in requirements))
            z.writestr(d+"WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
        return hashlib.sha256(p.read_bytes()).hexdigest(), p

    def test_transitive_extras_wasi_markers_and_base(self):
        a = self.wheel("alpha", requirements=(
            "beta>=1", "linuxonly; sys_platform == 'linux'",
            "addon; extra == 'opt'", "wasihelper; sys_platform == 'wasi'",
        ))
        b = self.wheel("beta", requirements=("numpy>=2", "alpha>=1"))
        c, d = self.wheel("addon"), self.wheel("wasihelper")
        out = self.root / "out"
        plan = prepare(["alpha[opt]"], [a,b,c,d], out, {"numpy":"2.5.4"})
        names = {p["name"] for b in plan["bundles"] for p in b["packages"]}
        self.assertEqual(names, {"alpha","beta","addon","wasihelper"})
        self.assertEqual(plan["base_used"], {"numpy":"2.5.4"})
        self.assertEqual(plan["marker_environment"]["sys_platform"], "wasi")
        for b in plan["bundles"]:
            self.assertEqual(hashlib.sha256((out/b["filename"]).read_bytes()).hexdigest(), b["dataset_id"])

    def test_missing_conflict_and_base_conflict(self):
        a = self.wheel("alpha", requirements=("beta>=2",))
        b = self.wheel("beta")
        for wheels in ([a], [a,b]):
            with self.assertRaises(ValueError):
                prepare(["alpha"], wheels, self.root/"out")
        with self.assertRaisesRegex(ValueError, "base version"):
            resolve(["alpha"], [a], {"beta":"1"})
        self.assertFalse((self.root/"out").exists())

    def test_extra_context_revisited(self):
        a = self.wheel("alpha", requirements=("extra_dep; extra == 'new'",))
        b = self.wheel("beta", requirements=("alpha[new]",))
        c = self.wheel("extra_dep")
        g, _ = resolve(["alpha","beta"], [a,b,c])
        self.assertEqual({x[0] for x in g}, {"alpha","beta","extra-dep"})

    def test_partition_and_determinism(self):
        wheels = [self.wheel(n, count=80) for n in ("alpha","beta","gamma")]
        reqs = ["alpha","beta","gamma"]
        a = prepare(reqs, wheels, self.root/"a")
        b = prepare(list(reversed(reqs)), list(reversed(wheels)), self.root/"b")
        self.assertEqual(a["dependency_ids"], b["dependency_ids"])
        self.assertEqual(len(a["bundles"]), 3)
        fourth = self.wheel("delta", count=80)
        with self.assertRaisesRegex(ValueError, "three L1 bundles"):
            prepare(reqs+["delta"], wheels+[fourth], self.root/"bad")
        self.assertFalse((self.root/"bad").exists())

    def test_collisions_and_no_overwrite(self):
        a, b = self.wheel("alpha", root="same"), self.wheel("beta", root="same")
        with self.assertRaisesRegex(ValueError, "collision"):
            resolve(["alpha","beta"], [a,b])
        with self.assertRaisesRegex(ValueError, "override"):
            resolve(["alpha"], [a], {"alpha":"1.0"})
        out = self.root/"existing"
        out.mkdir()
        (out/"keep").write_text("original")
        with self.assertRaises(FileExistsError):
            prepare(["alpha"], [a], out)
        self.assertEqual((out/"keep").read_text(), "original")

    def test_direct_url_and_invalid_hash(self):
        a = self.wheel("alpha")
        with self.assertRaisesRegex(ValueError, "direct URL"):
            resolve(["alpha @ https://example.invalid/a.whl"], [a])
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            resolve(["alpha"], [("0"*64,a[1])])


if __name__ == "__main__":
    unittest.main()
