# Six independent upstream-source candidates (offline)

These six archives use unchanged Python source and original license bytes
from the official release commits in [source-lock.json](source-lock.json).
They are built separately, not installed or merged, and are not the PyPI
wheel bytes in the bulk queue. An upstream tag is not a dependency lock;
a passing host smoke test does not qualify the guest or its dependencies.
Each exact archive is under the offline 256 KiB intake ceiling.

- cachetools: access-ordered LRU eviction
- cycler: Cartesian product of plot styles
- typing-extensions: named type alias
- lazy-loader: lazy access to a standard-library module
- click: bounded CLI input and rejection
- tqdm: iteration without console output

From reviewed checkouts at the exact commits, one directory per
distribution as named in the lock, build and test:

```sh
python3 -I -B build_sources.py /path/to/checkouts /path/to/new-archives > prepared.json
python3 -I -B check_host.py /path/to/new-archives
```

`build_sources.py` reads tracked blobs directly by commit and retains
licenses, per-member hashes and archive digest. It does not run setup or
import package code. It tries every entry and returns nonzero after the
batch if preparation is incomplete. It will not overwrite an output ZIP.
Run in two different output directories to compare archive bytes; stored
ZIPs do not depend on zlib, and DEFLATE proofs record the zlib version.

[Source preparation evidence](source-preparation.json) contains the per-archive
identities; all six were rebuilt byte-identically in this environment.
[Host smoke evidence](host-smoke.json) asserts the actual import path
from each exact ZIP, in its own process. It is **not** a production
installation, Sites deployment, wheel-equivalence or full API claim.
