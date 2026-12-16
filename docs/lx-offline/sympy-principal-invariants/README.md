# Original SymPy inverse calibration of planar principal values

For a real symmetric planar tensor, its trace and determinant constrain
the two principal values. This fixed-data profile uses original SymPy
1.14.0 lexicographic Gröbner basis over QQ and exact Poly.real_roots.
It recovers values, not principal directions, and accepts only the
three supplied rational cases, not arbitrary formulas.

| Trace, determinant | Eliminant | Discriminant | Ordered real pairs (multiplicity) |
| --- | --- | --- | --- |
| 7, 10 | y²−7y+10 | 9 | (5,2), (2,5), each 1 |
| 6, 9 | y²−6y+9 | 0 | (3,3), 2 |
| 2, 5 | y²−2y+5 | −16 | none |

The independent stdlib oracle substitutes x=s−y into xy=p to derive
y²−sy+p, computes the discriminant exactly, and checks each real pair
against the original constraints. A negative discriminant excludes
every real pair: the complex algebraic solutions do not represent
principal values of a real symmetric tensor. Both original generators
reduce to zero in each retained basis.

One ordinary offline LX project execution, one claim, observed physical
stop and two identical read-only results. Exit 0, empty stderr,
239,148,777 of 650M fuel at unchanged 96 MiB cap. Saved 321-byte output
matches original host SymPy. These fixed cases do not establish broad
root isolation support or hosted Sites compatibility.

`python pack-project.py` reconstructs the pinned admitted input.
Recheck the saved stdout without rerunning a guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

START: `3d0f1e6bb7cd34c0a7527934a3a98ecab6106b8863ed0a0d7062f9b87133235f`.
Terminal: `b6fd89191ada53dda3668f6295c285c873109ba8658da660fc354135bcbdc57d`.
Stdout: `b5f3954bfdb69221406ac0742890d4dbc19c7f57c4ca2c8d355b5efff485bc9c`.
