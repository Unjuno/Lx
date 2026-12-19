from __future__ import annotations

import os
from pathlib import Path
import unittest

import audit_native_sources as m


class WheelTagTests(unittest.TestCase):
    def test_distinguishes_metadata_only_from_natively_compatible(self):
        self.assertEqual(m.wheel_tag("jax-0.5.3-py3-none-any.whl"), "py3-none-any")
        self.assertEqual(
            m.wheel_tag("e-1-cp312-cp312-manylinux2014_x86_64.whl"),
            "cp312-cp312-manylinux2014_x86_64",
        )

    def test_rejects_truncated_wheel_basename(self):
        with self.assertRaises(ValueError):
            m.wheel_tag("renamed.whl")


@unittest.skipUnless(os.getenv("LX_NATIVE_AUDIT_INPUTS"), "requires fixed public source captures")
class PinnedSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = m.read_inputs(Path(os.environ["LX_NATIVE_AUDIT_INPUTS"]))

    def test_three_original_cases_and_four_pinned_wheels(self):
        r = m.audit(self.raw)
        self.assertEqual(set(r["cases"]), {"wavelets", "jax", "torch"})
        self.assertEqual(sum(len(x["wheels"]) for x in r["cases"].values()), 4)
        for x in r["cases"].values():
            self.assertEqual(x["legacy_linux"]["state"], "succeeded")
            self.assertIs(x["legacy_linux"]["stop_observed"], True)
            self.assertEqual(x["legacy_linux"]["exit_code"], 0)
            self.assertEqual(x["legacy_native_wheel_transport"], "unsupported")
            self.assertEqual(x["current_v71_case_run_and_readback"], "not_established")

    def test_exact_api_dependencies_not_substitutes(self):
        c = m.audit(self.raw)["cases"]
        self.assertEqual(c["wavelets"]["native_requirements"], ["_cwt", "_dwt", "_pywt", "_swt"])
        self.assertIn("jaxlib.xla_client", c["jax"]["native_requirements"])
        self.assertIn("torch._C", c["torch"]["native_requirements"])
        self.assertEqual(c["jax"]["wheels"][0]["tag"], "py3-none-any")

    def test_historical_record_is_not_a_current_lx_run(self):
        r = m.audit(self.raw)
        self.assertEqual(r["guests_started"], 0)
        self.assertEqual(r["site_calls"], 0)
        self.assertEqual(r["status"], "blocked_pending_target_native_evidence")

    def test_byte_change_in_every_captured_source_fails(self):
        for name, original in self.raw.items():
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "pin mismatch"):
                m.audit({**self.raw, name: original[:-1] + b"\x00"})

    def test_missing_source_fails(self):
        missing = dict(self.raw)
        del missing["v71-acceptance.md"]
        with self.assertRaisesRegex(ValueError, "snapshot names"):
            m.audit(missing)
