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
TYPE = section(1, b"\1\x60\0\0")
CODE = section(10, b"\1\x18\0" + b"\1" * 22 + b"\x0b")
DATA_RAW = b"\1\0\x41\0\x0b\x0c" + b"\0" * 12
DATA = section(11, DATA_RAW)
LINK = custom("linking", b"\2\x08\x0b\2\0\x10\0\1\2\1d\0\0\x0c")
CODE_RELOCS = custom("reloc.CODE", b"\1\1\0\2\0")
DATA_RELOC_BODY = b"\2\1\x05\x06\1\x7f"  # One i32 memory relocation; signed addend -1.
DATA_RELOCS = custom("reloc.DATA", DATA_RELOC_BODY)
# Structural parser fixtures only. These are not evidence of executable code.
BASE = HEADER + TYPE + CODE + DATA + LINK
VALID = BASE + CODE_RELOCS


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

    def test_optional_data_relocations(self):
        for raw, expects in [
                (VALID, False),
                (VALID + custom("reloc.DATA", b"\2\0"), True),
                (VALID + DATA_RELOCS, True),
                (VALID.replace(b"\x0a\x1a", b"\x0a\x9a\x80\x80\x80\0"), False),
                (VALID.replace(DATA, section(11, b"\1\1\x0c" + b"\0" * 12)), False),
                (VALID.replace(DATA, section(11, b"\1\2\0\x41\0\x0b\x0c" + b"\0" * 12)), False)]:
            with self.subTest(expects=expects):
                self.assertEqual(gate.check_sections(raw), [
                    "linking", "reloc.CODE", *(["reloc.DATA"] if expects else [])])

    def test_custom_data_relocation(self):
        fixture = VALID + custom(".debug_info", b"\0" * 8)
        raw = fixture + custom("reloc..debug_info", b"\5\1\x09\0\0\0")
        self.assertIn("reloc..debug_info", gate.check_sections(raw))
        with self.assertRaisesRegex(ValueError, "custom relocation target"):
            gate.check_sections(raw.replace(b"reloc..debug_info", b"reloc..debug_line"))

    def test_reject_malformed_sections(self):
        bad = [
            b"", HEADER, VALID[:-1], VALID + b"\0\xff\xff\xff\xff\xff",
            VALID + b"\0\x81", BASE, VALID + LINK, VALID + DATA,
            VALID.replace(DATA, b""),
            VALID.replace(DATA, section(11, b"\0")),
            VALID.replace(DATA, section(11, b"\1\3")),
            VALID.replace(DATA, section(11, b"\1\2\1")),
            VALID.replace(DATA, section(11, DATA_RAW.replace(b"\x0b", b"\x0a", 1))),
            VALID.replace(DATA, section(11, DATA_RAW[:-1])),
            VALID.replace(DATA, section(11, DATA_RAW + b"\0")),
            VALID.replace(LINK, custom("linking", b"\1\x08\x04\1\0\x10\0")),
            VALID.replace(LINK, custom("linking", b"\2\x08\x04\3\0\x10\0")),
            VALID.replace(LINK, custom("linking", b"\2\x08\x04\1\0\x10")),
            VALID.replace(CODE, section(10, b"\1\2\0\x01")),
            HEADER + TYPE + CODE + DATA + section(12, b"\2") + LINK + CODE_RELOCS,
        ]
        for raw in bad:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                gate.check_sections(raw)

    def test_reject_malformed_relocations(self):
        bad_code = [
            b"\2\1\0\2\0",                  # wrong target
            b"\1\0",                       # no code relocations
            b"\1\1\0\2",                  # truncated index
            b"\1\2\0\2\0",                 # count exceeds entries
            b"\1\1\x7f\2\0",               # unknown type
            b"\1\1\0\1\0",                 # relocation in the vector header
            b"\1\1\0\x18\0",               # relocation past function end
            b"\1\1\0\2\2",                 # symbol index out of range
            b"\1\1\6\2\1",                 # type index out of range
            b"\1\2\0\x0a\0\0\2\0",         # descending offsets
            b"\1\2\0\x02\0\0\6\0",         # overlapping byte ranges
            b"\1\1\0\2\0\0",               # trailing byte
        ]
        bad_data = [
            b"\1\1\x05\x06\0\x7f",         # wrong target
            DATA_RELOC_BODY[:-1],          # truncated signed addend
            DATA_RELOC_BODY[:-1] + b"\xff\xff\xff\xff\x0f",  # signed overflow
            b"\2\1\x05\x05\0\0",           # before the data payload
            b"\2\1\x05\x10\0\0",           # beyond the data payload
            b"\2\0\0",                     # trailing byte after empty table
        ]
        for raw in [BASE + custom("reloc.CODE", x) for x in bad_code] + [
                VALID + custom("reloc.DATA", x) for x in bad_data] + [
                VALID + CODE_RELOCS, VALID + DATA_RELOCS * 2,
                VALID + custom("reloc.OTHER", b"\1\0")]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                gate.check_sections(raw)

    def test_symbols(self):
        raw = "\n".join("        U " + name + ("int)" if name.endswith("(") else "")
                        for name in gate.NEEDED)
        gate.check_symbols(raw.encode())
        for name in gate.NEEDED:
            with self.subTest(name=name), self.assertRaises(ValueError):
                gate.check_symbols(raw.replace(name, "missing").encode())
