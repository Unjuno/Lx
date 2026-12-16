# Original SymPy paraxial teaching optics

Verified ideal ray and Gaussian-beam propagation through two bounded
teaching layouts using SymPy 1.14.0 `FreeSpace`, `ThinLens`,
`GeometricRay`, `RayTransferMatrix` and `BeamParameter`. Input is fixed
bounded rational layout and test data, not equipment commands or
arbitrary expressions. This is an ideal paraxial educational model,
not a hardware calibration, performance claim, or Sites deployment.

The independent stdlib Fraction oracle composes the transfer matrix
analytically and computes the complex Möbius transform in rational
real/imaginary components. It checks determinant 1 and confirms the
positive imaginary component transforms as Im(q)/|Cq+D|². Results:

| Case | ABCD rows | Ray (height, angle) | Beam q |
| --- | --- | --- | --- |
| General | (−1/5, 13/50), (−4, 1/5) | (11/1000, −3/100) | 27/40 + 5i/8 |
| 2f imaging | (−1, 0), (−10, −1) | (−1/100, −3/20) | 1/50 + i/25 |

Both exact inverse round trips recover original ray (1/100, 1/20)
and q=i/20. Results are byte-identical to an original-package host
run. No equipment was controlled or queried.

The retained v35 native/stdlib pair is unchanged from [genuine symbolic
mechanics](../sympy-coupled-mechanics/); original SymPy 1.14.0 and mpmath
1.3.0 release/optics member digests are retained in runtime-source-pins.json.
Ordinary local job: one claim, physical stop observed, exit 0, two equal
read-only recoveries, 449,640,460 of 650M fuel, unchanged 96 MiB cap,
3.842 s. No binaries, permissions or runtime changes.

`python pack-project.py` reconstructs the admitted fixture ZIP.
Verify saved results without running a guest:
```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

Project: `12d8b56335547e6296b4f441ce4609189a9866407da107af6bdc48c4dae8e727`.
START: `0c6f6f8873a3837771ec98c9a879ededd518339c473ecb8977aacc127421a681`.
Terminal: `930e3d55e3ed0e2ca7a55725183f104cc28d4b62de9e0371ad23ea766410a122`.
Stdout: `9990cb146a30230c1b57e304bc085d49288421de53741c1981ec5b37d05d605b`.
