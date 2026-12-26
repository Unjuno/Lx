# NumPy core and genuine Linalg: WASIp1 source-preflight

This is an **incomplete, source-only preflight**, not a runnable NumPy distribution or an executable build recipe. The lock records 138 distinct source roles and their measured input SHA-256 pins from a separately performed local build. The stock-source Git identity and full transitive source/transform/tool/license locks have not been completed. No raw generated source, native binaries, Wasm, link maps, private workspace locations, or operator data are included.

## Scope

- CPython 3.13.18, genuine pinned NumPy 2.2.6, WASI SDK34 noEH profile. CPython's measured corrected static configuration uses the stock dynload stub, explicit no-dlopen cache results and no `-ldl`. This is not a claim that every configure macro has been measured.
- NumPy used a **derivative Meson graph** with genuine bundled Linalg fallback (not a vanilla upstream configuration). It includes core 128 translation roles and Linalg 10, of which 112 are stock inputs and 26 are generated. Eleven template-generator edges are identified; fifteen configured baseline generated-input mechanisms still need a reproducibility lock. The separately compiled native wrapper is `_umath_linalg`; `lapack_lite` is not certified by this eager-import scope.
- Separate measured local evidence: core18 + Linalg2 ordinary archives, strict static link RC0, generated Wasm 34,600,803 bytes, map 6,906,516 bytes, independent exact current three-artifact verification of 41,533,711 bytes. The module has 40 typed WASIp1 imports, 21 selected callable definitions, 22 map owner/address rows including a 624-byte inittab extent, 17,087 CODE frames, funcref table min/max 11,247, initial nonshared memory 67 pages. A current engine accepted validation and Module construction and reflected the same 40 imports and two exports. There was **no Instance creation, start, actual NumPy import, guest execution or scientific output**.
- The planned isolated CPython entry registers both real dotted native names and uses supplementary NumPy add/solve checks. Those checks have not run and are not the original legacy SciPy solve + Pandas groupby case. The bundled f2c ABI is not a general SciPy/PySCF BLAS/LAPACK substitute.

## Use offline

From the common recipe directory:

```text
python -IB run-recipe.py check numpy-core-linalg-real-import-wasip1
python -IB run-recipe.py test numpy-core-linalg-real-import-wasip1
python -IB run-recipe.py run numpy-core-linalg-real-import-wasip1 verify_source.py -- plan
```

The plan command verifies exact lock bytes, schema, unique role/source paths, partition counts and explicit missing prerequisites. The `verify` command intentionally returns HOLD (exit 2) without opening operator source or invoking a compiler. The included tests demonstrate deterministic schema and refusal behavior, not scientific execution or reproducibility.

## Before any complete source verification

Finish official per-file Git and transitive source/header/template locks, the deterministic derivative transform, all generator mechanisms and host/target tool identities, and upstream license/notice locks. Respect the CPython/NumPy/WASI SDK and bundled component licenses; this package does not redistribute their source or notices. Revalidate a complete source lock independently, then use a separately scoped build and full-engine/guest admission. A future genuine RO runner must bind the exact validated module and verified package/stdlib files, and real guest execution needs separate approval. Nothing in this preflight enables or qualifies an LX Site.
