# packaging 26.4: offline source ZIP candidate

This standalone candidate qualifies selected PEP 440/508 operations in the **archived local WASI** runner. It is not a PyPI wheel, an installable distribution, a resolver, a new L1 built-in, or a change to the `dispatch/requirements-wheel-tools.txt` host lock (which remains packaging 25.0 on the integration base).

## Provenance and scope

- [Upstream release source](https://github.com/pypa/packaging/tree/19a13d0652ab358ac6be3f069a7fb2f1b304ac73), official annotated tag `26.4` object `940c403705c4cbe216b3b46442deba3e644deef6`. Source package tree `cbf367605d79ba4d42542b28759f0d43798eac08`; 23 package members and all three unmodified upstream license files in the ZIP. Metadata `Python >=3.10`, no runtime dependencies, Apache-2.0 OR BSD-2-Clause.
- The [PyPI release](https://pypi.org/project/packaging/26.4/#files) identifies `packaging-26.4-py3-none-any.whl` SHA-256 `81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2`. Its CDN timed out; the wheel was not obtained or verified. PyPI's publish-attestation commit `8fb1b46edad14e6fa2f0af581d65d7567f70e3b0` has `__version__ == "26.5.dev0"` in the Git tree. It is not the input pin for this candidate, and this observation does not establish what the wheel contains.
- Candidate SHA-256 `c62d37163e0d1ba34ba53cadbad8178121646b757cba04f7b1d18e26e6405cc0`, 135,907 compressed bytes (26 entries, 527,706 expanded bytes), reproduced byte-for-byte. Deflate output is checked against the known archive hash; the producing tools were CPython 3.12.16 and zlib 1.4. Do not accept a changed hash as the archived candidate.
- Host 3/3 tests: repeatable archive and exact source/version import, altered/missing/additional source and changed license refused, and existing output not overwritten. Exact archived WASI CPython 3.15.2 ran both copies, exit 0, no stderr, 273 B exact JSON, 94,494,470 and 94,497,914 fuel, 2.635 and 2.248 seconds locally. This was a test-only read-only ZIP adapter, not hosted dependency transport.
- Canary covers canonical project/extras, inclusive and exclusive boundaries, negative/local versions, compatible release, version normalization/epoch, explicit target markers, invalid grammar, and prerelease behavior. In 26.4 `contains("1.9rc1")` may accept a lone compatible candidate by default, while `prereleases=False` rejects it and `filter` selects stable results when available. The exclusive `<2` bound rejects `2.0rc1` even with prereleases explicitly enabled. A marker example is not transitive resolution.

## Reproduce

Use this directory as `CANDIDATE`. Fetch only the official public tag into a new scratch repo; check the tag resolves to the pinned commit before staging. After that, all steps run offline.

```sh
CANDIDATE=/absolute/path/to/this/directory
TEMP=$(mktemp -d)
mkdir "$TEMP/src"
git init -q "$TEMP/upstream"
git -C "$TEMP/upstream" fetch -q --depth=1 https://github.com/pypa/packaging.git \
  refs/tags/26.4:refs/tags/26.4
REF=19a13d0652ab358ac6be3f069a7fb2f1b304ac73
test "$(git -C "$TEMP/upstream" rev-parse 'refs/tags/26.4^{commit}')" = "$REF"
git -C "$TEMP/upstream" archive "$REF" src/packaging LICENSE LICENSE.APACHE LICENSE.BSD pyproject.toml \
  | tar -xf - -C "$TEMP/src"
python3 -I -S -B "$CANDIDATE/test_candidate.py" "$TEMP/src" -v
python3 -I -S -B "$CANDIDATE/prepare_source.py" "$TEMP/src" "$TEMP/packaging.zip"
node "$CANDIDATE/verify_prior_wasi.mjs" "$TEMP/packaging.zip" "$ARCHIVED_WASI_DIR"
```

The final command expects the same three frozen runtime and pinned shim assets as the neighboring [SortedContainers verifier](../sortedcontainers/verify_prior_wasi.mjs); it refuses mismatched bytes. No wheel, generated ZIP, upstream download, or runner binary belongs in this folder. Hosted deployment, allowlist/transfer qualification, and dependency solving remain untested.
