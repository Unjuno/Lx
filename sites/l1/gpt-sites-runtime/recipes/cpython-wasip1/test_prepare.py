import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import unittest

# The repo runner discovers this test file normally. An isolated source-only
# verification may inject the exact module/profile in memory (no build).
if "P" not in globals():
    spec = importlib.util.spec_from_file_location("cpython_recipe_prepare", Path(__file__).with_name("prepare.py"))
    P = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P)
if "PROFILE" not in globals():
    PROFILE = json.loads(Path(__file__).with_name("profile.json").read_text(encoding="utf-8"))

SRC = "/opt/cpython/Python-3.13.18"
SDK = "/opt/wasi-sdk-34"
BUILD = "/tmp/lx-cpython-build"
PY = "/usr/bin/python3.13"
LIBEDIT = "/opt/host-libedit/lib"

def plan(*args, **kwargs):
    return P.make_plan(PROFILE, *(args or (SRC, SDK, BUILD, PY)), **kwargs)

def configured_text():
    m = "\n".join([
        "VERSION=\t3.13", "ABIFLAGS=\t", "LIBRARY=\tlibpython$(VERSION)$(ABIFLAGS).a",
        "HOSTRUNNER= /usr/bin/false", "PYTHON_FOR_FREEZE=/usr/bin/python3.13",
        "FREEZE_MODULE_BOOTSTRAP=$(PYTHON_FOR_FREEZE) $(srcdir)/Programs/_freeze_module.py",
        "FREEZE_MODULE=$(FREEZE_MODULE_BOOTSTRAP)",
        "$(LIBRARY): $(LIBRARY_OBJS)", "\t-rm -f $@", "\t$(AR) $(ARFLAGS) $@ $(LIBRARY_OBJS)",
    ]) + "\n"
    h = "\n".join("#define " + k + " " + str(v) for k,v in PROFILE["configure"]["size_macros"].items())
    h += "\n/* #undef Py_GIL_DISABLED */\n"
    return m,h

class RecipeTests(unittest.TestCase):
    def test_exact_static_only_plan(self):
        actual = plan()
        self.assertEqual(actual["configure"]["argv"], [
            "/usr/bin/sh", SRC + "/configure", "--host=wasm32-wasip1",
            "--build=x86_64-pc-linux-gnu", "--with-build-python=" + PY])
        self.assertEqual(actual["static_build"]["argv"], ["/usr/bin/make", "-j2", "libpython3.13.a"])
        self.assertEqual(actual["configure"]["cwd"], BUILD)
        self.assertEqual(actual["static_build"]["cwd"], BUILD)
        e = actual["configure"]["env"]
        self.assertEqual(e["CC"], SDK + "/bin/clang-23 --target=wasm32-wasip1 --sysroot=" + SDK + "/share/wasi-sysroot --no-default-config")
        self.assertEqual(e["HOSTRUNNER"], "/usr/bin/false")
        self.assertEqual(e["CONFIG_SITE"], SRC + "/Tools/wasm/config.site-wasm32-wasi")
        self.assertEqual(actual["static_build"]["env"]["PYTHONDONTWRITEBYTECODE"], "1")
        self.assertFalse(actual["target_guest"])
        self.assertFalse(actual["target_interpreter_link"])

    def test_environment_is_finite_and_optional_libedit(self):
        a=plan(host_libedit_dir=LIBEDIT)
        self.assertEqual(a["configure"]["env"]["LD_LIBRARY_PATH"],LIBEDIT)
        self.assertNotIn("LD_LIBRARY_PATH",plan()["configure"]["env"])
        self.assertEqual(a["configure"]["env"]["PKG_CONFIG_PATH"],"")
        self.assertEqual(a["configure"]["env"]["PKG_CONFIG_SYSROOT_DIR"],SDK+"/share/wasi-sysroot")
        self.assertNotIn("PYTHONPATH",a["configure"]["env"])

    def test_paths_reject_relative_whitespace_overlap_and_traversal(self):
        for s,k,b,y in [("relative",SDK,BUILD,PY), (SRC,SDK,SRC+"/build",PY),
                         (SRC,SDK,SDK+"/build",PY),(SRC,SDK,"/tmp/unsafe build",PY),
                         (SRC,SDK,"/tmp/a/../build",PY),(SRC,SDK,BUILD,"/usr/bin/python3.13\n")]:
            with self.subTest(paths=(s,k,b,y)),self.assertRaises(ValueError):
                plan(s,k,b,y)

    def test_profile_rejects_modified_target_and_command(self):
        for mutate in (lambda p:p["toolchain"].update(target="wasm32-unknown-unknown"),
                       lambda p:p["build"].update(argv=["/usr/bin/make","all"]),
                       lambda p:p["configure"].update(hostrunner="/usr/bin/true")):
            bad=copy.deepcopy(PROFILE);mutate(bad)
            with self.assertRaises(ValueError):
                P.make_plan(bad,SRC,SDK,BUILD,PY)

    def test_stream_pin_exact_size_and_digest(self):
        raw=b"official-material"
        pin={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
        self.assertEqual(P.check_stream(io.BytesIO(raw),pin),pin)
        for other in (raw+b"x",raw[:-1],b"Official-material"):
            with self.assertRaises(ValueError):
                P.check_stream(io.BytesIO(other),pin)

    def test_configured_text_accepts_exact_static_target_and_macros(self):
        m,h=configured_text()
        result=P.check_configured_text(PROFILE,m,h,PY)
        self.assertEqual(result["static_target"],"libpython3.13.a")
        self.assertFalse(result["target_link_proven"])

    def test_configured_text_rejects_wrong_architecture_or_guest_runner(self):
        m,h=configured_text()
        for badm,badh in [(m,h.replace("SIZEOF_VOID_P 4","SIZEOF_VOID_P 8")),
                          (m.replace("/usr/bin/false","/usr/bin/true"),h),
                          (m.replace("ABIFLAGS=\t","ABIFLAGS=t"),h),
                          (m,h.replace("/* #undef Py_GIL_DISABLED */","#define Py_GIL_DISABLED 1"))]:
            with self.assertRaises(ValueError):
                P.check_configured_text(PROFILE,badm,badh,PY)

if __name__ == "__main__":
    unittest.main()
