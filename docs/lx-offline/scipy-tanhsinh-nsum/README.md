# SciPy tanh–sinh integration and numerical sums

The [historical offline receipt](guest-terminal.json) records four cases in one WASI guest using original SciPy 1.18.1 `tanhsinh` and `nsum`. It used metered WASM `bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066`. Its exact v33 WASM is not included in the public recovery archive. The unchanged fixture's opening comment predates that run; the saved receipt records the real execution.

| Case | Independent reference | Absolute tolerance |
| --- | ---: | ---: |
| Log-domain Gaussian | −800 + log(π)/2 | 2e−10 |
| Square-root endpoint singularity | π/2 | 2e−10 |
| Finite stride sum | 5/34 | 2e−12 |
| Infinite telescoping tail | 1/64 | 2e−10 |

## Cold recovery of the verified public profile

From a fresh LX checkout, use Python 3 and Node **v24.24.0**. The public v38 parts supply an existing Linux-independent metered WASI module `fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096` and the exact 1,988-member raw special-function ZIP. The overlay adds the original SciPy source from commit [e4e854ea](https://github.com/scipy/scipy/blob/e4e854eaa8f18d807cd3496028e257e36caa93cc/scipy/integrate/_tanhsinh.py). Both the source SHA-256 and the resulting historical overlay SHA-256 `f5117df147ff477e1b796249a3c28352ae3dd2e055eaf75b4b667a8063f803e9` are enforced.

```sh
set -eu
work=$(mktemp -d)
recipe=docs/lx-offline/scipy-tanhsinh-nsum
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
curl -fLsS https://raw.githubusercontent.com/scipy/scipy/e4e854eaa8f18d807cd3496028e257e36caa93cc/scipy/integrate/_tanhsinh.py \
  -o "$work/_tanhsinh.py"
python3 -IB "$recipe/make_overlay.py" "$work/runtime/integration-base.zip" \
  "$work/_tanhsinh.py" "$work/integration.zip"
node "$recipe/run_once.mjs" "$work/runtime/ode.wasm" "$work/integration.zip" \
  "$recipe/fixture.py" "$work/runtime/loader.mjs" "$work/unused-journal" verify public-v38
```

`verify` must return `admitted: true` and `instances: 0`. It checks exact bytes, the module ABI and loader admission; it does not start a guest. The native module is different from the historical one, even though the Python overlay is byte-identical.

## Recorded public-v38 result

[One new offline guest](public-v38-validation/terminal.json) ran all four cases. It produced the same **782 stdout bytes** as the archived v33 guest (SHA-256 `67b4affa5122bf29d33af850acdb97644ce480733f8bb2dcfb4a75fa4cca12ed`). The independent rational/60-digit Decimal checks found absolute errors of 5.29e−18 (finite stride), 9.16e−15 (infinite tail), 9.99e−14 (log Gaussian), and 1.82e−15 (singular endpoint). No result differed from the historical reported value.

It stopped normally in 3.657 s in the local runner, with no stderr or trap, using 321,278,129 of 650,000,000 fuel. That is 504,221 fuel (+0.157%) more than the historical run. The 96 MiB memory figure is the configured cap, not peak usage. Use the **public-v38** profile for these verified offline workflows; retain **archived-v33** as the historical baseline. This does not establish a common runtime for every SciPy workflow.

To check the saved receipt again without instantiating a guest:

```sh
python3 -IB docs/lx-offline/scipy-tanhsinh-nsum/verify_equivalence.py
```

### Running a new test

For a separately authorized new equivalence test, reconcile any active or unresolved attempts first. Use a previously absent path in the durable run ledger, apply a 20-second outer timeout with 2-second termination grace, and replace `verify` with `run` (keep `public-v38`). The runner checks SciPy version, successful statuses, finite values and all four analytic bounds. It also compares each observed value to the immutable historical receipt with the same case-specific tolerance. It records both errors under `oracle`. A start without a terminal is unresolved; do not retry or choose another journal to evade it. The archived profile remains accessible as `archived-v33` with its original exact WASM and overlay pins.

No Sites changes or blanket SciPy support follow from this procedure.
