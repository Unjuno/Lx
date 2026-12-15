# LX archived WASI: PyYAML 6.0.4 configuration

This uses the actual pure-Python PyYAML **6.0.4** safe APIs in archived
CPython **3.15.2**/WASI. The source is
[the exact upstream release commit](https://github.com/yaml/pyyaml/commit/575f0e87bcc3b95f4df8da4aaddb0bef4e4553fc),
not the local host's installed version or an official wheel. GitHub
Contents provided the 19 original files listed in the lock after the
archive download timed out. Each selected Git blob is verified again
before packaging. The package has 17 unmodified `yaml/*.py` members and
the original MIT license; `setup.py` is checked for release identity but
not packaged or run. No libyaml extension is present.

## Exact fixtures and outcomes

The legacy `safe_dump` / `safe_load` job is
`{"name":"job","steps":[{"run":"a","n":2},{"run":"b","ok":true}],"when":null,"ratio":0.5}`.
The test also loads, dumps, and reloads this bounded scientific configuration:

```yaml
run: "007"
solver:
  mode: "off"
  steps: 3
  damping: 0.125
  enabled: true
  baseline: null
  grid: [0, 0.5, 1.0]
  series: ["α", "yes"]
```

Both checks compare nested values **and exact Python types**, so bool
cannot be confused with int, or `1.0` with `1`. The grid stays
int/float/float, `steps` int, `damping` float, `enabled` bool, `baseline`
None, and the quoted tokens and Unicode characters stay strings.
The separate harmless `!unknown_science_tag` control raises
`ConstructorError`; the fixture does not register any custom loader.

## Reproduce

Export the paths in [source-lock.json](source-lock.json) from exactly
`yaml/pyyaml@575f0e87bcc3b95f4df8da4aaddb0bef4e4553fc` into
`$EXACT_PYYAML_SOURCE`, retaining the path hierarchy. The packager reads
and hashes the exported files but does not install or fetch anything.

```sh
python3 -I -S -B prepare_source.py "$EXACT_PYYAML_SOURCE" "$NEW_PYYAML_ZIP" &&
node verify.mjs "$ARCHIVED_PREFLIGHT" "$NEW_PYYAML_ZIP"
```

The 18-member ZIP reproduced byte-for-byte: **41,591 B**, SHA-256
`6f20a732bb21a02270d8b2f75a710be13a0a5c80ed0c228c3f825da945ad7e3a`.
Observed **484 B** stdout, SHA-256
`0914ae3cb42c67043ab1e8bc0a82a6e2e14edc447d0fb80f9f4d5c4b34770fda`;
guest exit 0, empty stderr, no trap; one measured run 59,258,670 fuel
and 881 ms. No dependency blocks this bounded configuration round trip.

Native `CSafeLoader`/`CSafeDumper` were not available in this test.
No support claim is made for arbitrary custom tags or constructors,
YAML 1.2 scalar semantics, multi-document streams, malicious input
resource limits, the official wheel, or the current hosted dependency
route. No production call was made. Keep generated ZIPs outside Git.
