Host only, no compile, link or guest.

```text
C/source/fixture/frame 2607b8f5c343f5c74a65585889cac9c6ce916267bcd79f378d605f04f5bf9a1e ee89ccf04490f3e9aec657072df3f8a1bcecab29fd4e5abfee55040b51cdf10b 8f891945f0d1a29b27a5e81219b779908d7e404cfb9a34086c9043fa4954f798 fa3b99221bb50cc7bb2ed3bf1c4a000a24e9f9905a5d12aeebe247d3d818253d
test_bad_output (__main__.Tests.test_bad_output) ... ok
test_exact (__main__.Tests.test_exact) ... ok
test_input (__main__.Tests.test_input) ... ok
test_inverse (__main__.Tests.test_inverse) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.002s

OK

```

Same exact-archive rule as the earlier bounded user QP. Admit only its nine known Preview 1 imports (including authenticated fd0 read), 128 KiB binary cap, ≤8 initial pages and exact 1,536 max pages, 32-bit unshared memory, no start section. Pin runner + input in separate guest START with 650M fuel, 20s, 2,000 B per output stream, no inherited terminal/env/network or filesystem, and stop upon failed independent KKT.
