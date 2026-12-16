"""Run: python3 -B -m unittest test_serial_probe_v2 (no compiler or network)."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import sys

import serial_probe_v2 as gate


def section(kind, payload):
    return bytes((kind, len(payload))) + payload


def custom(name, payload):
    return section(0, bytes((len(name),)) + name.encode() + payload)


HEADER = b"\0asm\1\0\0\0"
BASE = (HEADER + section(10, b"\1\2\0\x0b") + section(11, b"\1\1\1\x01")
        + custom("linking", b"\2\1"))
# Structural parser fixtures only. These are not evidence of executable code.
VALID = (BASE + custom("reloc.CODE", b"\0\1\0\0\0")
         + custom("reloc.DATA", b"\1\1\0\0\0"))


class SerialProbeTests(TestCase):
    def test_no_execution_by_default(self):
        with patch.object(sys, "argv", ["probe", "source", "sdk"]), \
                patch.object(gate, "pinned", return_value=b"stub"), \
                patch.object(gate, "admit") as admit, \
                patch.object(gate.subprocess, "Popen") as child, \
                patch("builtins.print") as output:
            gate.main()
            child.assert_not_called()
            self.assertEqual(admit.call_count, 2)
            self.assertTrue(all(c.args[-1] is None for c in admit.call_args_list))
            self.assertIn('"compiler_runs": 0', output.call_args.args[0])

    def test_probe_and_command(self):
        self.assertEqual(gate.sha(gate.PROBE), gate.PROBE_SHA)
        self.assertIn("--target=wasm32-wasip1", gate.BUILD)
        self.assertEqual(gate.BUILD[-4:], ["-c", "train.cc", "-o", "train.o"])
        self.assertNotIn("-fopenmp", gate.BUILD)
        self.assertEqual(gate.INSPECT[1:], ["--demangle", "--undefined-only", "train.o"])

    def test_mismatched_pin(self):
        fixture = Path(__file__)
        for size in [0, fixture.stat().st_size]:
            with self.assertRaises(ValueError):
                gate.pinned(fixture, size, "0" * 64)

    def test_sections(self):
        for raw in [VALID, VALID.replace(b"\x0a\x04", b"\x0a\x84\x80\x80\x80\0")]:
            self.assertEqual(gate.check_sections(raw), ["linking", "reloc.CODE", "reloc.DATA"])

    def test_section_rejections(self):
        for raw in [b"", HEADER, VALID[:-1], VALID + b"\0\xff\xff\xff\xff\xff",
                    VALID + b"\0\x81", BASE, VALID.replace(b"CODE\0", b"CODE\1"),
                    VALID.replace(b"DATA\1\1", b"DATA\1\0"),
                    VALID.replace(b"linking\2", b"linking\1"),
                    VALID + custom("linking", b"\x02\x01")]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                gate.check_sections(raw)

    def test_symbols(self):
        raw = "\n".join("        U " + name + ("int)" if name.endswith("(") else "")
                        for name in gate.NEEDED)
        gate.check_symbols(raw.encode())
        for name in gate.NEEDED:
            with self.subTest(name=name), self.assertRaises(ValueError):
                gate.check_symbols(raw.replace(name, "missing").encode())
