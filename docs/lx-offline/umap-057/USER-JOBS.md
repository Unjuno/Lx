# Run the dense UMAP–HDBSCAN profile with numeric data

The [one-shot WASI example](user-receipt/terminal.json) embedded a
shuffled 60×4 dataset into 60×2. It found three groups of 20 and no
noise, with ARI 1.0 and 1,770/1,770 independently checked pairs.
Trustworthiness at five neighbors was 0.9653846154. It used
549,385,717 of 650,000,000 fuel, took 3,351 ms after module
compilation, and returned 1,484 bytes. The exact same native module
was [reproduced](user-relink/guard-terminal.json) before this second
dataset was admitted; no cap changed and the guest was not replayed.

Use the [worked input](job-example.json) as a format example. Submit
one UTF-8 JSON object; it contains data only.

- `points`: 16–96 rows with 1–6 finite numeric features each, all rows
  the same width. Values must be from −10,000 to 10,000; rows must
  remain distinct after conversion to float32. Maximum input: 64 KiB.
- `min_cluster_size`: integer 5…rows, default 10.
- `min_samples`: integer 1…rows−1, default 4.
- `truth`: optional array of integer labels to calculate ARI. It never
  enters the embedding or clustering. Omit it for unlabeled data.

Layout settings are fixed to the verified dense Euclidean run with
10 neighbors, seed 11, 80 epochs and the pinned coefficients for the
legacy spread and minimum distance. Outputs are labels in input order,
memberships and a two-column embedding. Noise has label −1 and zero
membership. The observer computes trustworthiness independently and
checks any returned ARI against direct pair counting. Arbitrary datasets
need not have three groups, no noise, ARI 1, or trustworthiness above .90.

To generate the project for the ordinary LX project-archive interface
using the [recovered inputs](RECOVERY.md):

```sh
python3 -IB pack_user_wasi.py classical/project.zip classical/dependencies.zip "$HDBSCAN_SOURCE" "$SKLEARN_SOURCE" "$UMAP_SOURCE" my-job.json > my-project.zip
```

Use `my-project.zip` and the unchanged `classical/dependencies.zip`,
with entry module `lx_model`. No Python source from the input is
executed. The checked launcher `run_user_wasi.mjs` also accepts these
paths and the input JSON, in the same order as the [fresh launcher](RECOVERY.md).
By default it dry-checks the ZIP and source pins. For admission the
artifact must be the exact previously metered module. Set
`LX_UMAP_PROJECT_SHA` to the dry receipt’s project hash and use
`--admit`. Use the resulting JSON as `LX_UMAP_ADMISSION` for one
`--run` in a new receipt directory. Never resend an unresolved start.

No limits were raised: less than 32 MiB module, max 96 MiB linear
memory, fuel 650 million, output <4,000 bytes. These are hard limits,
not promises about performance or clustering quality for arbitrary
inputs. Keep real datasets and receipts private; only synthetic
examples are committed here.
