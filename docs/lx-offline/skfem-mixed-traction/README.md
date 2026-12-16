# Original scikit-fem mixed-boundary plane-strain traction

Genuine scikit-fem 11.0.0 vector P1 elasticity with a fixed left
edge, body load, and varying traction on the other three edges.
Uses the exact [scoped original source bundle](../skfem-elastic-patch/)
and unchanged v35 WASI native/stdlib pairing. The analytic benchmark
is a manufactured square, **not a general convergence rate, material
law claim, or hosted production test**.

For the declared Lamé parameters, continuum displacement is
`u=(x²/50, xy/100)`. The tractions are `σn` from the same continuum,
and the body load is `−div σ = (−0.2825, 0)`. A separate stdlib-only
oracle constructs each constant gradient and stiffness entry in exact
rational arithmetic, includes consistent body and affine edge forces
(edge nodal weight L(2t_i+t_j)/6), and solves the discrete system with
its own elimination. The continuum strain energy is 33/16000=0.0020625.

| Mesh divisions per side | Free DOFs | Strain energy | Max nodal displacement error vs continuum |
| --- | ---: | ---: | ---: |
| 2 | 12 | 0.001954506523893098 | 0.003034137567266554 |
| 4 | 40 | 0.0020342647080668274 | 0.0011516157794148247 |

Both meshes' nodal displacement components (34 nodes), all eight clamp
reaction vectors, mean stress, external work and discrete residual
agree with independent rational references. Largest displacement
difference is 5.031e-17, clamp reaction difference 4.733e-17, mean stress
difference 5.552e-17, and energy difference 8.674e-19 in consistent fixture
units. The signed clamp resultant is (0, −7/800). These two cases show
the expected refinement trend for this exact manufactured load only.

One ordinary local job, one claim, observed stop, exit 0, two equal
read-only result recoveries, 411,741,722 of 650M fuel, 96 MiB cap, 3.033 s.
Host and guest records are both included; floating-point output is not
claimed byte-identical across host and WASI. No runtime, permissions,
binaries or Sites changes.

Rebuild input with `python pack-project.py`; dependency reproduction
uses the original 119-member [recipe](../skfem-elastic-patch/).
Verify the retained result without starting another guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

Project: `ddc08efb9389de151354d9f70f7fdbd26e1b7e4f9a5d2bc4e74af65111c7df47`.
Dependency: `03eae70e883ce797a009e48ca7211bd50b29570018e46b1ffead528e193c0a4e`.
START: `6beeb6640dd97c88341e7828f9e6d80d7e845e1b0b1aaf3a945057355bd01c0d`.
Terminal: `97db8a5d1e2cb02b1f23e730a13069f9356da104b360074fcb7a160291e03fcd`.
Stdout: `741cc0a2d203323e12f32c753116330104d77601aea4ccc8231992441e4d4786`.
