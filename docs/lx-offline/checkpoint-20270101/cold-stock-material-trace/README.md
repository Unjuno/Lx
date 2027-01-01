# Passive cold stock material trace and bounded reduction — source only

This is a generic source candidate, not an implemented interpreter/host integration and not a test of an original scientific workload. The bundled synthetic test uses invented logical file names, pins and observations only. It runs no Wasm, native compiler, source acquisition, filesystem or network actor.

## Observer boundary

Use only a future independently verified, exact read-only material filesystem adapter in the same cold native guest and exact unmodified fixture/inputs. The passive wrapper calls the original selected operation once and returns its exact original result or rethrows the original exception. Normalize only already observed result metadata. Never modify returned data, add guest imports, inject fake modules, access an external source, or change the fixture. A recording problem/overflow is sticky H in the trace evidence; it does not throw a new exception into the guest. Seal only after the actual stop and cleanup are independently known.

The observer must account for *all* relevant material path/FD operations, complete ordered directory enumerations, resolved module origins (including dynamic and delayed imports), and all file/resource reads through original terminal. File source identity and returned bytes must be bound to an immutable independently verified source manifest. A successful import trace or a list of modules at exit is not by itself full resource-read evidence. A raw read of an opaque ZIP is not an observed inner member read. Unknown import provenance, missing observer opportunities, opaque archive origin, partial directory pagination, late observations, unsupported operations or cleanup uncertainty are H. Do not infer complete resolved-import coverage merely from a generic interpreter audit hook. The actual observer and native built-in registry are separate unresolved integration evidence.

Canonical material paths are logical relative paths under explicitly selected roots, never host paths. Supply stock and generated source-only data separately from exact unchanged baseline material. No native object/shared library/bytecode/Wasm is admitted as candidate data. Actual baseline/native module and all exact identity pins are supplied and independently verified by the caller, not asserted by this reducer. Never use fixture code, input values, actual trace rows, result bytes, personal identifiers or credentials in public source storage.

## Normalized observations

The collector accepts these arrays, then prefixes a monotonically increasing sequence and stores bounded ASCII JSONL without file contents:

- `["lookup", logicalPath, "file"|"dir"|"missing"]`: exact lookup/stat/negative resolution.
- `["open", logicalFile, generationHandle]`, `["read"|"pread", handle, offset, requested, returned]`, `["seek", handle, oldOffset, newOffset]`, `["close", handle]`: unique per-open generation identity, not reusable numeric FD. Map all actual supported stock calls; unknown FDs or unobserved alias/renumber are H.
- `["readdir", logicalDirectory, orderedNames]`: complete exact child list after verified pagination. The reducer conservatively preserves the enumerated subtree, never manufactures empty file placeholders or assumes unused directory entries can be removed.
- `["import", moduleName, "file", logicalFile]`, `["import", moduleName, "namespace", orderedDirectoryList]`, or `["import", moduleName, "builtin"|"frozen", exactRegistryIdentitySHA256]`: resolved origin, not only a requested import name.

The empty path denotes the logical directory root only. Require actual normalized directory semantics; if dot entries or pagination cannot be normalized without loss of relevant semantics, hold. All handles must be closed/known on terminal. Keep actual trace authority and original scientific fixture separately private.

The reducer rehashes canonical exact source manifest rows, native registry rows, and the bounded event stream, requires exact caller-bound identity pins and independent proof predicates, and returns an observation-bound conservative candidate file roster with exact stock SHA, read summaries, required directory constraints, missing paths and candidate roster digest. The source code cannot independently establish the truth of observer or scientific evidence predicates. Its success marker is source-only, not actual/formal runtime admission.

## Route comparison and real package measurement

Compare exact candidate raw file count and bytes to the existing declared inline-dependency limits: directory at most 256 files, 2 MiB raw/container, individual file 1 MiB, 1024 nodes; at most three dependency ZIPs without directory or two with directory; each ZIP at most 128 entries including directories, 2 MiB expanded and 256 KiB wire, each file at most 1 MiB. The best theoretical combined inline bound is 512 file slots and 6 MiB expanded. These are upper bounds, not proof compressed wire fits.

For a real package candidate, supply an independently measured/reopened exact directory container pin and/or exact stock ZIP wire pin, exact regular file path/size/SHA rows, explicit directory entries, and independent exact contents-readback pins in the package-plan shape enforced by the reducer. It checks the partition, required directories, allowed ZIP data-resource types, count/raw/actual supplied wire limits and exact file hashes. It does not generate a ZIP, estimate compressed bytes or invent a container proof. An empty required directory cannot silently disappear. Explicitly empty directories must be genuinely empty: ancestor/descendant contradictions are rejected independently of source-row order, and the directory cap is enforced before each new insertion. Actual per-package measurement and independent source/reopened ZIP bytes are future separately selected work.

Changing directory/ZIP representation can alter import origins and resource behavior. The reducer never claims that route-cap fit proves equivalent original execution. Retain the full stock reference source and exact existing baseline; a later selected genuine same-guest cold candidate must preserve original result and observable material semantics under exact current runtime/resource/ABI authority. If the true closure does not fit, do not substitute native wheels, fake files, or dynamic executable loading.

## Reproduce the pure synthetic test

From this directory, run only the generic module's invented synthetic fixture:

```sh
node --input-type=module -e 'import {runColdStockMaterialSyntheticSelftest} from "./stock-cold-material-trace-reducer.mjs"; console.log(runColdStockMaterialSyntheticSelftest())'
```

No actual observer, native module, original fixture, execution or deployment is selected by this source checkpoint.
