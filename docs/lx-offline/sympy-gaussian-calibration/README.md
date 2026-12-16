# Original SymPy independent Gaussian calibration

The fixed nonlinear response is Z=X+XY+Y² for two independent Gaussian
inputs. Original SymPy 1.14.0 Normal and E provide exact univariate
moments and Poly provides the multivariate algebra. The project combines
moments using independence; this is not a generic multivariate
integration, correlated-input, or arbitrary-formula implementation.
A direct multivariate host trial returned unsimplified involving erf/erfc and is not evidence for this profile.

| Input means (X,Y) | Input standard deviations (X,Y) | E[Z] | Var(Z) | Cov(Z,X) | Cov(Z,Y) |
| --- | --- | ---: | ---: | ---: | ---: |
| (1,−1) | (2,1) | 2 | 7 | 0 | −1 |
| (0,2) | (1,3) | 13 | 324 | 3 | 36 |

Original Normal rejects the fixed zero-standard-deviation case.
The independent stdlib oracle checks every moment twice: exact Fraction
arithmetic by binomial expansion of normal moments and a numerical 3×3
tensor product using standard-normal nodes −√3, 0, √3 and weights
1/6, 2/3, 1/6. This integrates through degree five in each axis, which
covers all polynomials used for the four outputs. Agreement tolerance
for the numerical check is 1e-10; the rational check is exact.

Ordinary offline LX: one claim and run, observed stop, two identical
read-only recoveries, exit 0, empty stderr, 370,103,535 of 650M fuel
under unchanged 96 MiB. The 247-byte saved stdout matches upstream host
SymPy byte-for-byte. No binaries or hosted Sites validation.

`python pack-project.py` reconstructs the exact admitted input ZIP.
Recheck the saved output without rerunning a guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

START: `f379f403e3fb89e57824eccf1606227354c79d4d72b065871e6fa7820a0a8af7`.
Terminal: `3f7654ab337089e06eba55cfe489e925ec88ced5762043930d77ce1530591669`.
Stdout: `6bd75871a2ee3a3db7c1a1a87ca8cadf5d1b0a30dcd4ead896a5f270cc700357`.
