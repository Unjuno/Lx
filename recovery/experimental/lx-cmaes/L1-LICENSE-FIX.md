# cmaes packaging correction

The original source ZIP reached L1 but was rejected before the user code ran: [evidence](../../../docs/evidence/l1-cmaes-0131-license-filename-rejection.json). The only incompatible entry had no extension. The updated builder changes exactly one archive destination, from `cmaes/LICENSE` to `cmaes/LICENSE.txt`. The upstream MIT text and all thirteen upstream Python modules are byte-for-byte unchanged. No L1 validation rule changes.

```
python test_l1_cmaes_package.py PINNED_SOURCE
python build_cmaes.py PINNED_SOURCE cmaes-fixed.zip
```

On Python 3.12.16 with zlib 1.3.2, the repeatable corrected ZIP is 50,217 bytes with SHA-256 `3a98e4b20d4865aebb48656d2513b3a35421e405bfd3b9e699ee4fa0369bf040`. The regression test fails on the original packer, verifies allowed suffixes and archive CRCs, compares all payload bytes to the pinned upstream input, and verifies repeat determinism. A separate clean-directory run proved that the optimizer is loaded through zipimport and reaches best 0.0000276364564592599 in 128 evaluations on the fixed objective. This local check does not establish L1 performance or importability. The failed ZIP should not be resubmitted.
