import hashlib
import io
import json
import sys
from types import SimpleNamespace
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import cold_old1d_ci as ci


class IngressTest(unittest.TestCase):
    @staticmethod
    def proof(out, content=b"local transport fixture"):
        out.mkdir()
        (out / "c-common.o").write_bytes(content)
        (out / "common-receipt.json").write_text(json.dumps({
            "schema": "lx.pywt.common-object/v1",
            "state": "one_pinned_c_common_object",
            "object_bytes": len(content),
            "object_sha256": hashlib.sha256(content).hexdigest(),
            "linking": True,
        }), encoding="ascii")

    def test_proof_checks_same_bytes_not_just_exit_status(self):
        check = getattr(ci, "verify_common_product", None)
        self.assertTrue(callable(check), "no retained single-object validation")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "one"
            self.proof(out)
            with patch.dict(sys.modules, {"preflight_common": SimpleNamespace(
                    require_receipt=lambda p: json.loads((p / "common-receipt.json").read_bytes()))}):
                original = check(out)
            self.assertEqual(original["object_sha256"], hashlib.sha256(b"local transport fixture").hexdigest())
            (out / "c-common.o").write_bytes(b"local transport fixturE")
            with self.assertRaisesRegex(ValueError, "changed c-common"):
                check(out)

    def test_an_observed_scale_header_receipt_is_not_artificially_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "full-include-receipt"
            self.proof(out)
            rp = out / "common-receipt.json"
            row = json.loads(rp.read_bytes())
            row["dependencies"] = [["sdk_include", f"standard/headers/fixture-{i}.h", "f" * 64]
                                   for i in range(205)]
            rp.write_text(json.dumps(row))
            self.assertGreater(rp.stat().st_size, 16_384)
            with patch.dict(sys.modules, {"preflight_common": SimpleNamespace(
                    require_receipt=lambda p: json.loads((p / "common-receipt.json").read_bytes()))}):
                self.assertEqual(ci.verify_common_product(out)["dependencies"], row["dependencies"])

    def test_after_success_only_remainder_is_requested(self):
        self.assertTrue(callable(getattr(ci, "trial_ingress", None)), "missing fail-closed staged ingress")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            counts = {}
            prefix = frozenset({ci.upstream_source.NAME} | {f"prefix-{i}" for i in range(8)})
            rest = {f"rest-{i}" for i in range(12)}
            inputs = dict.fromkeys(prefix | rest, {})
            stages = []

            def acquire(_cache, selected, ledger, _deadline, net):
                self.assertIs(ledger, counts)
                stages.append(("fetch", set(selected), net))
                ledger.update({name: 1 for name in selected})
                return net - 3

            def gate(name, _cmd, work, _env, seconds, _initial):
                self.assertEqual(work, root)
                self.assertEqual(name, "preflight-c-common")
                self.assertGreater(seconds, 0)
                self.assertLessEqual(seconds, 100)
                stages.append(("single",))
                self.proof(root / "common-before-cold")

            with (patch.object(ci, "public_inputs", return_value=inputs),
                  patch.object(ci, "common_asset_names", return_value=prefix),
                  patch.object(ci, "fetch_guarded", side_effect=acquire),
                  patch.object(ci, "phase", side_effect=gate),
                  patch.object(ci, "new_transfer_ledger", return_value=counts),
                  patch.dict(sys.modules, {"preflight_common": SimpleNamespace(
                      require_receipt=lambda p: json.loads((p / "common-receipt.json").read_bytes()))})):
                ci.trial_ingress(root, {}, time.monotonic() + 2400, 1, lambda cap: [str(cap)])
            self.assertEqual(stages[:2], [("fetch", set(prefix), 160), ("single",)])
            self.assertEqual(stages[2][:2], ("fetch", rest))
            self.assertGreaterEqual(stages[2][2], 12)
            self.assertLessEqual(stages[2][2], 145)
            self.assertEqual(set(counts), set(inputs))

    def test_no_later_download_on_missing_receipt_even_when_child_exits_zero(self):
        self.assertTrue(callable(getattr(ci, "trial_ingress", None)), "missing fail-closed staged ingress")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            used = []
            prefix = frozenset({ci.upstream_source.NAME} | {f"prefix-{i}" for i in range(8)})
            rest = {f"rest-{i}" for i in range(12)}

            def fetch_once(_cache, selected, _counts, _deadline, net):
                used.append(set(selected))
                return net - 3

            with (patch.object(ci, "public_inputs", return_value=dict.fromkeys(prefix | rest, {})),
                  patch.object(ci, "common_asset_names", return_value=prefix),
                  patch.object(ci, "fetch_guarded", side_effect=fetch_once),
                  patch.object(ci, "phase", return_value=None)):
                with self.assertRaisesRegex(ValueError, "missing preflight object or receipt"):
                    ci.trial_ingress(root, {}, time.monotonic() + 2400, 1, lambda cap: [str(cap)])
            self.assertEqual(used, [prefix])

    def test_real_copy_logic_spans_two_stages_without_refetch(self):
        self.assertTrue(callable(getattr(ci, "new_transfer_ledger", None)), "missing cumulative transfer ledger")
        src = ci.upstream_source.NAME
        fixed_a, fixed_b = "A.bin", "B.bin"
        content = {src: b"SOURCE", fixed_a: b"abcdefgh", fixed_b: b"xy"}
        urls = {src: ci.upstream_source.URL, fixed_a: "https://github.com/one", fixed_b: "https://github.com/two"}
        pins = {n: {"url": urls[n], "sha256": hashlib.sha256(v).hexdigest()} for n, v in content.items()}
        sizes = {n: len(content[n]) for n in (fixed_a, fixed_b)}
        hits = []

        class Reply(io.BytesIO):
            status = 200
            def __init__(self, n):
                super().__init__(content[n])
                self.url = urls[n]
                self.headers = {"Content-Length": str(len(content[n]))}
            def geturl(self):
                return self.url

        class Connector:
            def open(self, req, timeout):
                name = next(n for n, u in urls.items() if u == req.full_url)
                hits.append(name)
                return Reply(name)

        def source_copy(response, out, allowance):
            return ci.copy_validated(response, out, allowance, None,
                                     lambda _p, sha: {"archive_sha256": sha})

        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            ledger = ci.new_transfer_ledger()
            with (patch.object(ci, "public_inputs", return_value=pins),
                  patch.object(ci, "SIZES", sizes),
                  patch.object(ci, "UNKNOWN_SIZE", {src}),
                  patch.object(ci, "TRANSFER", 20),
                  patch.object(ci, "build_opener", return_value=Connector()),
                  patch.object(ci, "copy_committed", side_effect=source_copy)):
                ci.fetch(cache, {src, fixed_a}, ledger)
                self.assertFalse((cache / fixed_b).exists())
                ci.fetch(cache, {fixed_b}, ledger)
                with self.assertRaisesRegex(ValueError, "invalid or repeated public asset selection"):
                    ci.fetch(cache, {fixed_b}, ledger)
            self.assertEqual(hits, [src, fixed_a, fixed_b])
            self.assertEqual(ledger, {n: len(b) for n, b in content.items()})
            self.assertEqual((cache / fixed_b).read_bytes(), content[fixed_b])
