# Original Linux python-control first-order step response

The [legacy engineering case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L57-L61)
uses the genuine `control.tf([1],[1,1])` and
`control.step_response(..., T=numpy.linspace(0,5,101))` APIs. The program
above repeats this fixed textbook case and emits all 101 time/response pairs.
It does not certify hardware control, plotting, arbitrary systems, or the
full python-control API. The independent reference integrates
`y' + y = 1, y(0)=0` by the analytical formula `1-exp(-t)` at exact
rational times, using Decimal arithmetic and the original absolute
error cutoff of `1e-10`.

## Verified preparation

Provide the exact `control-0.10.2-py3-none-any.whl` specified by the original
engineering lock (SHA-256 `8f7b5c58f5ccd761a6c070e3dedceca4c53c7a9cf105fcc22caba7a67f99025a`).
The preparation and verification scripts do not download anything.

- `python3 -IB prepare.py /path/to/wheel` reports the reproducible project and
  read-only directory dependency IDs without writing files. Add
  `--write ABSENT_LOCAL_DIRECTORY` only to prepare a local copy.
- The runtime source subset keeps the original package Python files outside
  tests, plus original metadata and license. The license is unchanged and
  transported under the allowed `.txt` suffix. No numerical algorithm was
  modified and no native module is supplied. The directory form is
  1,331,154 bytes in 50 entries and passes the current L1 source parser,
  whereas a compressed package source ZIP exceeds the per-ZIP 256 KiB cap.
- `python3 -IB native_smoke.py /path/to/wheel /path/to/isolated-cache-directory`
  executes the project payload directly on native Python plus its installed
  NumPy/SciPy/Matplotlib and runs the independent checker. Matplotlib may
  write a font cache in that directory.

## Blocker on the current LX runtime

The publicly reproducible small SymPy donor identified by decoded ZIP SHA
`b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1`
has neither `scipy.interpolate` nor Matplotlib, and only three
`scipy/signal/` files. The inspected v71 source advertises a plotting
subset and `scipy.signal.windows`, not the full Signal or Interpolate
closures. Real `control` eagerly imports `scipy.interpolate.splev`,
`splprep`, and `scipy.signal.StateSpace`, `TransferFunction`,
`cont2discrete`, `tf2zpk` and `zpk2tf`. Passing the directory parser is
not passing these imports. Local native and separate public WASI evidence are not a formal L1 result.
No scope has deployed or uploaded any of these files.

A follow-on needs an LX-compatible WASI runtime and dependency closure with
genuine SciPy/Matplotlib modules in the same runtime, then an independent
review of all 101 produced points. Do not substitute a locally calculated
analytical result for the package or retry an unresolved hosted job.

## The same original API runs on a separate public WASI donor

A genuine python-control 0.10.2 step response completed on the pinned
**wasi-python 0.1.7 / Wasmtime 51.0.0** donor containing the real SciPy
Signal/Interpolate and Matplotlib modules. It used the same 772-byte project and
unchanged source files from the same hashed read-only directory package. The
one local guest returned all 101 points with no stderr in about 5.434 s; the
independent Decimal maximum error was `3.9143011e-16`. The Wasmtime fuel used
was 19,170,460,914 under a 24-billion cap; these units do not establish cost or
fuel consumption in LX's metering. The 192 MiB setting was a limit, not a
measurement of actual memory. A setup permission refusal preceded any guest.

[Saved donor terminal](public-wasi-evidence.json) is scoped scientific evidence,
not a production or current L1 compatibility claim. It did not use Sites
admission or storage. Recheck the saved result without an execution:

```sh
python3 -IB verify_saved_donor.py
```
