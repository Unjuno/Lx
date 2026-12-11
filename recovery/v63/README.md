# L1 v63: bounded resumable inputs

Use `bash recovery/restore-v63.sh PRIVATE_SITE_PROJECT_ID EMPTY_DIRECTORY`.
This rebuilds the source and artifact on top of v62; existing private runtime
objects still must be seeded separately. It does not publish the site or
restore private job and dataset contents.

The existing `runner_transfer_start` supports a total of up to 1 MiB.
Individual transfer chunks remain 64 KiB and `runner_dataset_run` still
loads at most 256 KiB per execution. After a disconnect, query
`runner_transfer_status` and resume the confirmed position. After all data
has been stored, `runner_transfer_finish` re-verifies the whole SHA-256 and
returns the immutable dataset ID. A conditional write cannot advance the
receipt if the existing content has the wrong size or hash. This version
does not verify larger datasets, memory budgets for whole-dataset algorithms,
or 1–2 GB transfers.
