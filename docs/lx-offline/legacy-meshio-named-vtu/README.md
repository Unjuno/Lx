# Legacy meshio triangle, named VTU readback

The [original Linux engineering case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L38-L47) wrote one triangle with temperatures 1, 2 and 3, then checked its readback. [The earlier offline receipt](../meshio-vtu/README.md) used real meshio 5.3.5, narrowed to VTU and adapted to a memory stream, and checked the original and an extended case via stdout. This evidence is distinct: it exercises only the **original triangle** and returns its VTU bytes as a **named output**. It does not add a new original workflow to the frozen crosswalk.

- `meshio.Mesh`, `meshio.write` and `meshio.read` run in one actual **local** metered WASI guest; the original temporary path is replaced by a memory stream and an explicit output descriptor. The VTU-only adaptation is unchanged from the earlier candidate; no general filesystem and no other formats are claimed. NumPy is 2.5.4.
- The local v71 source project/receipt/named-output handlers used an independent in-process mock store, exact source pins, the tracked public mixed ZIP and dummy plot paths. Guest exit 0 and stop observed, 1.145 s and 154,926,954 of 650,000,000 fuel. There were no external calls.
- The same job, attempt and 955 archived bytes were read before and after **a simulated 24 hours**, with no additional guest, writes or resubmission. The independent bounded stdlib decoder (no meshio) verified 5 arrays and all 17 scalars, including coordinates, connectivity, cell type and temperature sum 6. SHA-256: `db4b592e1e0a1495488bf5cf146636ca281dd9480dc5b020432b4fd98cbe55bd`.
- This is not the deployed Worker, the hosted R2 contents, formal L1 admission, or actual retention across time or deployment. Individual old numerical and format parity is not byte-for-byte parity with an unpreserved Linux temporary file.

## Read saved evidence

From this directory:

```sh
node run_vtu.mjs --verify-saved /unused /unused /unused triangle-a
```

The saved-only mode uses no guest or network. The [start](triangle-a.started.json) and [terminal](triangle-a.terminal.json) fix the exact project/runtime pair and result. The project contains only the verified existing 13-file VTU source profile and the fixed entry.

With an independently verified local checkout of upstream meshio commit `b2ee99842e119901349fdeee06b5bf61e01f450a`, run `python3 -IB prepare.py /path/to/upstream /new/local/project.zip` to create the exact ZIP (72,794 bytes, SHA-256 `1d7fd6ccd0001d17ea8b10b33a8190d2702d70d300a950226c98dc20327a117a`). Package creation does not run a guest. A separate local replay requires a new journal and the exact v71 source and local dist used by this receipt; reconcile any unfinished start before running. Do not submit to a Site based on this evidence.
