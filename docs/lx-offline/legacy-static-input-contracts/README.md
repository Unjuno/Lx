# Static contracts for four exact legacy inputs

This small read-only utility extracts named fixture strings from the
two reviewed old source files at commit `eb36f74e482edd41fbb5911754a28160037a12a3`.
It verifies the original Git blob before comparing selected syntax of
the candidate. Neither input source is imported or executed.

- HiGHS: column bounds, cost and constraint in the first model, plus
  SciPy LP literal arguments. Recognizes the reviewed corrected helper only.
- Poisson: amplitude/functional, all three refinement levels, and the
  condensed P1 solve.
- SALib: exact input problem, sampling/analyzer seed and flags, and response.
- Control: exact time grid, transfer function and step response call.

This prevents accidental transcription errors, such as matching the
HiGHS scalar while silently dropping its upper bound and objective.
It is **not a semantic equivalence verifier**: it does not prove that
the checked calls execute in a candidate, what module received them,
runtime ABI compatibility, output correctness or hosted storage. Keep
the independent numerical/receipt gate. Do not run untrusted source
on the strength of this check. The distribution and operation ledgers
remain unchanged.

Provide a local exact original verifier file and the candidate source:

```sh
python3 -IB check_legacy_contract.py highs OLD_VERIFY_LINUX_CPU CORRECTED_HIGHS_WORKLOAD
```

For the bounded self-test, provide the original base/engineering files
and the reviewed four candidate files:

```sh
python3 -IB test_contracts.py --help
python3 -IB test_contracts.py BASE ENGINEERING HIGHS POISSON SALIB CONTROL
```

The saved check admitted four source cases and refused nine mutations.
Neither the old nor candidate input code ran, and no guest started.
