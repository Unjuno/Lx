# Original SymPy coupled Lagrangian mechanics

SymPy 1.14.0 public `sympy.physics.mechanics.LagrangesMethod` derives
a fixed nonlinear two-degree-of-freedom Lagrangian. The kinetic energy
includes cross inertial coupling; the potential includes quadratic
coupling and a quartic term in x. All input is bounded integer sample
values, not expressions or executable model code. No claim is made
about arbitrary models, a numerical time integrator or hosted Sites.

The stdlib-only independent Fraction oracle derives exact matrices and
forcing coefficients:
- Mass `[[2, 1/2], [1/2, 3]]`.
- Force `(Fx-5*x+y-2*x^3, Fy+x-6*y)`.
- Stationary stiffness `[[5,-1],[-1,6]]`.
- Squared-frequency characteristic polynomial `(23/4)*lambda^2-28*lambda+29`.
- Three rational sample accelerations `(-171/184,425/368)`,
  `(40/23,-22/23)` and `(0,0)`, each with exact zero residual.

The official legacy wheels are SymPy 1.14.0 SHA-256
`e091cc3e99d2141a0ba2847328f5479b05d94a6635cb96148ccb3f34671bd8f5`
and mpmath 1.3.0
`a0b2b9fe80bbcd81a6647ff13108738cfb482d481d826cc0e02f5b35e5c88d2c`.
No wheel was injected; the retained v35 runtime already includes
the original releases. Member SHA-256 values are in runtime-source-pins.json.
The corresponding upstream source anchors are
[SymPy 1.14.0](https://github.com/sympy/sympy/tree/16fa855354eb7bcabd3fe10993841e03b1382692)
and [mpmath 1.3.0](https://github.com/mpmath/mpmath/tree/b5c04506ef0cd4a1f1213f8389ee21c9c3551582).
No native or runtime changes.

Ordinary local job observed one claim, exit 0, stop and two equal
read-only recoveries. Fuel 286,077,398 of 650M, 96 MiB cap, 2.747 s.
The verified 671-byte result is exact and byte-identical to the
independent original-package host execution (the rational oracle does
not import either package). `python pack-project.py` rebuilds the input.

Read-only verification with no guest:
```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

Project: `40c15863ce9d30aaf0c1ce9bf83e669948277d1ca3e30a6045f148793fa27f0e`.
START: `90cc0a5da5db0474ef4d183faa4f1b2f6d1b316226e3c0cd813c0537d5da96ec`.
Terminal: `088079b1a080c61536d28bc4be175afe6094b4f8a3b65e7ddcea6057ca76b4b5`.
Stdout: `8f68b067282bf9f746168dcf792c1318f9d72da944ed64be86fe23ec34ee4532`.
