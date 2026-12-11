# L1 v65: indexed binary datasets

Use `bash recovery/restore-v65.sh PRIVATE_SITE_PROJECT_ID EMPTY_DIRECTORY`.
This recreates source and build artifacts, not a published Site or private R2 data.

Use `runner_transfer_index_start` and the owner-authenticated raw upload procedure in
[v64](../v64/README.md), with 4 MiB instead of 1 MiB per nonfinal block.
The server hashes each already-verified block before recording the next offset.
The same conditional checkpoint commits that offset, the immutable block
reference, and serializable SHA-256 state. `runner_transfer_finish` publishes only
a metadata index, after comparing the ordinary whole-file SHA-256. It does not
reread or recopy the dataset. Python reads the selected ranges directly from
the immutable blocks through the existing `runner_dataset_run` MCP tool.

The SHA-256 implementation is StableLib (MIT); exact upstream Git blob hashes
and the transformation are recorded in [SOURCE.json](vendor/SOURCE.json) with
its [license](vendor/LICENSE). No invented hash is used. Indexed ingress has a
64 MiB configured ceiling and still limits each guest read to 256 KiB. These
are not performance benchmarks or verification of the maximum. No 1–2 GB
support is claimed. Keep the owner-only audience; don't publish credentials.
