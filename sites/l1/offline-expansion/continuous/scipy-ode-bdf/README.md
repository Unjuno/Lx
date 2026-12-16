# Offline SciPy 1.18.1 BDF on a stiff two-state system

This test calls the public `scipy.integrate.solve_ivp(method="BDF")` with a constant dense Jacobian. It validates the exact compact ODE profile in [guest-receipt.json](guest-receipt.json), not Sites or all SciPy steppers.

The system is x′ = −x + 49y, y′ = −50y, with x(0)=2, y(0)=1. Its two rates differ by a factor of 50. Since (x+y)′ = −(x+y), independent references are y = exp(−50t), x = 3 exp(−t) − y. [The Decimal oracle](oracle.py) checks x, y and the slow mode at five points, version and reached-final-time status, and actual dense-factorization evidence (positive nlu with the supplied constant Jacobian).

Exactly one offline instance ran; exit 0, empty stderr, 274 evaluations, 28 LU factorizations, 15/15 comparisons, maximum state absolute error about 3.95e−6, 3.705 s elapsed in the local runner, 421,764,572/650,000,000 fuel, 96 MiB configured maximum (not measured usage). No throughput claim is implied.

For a fresh separately authorized attempt, verify the already pinned runtime artifacts and use an absent journal path in writable local storage. The runner arguments are `DONOR_WASM DONOR_STDLIB_GZIP fixture.py oracle.py ARCHIVED_LOADER FRESH_JOURNAL verify` for no-instance verification. In the same environment, use `run` in place of `verify` only after verifying no existing start and apply the fixed outer 20-second timeout with 2-second termination grace. Do not replay a started attempt without a known terminal result. This directory distributes text, not the runtime.
