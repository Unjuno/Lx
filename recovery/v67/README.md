# L1 v67: import pinned dependencies in inline CPython

Run `bash recovery/restore-v67.sh PRIVATE_SITE_PROJECT_ID EMPTY_DIRECTORY`.
It recreates the source and packaged runtime, not a deployed Site, installed
MCP connector, or stored private inputs.

Register a normalized ZIP of compatible pure-Python package files on L1 with
`runner_dataset_put` or the small-file transfer path. Each ZIP is limited to
256 KiB compressed, 128 entries, 2 MiB expanded. Native extensions, wheel
installation, path escapes, special entries and encrypted ZIPs are not supported.
Use ordinary Python `import` and pass the stored SHA-256 IDs (up to three,
ordered) as `inputs.dependency_ids` on the existing
`runner_submit_site_wasi` operation; no project archive or redeployment is
required. The original source and dependency IDs are recorded in the
execution manifest. Larger CPU jobs still need an explicit decomposition;
this update does not extend the time, fuel or memory allowance.
