# Genuine KMeans legacy workload in isolated LX WASI

**PASS for the fixed archived workload.** Real scikit-learn 1.9.1 KMeans and its compiled Lloyd kernel ran on the verified metered WASM and reviewed dependency ZIP. The old procedure's four points, explicit initial centers, single initialization, and seed 3 were kept. It returned centers `[[0,0.5],[10,10.5]]`, fit and prediction labels `[0,0,1,1]`, inertia `1.0`, and two iterations.

The [terminal receipt](kmeans-reviewed-fit-terminal.json) records exit 0, 312 bytes of stdout, no stderr, and 568,377,476 of 650,000,000 fuel in 17.148s. Declared guest memory was capped at 96 MiB; peak guest memory was not measured. The [separate overlay preflight](../overlay-preflight/README.md) validates artifact identity without compiling or starting a guest. The original pair's import failure is retained [separately](../python-closure/README.md).

This is not host-version parity with scikit-learn 1.6.1, a general scikit-learn compatibility guarantee, a result for other datasets, or a Sites deployment. Replay inputs and pinned artifacts are documented in the source and preflight. No large runtime binaries are tracked here.
