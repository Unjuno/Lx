# L1 v66: one MCP start tool for small and indexed uploads

Run `bash recovery/restore-v66.sh PRIVATE_SITE_PROJECT_ID EMPTY_DIRECTORY`.
The script reconstructs the build only; existing private runtime objects and
job data are not in this repository.

Use `runner_transfer_stream_start` and take the part size from its
`chunk_bytes` field. It selects the previous compatible raw path up to 8 MiB,
or the [no-copy indexed path](../v65/README.md) for a larger accepted file.
Continue from `runner_transfer_status` and finish with
`runner_transfer_finish`. The full file need not be reread or recopied on the
indexed path. The 64 MiB configured limit does not establish support for that
size, for 1–2 GB inputs, or for jobs that require the whole file in guest RAM.
