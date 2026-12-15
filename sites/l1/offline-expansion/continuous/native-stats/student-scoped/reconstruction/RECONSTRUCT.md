# LX bounded Student-t offline profile

Local profile identifiers: native-151 (b57f044a), scipy-stats-student-bounded (57c1202c), fixture student3-double-slope-v3 (934e250d). These are descriptive IDs, not deployed Site revisions.

| Asset (not in this text bundle) | Bytes | SHA-256 |
|---|---:|---|
| Metered WASM | 61794235 | b57f044afec7fead569bba1f87a35d5c13529724ed2d1ed615cbe321d3388350 |
| Bounded Python ZIP | 18668972 | 57c1202c690f6456dd70efc59d5fce4c65fe9ebe19b60abc68e6698a6dec5fb2 |
| Original 151 Python ZIP | 18674473 | 138418f6e7ff380309f35d04ee5cf0e2f93a13d31b00fe350f79465095a222f2 |

The local binaries were verified before execution and lost again when scratch reset. Do not treat their hashes as a download location. Earlier source prerequisites are pinned below. The runner archives and compiled inputs are not included.

## Reconstruction

1. At Unjuno/Lx commit bd3dc7bf7d1a7f17c4d07db6941322e45f943fdb, use sites/l1/offline-expansion/native-linprog/relink and fft-acceptance. Restore the archived build inputs named in their READMEs. Apply both pack.py recipes; the 137 ZIP expands to SHA 0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d. Recover the native predecessor and follow bulk-intake/scipy-stats-on-highs-fft then bulk-intake/scipy-stats-146-link under the same directory. Use their manifest gates; do not substitute Linux wheel binaries.
2. On exact 146, append (in order) scipy.interpolate._fitpack, _dierckx, _ppoly, _interpnd and scipy.spatial._qhull to the existing constructor using the same package-context wrappers and fatal-on-failure append checks. Follow scipy-interp/narrow-link/relink_interp_v5.py for archive/sidecar pins; reuse existing Qhull, OpenBLAS and g77 flags. Add lib__fitpack.a and its pinned thin member. No changes to existing 146 mappings, 43 typed WASI imports, 40/96 MiB memory, or 16 MiB stack. Unmetered target SHA 861734a77743af0613868109ff7b919bcd3634ff99952c45180a45738b8bf9ae; stripped SHA 697a8df546ba9c246531dfc4ee19f71ea6c3544b5733f22805e13435f73f8304. Use the canonical serial WABT 1.0.39 pipeline from scipy-stats-146-link for the final target. Expect 67310 entry and 107516 loop hooks. Validate WASM and require the final hash above.
3. Append the five reviewed Python interpolation modules from the narrow-link recipe, exact upstream scipy/interpolate/_fitpack2.py, and a focused initializer exporting BSpline, interp1d, RectBivariateSpline and InterpolatedUnivariateSpline. Preserve existing cKDTree initializer and all other ZIP members. The exact original 151 ZIP is the required input to pack.py here. This bundle does not include the archived compiler inputs or a standalone 151 native build driver.
4. Run python3 -I -B pack.py ORIGINAL151.zip bounded_stats_init.py OUTPUT.zip. The profile changes only scipy/stats/__init__.py, preserving the other 2766 compressed local records. Verify the output SHA, not just its file name.

## Eligibility and observed results

Only the archived offline CPython 3.15.2 / SciPy 1.18.1 bounded profile is qualified, with original 650M fuel and 96 MiB caps. Public sem and t are identical to their respective genuine SciPy objects. The fixture exercised sem, t.interval and t.ppf; fit, gmean, Barnard/Boschloo, other distributions, statistical tests, QMC, other t methods/backends and arbitrary inputs are not qualified. This is not a full scipy.stats replacement or a hosted deployment. Do not replay any unknown-status job.

Input [0,1,3,4], df=3, coverage 0.959480673646166, analytic interval 2±sqrt(10). Observed SEM 0.9128709291752769, critical t 3.464101615137757, interval [-1.1622776601683786,5.162277660168382], max error 1.7763568394002505e-15. One offline guest; exit 0, no stderr/trap; 612529329 fuel, 8202 ms. UTC terminal 2026-12-15T17:26:57.910Z; stdout SHA d0dcff8ce54a400522dc57d318494aca1005d421b9749bfd7b8afaa522457c7f. The prior full receipt was not retained across this reset.
