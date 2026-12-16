# Fresh, metered UMAP/HDBSCAN build

One guarded [build](native/guard-terminal.json) exited 0 after 53.104 s.
It rebuilt only the needed helper objects; all six bytes matched their
earlier object hashes. The three HDBSCAN kernel objects also matched.
The earlier classical binary was not relinked or used to certify the new run.

The [link receipt](native/link-terminal.json) records 33,185,065 bytes,
35,073 metered function entries, 73,634 metered loop entries and the
exact WASI signature digest. The [loader receipt](native/admission.json)
confirms 42 WASI imports, 640 initial / 1,536 maximum memory pages,
the fixed 650,000,000-fuel cap, and the input, project, runtime and binary
hashes.

**Zero guest instances and executions.** Module size and the configured
limits are observed; scientific correctness, actual fuel and elapsed
guest time are not yet measured. The WASM binary and machine-specific
working files are deliberately excluded.
