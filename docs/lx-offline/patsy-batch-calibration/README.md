# Original Patsy batch calibration

Genuine Patsy 1.0.3 stateful `DesignInfo`, sum contrasts and centering,
paired with NumPy least squares. A fixed trusted formula in main.py
creates nine training rows and reuses its fitted design for four holdout
rows. Inputs cannot supply formulas or code. No claim is made of
arbitrary Patsy formulas, DesignInfo persistence across processes,
general model accuracy, or a hosted Sites rollout.

Exact named columns and every element of the 9×6 and 4×6 matrices
match the independent rational oracle. It forms design rows from
sum-contrast vectors A=(1,0), B=(0,1), C=(−1,−1) and solves its
normal equations with Fraction arithmetic. Training mean 1 is
reused (holdout mean 1.25). Coefficients are [13, 2, −1, 3, −1, 0.5]
with max error 1.777e-15; predictions [26, 5, 19, 1.5] have max
error 7.106e-15. Patsy's held-out matrix builder rejected batch D.

The [official PyPI release wheel](https://pypi.org/project/patsy/1.0.3/)
is 233,318 bytes, SHA-256
`d3dbebe8fd5f46e29912d030b63c6268647b59bf788a99e2af28a30234cf357c`.
All 23 selected original files and unchanged BSD notice reproduce
their wheel RECORD and official [tag
commit](https://github.com/pydata/patsy/tree/175b151b3360fc38cf165189f01e96fa6df697f8)
`175b151b3360fc38cf165189f01e96fa6df697f8`. Reduced host output equals
full official-wheel host output byte-for-byte. The host baseline
and guest output are separately retained and do not have to be
byte-identical across architectures.

The deterministic 24-member dependency ZIP is 114,064 bytes on Python
3.12.16/zlib 1.4. Run `python pack-deps.py WHEEL source-manifest.json
closure.json dependencies.zip` and `python pack-project.py`.
The original ordinary runtime archive validator accepted both bundles.
The v35 WASI pair is unchanged (see [prior scoped scientific
workflow](../skfem-elastic-patch/)). One guest claim observed stop and
exit 0, with two equal read-only results, 159,926,309 of 650M fuel,
96 MiB cap, 1.691 s. No binaries or Site updates.

Recheck the retained output without executing Patsy:
```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

Project: `2b8db3e2f10f4134afe6c7c1f0033b1661550c819606f9dad530c2ee8dc307a5`.
Dependency: `cd7481f6fc57fc30d407fca1f108cb3b7c9172330579429d178ec32edb919581`.
START: `06710881e96c304140e84fafb1687f6480bc83e651a4fd68941034f3b411ccca`.
Terminal: `35365750621c1dcbe0be2e0c92d9849b02575ce8ff391987eab1905a3f204299`.
Stdout: `fda78918e3f573c155ed644f1a126b2dd23cacef14db090dbb3c5fe94d54ed08`.
