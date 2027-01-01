# Arrow20 / WASI SDK34 source checkpoint

This directory preserves public-source-only reproducibility and pure tests. It is inert documentation, not a GitHub Actions workflow. It does not run CMake, a compiler, a linker, a guest, or a deployment.

## Existing public source

The following exact commits already preserve the selected public workflow/source on their separate branches. The checkpoint does not promote any of them to main or start a run.

| Scope | Commit |
| --- | --- |
| SDK34 contained tool metadata V5 | c5106210bdf06e576c0458f575e805248d78353f |
| Benign contained family V1.1 | cb35f5b7167072a9e0ac3a2fb270502ba460cd8e |
| Arrow configure V2.2 | 5c99bc80de33887b3fc8a430d320593e4f363476 |
| Arrow configure V2.4 | f98a514874e77e27dc5256dd94ab4a55bdeab780 |
| Arrow configure V2.5 | d94b467a0c4c2aca73975662dfd9da31eca5878e |
| Arrow configure V2.6 | 39132fefdacd50972d4366217232025298a8ac4b |
| Arrow configure V2.7.1 | dcae6e2028117c0eefb672698a0a852fbf078bed |

The final row contains the exact reviewed source at `.github/workflows/lx-arrow20-sdk34-contained-genuine-configure-v2-7-1.yml`. Public source SHA-256: `8c673154964cf77170aaf6021fe7cef9218e8bbab242d04815cc588ff65d5b5e`; Git blob: `9c727788d615192b19248d257dcc2dfed7193669`. This is a genuine configure diagnostic candidate, not completed scientific/runtime verification.

## Repeat the pure checks

From a worktree containing this directory:

```sh
python3 -I -B rc1-diagnostic-pure.py
```

The script uses synthetic inputs and mocked descriptors and clocks, including the previous diagnostic deadline bug and the one-line correction. It creates no real data files, performs no network requests, and starts no configure/native/guest actor. Dummy sentinel strings are deliberately fabricated test values; they are not user data.

To verify the already-published workflow as source only, use a local repository that contains the pinned commit:

```sh
git show dcae6e2028117c0eefb672698a0a852fbf078bed:.github/workflows/lx-arrow20-sdk34-contained-genuine-configure-v2-7-1.yml > /tmp/lx-public-arrow20-workflow.yml
python3 -I -B verify-workflow-source.py /tmp/lx-public-arrow20-workflow.yml
```

The verifier hashes the exact local public workflow, parses the inert Python controller and the three embedded source modules, and verifies their byte identities. Do not execute the workflow to run these source checks. Any actual workflow, source acquisition, build, or formal guest verification remains a separate decision.
