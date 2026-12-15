# 151 static linker plan

```sh
python3 -I -B plan151.py "$COMMANDS146" "$INPUTS146" "$C146" "$HIGHS_MANIFEST" \
  "$HISTORICAL_OUTPUT/candidate-inittab.c" --historical-output "$HISTORICAL_OUTPUT" > local-plan.json
```

Use a fresh local output directory; the tool exclusively creates the C file
and emits a local plan. The historical directory is supplied privately by the
operator; relocation is not attested. Exact predecessor argv, manifests,
constructor and donor bytes are mandatory. SHA-256 checks precede output.
Regenerate the predecessor command/input manifests with the deposited
146 gate. The script does not run a compiler or guest.

Keep generated argv, manifests of absolute input paths, working directory,
logs/link maps and shell command history out of Git. Do not infer a historical
path from a filename or accept a different hash due to relocation. Before any
separately authorized build, verify the thin indexes with the pinned LLVM
tools and check the emitted historical weak gate and output fingerprints.
