# Recover the LX offline examples without deploying

The frozen source snapshot is
[`724a4a1f`](https://github.com/Unjuno/Lx/tree/724a4a1f5efc12d6a1d6cc35ba2f60ecea0c4cd3)
on `lx-wasi-library-expansion-offline`, continuing
[`6de7270`](https://github.com/Unjuno/Lx/tree/6de7270afd67236f78dfdad760458b7309843aa1).
This was confirmed separately from PR #1's head (then `ef673b7a`), main and
the current Site. Restoring these Git files is not recovering a live
workspace, all dependencies, deployments, or results.

## Fetch source once, then verify offline

Start in an empty authorized directory. The manifest covers tracked source,
tests, golden synthetic fixtures, readmes, and pinned evidence for the first
two offline batches, the allocation handoff exemplar, release staging
instructions, and the 58-wheel registry. After the optional ordinary Git fetch,
the verifier only hashes local files and never executes candidates.

```sh
CHECK=/absolute/path/to/this/directory
REF=724a4a1f5efc12d6a1d6cc35ba2f60ecea0c4cd3
WORK=$(mktemp -d)
git init -q "$WORK/Lx"
git -C "$WORK/Lx" fetch -q --no-tags --depth=1 https://github.com/Unjuno/Lx.git "$REF"
git -C "$WORK/Lx" checkout -q --detach FETCH_HEAD
test "$(git -C "$WORK/Lx" rev-parse HEAD)" = "$REF"
python3 -I -S -B "$CHECK/test_verify_recovery.py" -v
python3 -I -S -B "$CHECK/verify_recovery.py" \
  --manifest "$CHECK/snapshot-724a4a1f.json" --repo "$WORK/Lx"
```

Exit 0 confirms only the requested byte checks. Unspecified asset groups
remain `not_supplied`, appear in `unverified_external_groups`, and say nothing
about replayability. Exit 1 signals a
missing or mismatched source or explicitly supplied asset. Exit 2 means an
invalid manifest/invocation or an environment error. For byte-identical
recovery from an independently verified source export rather than Git, pass
its local tree to `--repo` and retain separate provenance for the export.

## What Git cannot recover here

Do not invent missing bytes or substitute a same-named runtime. `preflight-wasi`
and `legacy-wasi` pin **different** older WASI executables, stdlibs, and
shim bytes; neither is a fresh Site copy. Even the public tree's
`fixtures/site-wasi/site-wasi-runtime.mjs` does not match the archived legacy
loader required by these tests. The former compiled pyparsing source archive
and the original SortedContainers wheel are separate local inputs. The bulk
registry records version, byte count and SHA-256 for 58 approved legacy wheel
pins, not the wheels themselves. For source-built packages use the exact
public upstream Git objects and local builders from the registered recipes;
those neither produce nor substitute for the PyPI wheels.

If the original files are still present in already authorized storage, use
their containing directories, without copying binaries into the repository:

```sh
python3 -I -S -B "$CHECK/verify_recovery.py" \
  --manifest "$CHECK/snapshot-724a4a1f.json" --repo "$WORK/Lx" \
  --assets "preflight-wasi=$LOCAL_PREFLIGHT_WASI" \
  --assets "preflight-shim=$LOCAL_PREFLIGHT_SHIM" \
  --assets "legacy-wasi=$LOCAL_LEGACY_WASI" \
  --assets "pyparsing-origin=$LOCAL_PYPARSING_ORIGIN_ROOT" \
  --assets "sortedcontainers-wheel=$LOCAL_SORTEDCONTAINERS_WHEEL_DIR"
```

Pass only available aliases. Each alias must contain the paths in the pinned
manifest. Supply the actual, already authorized shim directory separately;
member symlinks within a supplied directory are refused. The five groups
are checked independently. This does not mark upstream source checkout or
generated ZIP possession as verified. External paths,
generated files, and receipts are not exported by the verifier.

| Example(s) | Exact inputs beyond saved source | Next optional offline check |
| --- | --- | --- |
| cmaes 0.13.1, toolz 1.2.0, attrs 26.1.0 | respective Git source pins and `legacy-wasi` | use the example builder and archived replay from its README |
| SortedContainers 2.4.0 | original pinned wheel, `preflight-wasi` + `preflight-shim` | build the standalone ZIP, then run the exact local replay |
| packaging 26.4 | pinned upstream release source, `preflight-wasi` + `preflight-shim` | recreate the source ZIP and run its pinned PEP 440/508 canary |
| pyparsing 3.3.3 | `pyparsing-origin` and `preflight-wasi` + `preflight-shim` | rebuild the pinned stdlib projection; it is not dependency transport |
| Fisher exact, Gaussian process, allocation handoff | synthetic inputs or scoped fixture code in Git | read each oracle/evidence file; run only its documented local tests |

After a source/assets check, a scoped archived replay is optional and is
not performed by this tool. Keep local vs hosted evidence separate. No
Sites, Codex, network of a running guest, deploy, installation, or private
data restore is required.
