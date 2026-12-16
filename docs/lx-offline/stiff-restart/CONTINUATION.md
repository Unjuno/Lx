# Data-only continuation contract

This is a local preparation and audit step, not a hosted authentication layer or a guest launcher. It supports a first segment or any later certified segment. Keep the prepared project and the exact accepted and terminal JSON files from the trusted LX connection. Record their SHA-256 checksums when you save them, separately from the files; do not derive expected checksums from files you already suspect were altered.

```sh
tool=docs/lx-offline/stiff-restart/continuation_contract.py
python3 -IB "$tool" next PREPARED ACCEPTED.json TERMINAL.json NEW_OUTPUT_DIR \
  --expected-accepted-sha256 SAVED_ACCEPTED_DIGEST \
  --expected-terminal-sha256 SAVED_TERMINAL_DIGEST --times 3.4 4.2 5.5 7.5
python3 -IB "$tool" verify PREPARED ACCEPTED.json TERMINAL.json NEW_OUTPUT_DIR \
  --expected-accepted-sha256 SAVED_ACCEPTED_DIGEST \
  --expected-terminal-sha256 SAVED_TERMINAL_DIGEST
```

`next.json` is the exact UTF-8 input for the [ordinary project flow](README.md). `link.json` has schema `lx.continuation-link/v1` and binds both receipt-byte hashes, predecessor job ID, runtime/build, project ID, request fingerprint, input and stdout hashes, checkpoint SHA-256 and exact continuation-input SHA-256. Retain both files and the trusted receipts. `verify` regenerates both and requires an exact match before submission. Its hashes are integrity bindings, not signatures or access control.

Continuation times must be strictly after the predecessor endpoint and within the existing model horizon. From a later segment, a new checkpoint comes from that segment's authenticated endpoint and preserves the original input binding; no preceding segment is run again. Use a new stable request ID per new segment. If submit acknowledgement or stop is unknown, recover the original job read-only rather than guessing, reusing its state, or replaying it.

The tests use the two already executed guest receipts. They verify byte-identical A→B reconstruction and prepare a third segment from B without launching it; they reject changed receipt checksums, swapped jobs, forged state even with recomputed hashes, foreign model, rewound time, unknown stop, and extra executable-like fields. They parse inputs strictly as data and never launch a guest. The WASI workload and the two historical receipts are unchanged.

```sh
python3 -B docs/lx-offline/stiff-restart/test_continuation_contract.py
```
